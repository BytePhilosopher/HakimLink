"""HakimLink command-line app: accounts, a user menu and an admin menu.

Start screen: log in, create an account, or exit. Sign-up creates a
patient, clinic or health-center account; admins are created from the
command line (python -m hakimlink.auth create-admin USERNAME).

Users find doctors (nearest first, by road), request one, follow their
requests, cancel them and rate the doctor who served them. Admins manage
doctors, run the request queue and see bookings, activity and accounts.

Input rules: every answer is lowercased and trimmed before it is checked,
so case never matters (passwords excepted: they are case-sensitive). A bad
answer prints what is wrong and asks again; "cancel" at any question goes
back to the menu. Lists can be answered by number, by name, or by the
first letters of a name.

Owner: Zufan Fekadie
"""

import getpass
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hakimlink import matching, registration
from hakimlink.auth import (
    DEFAULT_USERS_PATH, ROLE_LABELS, SIGNUP_ROLES, AccountStore,
)
from hakimlink.matching import MatchingEngine
from hakimlink.models import Request
from hakimlink.structures.linked_list import DoublyLinkedList
from hakimlink.validation import (
    PASSWORD_RULES, PHONE_RULES, TIME_RULES, USERNAME_RULES,
    check_duration, check_password, clean, format_time, parse_doctor_name,
    parse_license, parse_organization_name, parse_person_name, parse_phone,
    parse_rate, parse_search_text, parse_specialty_name, parse_stars,
    parse_time, parse_username, parse_yes_no, pick, pick_many,
)

MAX_LOGIN_ATTEMPTS = 3
CANCEL_WORD = "cancel"
LIST_LIMIT = 15
LANGUAGES = ["Amharic", "Afaan Oromo", "Tigrinya", "Somali", "Sidamo", "Afar",
             "Wolaytta", "Gurage", "Hadiyya", "English"]
URGENCY = [  # (label, explanation); list position = urgency level 0, 1, 2
    ("Emergency", "life-threatening, needs a doctor now"),
    ("Urgent", "needs a doctor today"),
    ("Routine", "check-up or follow-up visit"),
]
STATUS_TEXT = {
    matching.WAITING: "WAITING",
    matching.BOOKED: "BOOKED",
    matching.NOT_MATCHED: "NOT MATCHED",
    matching.WITHDRAWN: "WITHDRAWN",
    matching.CANCELLED: "CANCELLED",
    matching.VISITED: "VISITED",
}

START_MENU = ("HakimLink: find a licensed doctor near you", [
    ("1", "Log in"),
    ("2", "Create an account"),
    ("0", "Exit"),
])
USER_MENU = [
    ("1", "Find a doctor"),
    ("2", "Request a doctor"),
    ("3", "My requests"),
    ("4", "Cancel a request"),
    ("5", "Rate a doctor"),
    ("6", "My account"),
    ("0", "Log out"),
]
ADMIN_MENU = [
    ("1", "Review doctor sign-ups"),
    ("2", "Remove a doctor"),
    ("3", "Update a doctor"),
    ("4", "Find a doctor"),
    ("5", "Process the next request"),
    ("6", "Request queue"),
    ("7", "Doctor profile and schedule"),
    ("8", "Cancel a booking"),
    ("9", "Activity log"),
    ("10", "User accounts"),
    ("0", "Log out"),
]


class ActionCancelled(Exception):
    """The person typed 'cancel': drop the current action and show the menu."""


class Session:
    """What a logged-in person's actions need."""

    def __init__(self, engine, accounts, account, activity_log):
        self.engine = engine
        self.accounts = accounts
        self.account = account
        self.activity_log = activity_log

    @property
    def home_town(self):
        return self.account.town or None


# ------------------------------------------------------------- engine setup

def build_default_engine(
    doctors_path="data/doctors.json",
    towns_path="data/towns.json",
    requests_path="data/requests.json",
    activity_log=None,
):
    """Load data files and build a MatchingEngine."""
    if activity_log is None:
        activity_log = DoublyLinkedList(capacity=100)
    return MatchingEngine.from_files(
        doctors_path, towns_path, requests_path, activity_log=activity_log
    )


