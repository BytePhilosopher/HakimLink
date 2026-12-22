"""HakimLink web app: a JSON API (Flask) plus a React + Tailwind frontend.

    python main.py --web          # then open http://127.0.0.1:5000

The React app lives in frontend/ and is built into hakimlink/web/dist,
which this server hands out for every non-API path. All data goes through
/api/... and uses the same MatchingEngine, AccountStore and validation
rules as the command-line app. Every change is saved to data/state.json
(requests, bookings, doctors) and data/users.json (accounts).

Automatic matching: with ``auto_match_every`` set (main.py sets it), a
background thread empties the request queue every few seconds, highest
priority first, and straight away when an emergency arrives. Waiting a few
seconds instead of matching each request the instant it arrives lets the
heap's urgency order decide who gets a scarce doctor. Each owner then gets a
notification (data/notifications.json): which doctor was assigned, or why
no doctor was available and what to try instead.

Security basics: passwords are hashed (auth.py), the session is a signed
HttpOnly cookie, every POST/PUT/DELETE must send the session's CSRF token
in an X-CSRF-Token header, logins lock for a minute after five failures,
and every endpoint checks the visitor's role.

Errors come back as JSON: {"errors": {field: message}} for invalid input
(status 400) and {"error": message} otherwise (401, 403, 404, 409).
"""

import datetime
import functools
import logging
import os
import secrets
import threading
import time

from flask import Flask, g, jsonify, request, send_from_directory, session
from werkzeug.exceptions import HTTPException

from hakimlink import matching, notifications, storage
from hakimlink.auth import (
    APPROVED, DEFAULT_USERS_PATH, PENDING, REJECTED, REMOVED, ROLE_LABELS, SIGNUP_ROLES,
    AccountStore,
)
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph as town_graph
from hakimlink.validation import (
    LICENSE_RULES, PASSWORD_RULES, PHONE_RULES, TIME_RULES, USERNAME_RULES,
    check_duration, clean, format_time, parse_doctor_name, parse_license,
    parse_organization_name, parse_person_name, parse_phone, parse_rate,
    parse_search_text, parse_specialty_name, parse_stars, parse_time, parse_username,
    password_problems, pick,
)

DIST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")
LANGUAGES = ["Amharic", "Afaan Oromo", "Tigrinya", "Somali", "Sidamo", "Afar",
             "Wolaytta", "Gurage", "Hadiyya", "English"]
URGENCY = [
    {"level": 0, "label": "Emergency", "meaning": "Life-threatening: needs a doctor now"},
    {"level": 1, "label": "Urgent", "meaning": "Needs a doctor today"},
    {"level": 2, "label": "Routine", "meaning": "Check-up or follow-up visit"},
]
STATUS_LABELS = {
    matching.WAITING: "Waiting",
    matching.BOOKED: "Booked",
    matching.VISITED: "Visited",
    matching.NOT_MATCHED: "Not matched",
    matching.WITHDRAWN: "Withdrawn",
    matching.CANCELLED: "Cancelled",
}
APPLICATION_LABELS = {PENDING: "Waiting for review", APPROVED: "Approved",
                      REJECTED: "Not approved", REMOVED: "Removed"}
ROLE_HINTS = {
    "patient": "Requesting care for yourself or family",
    "clinic": "A private clinic needing doctors",
    "health_center": "A public health center",
}
DEFAULT_AUTO_MATCH_SECONDS = 10
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 60


class ApiError(Exception):
    def __init__(self, status, message=None, errors=None):
        super().__init__(message)
        self.status, self.message, self.errors = status, message, errors


class FormErrors(dict):
    """field name -> message; ``check`` runs a parser and records its error."""

    def check(self, name, parse, raw, required=True):
        raw = "" if raw is None else str(raw).strip()
        if not raw:
            if required:
                self[name] = "This field is required."
            return None
        try:
            return parse(raw)
        except ValueError as exc:
            message = str(exc)
            self[name] = message[0].upper() + message[1:]
            return None

    def raise_if_any(self):
        if self:
            raise ApiError(400, "Please correct the highlighted fields.", errors=dict(self))


