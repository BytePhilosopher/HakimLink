"""Web API (Flask) behind the React frontend: auth, roles, CSRF, validation,
requests, admin actions, and saving to state.json.

Each test gets its own temporary state.json and users.json built from the
sample data, so the real data files are never touched.
"""

import json

import pytest

pytest.importorskip("flask")

from hakimlink import storage                           # noqa: E402
from hakimlink.auth import AccountStore                  # noqa: E402
from hakimlink.web import create_app                     # noqa: E402

ADMIN = ("admin", "Hakim2026x")
PATIENT = ("abebe", "Tadesse2026")


@pytest.fixture
def paths(tmp_path):
    users = tmp_path / "users.json"
    store = AccountStore(path=str(users))
    store.create(*ADMIN, "admin", name="Administrator")
    store.create(*PATIENT, "patient", name="Abebe Kebede", town="Adama", phone="+251911223344")
    return {"state": str(tmp_path / "state.json"), "users": str(users),
            "dist": str(tmp_path / "dist")}


def make_app(paths):
    return create_app(state_path=paths["state"], users_path=paths["users"],
                      secret_key="test", dist_dir=paths["dist"])


class Api:
    """Test client that keeps the CSRF token like the React app does."""

    def __init__(self, app):
        self.client = app.test_client()
        self.csrf = self.client.get("/api/session").get_json()["csrf"]

    def _send(self, method, path, data, csrf=True):
        headers = {"X-CSRF-Token": self.csrf} if csrf else {}
        response = self.client.open(f"/api{path}", method=method, json=data, headers=headers)
        body = response.get_json(silent=True) or {}
        if "csrf" in body:
            self.csrf = body["csrf"]
        return response.status_code, body

    def get(self, path):
        response = self.client.get(f"/api{path}")
        return response.status_code, response.get_json(silent=True) or {}

    def post(self, path, data=None, **kw):
        return self._send("POST", path, data if data is not None else {}, **kw)

    def put(self, path, data):
        return self._send("PUT", path, data)

    def delete(self, path):
        return self._send("DELETE", path, None)

    def login(self, username, password):
        return self.post("/login", {"username": username, "password": password})


@pytest.fixture
def app(paths):
    return make_app(paths)


@pytest.fixture
def anon(app):
    return Api(app)


@pytest.fixture
def user(app):
    api = Api(app)
    assert api.login(*PATIENT)[0] == 200
    return api


@pytest.fixture
def admin(app):
    api = Api(app)
    assert api.login(*ADMIN)[0] == 200
    return api


def engine_of(app):
    return app.extensions["hakimlink"].engine


REQUEST = {"specialty": "Cardiology", "town": "Adama", "urgency": "0", "start": "09:00", "end": "10:00"}


def saved_request(paths, request_id):
    data = json.load(open(paths["state"]))
    return next(r for r in data["requests"] if r["request_id"] == request_id)


# ------------------------------------------------------------- access

def test_session_and_meta_are_public(anon):
    status, body = anon.get("/session")
    assert status == 200 and body["user"] is None and body["csrf"]
    status, meta = anon.get("/meta")
    assert "Adama" in meta["towns"] and meta["specialties"]["Pediatrics"] == 4
    assert [u["label"] for u in meta["urgency"]] == ["Emergency", "Urgent", "Routine"]
    assert list(meta["statuses"]) == ["waiting", "booked", "visited", "not matched",
                                     "withdrawn", "cancelled"]


def test_endpoints_need_login_and_the_right_role(anon, user, admin):
    assert anon.get("/requests/mine")[0] == 401
    assert user.get("/admin/dashboard")[0] == 403
    assert admin.post("/requests", REQUEST)[0] == 403
    assert admin.get("/admin/dashboard")[0] == 200
    assert anon.get("/nope")[0] == 404


def test_changes_without_csrf_token_are_rejected(anon, user):
    status, body = anon.post("/login", {"username": "abebe", "password": "Tadesse2026"}, csrf=False)
    assert status == 403 and "session expired" in body["error"]
    assert user.post("/requests", REQUEST, csrf=False)[0] == 403