def _towns(road_graph):
    return list(road_graph.towns)


# ---------------------------------------------------------------- prompts

_NO_DEFAULT = object()


def _ask(prompt, parse, default=_NO_DEFAULT, allow_cancel=True, keep_case=False):
    """Ask until ``parse`` accepts the answer, and return what it returns.

    The answer is lowercased and trimmed first (``keep_case`` only trims, for
    free text someone else will read). Enter returns ``default`` when one is
    given. "cancel" raises ActionCancelled (not in menus).
    """
    hint = f" Try again, or type '{CANCEL_WORD}' to go back." if allow_cancel else " Try again."
    while True:
        raw = input(prompt)
        answer = " ".join(raw.split()) if keep_case else clean(raw)
        if allow_cancel and answer.lower() == CANCEL_WORD:
            raise ActionCancelled
        if not answer and default is not _NO_DEFAULT:
            return default
        if not answer:
            print("  Please type an answer." + hint)
            continue
        try:
            return parse(answer)
        except ValueError as exc:
            print(f"  Invalid input: {exc}{hint}")


def _read_password(prompt):
    """Read a password without showing it on screen."""
    return getpass.getpass(prompt)


def _ask_new_password(username):
    """Ask for a new password twice; repeat until it meets every rule."""
    print(f"  Password rules: {PASSWORD_RULES}. Passwords are case-sensitive.")
    while True:
        password = _read_password("New password: ")
        if password.strip().lower() == CANCEL_WORD:
            raise ActionCancelled
        try:
            check_password(password, username)
        except ValueError as exc:
            print(f"  Weak password: {exc} Try again, or type '{CANCEL_WORD}' to go back.")
            continue
        if _read_password("Repeat the password: ") != password:
            print("  The two passwords do not match. Try again.")
            continue
        return password


def _print_options(options, columns=3):
    """Numbered list in columns: '1) Adama   2) Ambo ...'."""
    digits = len(str(len(options)))
    width = digits + 2 + max(len(option) for option in options) + 3
    for row_start in range(0, len(options), columns):
        row = options[row_start:row_start + columns]
        print("  " + "".join(
            f"{row_start + i + 1:>{digits}}) {option}".ljust(width) for i, option in enumerate(row)
        ).rstrip())


def _choose(prompt, options, what, default=_NO_DEFAULT, columns=3):
    """Show a numbered list and return the chosen option."""
    _print_options(options, columns)
    return _ask(prompt, lambda answer: pick(answer, options, what), default)


def _menu(title, items):
    print()
    print(f"=== {title} ===")
    for key, label in items:
        print(f"{key:>2}) {label}")
    keys = [key for key, _ in items]
    return _ask("Choose an option: ", lambda answer: _menu_key(answer, keys), allow_cancel=False)


def _menu_key(answer, keys):
    if answer not in keys:
        raise ValueError(f"type one of the numbers shown: {', '.join(keys)}.")
    return answer


def _confirm(prompt):
    return _ask(f"{prompt} (y/n): ", parse_yes_no)


# ------------------------------------------------------------- formatting

def _slot(start, end):
    return f"{format_time(start)}–{format_time(end)}"


def _rating_text(doctor):
    return f"{doctor.rating:.1f}/5" if doctor.rating else "no ratings yet"


def _doctor_line(doctor, distance=None):
    where = doctor.town if distance is None else f"{doctor.town}, {distance:g} km"
    flag = "" if doctor.verified else " | NOT VERIFIED"
    return (f"{doctor.name} | {doctor.specialty} | {where} | {doctor.rate:g} ETB/hr | "
            f"{_rating_text(doctor)}{flag}")


def _distances_from(town, road_graph):
    if not town:
        return {}
    try:
        return road_graph.dijkstra(town)
    except ValueError:
        return {}