class AppState:
    """The engine, accounts and notifications the API shares, behind one lock."""

    def __init__(self, engine, accounts, state_path, notes):
        self.engine = engine
        self.accounts = accounts
        self.state_path = state_path
        self.notifications = notes
        self.matcher = None         # AutoMatcher, when automatic matching is on
        self.lock = threading.RLock()
        self.failed_logins = {}     # username -> (failures, locked_until)

    def reset(self):
        with self.lock:
            self.engine = storage.reset_state(self.state_path)
            self.notifications.clear()
            # Doctors approved since the sample data was made are no longer in
            # the registry: send them back to the admin's review list.
            for account in self.accounts.accounts():
                if (account.doctor_status == APPROVED
                        and self.engine.find_doctor(account.license) is None):
                    account.application.update(
                        status=PENDING, note="The demo data was reset; waiting for approval again.")
            self.accounts.save()

    def doctor_account(self, doctor):
        """The account linked to a registry doctor, or None (sample doctors have none)."""
        return self.accounts.by_license(doctor.license_number) if doctor else None

    # Every way a request gets processed goes through here, so its owner
    # is always told the result.
    def process_next(self):
        """Match the highest-priority waiting request; None if nobody waits."""
        with self.lock:
            result = self.engine.process_next_request()
            if result is not None:
                self.notify_outcome(result)
            return result

    def process_all(self):
        """Match everyone waiting; return (booked, not_matched)."""
        booked = not_matched = 0
        with self.lock:
            while (result := self.process_next()) is not None:
                if result.matched:
                    booked += 1
                else:
                    not_matched += 1
        return booked, not_matched

    def notify_outcome(self, result):
        req = result.request
        if req.owner is not None:
            self.notifications.add(req.owner, *outcome_notice(result), request_id=req.request_id)
        doctor_account = self.doctor_account(result.doctor) if result.matched else None
        if doctor_account is not None:
            patient = self.accounts.get(req.owner) if req.owner else None
            who = (f"{patient.name} ({req.requester}), {patient.phone}" if patient
                   else f"a {req.requester.lower()} (sample data)")
            self.notifications.add(
                doctor_account.username, notifications.ASSIGNED,
                f"New visit: {req.specialty} in {req.town}, {format_time(req.start)}",
                f"You are booked for {req.request_id} today, "
                f"{format_time(req.start)}–{format_time(req.end)} in {req.town}, for {who}. "
                f"Fee: {result.fee_etb:,.0f} ETB. Mark it as visited after the visit.",
                request_id=req.request_id)

    def notify_doctor_cancelled(self, request, doctor, by_whom):
        account = self.doctor_account(doctor)
        if account is not None:
            self.notifications.add(
                account.username, notifications.CANCELLED,
                f"Visit cancelled: {request.request_id}",
                f"Your visit in {request.town} today, {format_time(request.start)}–"
                f"{format_time(request.end)}, was cancelled {by_whom}. The time is free again.",
                request_id=request.request_id)

    def notify_cancelled(self, request_id, doctor, why):
        """Tell the owner that staff cancelled their booking with ``doctor``."""
        request = self.engine.request_info(request_id)[0]
        if request.owner is None:
            return
        slot = f"{format_time(request.start)}–{format_time(request.end)}"
        self.notifications.add(
            request.owner, notifications.CANCELLED,
            f"Booking cancelled: {doctor.name}",
            f"Your {request.specialty} booking with {doctor.name} today, {slot}, was "
            f"cancelled {why}. We are sorry. You can send a new request and we will "
            "find another doctor.",
            request_id=request_id)

    def notify_doctor_decision(self, account):
        app = account.application
        if app["status"] == APPROVED:
            self.notifications.add(
                account.username, notifications.APPROVED, "Your registration is approved",
                f"We checked license {account.license}. You are now listed as a "
                f"{app['specialty']} doctor in {account.town} and can be booked by patients.")
        else:
            title = ("Your profile was removed" if app["status"] == REMOVED
                     else "Your registration was not approved")
            self.notifications.add(account.username, notifications.REJECTED, title,
                                   f"Reason: {app['note']} You can correct your details and "
                                   "send them again.")


class AutoMatcher:
    """Background thread that processes the request queue on its own.

    It wakes every ``every`` seconds, or at once when ``wake()`` is called
    (an emergency was submitted), and matches everyone waiting.
    """

    def __init__(self, state, every, logger=None):
        self.state = state
        self.every = every
        self.logger = logger or logging.getLogger(__name__)
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="hakimlink-matcher", daemon=True)

    def start(self):
        self._thread.start()
        return self

    def wake(self):
        self._wake.set()

    def stop(self, timeout=5):
        self._stop.set()
        self._wake.set()
        self._thread.join(timeout)

    def _run(self):
        while not self._stop.is_set():
            self._wake.wait(self.every)
            self._wake.clear()
            if self._stop.is_set():
                break
            try:
                self.state.process_all()
            except Exception:       # keep matching later requests whatever happens
                self.logger.exception("Automatic matching failed")


# ------------------------------------------------------------- serializers

def _km(value):
    return None if value is None or value == float("inf") else value


def account_json(account):
    if account is None:
        return None
    return {
        "username": account.username, "role": account.role, "role_label": account.role_label,
        "name": account.name, "town": account.town, "phone": account.phone,
        "created": account.created, "is_admin": account.is_admin,
        "is_doctor": account.is_doctor, "license": account.license or None,
        "doctor_status": account.doctor_status,
    }


def application_json(account, engine):
    """A doctor's registration as the admin and the doctor see it."""
    app = account.application or {}
    existing = engine.find_doctor(account.license) if account.license else None
    return {
        "username": account.username, "name": account.name, "phone": account.phone,
        "town": account.town, "license": account.license,
        "specialty": app.get("specialty"), "languages": app.get("languages", []),
        "rate": app.get("rate"), "status": app.get("status"),
        "status_label": APPLICATION_LABELS.get(app.get("status"), app.get("status")),
        "note": app.get("note") or None, "submitted": app.get("submitted"),
        "reviewed": app.get("reviewed"), "reviewed_by": app.get("reviewed_by"),
        # Already in the registry (e.g. the sample data): the admin can compare.
        "registry": doctor_json(existing) if existing else None,
    }


def visit_json(accounts, entry):
    """One booking as the doctor sees it: who, where, when, and how to reach them."""
    req, status, outcome = entry
    patient = accounts.get(req.owner) if req.owner else None
    return {
        "id": str(req.request_id), "specialty": req.specialty, "town": req.town,
        "start": req.start, "end": req.end,
        "time": f"{format_time(req.start)}–{format_time(req.end)}",
        "urgency_label": URGENCY[req.urgency]["label"],
        "status": status, "status_label": STATUS_LABELS.get(status, status),
        "patient": {
            "name": patient.name if patient else f"{req.requester} (sample data)",
            "type": req.requester,
            # The phone is shared only while the visit is on, or for the record after it.
            "phone": patient.phone if patient and status != matching.CANCELLED else None,
        },
        "distance_km": _km(outcome.distance_km), "fee_etb": outcome.fee_etb,
    }


def doctor_json(doctor, distance=None):
    return {
        "license": doctor.license_number, "name": doctor.name, "specialty": doctor.specialty,
        "town": doctor.town, "rate": doctor.rate, "languages": list(doctor.languages),
        "verified": doctor.verified, "rating": round(doctor.rating, 2),
        "rating_count": doctor.rating_count, "distance_km": _km(distance),
    }