def test_login_username_case_insensitive_password_case_sensitive(anon):
    status, body = anon.login(" ABEBE ", "Tadesse2026")
    assert status == 200 and body["user"]["name"] == "Abebe Kebede"
    assert body["user"]["role_label"] == "Patient"
    anon.post("/logout")
    status, body = anon.login("abebe", "tadesse2026")
    assert status == 401 and body["error"] == "Wrong username or password."


def test_login_locks_after_five_failures(anon):
    for _ in range(5):
        anon.login("abebe", "wrong")
    status, body = anon.login(*PATIENT)
    assert status == 429 and "Too many failed attempts" in body["error"]


def test_logout_ends_the_session(user):
    assert user.post("/logout")[0] == 200
    assert user.get("/session")[1]["user"] is None
    assert user.get("/requests/mine")[0] == 401


# -------------------------------------------------------------- sign-up

def test_signup_reports_every_field_error(anon):
    status, body = anon.post("/signup", {
        "username": "admin", "role": "doctor", "name": "x", "town": "Paris",
        "phone": "123", "password": "password", "password2": ""})
    errors = body["errors"]
    assert status == 400
    assert "is reserved" in errors["username"]
    assert errors["role"] == "Choose one of the options."
    assert "is not a town in the list" in errors["town"]
    assert errors["phone"].startswith("Enter an Ethiopian mobile number")
    assert errors["password"] == "Please include at least one digit; this password is too common."
    assert anon.post("/signup", {"username": "selam", "role": "patient", "name": "Selam",
                                 "town": "Adama", "phone": "0911223344", "password": "Strong2026",
                                 "password2": "Strong2027"})[1]["errors"] == {
        "password2": "The two passwords do not match."}


def test_signup_creates_account_and_logs_in(anon, paths):
    status, body = anon.post("/signup", {
        "username": "Hawassa_HC", "role": "health_center", "name": "hawassa health center",
        "town": "hawa", "phone": "0912345678", "password": "Clinic2026", "password2": "Clinic2026"})
    assert status == 201
    assert body["user"] == {**body["user"], "username": "hawassa_hc", "name": "Hawassa Health Center",
                            "town": "Hawassa", "phone": "+251912345678"}
    assert anon.get("/requests/mine")[0] == 200
    assert AccountStore.from_file(paths["users"]).get("hawassa_hc").role == "health_center"


# ------------------------------------------------------------- requests

def test_review_validates_and_estimates_without_saving(user, app):
    status, body = user.post("/requests/review", {
        "specialty": "astrology", "town": "", "urgency": "7", "start": "9:10", "end": ""})
    assert status == 400
    assert "is not a specialty in the list" in body["errors"]["specialty"]
    assert body["errors"]["town"] == "This field is required."
    assert body["errors"]["urgency"] == "Choose one of the options."
    assert body["errors"]["start"] == "Minutes must be :00, :15, :30 or :45."
    assert body["errors"]["end"] == "This field is required."
    status, body = user.post("/requests/review", {**REQUEST, "end": "09:15"})
    assert body["errors"]["end"] == "A request must be at least 30 minutes long."

    status, review = user.post("/requests/review", {**REQUEST, "specialty": "cardiology", "town": "adama"})
    assert status == 200
    assert review["doctors"] == 2 and review["nearest_km"] == 0 and review["time"] == "09:00–10:00"
    assert review["fee_min"] <= review["fee_max"]
    assert engine_of(app).requests_for("abebe") == []


def test_submitted_request_is_saved_and_listed(user, paths):
    status, body = user.post("/requests", REQUEST)
    assert status == 201
    assert "Request REQ-00051 submitted. It is number" in body["message"]
    record = saved_request(paths, "REQ-00051")
    assert (record["owner"], record["requester"], record["status"]) == ("abebe", "Patient", "waiting")
    mine = user.get("/requests/mine")[1]["requests"]
    assert mine[0]["id"] == "REQ-00051" and mine[0]["queue_position"] >= 1