def _print_profile(engine, doctor, from_town=None):
    distance = _distances_from(from_town, engine.graph).get(doctor.town)
    print()
    print(f"{doctor.name}  ({doctor.license_number})")
    print(f"  Specialty:  {doctor.specialty}")
    town_text = doctor.town
    if distance == 0:
        town_text += " (your town)"
    elif distance is not None and distance != float("inf"):
        town_text += f" ({distance:g} km by road from {from_town})"
    print(f"  Town:       {town_text}")
    print(f"  Languages:  {', '.join(doctor.languages) or 'not listed'}")
    print(f"  Rate:       {doctor.rate:g} ETB per hour")
    print(f"  Rating:     {_rating_text(doctor)}")
    print(f"  License:    {'verified' if doctor.verified else 'NOT verified (cannot be booked)'}")
    slots = engine.doctor_schedule(doctor.license_number)
    print(f"  Booked:     {', '.join(_slot(s, e) for s, e in slots) if slots else 'no bookings'}")
    free = engine.next_free_slot(doctor.license_number, 8, 1)
    print(f"  Next free hour from 08:00: {format_time(free)}")


def format_log_event(event):
    """Format an activity_log entry into a human-readable line."""
    if isinstance(event, str):
        return event
    if not isinstance(event, dict):
        return str(event)

    kind = event.get("type", "event")
    doctor = event.get("doctor")
    doc_name = getattr(doctor, "name", str(doctor)) if doctor is not None else "Unknown doctor"
    if kind == "removal":
        return f"REMOVED {doc_name} ({getattr(doctor, 'license_number', '?')})"
    start, end = event.get("start"), event.get("end")
    slot = _slot(start, end) if start is not None and end is not None else "unknown slot"
    if kind == "booking":
        req = event.get("request")
        town = getattr(req, "town", getattr(doctor, "town", "unknown"))
        km = event.get("distance_km")
        km_str = f"{km:g} km" if km is not None else "? km"
        return f"BOOKED {doc_name} {slot} ({town}, {km_str})"
    if kind == "cancellation":
        return f"CANCELLED {doc_name} {slot} ({getattr(doctor, 'town', 'unknown')})"
    return f"{kind.upper()} {doc_name} {slot}"


def _request_summary(request):
    return (f"{request.request_id}  {request.specialty} in {request.town}, "
            f"{_slot(request.start, request.end)}, {URGENCY[request.urgency][0]}")


def _status_line(engine, request, status, outcome):
    label = STATUS_TEXT.get(status, status.upper())
    if status == matching.WAITING:
        position = engine.queue_position(request.request_id)
        return f"{label}: number {position} in the queue"
    if status in (matching.BOOKED, matching.VISITED):
        doctor = outcome.doctor
        text = (f"{label}: {doctor.name} ({doctor.town}, {outcome.distance_km:g} km away), "
                f"fee {outcome.fee_etb:g} ETB")
        stars = engine.rating_for(request.request_id)
        return text + (f". You rated {stars} star(s)." if stars else ".")
    if status == matching.NOT_MATCHED:
        text = f"{label}: {outcome.reason}"
        if outcome.alternative_slot is not None and outcome.suggested_doctor is not None:
            text += (f" {outcome.suggested_doctor.name} is free from "
                     f"{format_time(outcome.alternative_slot)}; you can request that time.")
        return text
    if status == matching.WITHDRAWN:
        return f"{label}: you cancelled it before it was processed."
    return f"{label}: the booking was cancelled."


# ---------------------------------------------------------- shared parsers

def _existing_doctor(engine):
    def parse(answer):
        license_number = parse_license(answer)
        doctor = engine.find_doctor(license_number)
        if doctor is None:
            raise ValueError(f"no doctor is registered with license {license_number}.")
        return doctor
    return parse


def _ask_doctor(engine, prompt="Doctor's license number (e.g. MOH-2019-04517): "):
    return _ask(prompt, _existing_doctor(engine))


def _end_time_parser(start):
    def parse(answer):
        end = parse_time(answer, allow_midnight_end=True)
        return check_duration(start, end)
    return parse


def _ask_town(prompt, road_graph, default=None):
    towns = _towns(road_graph)
    if default:
        prompt = f"{prompt} [Enter = {default}]: "
        return _choose(prompt, towns, "town", default=default)
    return _choose(f"{prompt}: ", towns, "town")


# --------------------------------------------------------- start screen