def request_json(engine, accounts, req, status, outcome):
    data = {
        "id": str(req.request_id), "specialty": req.specialty, "town": req.town,
        "urgency": req.urgency, "urgency_label": URGENCY[req.urgency]["label"],
        "start": req.start, "end": req.end, "time": f"{format_time(req.start)}–{format_time(req.end)}",
        "status": status, "status_label": STATUS_LABELS.get(status, status),
        "requester": req.requester, "owner": req.owner,
        "queue_position": engine.queue_position(req.request_id) if status == matching.WAITING else None,
        "rating_given": engine.rating_for(req.request_id),
    }
    if req.owner is None:
        data["requested_by"] = f"{req.requester} (sample data)"
    else:
        account = accounts.get(req.owner)
        data["requested_by"] = f"{account.name if account else 'Deleted account'} · {req.requester}"
    if outcome is not None:
        data["doctor"] = doctor_json(outcome.doctor) if outcome.doctor else None
        data["distance_km"] = _km(outcome.distance_km)
        data["fee_etb"] = outcome.fee_etb
        data["reason"] = outcome.reason
        if outcome.alternative_slot is not None and outcome.suggested_doctor is not None:
            data["suggestion"] = {"doctor": outcome.suggested_doctor.name,
                                  "from": format_time(outcome.alternative_slot)}
    return data


def outcome_notice(result):
    """(kind, title, message) telling a request's owner how it was processed."""
    req = result.request
    slot = f"{format_time(req.start)}–{format_time(req.end)}"
    if result.matched:
        doctor = result.doctor
        where = (f"from {doctor.town}, {result.distance_km:g} km away" if result.distance_km
                 else f"from {doctor.town}, in your town")
        return (notifications.BOOKED,
                f"Doctor assigned: {doctor.name}",
                f"Your {req.specialty} request ({req.request_id}) is booked. {doctor.name} "
                f"will come {where}, today {slot}. Cost: {result.fee_etb:,.0f} ETB.")

    rid = req.request_id
    if result.reason == matching.NO_SPECIALTY:
        title = f"No {req.specialty} doctor available"
        message = (f"There is no {req.specialty} doctor registered on HakimLink right now, "
                   f"so request {rid} could not be booked. Try a General Practice doctor or "
                   "your nearest health center.")
    elif result.reason == matching.UNREACHABLE:
        title = f"No {req.specialty} doctor can reach {req.town}"
        message = (f"No verified {req.specialty} doctor can reach {req.town} by road right "
                   f"now, so request {rid} could not be booked. Try another specialty or "
                   "your nearest health center.")
    elif result.reason == matching.ALL_BOOKED:
        title = f"{req.specialty} doctors are busy at {format_time(req.start)}"
        message = (f"Every {req.specialty} doctor near {req.town} is already booked for "
                   f"{slot}, so request {rid} could not be booked.")
        if result.suggested_doctor is not None and result.alternative_slot is not None:
            message += (f" {result.suggested_doctor.name} ({result.suggested_doctor.town}) is "
                        f"free from {format_time(result.alternative_slot)}: send a new "
                        "request for that time.")
        else:
            message += " Send a new request for another time."
    else:
        title = "We could not find a doctor"
        message = f"Request {rid} could not be booked: {result.reason}"
    return notifications.NOT_MATCHED, title, message


def describe_event(event):
    """{kind, text} for one activity-log entry."""
    kind = event.get("type", "event")
    doctor = event.get("doctor")
    name = getattr(doctor, "name", "Unknown doctor")
    if kind == "removal":
        text = f"{name} ({getattr(doctor, 'license_number', '?')}) was removed"
    else:
        start, end = event.get("start"), event.get("end")
        slot = f"{format_time(start)}–{format_time(end)}" if start is not None else ""
        if kind == "booking":
            req = event.get("request")
            town = getattr(req, "town", getattr(doctor, "town", ""))
            km = event.get("distance_km")
            text = f"{name} booked {slot} for a request in {town}" + (
                f" ({km:g} km away)" if km is not None else "")
        elif kind == "cancellation":
            text = f"{name}'s booking {slot} was cancelled"
        elif kind == "visit":
            req = event.get("request")
            text = f"{name} completed the visit {slot} in {getattr(req, 'town', '')}".rstrip()
        else:
            text = f"{kind} {name} {slot}"
    return {"kind": kind, "text": text}


# ------------------------------------------------------------------- app