def test_request_survives_restart_then_gets_booked_and_rated(user, paths):
    user.post("/requests", REQUEST)

    restarted = make_app(paths)                       # brand-new server, same files
    admin = Api(restarted)
    admin.login(*ADMIN)
    waiting = admin.get("/admin/requests?status=waiting")[1]["requests"]
    assert any(r["id"] == "REQ-00051" for r in waiting)
    while engine_of(restarted).request_info("REQ-00051")[1] == "waiting":
        status, body = admin.post("/admin/process")
        assert status == 200 and body["message"]
        if body["request"]["id"] == "REQ-00051":
            assert body["route"] == body["request"]["route"]

    patient = Api(restarted)
    patient.login(*PATIENT)
    mine = patient.get("/requests/mine")[1]["requests"][0]
    assert mine["status"] == "booked" and mine["doctor"]["name"] and mine["fee_etb"] > 0
    assert mine["route"][0] == "Adama"
    assert mine["route"][-1] == mine["doctor"]["town"]
    saved = saved_request(paths, "REQ-00051")
    assert saved["outcome"]["route"] == mine["route"]
    assert patient.post("/requests/REQ-00051/rate", {"stars": "5"})[0] == 409   # not visited yet
    engine_of(restarted).mark_visited("REQ-00051")
    status, body = patient.post("/requests/REQ-00051/rate", {"stars": "5"})
    assert status == 200 and "average rating is now" in body["message"]
    assert patient.post("/requests/REQ-00051/rate", {"stars": "4"})[0] == 409
    assert patient.post("/requests/REQ-00051/rate", {"stars": "9"})[1]["errors"]["stars"].startswith(
        "Give a whole number of stars")
    assert saved_request(paths, "REQ-00051")["rating"] == 5


def test_user_can_cancel_only_own_requests(user, app):
    user.post("/requests", REQUEST)
    assert user.post("/requests/REQ-00001/cancel")[0] == 404           # sample-data request
    status, body = user.post("/requests/REQ-00051/cancel")
    assert status == 200 and "removed from the queue" in body["message"]
    assert body["request"]["status"] == "withdrawn"
    assert user.post("/requests/REQ-00051/cancel")[0] == 409


def test_find_doctors(user):
    status, body = user.get("/doctors?specialty=pediatrics&town=Adama")
    assert body["title"] == "Pediatrics doctors nearest to Adama"
    distances = [d["distance_km"] for d in body["results"]]
    assert distances == sorted(distances)
    assert user.get("/doctors?q=a")[1]["errors"]["q"] == "Type at least 2 characters."
    assert user.get("/doctors?q=moh-2021-00097")[1] == {"exact": "MOH-2021-00097"}
    status, body = user.get("/doctors?q=selam")
    assert status == 200 and all("selam" in d["name"].lower() for d in body["results"])
    status, profile = user.get("/doctors/moh-2021-00097")
    assert profile["doctor"]["license"] == "MOH-2021-00097" and profile["next_free"] == "08:00"
    assert user.get("/doctors/MOH-0000-00000")[0] == 404


def test_account_password_and_profile(user, paths):
    status, body = user.post("/account/password", {"current_password": "nope",
                                                    "new_password": "NewPass2027", "new_password2": "NewPass2027"})
    assert body["errors"] == {"current_password": "The current password is wrong."}
    status, body = user.post("/account/password", {"current_password": "Tadesse2026",
                                                    "new_password": "NewPass2027", "new_password2": "NewPass2027"})
    assert status == 200
    status, body = user.post("/account/profile", {"town": "hawassa", "phone": "07 11 22 33 44"})
    assert body["user"]["town"] == "Hawassa" and body["user"]["phone"] == "+251711223344"
    assert AccountStore.from_file(paths["users"]).authenticate("abebe", "NewPass2027") is not None


# ---------------------------------------------------------------- admin