def _login(accounts):
    """Return the logged-in account, or None after too many failures."""
    print("\nLog in (type 'cancel' to go back).")
    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        username = _ask("Username: ", lambda answer: answer)
        password = _read_password("Password: ")
        account = accounts.authenticate(username, password)
        if account is not None:
            print(f"\nWelcome, {account.name}.")
            return account
        left = MAX_LOGIN_ATTEMPTS - attempt
        print("  Wrong username or password." + (f" {left} attempt(s) left." if left else ""))
    print("Too many failed attempts. If you have no account, choose 'Create an account'.")
    return None


def _signup(accounts, road_graph):
    """Create a patient, clinic or health-center account and return it."""
    print("\nCreate an account (type 'cancel' at any question to go back).")
    print(f"  Username: {USERNAME_RULES}.")

    def available(answer):
        username = parse_username(answer, for_signup=True)
        if accounts.exists(username):
            raise ValueError(f"the username {username!r} is already taken.")
        return username

    username = _ask("Choose a username: ", available)
    print("Who are you?")
    labels = [ROLE_LABELS[role] for role in SIGNUP_ROLES]
    role = SIGNUP_ROLES[labels.index(_choose("Account type: ", labels, "account type"))]
    if role == "patient":
        name = _ask("Your full name: ", parse_person_name)
    else:
        name = _ask(f"{ROLE_LABELS[role]} name: ", parse_organization_name)
    town = _ask_town("Your town (number or name)", road_graph=road_graph)
    phone = _ask(f"Phone number ({PHONE_RULES}): ", parse_phone)
    password = _ask_new_password(username)
    account = accounts.create(username, password, role, name=name, town=town, phone=phone)
    print(f"\nAccount created. Welcome, {account.name}! Remember your username: {username}")
    return account


# ------------------------------------------------------------- user side

def _find_doctor(session):
    engine = session.engine
    choice = _menu("Find a doctor", [
        ("1", "Browse by specialty (nearest first)"),
        ("2", "Search by doctor name"),
        ("3", "Look up a license number"),
        ("0", "Back"),
    ])
    if choice == "0":
        return
    if choice == "3":
        _print_profile(engine, _ask_doctor(engine), session.home_town)
        return

    if choice == "1":
        specialties = engine.specialties()
        names = list(specialties)
        print("Specialties (number of doctors):")
        _print_options([f"{name} ({count})" for name, count in specialties.items()], columns=2)
        specialty = _ask("Specialty (number or name): ",
                         lambda answer: pick(answer, names, "specialty"))
        town = session.home_town or _ask_town(
            "Search from which town", road_graph=engine.graph
        )
        found = engine.doctors_near(specialty, town)
        title = f"{specialty} doctors nearest to {town}"
    else:
        text = _ask("Doctor name or part of it (e.g. abebe): ", parse_search_text)
        distances = _distances_from(session.home_town, engine.graph)
        found = [(distances.get(d.town), d) for d in engine.search_doctors(text)]
        title = f"Doctors matching '{text}'"

    if not found:
        print("No doctors found. Try another search.")
        return
    shown = found[:LIST_LIMIT]
    print(f"\n{title}" + (f" (first {LIST_LIMIT} of {len(found)})" if len(found) > LIST_LIMIT else ""))
    for number, (distance, doctor) in enumerate(shown, start=1):
        print(f"{number:>3}) {_doctor_line(doctor, distance)}")
    doctors = [doctor for _, doctor in shown]
    chosen = _ask("Number to see a full profile (Enter to go back): ",
                  lambda answer: _pick_number(answer, doctors), default=None)
    if chosen is not None:
        _print_profile(engine, chosen, session.home_town)


def _pick_number(answer, items):
    if not answer.isdigit() or not 1 <= int(answer) <= len(items):
        raise ValueError(f"type a number from 1 to {len(items)}.")
    return items[int(answer) - 1]