def create_app(engine=None, accounts=None, state_path=storage.DEFAULT_STATE_PATH,
               users_path=DEFAULT_USERS_PATH, secret_key=None, dist_dir=DIST_DIR,
               notifications_path=None, auto_match_every=0):
    """Build the Flask app.

    ``auto_match_every``: seconds between automatic matching rounds; 0 (the
    default, used by tests) leaves matching to the admin's buttons.
    ``notifications_path`` defaults to notifications.json next to state.json.
    """
    app = Flask(__name__, static_folder=None)
    app.config.update(
        SECRET_KEY=secret_key or os.environ.get("HAKIMLINK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.json.sort_keys = False       # keep the order the API builds (e.g. status filters)
    if engine is None:
        engine = storage.open_engine(state_path)
    if accounts is None:
        accounts = AccountStore.from_file(users_path)
    if notifications_path is None:
        notifications_path = os.path.join(os.path.dirname(state_path) or ".", "notifications.json")
    state = AppState(engine, accounts, state_path,
                     notifications.NotificationStore(notifications_path))
    app.extensions["hakimlink"] = state
    if auto_match_every and auto_match_every > 0:
        state.matcher = AutoMatcher(state, auto_match_every, app.logger).start()

    # ------------------------------------------------------------ plumbing

    @app.before_request
    def _before():
        if not request.path.startswith("/api/"):
            return None
        state.lock.acquire()
        g.locked = True
        g.engine = state.engine
        g.accounts = state.accounts
        username = session.get("user")
        g.account = state.accounts.get(username) if username else None
        if username and g.account is None:
            session.pop("user", None)
        # The token is created only by GET /api/session. If every response could
        # create one, two requests sent at once on a first visit would each set a
        # different token and the browser would keep whichever cookie came last.
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            token = session.get("csrf")
            if not token or request.headers.get("X-CSRF-Token") != token:
                raise ApiError(403, "Your session expired. Reload the page and try again.")
        return None

    @app.teardown_request
    def _after(_exc=None):
        if g.pop("locked", False):
            state.lock.release()

    @app.errorhandler(ApiError)
    def _api_error(error):
        body = {"error": error.message}
        if error.errors:
            body["errors"] = error.errors
        return jsonify(body), error.status

    @app.errorhandler(HTTPException)
    def _http_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": error.description}), error.code
        return error

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ApiError(400, "Send the data as a JSON object.")
        return data

    def login_required(role=None):
        def decorate(view):
            @functools.wraps(view)
            def wrapped(*args, **kwargs):
                if g.account is None:
                    raise ApiError(401, "Please log in first.")
                if role == "admin" and not g.account.is_admin:
                    raise ApiError(403, "This is for administrators.")
                if role == "user" and g.account.role not in SIGNUP_ROLES:
                    raise ApiError(403, "This is for patient, clinic and health-center accounts.")
                if role == "doctor" and not g.account.is_doctor:
                    raise ApiError(403, "This is for doctor accounts.")
                return view(*args, **kwargs)
            return wrapped
        return decorate

    def towns():
        return list(town_graph.towns)

    def find_doctor_or_404(license_number):
        doctor = g.engine.find_doctor(license_number.upper())
        if doctor is None:
            raise ApiError(404, f"No doctor is registered with license {license_number.upper()}.")
        return doctor

    def distances_from(town):
        try:
            return town_graph.dijkstra(town) if town else {}
        except ValueError:
            return {}

    def req_json(entry):
        return request_json(g.engine, g.accounts, *entry)

    # ------------------------------------------------------------- session

    @app.get("/api/session")
    def get_session():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return {"user": account_json(g.account), "csrf": session["csrf"]}

    @app.get("/api/meta")
    def get_meta():
        return {
            "towns": towns(),
            "specialties": g.engine.specialties(),
            "languages": LANGUAGES,
            "urgency": URGENCY,
            "statuses": STATUS_LABELS,
            "roles": [{"value": r, "label": ROLE_LABELS[r], "hint": ROLE_HINTS[r]}
                      for r in SIGNUP_ROLES],
            "auto_match_every": state.matcher.every if state.matcher else None,
            "rules": {"username": USERNAME_RULES, "password": PASSWORD_RULES,
                      "phone": PHONE_RULES, "time": TIME_RULES, "license": LICENSE_RULES},
        }

    @app.post("/api/login")
    def login():
        data = body()
        username = clean(data.get("username"))
        password = data.get("password") or ""
        failures, locked_until = state.failed_logins.get(username, (0, 0))
        if locked_until > time.time():
            wait = int(locked_until - time.time()) + 1
            raise ApiError(429, f"Too many failed attempts. Try again in {wait} seconds.")
        account = g.accounts.authenticate(username, password)
        if account is None:
            failures += 1
            locked = time.time() + LOCKOUT_SECONDS if failures >= MAX_FAILED_LOGINS else 0
            state.failed_logins[username] = (0 if locked else failures, locked)
            raise ApiError(401, "Wrong username or password.")
        state.failed_logins.pop(username, None)
        _start_session(account)
        return {"user": account_json(account), "csrf": session["csrf"]}

    def _start_session(account):
        session.clear()
        session["user"] = account.username
        session["csrf"] = secrets.token_urlsafe(32)

    @app.post("/api/signup")
    def signup():
        data = body()
        errors = FormErrors()

        def available(raw):
            username = parse_username(raw, for_signup=True)
            if g.accounts.exists(username):
                raise ValueError(f"the username {username!r} is already taken.")
            return username

        username = errors.check("username", available, data.get("username"))
        role = errors.check("role", lambda raw: _choice(raw, SIGNUP_ROLES), data.get("role"))
        name_parser = parse_person_name if role in (None, "patient") else parse_organization_name
        name = errors.check("name", name_parser, data.get("name"))
        town = errors.check("town", lambda raw: pick(raw, towns(), "town"), data.get("town"))
        phone = errors.check("phone", parse_phone, data.get("phone"))
        password = data.get("password") or ""
        password_error = _password_error(password, username or "")
        if password_error:
            errors["password"] = password_error
        elif (data.get("password2") or "") != password:
            errors["password2"] = "The two passwords do not match."
        errors.raise_if_any()
        account = g.accounts.create(username, password, role, name=name, town=town, phone=phone)
        _start_session(account)
        return {"user": account_json(account), "csrf": session["csrf"]}, 201

    def parse_application(data):
        """Validate a doctor's sign-up or corrected application; FormErrors on problems."""
        errors = FormErrors()
        engine = g.engine
        me = g.account.username if g.account else None

        def free_license(raw):
            license_number = parse_license(raw)
            holder = g.accounts.by_license(license_number)
            if holder is not None and holder.username != me:
                raise ValueError(f"license {license_number} already belongs to another account. "
                                 "If it is yours, contact HakimLink.")
            return license_number

        values = {
            "name": errors.check("name", parse_doctor_name, data.get("name")),
            "license": errors.check("license", free_license, data.get("license")),
            "specialty": errors.check(
                "specialty", lambda raw: pick(raw, list(engine.specialties()), "specialty"),
                data.get("specialty")),
            "town": errors.check("town", lambda raw: pick(raw, towns(), "town"), data.get("town")),
            "phone": errors.check("phone", parse_phone, data.get("phone")),
            "rate": errors.check("rate", parse_rate, data.get("rate")),
        }
        languages = data.get("languages")
        if not isinstance(languages, list) or not languages:
            errors["languages"] = "Choose at least one language."
        elif any(lang not in LANGUAGES for lang in languages):
            errors["languages"] = "Choose languages from the list."
        values["languages"] = [lang for lang in LANGUAGES if lang in (languages or [])]
        return values, errors

    def new_application(values):
        return {"specialty": values["specialty"], "languages": values["languages"],
                "rate": values["rate"], "status": PENDING, "note": "",
                "submitted": _now(), "reviewed": None, "reviewed_by": None}

    @app.post("/api/signup/doctor")
    def signup_doctor():
        data = body()
        values, errors = parse_application(data)

        def available(raw):
            username = parse_username(raw, for_signup=True)
            if g.accounts.exists(username):
                raise ValueError(f"the username {username!r} is already taken.")
            return username

        username = errors.check("username", available, data.get("username"))
        password = data.get("password") or ""
        password_error = _password_error(password, username or "")
        if password_error:
            errors["password"] = password_error
        elif (data.get("password2") or "") != password:
            errors["password2"] = "The two passwords do not match."
        if data.get("confirm") is not True:
            errors["confirm"] = "Confirm that the license is yours and the details are true."
        errors.raise_if_any()
        account = g.accounts.create(
            username, password, "doctor", name=values["name"], town=values["town"],
            phone=values["phone"], license=values["license"],
            application=new_application(values))
        _start_session(account)
        return {"user": account_json(account), "csrf": session["csrf"]}, 201

    @app.post("/api/logout")
    def logout():
        session.clear()
        session["csrf"] = secrets.token_urlsafe(32)
        return {"user": None, "csrf": session["csrf"]}

    @app.post("/api/account/password")
    @login_required()
    def change_password():
        data = body()
        account = g.account
        current = data.get("current_password") or ""
        new = data.get("new_password") or ""
        errors = FormErrors()
        if g.accounts.authenticate(account.username, current) is None:
            errors["current_password"] = "The current password is wrong."
        elif new == current:
            errors["new_password"] = "The new password must be different."
        elif _password_error(new, account.username):
            errors["new_password"] = _password_error(new, account.username)
        elif (data.get("new_password2") or "") != new:
            errors["new_password2"] = "The two passwords do not match."
        errors.raise_if_any()
        g.accounts.change_password(account.username, current, new)
        return {"message": "Password changed."}

    @app.post("/api/account/profile")
    @login_required("user")
    def change_profile():
        data = body()
        errors = FormErrors()
        town = errors.check("town", lambda raw: pick(raw, towns(), "town"), data.get("town"))
        phone = errors.check("phone", parse_phone, data.get("phone"))
        errors.raise_if_any()
        g.account.town, g.account.phone = town, phone
        g.accounts.save()
        return {"user": account_json(g.account), "message": "Profile updated."}

    # ------------------------------------------------------------- doctors

    @app.get("/api/doctors")
    @login_required()
    def list_doctors():
        engine = g.engine
        args = request.args
        errors = FormErrors()
        town = errors.check("town", lambda raw: pick(raw, towns(), "town"),
                            args.get("town") or g.account.town or "Addis Ababa")
        if args.get("q"):
            text = errors.check("q", parse_search_text, args.get("q"))
            errors.raise_if_any()
            exact = engine.find_doctor(text.upper())
            if exact is not None:
                return {"exact": exact.license_number}
            distances = distances_from(town)
            results = [doctor_json(d, distances.get(d.town)) for d in engine.search_doctors(text)]
            return {"title": f"Doctors matching “{text}”", "town": town, "results": results}
        specialty = errors.check(
            "specialty", lambda raw: pick(raw, list(engine.specialties()), "specialty"),
            args.get("specialty"))
        errors.raise_if_any()
        results = [doctor_json(d, km) for km, d in engine.doctors_near(specialty, town)]
        return {"title": f"{specialty} doctors nearest to {town}", "town": town,
                "results": results}

    @app.get("/api/doctors/<license_number>")
    @login_required()
    def get_doctor(license_number):
        doctor = find_doctor_or_404(license_number)
        from_town = None if g.account.is_admin else g.account.town
        distance = distances_from(from_town).get(doctor.town)
        bookings = g.engine.doctor_schedule(doctor.license_number)
        return {
            "doctor": doctor_json(doctor, distance),
            "from_town": from_town,
            "bookings": [{"start": s, "end": e, "time": f"{format_time(s)}–{format_time(e)}"}
                         for s, e in bookings],
            "next_free": format_time(g.engine.next_free_slot(doctor.license_number, 8, 1)),
        }

    # ------------------------------------------------------------ requests

    def parse_request(data):
        errors = FormErrors()
        specialties = list(g.engine.specialties())
        values = {
            "specialty": errors.check("specialty",
                                      lambda raw: pick(raw, specialties, "specialty"),
                                      data.get("specialty")),
            "town": errors.check("town", lambda raw: pick(raw, towns(), "town"), data.get("town")),
            "urgency": errors.check("urgency", lambda raw: _choice(raw, ("0", "1", "2")),
                                    data.get("urgency")),
            "start": errors.check("start", parse_time, data.get("start")),
        }
        if values["start"] is not None:
            values["end"] = errors.check(
                "end",
                lambda raw: check_duration(values["start"],
                                           parse_time(raw, allow_midnight_end=True)),
                data.get("end"))
        else:
            values["end"] = errors.check("end", lambda raw: raw, data.get("end"))
        errors.raise_if_any()
        values["urgency"] = int(values["urgency"])
        return values

    @app.post("/api/requests/review")
    @login_required("user")
    def review_request():
        values = parse_request(body())
        nearby = [(km, d) for km, d in g.engine.doctors_near(values["specialty"], values["town"])
                  if d.verified]
        hours = values["end"] - values["start"]
        fees = [d.rate * hours for _, d in nearby]
        return {
            "specialty": values["specialty"], "town": values["town"],
            "urgency": URGENCY[values["urgency"]],
            "time": f"{format_time(values['start'])}–{format_time(values['end'])}",
            "hours": hours,
            "doctors": len(nearby),
            "nearest_km": nearby[0][0] if nearby else None,
            "nearest_town": nearby[0][1].town if nearby else None,
            "fee_min": min(fees) if fees else None,
            "fee_max": max(fees) if fees else None,
        }

    @app.post("/api/requests")
    @login_required("user")
    def create_request():
        values = parse_request(body())
        engine = g.engine
        req = Request(
            request_id=engine.next_request_id(), requester=g.account.role_label,
            town=values["town"], specialty=values["specialty"], urgency=values["urgency"],
            start=values["start"], end=values["end"],
            arrival_time=engine.next_arrival_time(), owner=g.account.username,
        )
        engine.submit_request(req)
        if state.matcher is not None:
            if req.urgency == 0:
                state.matcher.wake()    # emergencies do not wait for the next round
            message = (f"Request {req.request_id} sent. We are finding the nearest "
                       f"{req.specialty} doctor now and will notify you here in a moment.")
        else:
            position = engine.queue_position(req.request_id)
            message = (f"Request {req.request_id} submitted. It is number {position} in the "
                       "queue; emergencies are served first.")
        return {"request": req_json(engine.request_info(req.request_id)),
                "message": message}, 201

    @app.get("/api/requests/mine")
    @login_required("user")
    def my_requests():
        entries = reversed(g.engine.requests_for(g.account.username))
        return {"requests": [req_json(e) for e in entries]}

    @app.post("/api/requests/<request_id>/cancel")
    @login_required("user")
    def cancel_request(request_id):
        try:
            status = g.engine.withdraw_request(request_id, owner=g.account.username)
        except KeyError:
            raise ApiError(404, "No such request.") from None
        except ValueError as exc:
            raise ApiError(409, str(exc)) from None
        if status == matching.CANCELLED:
            req, _, outcome = g.engine.request_info(request_id)
            state.notify_doctor_cancelled(req, outcome.doctor, "by the patient")
            message = f"Request {request_id} cancelled; the doctor's time slot is free again."
        else:
            message = f"Request {request_id} cancelled and removed from the queue."
        return {"message": message, "request": req_json(g.engine.request_info(request_id))}

    @app.post("/api/requests/<request_id>/rate")
    @login_required("user")
    def rate_request(request_id):
        errors = FormErrors()
        stars = errors.check("stars", parse_stars, body().get("stars"))
        errors.raise_if_any()
        try:
            average = g.engine.rate_request(request_id, stars, owner=g.account.username)
        except KeyError:
            raise ApiError(404, "No such request.") from None
        except ValueError as exc:
            raise ApiError(409, str(exc)) from None
        doctor = g.engine.request_info(request_id)[2].doctor
        return {"message": f"Thank you. {doctor.name}'s average rating is now {average:.1f}/5.",
                "request": req_json(g.engine.request_info(request_id))}

    # ------------------------------------------------------- notifications

    @app.get("/api/notifications")
    @login_required()
    def my_notifications():
        store = state.notifications
        return {"unread": store.unread_count(g.account.username),
                "notifications": store.for_user(g.account.username)}

    @app.post("/api/notifications/read")
    @login_required()
    def read_notifications():
        ids = body().get("ids")
        if ids is not None and (not isinstance(ids, list)
                                or not all(isinstance(i, int) and not isinstance(i, bool)
                                           for i in ids)):
            raise ApiError(400, "Send ids as a list of numbers, or leave it out for all.")
        state.notifications.mark_read(g.account.username, ids)
        return {"unread": state.notifications.unread_count(g.account.username)}

    # -------------------------------------------------------------- doctor

    def my_registry_entry():
        """The signed-in doctor's registry profile; 403 unless approved."""
        doctor = g.engine.find_doctor(g.account.license)
        if g.account.doctor_status != APPROVED or doctor is None:
            raise ApiError(403, "Your registration has not been approved yet.")
        return doctor

    @app.get("/api/doctor/me")
    @login_required("doctor")
    def doctor_home():
        account, engine = g.account, g.engine
        doctor = engine.find_doctor(account.license)
        approved = account.doctor_status == APPROVED and doctor is not None
        visits = [visit_json(g.accounts, e) for e in engine.requests_for_doctor(account.license)] \
            if approved else []
        upcoming = sorted((v for v in visits if v["status"] == matching.BOOKED),
                          key=lambda v: (v["start"], v["id"]))
        done = [v for v in reversed(visits) if v["status"] != matching.BOOKED]
        return {
            "application": application_json(account, engine),
            "profile": doctor_json(doctor) if approved else None,
            "upcoming": upcoming,
            "history": done,
            "stats": {
                "upcoming": len(upcoming),
                "visited": sum(v["status"] == matching.VISITED for v in visits),
                "earned_etb": sum(v["fee_etb"] or 0 for v in visits
                                  if v["status"] == matching.VISITED),
            },
        }

    @app.put("/api/doctor/application")
    @login_required("doctor")
    def doctor_resubmit():
        account = g.account
        if account.doctor_status == APPROVED:
            raise ApiError(409, "You are already approved. Ask an admin to change your profile.")
        values, errors = parse_application(body())
        errors.raise_if_any()
        account.name, account.town, account.phone = values["name"], values["town"], values["phone"]
        account.license = values["license"]
        account.application = new_application(values)
        g.accounts.save()
        return {"user": account_json(account),
                "application": application_json(account, g.engine),
                "message": "Sent. An admin will check your license and reply here."}

    @app.post("/api/doctor/visits/<request_id>/visited")
    @login_required("doctor")
    def doctor_mark_visited(request_id):
        doctor = my_registry_entry()
        try:
            g.engine.mark_visited(request_id, license_number=doctor.license_number)
        except KeyError:
            raise ApiError(404, "This visit is not one of yours.") from None
        except ValueError as exc:
            raise ApiError(409, str(exc)) from None
        entry = g.engine.request_info(request_id)
        req = entry[0]
        if req.owner is not None:
            state.notifications.add(
                req.owner, notifications.VISITED, f"Visit completed: {doctor.name}",
                f"{doctor.name} marked your visit today, {format_time(req.start)}–"
                f"{format_time(req.end)}, as done. How was it? You can now rate the doctor "
                "on My requests.", request_id=req.request_id)
        return {"message": f"Visit {request_id} marked as done. Thank you!",
                "visit": visit_json(g.accounts, entry)}

    # --------------------------------------------------------------- admin

    @app.get("/api/admin/dashboard")
    @login_required("admin")
    def admin_dashboard():
        engine = g.engine
        counts = {}
        for _, status, _ in engine.submitted_requests():
            counts[status] = counts.get(status, 0) + 1
        doctors = engine.all_doctors()
        pending = engine.pending_requests()
        return {
            "doctors": len(doctors),
            "verified": sum(d.verified for d in doctors),
            "accounts": len(g.accounts),
            "counts": counts,
            "pending_total": len(pending),
            "queue": [req_json(engine.request_info(r.request_id)) for r in pending[:12]],
            "activity": [describe_event(e) for e in list(engine.activity_log or [])[:8]],
            "auto_match_every": state.matcher.every if state.matcher else None,
            "doctor_signups": sum(a.doctor_status == PENDING for a in g.accounts.accounts()),
        }

    @app.post("/api/admin/process")
    @login_required("admin")
    def admin_process():
        result = state.process_next()
        if result is None:
            return {"matched": None, "message": "The request queue is empty."}
        rid = result.request.request_id
        if result.matched:
            message = (f"{rid} booked: {result.doctor.name} ({result.doctor.town}, "
                       f"{result.distance_km:g} km), {format_time(result.start)}–"
                       f"{format_time(result.end)}, {result.fee_etb:,.0f} ETB.")
        else:
            message = f"{rid} not matched: {result.reason}"
            if result.alternative_slot is not None and result.suggested_doctor is not None:
                message += (f" Suggested: {result.suggested_doctor.name} from "
                            f"{format_time(result.alternative_slot)}.")
        return {"matched": result.matched, "message": message,
                "request": req_json(g.engine.request_info(rid))}

    @app.post("/api/admin/process-all")
    @login_required("admin")
    def admin_process_all():
        booked, not_matched = state.process_all()
        if booked + not_matched == 0:
            return {"booked": 0, "not_matched": 0, "message": "Nobody is waiting."}
        message = f"Done: {booked} request{'s' if booked != 1 else ''} got a doctor"
        if not_matched:
            message += f", {not_matched} could not be matched"
        return {"booked": booked, "not_matched": not_matched, "message": message + "."}

    @app.post("/api/admin/reset")
    @login_required("admin")
    def admin_reset():
        state.reset()
        return {"message": "Demo data reset: doctors and requests are back to the sample "
                           "files. Accounts were kept."}

    @app.get("/api/admin/requests")
    @login_required("admin")
    def admin_requests():
        wanted = request.args.get("status", "")
        if wanted and wanted not in STATUS_LABELS:
            raise ApiError(404, "Unknown status filter.")
        entries = [e for e in reversed(g.engine.submitted_requests())
                   if not wanted or e[1] == wanted]
        return {"requests": [req_json(e) for e in entries]}

    @app.get("/api/admin/doctors")
    @login_required("admin")
    def admin_doctors():
        q = request.args.get("q", "")
        if q:
            errors = FormErrors()
            text = errors.check("q", parse_search_text, q)
            errors.raise_if_any()
            doctors = g.engine.search_doctors(text)
        else:
            doctors = g.engine.all_doctors()
        return {"doctors": [doctor_json(d) for d in doctors]}

    def parse_doctor(data, new):
        engine = g.engine
        errors = FormErrors()
        values = {}
        if new:
            def new_license(raw):
                license_number = parse_license(raw)
                if engine.find_doctor(license_number) is not None:
                    raise ValueError(f"license {license_number} is already registered.")
                return license_number
            values["license_number"] = errors.check("license", new_license, data.get("license"))
        values["name"] = errors.check("name", parse_doctor_name, data.get("name"))
        known = {name.lower(): name for name in engine.specialties()}

        def specialty(raw):
            name = parse_specialty_name(raw)
            return known.get(name.lower(), name)

        values["specialty"] = errors.check("specialty", specialty, data.get("specialty"))
        values["town"] = errors.check("town", lambda raw: pick(raw, towns(), "town"),
                                      data.get("town"))
        languages = data.get("languages")
        if not isinstance(languages, list) or not languages:
            errors["languages"] = "Choose at least one language."
            languages = []
        elif any(lang not in LANGUAGES for lang in languages):
            errors["languages"] = "Choose languages from the list."
        values["languages"] = [lang for lang in LANGUAGES if lang in languages]
        values["rate"] = errors.check("rate", parse_rate, data.get("rate"))
        if not isinstance(data.get("verified"), bool):
            errors["verified"] = "Say whether the license is verified."
        values["verified"] = data.get("verified") is True
        errors.raise_if_any()
        return values

    @app.post("/api/admin/doctors")
    @login_required("admin")
    def admin_create_doctor():
        doctor = Doctor(**parse_doctor(body(), new=True))
        if not g.engine.register_doctor(doctor):
            raise ApiError(400, errors={"license": "This license is already registered."})
        return {"doctor": doctor_json(doctor),
                "message": f"Registered {doctor.name} ({doctor.license_number})."}, 201

    @app.put("/api/admin/doctors/<license_number>")
    @login_required("admin")
    def admin_update_doctor(license_number):
        doctor = find_doctor_or_404(license_number)
        values = parse_doctor(body(), new=False)
        changes = {k: v for k, v in values.items() if v != getattr(doctor, k)}
        if changes:
            g.engine.update_doctor(doctor.license_number, **changes)
            message = f"Updated {doctor.name}: {', '.join(changes)}."
        else:
            message = "Nothing changed."
        return {"doctor": doctor_json(doctor), "message": message}

    @app.delete("/api/admin/doctors/<license_number>")
    @login_required("admin")
    def admin_remove_doctor(license_number):
        doctor = find_doctor_or_404(license_number)
        schedule = g.engine.doctor_schedule(doctor.license_number)
        affected = [g.engine.booked_request_id(doctor.license_number, s, e) for s, e in schedule]
        bookings = len(schedule)
        g.engine.remove_doctor(doctor.license_number)
        for request_id in filter(None, affected):
            if g.engine.request_info(request_id)[1] == matching.CANCELLED:
                state.notify_cancelled(request_id, doctor,
                                       "because the doctor is no longer on HakimLink")
        account = state.doctor_account(doctor)
        if account is not None and account.doctor_status == APPROVED:
            account.application.update(status=REMOVED, reviewed=_now(),
                                       reviewed_by=g.account.username,
                                       note="Your profile was taken out of the registry by an admin.")
            g.accounts.save()
            state.notify_doctor_decision(account)
        return {"message": f"Removed {doctor.name} ({doctor.license_number})"
                           + (f"; {bookings} booking(s) cancelled." if bookings else ".")}

    @app.post("/api/admin/doctors/<license_number>/cancel-booking")
    @login_required("admin")
    def admin_cancel_booking(license_number):
        doctor = find_doctor_or_404(license_number)
        data = body()
        for key in ("start", "end"):
            value = data.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ApiError(400, errors={key: "Send the booking time as a number of hours."})
        request_id = g.engine.booked_request_id(doctor.license_number, data["start"], data["end"])
        try:
            cancelled = g.engine.cancel_booking(doctor.license_number, data["start"], data["end"])
        except ValueError as exc:
            raise ApiError(409, str(exc)) from None
        if not cancelled:
            raise ApiError(404, "That booking does not exist.")
        if request_id is not None:
            state.notify_cancelled(request_id, doctor, "by HakimLink staff")
            state.notify_doctor_cancelled(g.engine.request_info(request_id)[0], doctor,
                                          "by HakimLink staff")
        return {"message": f"Cancelled {doctor.name}'s booking "
                           f"{format_time(data['start'])}–{format_time(data['end'])}."}

    @app.get("/api/admin/activity")
    @login_required("admin")
    def admin_activity():
        return {"events": [describe_event(e) for e in (g.engine.activity_log or [])]}

    @app.get("/api/admin/doctor-signups")
    @login_required("admin")
    def admin_doctor_signups():
        wanted = request.args.get("status", PENDING)
        if wanted not in (*APPLICATION_LABELS, "all"):
            raise ApiError(404, "Unknown status filter.")
        doctors = [a for a in g.accounts.accounts() if a.is_doctor]
        counts = {s: sum(a.doctor_status == s for a in doctors) for s in APPLICATION_LABELS}
        chosen = [a for a in doctors if wanted == "all" or a.doctor_status == wanted]
        chosen.sort(key=lambda a: (a.application or {}).get("submitted") or "")
        return {"counts": counts, "labels": APPLICATION_LABELS,
                "signups": [application_json(a, g.engine) for a in chosen]}

    def pending_signup_or_error(username):
        account = g.accounts.get(username.lower())
        if account is None or not account.is_doctor:
            raise ApiError(404, "No doctor sign-up with that username.")
        if account.doctor_status != PENDING:
            raise ApiError(409, f"This sign-up is already {APPLICATION_LABELS[account.doctor_status].lower()}.")
        return account

    @app.post("/api/admin/doctor-signups/<username>/approve")
    @login_required("admin")
    def admin_approve_doctor(username):
        account = pending_signup_or_error(username)
        if body().get("license_checked") is not True:
            raise ApiError(400, errors={"license_checked":
                                        "Confirm that you checked the license first."})
        app_data = account.application
        fields = {"name": account.name, "specialty": app_data["specialty"], "town": account.town,
                  "rate": app_data["rate"], "languages": list(app_data["languages"])}
        if g.engine.find_doctor(account.license) is not None:
            g.engine.update_doctor(account.license, **fields, verified=True)
        else:
            g.engine.register_doctor(Doctor(license_number=account.license, verified=True, **fields))
        app_data.update(status=APPROVED, note="", reviewed=_now(), reviewed_by=g.account.username)
        g.accounts.save()
        state.notify_doctor_decision(account)
        return {"message": f"Approved {account.name} ({account.license}). They can now be booked.",
                "signup": application_json(account, g.engine)}

    @app.post("/api/admin/doctor-signups/<username>/reject")
    @login_required("admin")
    def admin_reject_doctor(username):
        account = pending_signup_or_error(username)
        reason = " ".join(str(body().get("reason") or "").split())
        if not 10 <= len(reason) <= 300:
            raise ApiError(400, errors={"reason": "Tell the doctor why, in 10 to 300 characters."})
        if reason[-1] not in ".!?":
            reason += "."
        account.application.update(status=REJECTED, note=reason, reviewed=_now(),
                                   reviewed_by=g.account.username)
        g.accounts.save()
        state.notify_doctor_decision(account)
        return {"message": f"Sent {account.name} the reason. They can correct it and send it again.",
                "signup": application_json(account, g.engine)}

    @app.get("/api/admin/users")
    @login_required("admin")
    def admin_users():
        return {"users": [account_json(a) for a in g.accounts.accounts()]}

    @app.route("/api/<path:_unknown>", methods=["GET", "POST", "PUT", "DELETE"])
    def api_not_found(_unknown):
        raise ApiError(404, "Unknown API endpoint.")

    # ------------------------------------------------------- React frontend

    @app.get("/")
    @app.get("/<path:path>")
    def frontend(path=""):
        index = os.path.join(dist_dir, "index.html")
        if not os.path.exists(index):
            return ("<h1>The web frontend is not built yet</h1>"
                    "<p>Run: <code>cd frontend &amp;&amp; npm install &amp;&amp; npm run build</code>"
                    "</p>", 503)
        if path and os.path.isfile(os.path.join(dist_dir, path)):
            return send_from_directory(dist_dir, path)
        return send_from_directory(dist_dir, "index.html")   # React Router handles the path

    return app


# ------------------------------------------------------------------ helpers

def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _choice(raw, options):
    value = clean(raw)
    if value not in options:
        raise ValueError("choose one of the options.")
    return value


def _password_error(password, username):
    if not password:
        return "This field is required."
    problems = password_problems(password, username)
    if problems:
        return "Please " + "; ".join(problems) + "."
    return None


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run the HakimLink web app.")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--match-every", type=float, default=DEFAULT_AUTO_MATCH_SECONDS,
                        help="seconds between automatic matching rounds (0 = admin only)")
    args = parser.parse_args()
    app = create_app(auto_match_every=args.match_every)
    print(f"HakimLink is running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=args.port, debug=False, threaded=False)


if __name__ == "__main__":
    main()