def test_admin_verifies_doctors_but_cannot_register_them(admin, app, paths):
    doctor = {"license": "MOH-2024-00777", "name": "meron alemu", "specialty": "Cardiology",
              "town": "Bishoftu", "rate": "900", "languages": ["English", "Amharic"], "verified": True}
    assert admin.post("/admin/doctors", doctor)[0] in (404, 405)   # doctors sign up themselves
    assert engine_of(app).find_doctor("MOH-2024-00777") is None

    license_number = engine_of(app).all_doctors()[0].license_number
    path = f"/admin/doctors/{license_number}"
    status, body = admin.put(path, {"name": "d4wit", "specialty": "x", "town": "",
                                    "rate": "50", "languages": [], "verified": "yes"})
    errors = body["errors"]
    assert status == 400
    assert errors["name"].startswith("A name may contain only letters")
    assert errors["languages"] == "Choose at least one language."
    assert errors["rate"].startswith("The rate must be between 100 and 10,000")
    assert errors["verified"] == "Say whether the license is verified."

    status, body = admin.put(path, {**doctor, "name": "meron alemu", "town": "Adama"})
    assert status == 200 and body["message"].startswith("Updated Dr. Meron Alemu:")
    status, body = admin.delete(path)
    assert body["message"].startswith("Removed Dr. Meron Alemu")
    assert all(d["license"] != license_number for d in json.load(open(paths["state"]))["doctors"])
    assert admin.delete(path)[0] == 404


def test_admin_cancel_booking_updates_the_requester(user, admin, app):
    user.post("/requests", REQUEST)
    engine = engine_of(app)
    while engine.request_info("REQ-00051")[1] == "waiting":
        admin.post("/admin/process")
    outcome = engine.request_info("REQ-00051")[2]
    path = f"/admin/doctors/{outcome.doctor.license_number}/cancel-booking"
    assert admin.post(path, {"start": "9", "end": "10"})[0] == 400
    status, body = admin.post(path, {"start": outcome.start, "end": outcome.end})
    assert status == 200 and body["message"].startswith("Cancelled")
    assert user.get("/requests/mine")[1]["requests"][0]["status"] == "cancelled"
    assert admin.post(path, {"start": outcome.start, "end": outcome.end})[0] == 404


def test_admin_dashboard_lists_and_reset(user, admin, app):
    user.post("/requests", REQUEST)
    dash = admin.get("/admin/dashboard")[1]
    assert dash["doctors"] == 83 and dash["pending_total"] == 51 and len(dash["queue"]) == 12
    assert dash["queue"][0]["urgency_label"] == "Emergency"
    assert admin.get("/admin/requests?status=bogus")[0] == 404
    assert len(admin.get("/admin/requests")[1]["requests"]) == 51
    assert len(admin.get("/admin/doctors?q=pedi")[1]["doctors"]) == 4
    users = admin.get("/admin/users")[1]["users"]
    assert {u["username"] for u in users} == {"admin", "abebe"}
    assert "password_hash" not in json.dumps(users) and "salt" not in json.dumps(users)
    assert "Demo data reset" in admin.post("/admin/reset")[1]["message"]
    assert engine_of(app).requests_for("abebe") == []
    assert admin.get("/admin/dashboard")[1]["pending_total"] == 50


def test_frontend_is_served_with_history_fallback(app, paths, tmp_path):
    client = app.test_client()
    assert client.get("/").status_code == 503                  # not built in this temp dir
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<div id=root></div>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    assert client.get("/admin/doctors").get_data(as_text=True) == "<div id=root></div>"
    assert client.get("/assets/app.js").get_data(as_text=True) == "console.log(1)"


# -------------------------------------------------------------- storage

def test_storage_round_trip(paths):
    engine = storage.open_engine(paths["state"])
    for _ in range(5):
        engine.process_next_request()
    engine.withdraw_request(engine.pending_requests()[0].request_id)
    before = storage.engine_to_dict(engine)
    after = storage.engine_to_dict(storage.load_engine(paths["state"]))
    before.pop("saved_at"), after.pop("saved_at")
    assert before == after