def _request_doctor(session):
    engine, account = session.engine, session.account
    print("\nRequest a doctor (type 'cancel' at any question to go back).")

    specialties = engine.specialties()
    names = list(specialties)
    print("Which kind of doctor do you need? (number of doctors in brackets)")
    _print_options([f"{name} ({count})" for name, count in specialties.items()], columns=2)
    specialty = _ask("Specialty (number or name): ", lambda answer: pick(answer, names, "specialty"))

    town = _ask_town(
        "Where do you need the doctor? (number or name)",
        default=session.home_town,
        road_graph=engine.graph,
    )

    print("How urgent is it?")
    for number, (label, meaning) in enumerate(URGENCY, start=1):
        print(f"  {number}) {label}: {meaning}")
    labels = [label for label, _ in URGENCY]
    urgency = labels.index(_ask("Urgency (1-3): ", lambda answer: pick(answer, labels, "urgency")))

    print(f"  Times are {TIME_RULES}.")
    start = _ask("Start time: ", parse_time)
    end = _ask("End time: ", _end_time_parser(start))

    nearby = [(km, d) for km, d in engine.doctors_near(specialty, town) if d.verified]
    hours = end - start
    print("\nPlease check your request:")
    print(f"  Doctor:   {specialty}")
    print(f"  Where:    {town}")
    print(f"  When:     {_slot(start, end)} ({hours:g} hour(s))")
    print(f"  Urgency:  {URGENCY[urgency][0]}")
    if nearby:
        fees = [d.rate * hours for _, d in nearby]
        print(f"  Doctors:  {len(nearby)} verified, nearest {nearby[0][0]:g} km away")
        print(f"  Fee:      about {min(fees):g}–{max(fees):g} ETB, depending on the doctor")
    else:
        print("  Warning:  no verified doctor of this kind can reach this town by road,")
        print("            so this request will probably not be matched.")
    if not _confirm("Submit this request?"):
        print("Request not submitted.")
        return

    request = Request(
        request_id=engine.next_request_id(),
        requester=account.role_label,
        town=town,
        specialty=specialty,
        urgency=urgency,
        start=start,
        end=end,
        arrival_time=engine.next_arrival_time(),
        owner=account.username,
    )
    engine.submit_request(request)
    position = engine.queue_position(request.request_id)
    print(f"\nRequest {request.request_id} submitted. It is number {position} in the queue.")
    print("Emergencies are served first. Check 'My requests' to see which doctor you get.")


def _my_requests(session):
    engine = session.engine
    entries = engine.requests_for(session.account.username)
    if not entries:
        print("\nYou have no requests yet. Choose 'Request a doctor' to make one.")
        return
    print(f"\nYour requests ({len(entries)}):")
    for request, status, outcome in entries:
        print(f"- {_request_summary(request)}")
        print(f"    {_status_line(engine, request, status, outcome)}")


def _pick_own_request(session, statuses, empty_message, prompt):
    entries = [e for e in session.engine.requests_for(session.account.username)
               if e[1] in statuses]
    if not entries:
        print(empty_message)
        return None
    for number, (request, status, outcome) in enumerate(entries, start=1):
        print(f"{number:>3}) {_request_summary(request)}")
        print(f"      {_status_line(session.engine, request, status, outcome)}")
    return _ask(prompt, lambda answer: _pick_number(answer, entries))


def _cancel_request(session):
    print("\nCancel a request (type 'cancel' to go back).")
    entry = _pick_own_request(
        session, (matching.WAITING, matching.BOOKED),
        "You have no waiting or booked requests to cancel.",
        "Number of the request to cancel: ",
    )
    if entry is None:
        return
    request = entry[0]
    if not _confirm(f"Cancel request {request.request_id}?"):
        print("Nothing cancelled.")
        return
    status = session.engine.withdraw_request(request.request_id, owner=session.account.username)
    if status == matching.CANCELLED:
        print(f"Request {request.request_id} cancelled; the doctor's time slot is free again.")
    else:
        print(f"Request {request.request_id} cancelled and removed from the queue.")


def _rate_doctor(session):
    engine = session.engine
    entries = [e for e in engine.requests_for(session.account.username)
               if e[1] == matching.VISITED and engine.rating_for(e[0].request_id) is None]
    print("\nRate a doctor (type 'cancel' to go back).")
    if not entries:
        print("You can rate a doctor after they have visited you, once per visit.")
        return
    for number, (request, _status, outcome) in enumerate(entries, start=1):
        print(f"{number:>3}) {outcome.doctor.name} for {_request_summary(request)}")
    request, _status, outcome = _ask("Number of the booking to rate: ",
                                     lambda answer: _pick_number(answer, entries))
    stars = _ask("Stars, 1 (poor) to 5 (excellent): ", parse_stars)
    average = engine.rate_request(request.request_id, stars, owner=session.account.username)
    print(f"Thank you. {outcome.doctor.name}'s average rating is now {average:.1f}/5.")


def _my_account(session):
    account, accounts = session.account, session.accounts
    while True:
        print(f"\nUsername:  {account.username}")
        print(f"Type:      {account.role_label}")
        print(f"Name:      {account.name}")
        if not account.is_admin:
            print(f"Town:      {account.town}")
            print(f"Phone:     {account.phone}")
        print(f"Member since {account.created or 'the start'}")
        items = [("1", "Change password")]
        if not account.is_admin:
            items += [("2", "Change town"), ("3", "Change phone number")]
        choice = _menu("My account", items + [("0", "Back")])
        if choice == "0":
            return
        try:
            if choice == "1":
                current = _read_password("Current password: ")
                if accounts.authenticate(account.username, current) is None:
                    print("  The current password is wrong.")
                    continue
                accounts.change_password(account.username, current,
                                         _ask_new_password(account.username))
                print("Password changed.")
            elif choice == "2":
                account.town = _ask_town(
                    "New town (number or name)", default=account.town,
                    road_graph=session.engine.graph,
                )
                accounts.save()
                print(f"Town changed to {account.town}.")
            else:
                account.phone = _ask(f"New phone number ({PHONE_RULES}): ", parse_phone)
                accounts.save()
                print(f"Phone number changed to {account.phone}.")
        except ActionCancelled:
            print("Cancelled.")
        except ValueError as exc:
            print(f"  {exc}")


# ------------------------------------------------------------ admin side

def _review_signups(session):
    """Verify doctors who signed up on the web: approve after checking the license, or reject."""
    engine, accounts = session.engine, session.accounts
    print("\nReview doctor sign-ups (type 'cancel' to go back).")
    waiting = registration.pending_signups(accounts)
    if not waiting:
        print("No doctors are waiting for review. Doctors register themselves in the web app.")
        return
    for number, account in enumerate(waiting, start=1):
        app = account.application
        print(f"{number:>3}) {account.name}  {account.license}  {app['specialty']}, "
              f"{account.town}  (sent {app['submitted'][:10]})")
    account = _ask("Number of the sign-up to review: ", lambda answer: _pick_number(answer, waiting))
    app = account.application
    print(f"\n  Name:       {account.name}   (username {account.username})")
    print(f"  License:    {account.license}")
    print(f"  Specialty:  {app['specialty']}")
    print(f"  Town:       {account.town}")
    print(f"  Phone:      {account.phone}")
    print(f"  Languages:  {', '.join(app['languages'])}")
    print(f"  Rate:       {app['rate']:g} ETB per hour")
    existing = engine.find_doctor(account.license)
    if existing is not None:
        print(f"  Note: this license is already in the registry as {existing.name} "
              f"({existing.specialty}, {existing.town}); approving links and updates it.")

    decision = _choose("Decision: ", ["Approve", "Reject", "Decide later"], "decision", columns=3)
    if decision == "Approve":
        if not _confirm(f"Did you check license {account.license} in the Ministry of Health records?"):
            print("Not approved. Check the license first, then review this sign-up again.")
            return
        registration.approve(engine, accounts, account.username, session.account.username)
        print(f"Verified {account.name} ({account.license}). Patients can now be matched to them.")
    elif decision == "Reject":
        reason = _ask("Reason the doctor will see: ", registration.clean_reason, keep_case=True)
        registration.reject(accounts, account.username, session.account.username, reason)
        print(f"Rejected. {account.name} will see the reason and can send their details again.")
    else:
        print("Left for later.")


def _ask_specialty(engine, default=_NO_DEFAULT):
    names = list(engine.specialties())
    print("Specialties already offered (type a number, or a new specialty name):")
    _print_options(names, columns=3)

    def parse(answer):
        try:
            return pick(answer, names, "specialty")
        except ValueError:
            if answer.isdigit():
                raise
            return parse_specialty_name(answer)

    suffix = f" [Enter = {default}]" if default is not _NO_DEFAULT else ""
    return _ask(f"Specialty{suffix}: ", parse, default)