def test_damaged_state_file_is_reported(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("{not json")
    with pytest.raises(ValueError, match="not valid JSON"):
        storage.load_engine(str(path))
    path.write_text(json.dumps({"version": 99}))
    with pytest.raises(ValueError, match="unsupported"):
        storage.load_engine(str(path))


def test_admin_process_all_empties_the_queue(user, admin, app):
    user.post("/requests", REQUEST)
    status, body = admin.post("/admin/process-all")
    assert status == 200 and body["booked"] + body["not_matched"] == 51
    assert body["message"].startswith("Done:")
    assert engine_of(app).request_info("REQ-00051")[1] != "waiting"
    assert admin.post("/admin/process-all")[1]["message"] == "Nobody is waiting."
    assert user.post("/admin/process-all")[0] == 403


def test_first_visit_loads_in_parallel_keep_one_csrf_token(app):
    # The React app asks for /api/session and /api/meta at the same time on a
    # first visit. Only /api/session may set the token cookie, or the two
    # responses race and the browser can end up with a token the page never saw.
    client = app.test_client()
    assert "Set-Cookie" not in client.get("/api/meta").headers
    token = client.get("/api/session").get_json()["csrf"]
    client.get("/api/meta")
    status = client.post("/api/login", json={"username": "admin", "password": "x"},
                         headers={"X-CSRF-Token": token}).status_code
    assert status != 403
    fresh = app.test_client()
    assert fresh.post("/api/login", json={}, headers={"X-CSRF-Token": ""}).status_code == 403


# ------------------------------------------- automatic matching + notifications

def test_admin_processing_notifies_the_owner(user, admin, app):
    user.post("/requests", REQUEST)
    assert user.get("/notifications")[1] == {"unread": 0, "notifications": []}
    while engine_of(app).request_info("REQ-00051")[1] == "waiting":
        admin.post("/admin/process")
    body = user.get("/notifications")[1]
    assert body["unread"] == 1
    note = body["notifications"][0]
    outcome = engine_of(app).request_info("REQ-00051")[2]
    assert note["kind"] == "booked" and note["request_id"] == "REQ-00051"
    assert note["title"] == f"Doctor assigned: {outcome.doctor.name}"
    assert "Cost:" in note["message"] and "09:00–10:00" in note["message"]
    assert user.post("/notifications/read", {"ids": ["x"]})[0] == 400
    assert user.post("/notifications/read", {})[1]["unread"] == 0
    assert admin.get("/notifications")[1] == {"unread": 0, "notifications": []}


def test_not_matched_notification_explains_why_and_suggests_a_time(user, admin, app):
    engine = engine_of(app)
    admin.post("/admin/process-all")               # clear the sample queue first
    # Book every Neurology doctor for 09:00-10:00, then ask for one more.
    neurologists = [d for d in engine.all_doctors() if d.specialty == "Neurology" and d.verified]
    for d in neurologists:
        if not d.schedule.overlaps(9, 10):
            d.schedule.insert(9, 10)
    user.post("/requests", {**REQUEST, "specialty": "Neurology"})
    admin.post("/admin/process")
    note = user.get("/notifications")[1]["notifications"][0]
    assert note["kind"] == "not_matched"
    assert note["title"] == "Neurology doctors are busy at 09:00"
    assert "is free from 10:00" in note["message"]


def test_staff_cancellation_notifies_the_owner(user, admin, app):
    user.post("/requests", REQUEST)
    engine = engine_of(app)
    while engine.request_info("REQ-00051")[1] == "waiting":
        admin.post("/admin/process")
    doctor = engine.request_info("REQ-00051")[2].doctor
    admin.delete(f"/admin/doctors/{doctor.license_number}")
    note = user.get("/notifications")[1]["notifications"][0]
    assert note["kind"] == "cancelled" and "no longer on HakimLink" in note["message"]


def test_notifications_survive_a_restart_and_reset_clears_them(user, admin, app, paths):
    user.post("/requests", REQUEST)
    admin.post("/admin/process-all")
    patient = Api(make_app(paths))
    patient.login(*PATIENT)
    assert patient.get("/notifications")[1]["unread"] == 1
    admin.post("/admin/reset")
    assert user.get("/notifications")[1]["unread"] == 0


def test_automatic_matching_processes_requests_without_an_admin(paths):
    import time
    app = create_app(state_path=paths["state"], users_path=paths["users"], secret_key="test",
                     dist_dir=paths["dist"], auto_match_every=0.05)
    state = app.extensions["hakimlink"]
    try:
        patient = Api(app)
        patient.login(*PATIENT)
        status, body = patient.post("/requests", REQUEST)
        assert status == 201 and "will notify you" in body["message"]
        assert patient.get("/meta")[1]["auto_match_every"] == 0.05
        deadline = time.time() + 5
        while state.engine.pending_requests() and time.time() < deadline:
            time.sleep(0.02)
        assert state.engine.pending_requests() == []
        assert state.engine.request_info("REQ-00051")[1] == "booked"
        assert patient.get("/notifications")[1]["notifications"][0]["kind"] == "booked"
    finally:
        state.matcher.stop()


# ------------------------------------------------- doctor accounts and visits

DOCTOR_SIGNUP = {
    "username": "drmeron", "name": "Meron Alemu", "license": "MOH-2020-12345",
    "specialty": "Cardiology", "town": "Adama", "phone": "0911000111",
    "languages": ["Amharic", "English"], "rate": "800",
    "password": "Meron2026x", "password2": "Meron2026x", "confirm": True,
}


def doctor_signup(app, **changes):
    api = Api(app)
    status, body = api.post("/signup/doctor", {**DOCTOR_SIGNUP, **changes})
    assert status == 201, body
    return api


def test_doctor_signup_validates_and_waits_for_review(anon, user, app):
    status, body = anon.post("/signup/doctor", {"languages": ["Klingon"], "license": "X"})
    assert status == 400
    assert {"username", "name", "license", "specialty", "town", "phone", "rate", "languages",
            "password", "confirm"} <= set(body["errors"])
    doctor = doctor_signup(app)
    me = doctor.get("/session")[1]["user"]
    assert me["is_doctor"] and me["name"] == "Dr. Meron Alemu" and me["doctor_status"] == "pending"
    home = doctor.get("/doctor/me")[1]
    assert home["application"]["status"] == "pending" and home["profile"] is None
    assert engine_of(app).find_doctor("MOH-2020-12345") is None          # not bookable yet
    assert doctor.post("/requests", REQUEST)[0] == 403                      # doctors don't request
    assert doctor.post("/doctor/visits/REQ-00001/visited")[0] == 403
    assert user.get("/doctor/me")[0] == 403
    # The same license cannot be used by a second account.
    status, body = Api(app).post("/signup/doctor", {**DOCTOR_SIGNUP, "username": "other"})
    assert "already belongs to another account" in body["errors"]["license"]


def test_admin_approves_after_checking_the_license(admin, app):
    doctor = doctor_signup(app)
    signups = admin.get("/admin/doctor-signups")[1]
    assert signups["counts"]["pending"] == 1 and signups["signups"][0]["license"] == "MOH-2020-12345"
    assert admin.get("/admin/dashboard")[1]["doctor_signups"] == 1
    path = "/admin/doctor-signups/drmeron/approve"
    assert admin.post(path, {})[1]["errors"]["license_checked"]
    status, body = admin.post(path, {"license_checked": True})
    assert status == 200 and "can now be booked" in body["message"]
    registered = engine_of(app).find_doctor("MOH-2020-12345")
    assert registered.verified and registered.specialty == "Cardiology" and registered.rate == 800
    assert admin.post(path, {"license_checked": True})[0] == 409
    note = doctor.get("/notifications")[1]["notifications"][0]
    assert note["kind"] == "approved"
    assert doctor.get("/doctor/me")[1]["profile"]["license"] == "MOH-2020-12345"
    assert doctor.put("/doctor/application", DOCTOR_SIGNUP)[0] == 409


def test_rejected_doctor_sees_the_reason_and_can_resend(admin, app):
    doctor = doctor_signup(app)
    path = "/admin/doctor-signups/drmeron/reject"
    assert admin.post(path, {"reason": "bad"})[1]["errors"]["reason"]
    assert admin.post(path, {"reason": "The license number is not in the MOH records"})[0] == 200
    home = doctor.get("/doctor/me")[1]
    assert home["application"]["status"] == "rejected"
    assert home["application"]["note"] == "The license number is not in the MOH records."
    assert doctor.get("/notifications")[1]["notifications"][0]["kind"] == "rejected"
    status, body = doctor.put("/doctor/application", {**DOCTOR_SIGNUP, "license": "MOH-2020-54321"})
    assert status == 200 and body["application"]["status"] == "pending"
    assert body["application"]["note"] is None and body["user"]["license"] == "MOH-2020-54321"


def test_booked_doctor_is_notified_marks_visited_then_patient_rates(user, admin, app):
    engine = engine_of(app)
    admin.post("/admin/process-all")                          # clear the sample queue
    _, chosen = engine.doctors_near("Cardiology", "Adama")[0]  # who will get the next request
    doctor = doctor_signup(app, license=chosen.license_number, name=chosen.name)
    signup = admin.get("/admin/doctor-signups")[1]["signups"][0]
    assert signup["registry"]["name"] == chosen.name          # admin sees the existing entry
    admin.post("/admin/doctor-signups/drmeron/approve", {"license_checked": True})

    user.post("/requests", REQUEST)
    admin.post("/admin/process")
    assert engine.request_info("REQ-00051")[2].doctor.license_number == chosen.license_number
    note = doctor.get("/notifications")[1]["notifications"][0]
    assert note["kind"] == "assigned" and "Abebe Kebede" in note["message"]
    visit = doctor.get("/doctor/me")[1]["upcoming"][0]
    assert visit["id"] == "REQ-00051" and visit["patient"]["phone"] == "+251911223344"

    assert user.post("/requests/REQ-00051/rate", {"stars": "5"})[0] == 409
    other = doctor_signup(app, username="drother", license="MOH-2020-99999")
    assert other.post("/doctor/visits/REQ-00051/visited")[0] == 403      # not approved
    status, body = doctor.post("/doctor/visits/REQ-00051/visited")
    assert status == 200 and body["visit"]["status"] == "visited"
    assert doctor.post("/doctor/visits/REQ-00051/visited")[0] == 409
    home = doctor.get("/doctor/me")[1]
    assert all(v["id"] != "REQ-00051" for v in home["upcoming"])
    assert home["history"][0]["id"] == "REQ-00051"
    assert home["stats"]["visited"] == 1 and home["stats"]["earned_etb"] > 0

    mine = user.get("/requests/mine")[1]["requests"][0]
    assert mine["status"] == "visited"
    assert user.get("/notifications")[1]["notifications"][0]["kind"] == "visited"
    assert user.post("/requests/REQ-00051/rate", {"stars": "5"})[0] == 200
    assert user.post("/requests/REQ-00051/cancel")[0] == 409
    outcome = engine.request_info("REQ-00051")[2]
    path = f"/admin/doctors/{chosen.license_number}/cancel-booking"
    assert admin.post(path, {"start": outcome.start, "end": outcome.end})[0] == 409


def test_patient_cancel_notifies_the_doctor_and_removal_closes_the_account(user, admin, app):
    engine = engine_of(app)
    admin.post("/admin/process-all")
    _, chosen = engine.doctors_near("Cardiology", "Adama")[0]
    doctor = doctor_signup(app, license=chosen.license_number, name=chosen.name)
    admin.post("/admin/doctor-signups/drmeron/approve", {"license_checked": True})
    user.post("/requests", REQUEST)
    admin.post("/admin/process")
    user.post("/requests/REQ-00051/cancel")
    note = doctor.get("/notifications")[1]["notifications"][0]
    assert note["kind"] == "cancelled" and "by the patient" in note["message"]

    admin.delete(f"/admin/doctors/{chosen.license_number}")
    home = doctor.get("/doctor/me")[1]
    assert home["application"]["status"] == "removed" and home["profile"] is None
    assert doctor.get("/notifications")[1]["notifications"][0]["title"] == "Your profile was removed"


def test_reset_sends_new_doctors_back_to_review(admin, app):
    doctor_signup(app)
    admin.post("/admin/doctor-signups/drmeron/approve", {"license_checked": True})
    admin.post("/admin/reset")
    assert admin.get("/admin/doctor-signups")[1]["counts"]["pending"] == 1


def test_doctors_see_only_their_own_profile_not_the_doctor_list(admin, user, app):
    doctor = doctor_signup(app)
    assert doctor.get("/doctors?specialty=Cardiology&town=Adama")[0] == 403
    admin.post("/admin/doctor-signups/drmeron/approve", {"license_checked": True})
    status, body = doctor.get("/doctors/moh-2020-12345")
    assert status == 200 and body["doctor"]["name"] == "Dr. Meron Alemu"
    other = engine_of(app).all_doctors()[0].license_number
    assert doctor.get(f"/doctors/{other}")[0] == 403
    assert user.get("/doctors?specialty=Cardiology&town=Adama")[0] == 200   # patients still can