def _ask_languages(default):
    _print_options(LANGUAGES, columns=4)
    return _ask(f"Languages [Enter = {', '.join(default)}]: ",
                lambda answer: pick_many(answer, LANGUAGES, "language"), default=default)


def _remove_doctor(session):
    engine = session.engine
    print("\nRemove a doctor (type 'cancel' to go back).")
    doctor = _ask_doctor(engine)
    _print_profile(engine, doctor)
    bookings = engine.doctor_schedule(doctor.license_number)
    if bookings:
        print(f"Warning: {len(bookings)} booking(s) will be cancelled; the requests behind them will show as cancelled.")
    if not _confirm(f"Remove {doctor.name} permanently?"):
        print("Nothing removed.")
        return
    engine.remove_doctor(doctor.license_number)
    print(f"Removed {doctor.name} ({doctor.license_number}).")


def _update_doctor(session):
    engine = session.engine
    print("\nUpdate a doctor (type 'cancel' to go back; press Enter to keep a value).")
    doctor = _ask_doctor(engine)
    answers = {
        "name": _ask(f"Name [Enter = {doctor.name}]: ", parse_doctor_name, default=doctor.name),
        "specialty": _ask_specialty(engine, default=doctor.specialty),
    }
    answers["town"] = _ask_town(
        "Town", default=doctor.town, road_graph=engine.graph
    )
    print("Languages:")
    answers["languages"] = _ask_languages(doctor.languages or ["Amharic"])
    answers["rate"] = _ask(f"Hourly rate in ETB [Enter = {doctor.rate:g}]: ",
                           parse_rate, default=doctor.rate)
    answers["verified"] = _ask(
        f"License verified? (y/n) [Enter = {'y' if doctor.verified else 'n'}]: ",
        parse_yes_no, default=doctor.verified)
    changes = {field: value for field, value in answers.items()
               if value != getattr(doctor, field)}
    if not changes:
        print("Nothing changed.")
        return
    engine.update_doctor(doctor.license_number, **changes)
    print(f"Updated {doctor.name} ({doctor.license_number}): {', '.join(changes)}.")


def _owner_text(session, request):
    if request.owner is None:
        return f"{request.requester} (sample data)"
    account = session.accounts.get(request.owner)
    name = account.name if account else "deleted account"
    return f"{name} ({request.owner}, {request.requester})"


def _process_next(session):
    engine = session.engine
    result = engine.process_next_request()
    if result is None:
        print("\nThe request queue is empty.")
        return
    request = result.request
    print(f"\nProcessed {_request_summary(request)}")
    print(f"  Requested by {_owner_text(session, request)}")
    if result.matched:
        doctor = result.doctor
        print(f"  BOOKED {doctor.name} ({doctor.license_number}) in {doctor.town} "
              f"({result.distance_km:g} km) | {_slot(result.start, result.end)} | "
              f"{result.fee_etb:g} ETB")
        if result.route:
            print(f"  Route: {' -> '.join(result.route)}")
    else:
        print(f"  NOT MATCHED: {result.reason}")
        if result.alternative_slot is not None and result.suggested_doctor is not None:
            print(f"  Suggested: {result.suggested_doctor.name} from "
                  f"{format_time(result.alternative_slot)}")
    print(f"  {len(engine.pending_requests())} request(s) left in the queue.")


def _request_queue(session):
    pending = session.engine.pending_requests()
    if not pending:
        print("\nThe request queue is empty.")
        return
    print(f"\nRequest queue: {len(pending)} waiting, in the order they will be processed"
          + (f" (first {LIST_LIMIT} shown)" if len(pending) > LIST_LIMIT else ""))
    for position, request in enumerate(pending[:LIST_LIMIT], start=1):
        print(f"{position:>3}) {_request_summary(request)} | {_owner_text(session, request)}")


def _doctor_profile(session):
    _print_profile(session.engine, _ask_doctor(session.engine))


def _cancel_booking(session):
    engine = session.engine
    print("\nCancel a booking (type 'cancel' to go back).")
    doctor = _ask_doctor(engine)
    bookings = engine.doctor_schedule(doctor.license_number)
    if not bookings:
        print(f"{doctor.name} has no bookings to cancel.")
        return
    print(f"Bookings for {doctor.name}:")
    for number, (start, end) in enumerate(bookings, start=1):
        print(f"{number:>3}) {_slot(start, end)}")
    start, end = _ask("Number of the booking to cancel: ",
                      lambda answer: _pick_number(answer, bookings))
    if not _confirm(f"Cancel {doctor.name}'s booking {_slot(start, end)}?"):
        print("Nothing cancelled.")
        return
    engine.cancel_booking(doctor.license_number, start, end)
    print(f"Cancelled booking {_slot(start, end)} for {doctor.name}.")


def _activity_log(session):
    log = session.activity_log
    print("\nRecent activity (newest first):")
    if len(log) == 0:
        print("  No bookings, cancellations or removals yet.")
        return
    for event in log:
        print(f"- {format_log_event(event)}")


def _user_accounts(session):
    accounts = session.accounts.accounts()
    print(f"\nUser accounts ({len(accounts)}):")
    for account in accounts:
        details = f"{account.town}, {account.phone}" if not account.is_admin else "-"
        print(f"- {account.username:<20} {account.role_label:<14} {account.name} | {details} "
              f"| since {account.created or '-'}")


# ------------------------------------------------------------------ loop

USER_ACTIONS = {
    "1": _find_doctor, "2": _request_doctor, "3": _my_requests,
    "4": _cancel_request, "5": _rate_doctor, "6": _my_account,
}
ADMIN_ACTIONS = {
    "1": _review_signups, "2": _remove_doctor, "3": _update_doctor,
    "4": _find_doctor, "5": _process_next, "6": _request_queue,
    "7": _doctor_profile, "8": _cancel_booking, "9": _activity_log,
    "10": _user_accounts,
}


def _run_action(action, session):
    """Run one menu action; a cancel or an engine error returns to the menu."""
    try:
        action(session)
    except ActionCancelled:
        print("Cancelled. Back to the menu.")
    except (ValueError, KeyError) as exc:
        message = exc.args[0] if isinstance(exc, KeyError) and exc.args else exc
        print(f"Error: {message}")


def _greeting(session):
    entries = session.engine.requests_for(session.account.username)
    counts = {}
    for _, status, _ in entries:
        counts[status] = counts.get(status, 0) + 1
    if counts:
        parts = [f"{n} {STATUS_TEXT[s].lower()}" for s, n in counts.items()]
        print(f"Your requests: {', '.join(parts)}. See 'My requests' for details.")


def _session_loop(session):
    account = session.account
    if account.role == "doctor":
        print("Doctor accounts use the web app: python main.py --web")
        return
    if account.is_admin:
        title, items, actions = "Admin", ADMIN_MENU, ADMIN_ACTIONS
    else:
        title = f"{account.name} ({account.role_label}, {account.town})"
        items, actions = USER_MENU, USER_ACTIONS
        _greeting(session)
    while True:
        choice = _menu(title, items)
        if choice == "0":
            print("Logged out.")
            return
        _run_action(actions[choice], session)


def run_cli(engine=None, activity_log=None, accounts=None):
    """Run the start screen and the menus until the person exits."""
    if engine is None:
        from hakimlink import storage
        engine = storage.open_engine(activity_log=activity_log)
    if activity_log is None:
        activity_log = engine.activity_log
        if activity_log is None:
            activity_log = engine.activity_log = DoublyLinkedList(capacity=100)
    if accounts is None:
        accounts = AccountStore.from_file(DEFAULT_USERS_PATH)

    title, items = START_MENU
    try:
        while True:
            choice = _menu(title, items)
            if choice == "0":
                print("Goodbye!")
                return
            try:
                account = (
                    _login(accounts) if choice == "1"
                    else _signup(accounts, engine.graph)
                )
            except ActionCancelled:
                print("Cancelled.")
                continue
            if account is not None:
                _session_loop(Session(engine, accounts, account, activity_log))
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")


if __name__ == "__main__":
    run_cli()
