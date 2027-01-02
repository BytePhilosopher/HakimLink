"""Scripted CLI sessions: sign-up, login, user and admin menus.

Every answer is fed through input() (and the hidden password prompt) in
order, so each test reads like the session a person would type.

Owner: Zufan Fekadie
"""

import pytest

from hakimlink import cli
from hakimlink.auth import AccountStore
from hakimlink.cli import build_default_engine, format_log_event, run_cli
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie

ADMIN = ["1", "admin", "Hakim2026x"]            # start menu: log in as admin
PATIENT = ["1", "abebe", "Tadesse2026"]         # start menu: log in as patient (Adama)
LOGOUT_EXIT = ["0", "0"]


@pytest.fixture
def accounts():
    store = AccountStore()
    store.create("admin", "Hakim2026x", "admin", name="Administrator")
    store.create("abebe", "Tadesse2026", "patient", name="Abebe Kebede",
                 town="Adama", phone="+251911223344")
    return store


@pytest.fixture
def engine(sample_doctors, town_graph, activity_log):
    engine = MatchingEngine(
        request_heap=min_heap.create_heap(),
        specialty_trie=Trie(),
        doctor_table=HashTable(),
        activity_log=activity_log,
        road_graph=town_graph,
    )
    for d in sample_doctors:
        assert engine.register_doctor(Doctor(
            license_number=d["license"], name=d["name"], specialty=d["specialty"],
            town=d["town"], rate=d["rate"], languages=d["languages"],
            verified=d["verified"], rating=d["rating"],
        ))
    return engine


@pytest.fixture
def run(monkeypatch, capsys, engine, activity_log, accounts):
    """run([...answers]) -> everything printed."""
    def _run(answers):
        it = iter(answers)
        monkeypatch.setattr("builtins.input", lambda _prompt="": next(it))
        monkeypatch.setattr(cli, "_read_password", lambda _prompt="": next(it))
        run_cli(engine=engine, activity_log=activity_log, accounts=accounts)
        out = capsys.readouterr().out
        assert next(it, None) is None, "not every scripted answer was used"
        return out
    return _run


def _submit(engine, request_id, owner, **kwargs):
    fields = dict(requester="Patient", town="Bishoftu", specialty="Pediatrics",
                  urgency=0, start=14, end=15, arrival_time=engine.next_arrival_time())
    fields.update(kwargs)
    engine.submit_request(Request(request_id=request_id, owner=owner, **fields))


# ------------------------------------------------------------ start screen

def test_start_menu_rejects_bad_choice_then_exits(run):
    out = run(["9", "cancel", "0"])
    assert out.count("type one of the numbers shown: 1, 2, 0.") == 2
    assert "Goodbye!" in out


def test_login_three_failures_then_back_to_start(run):
    out = run(["1", "abebe", "tadesse2026", "nobody", "Tadesse2026", "", "x", "pw", "0"])
    assert "Wrong username or password. 2 attempt(s) left." in out
    assert "Please type an answer." in out
    assert "Too many failed attempts" in out
    assert "Welcome" not in out


def test_username_is_case_insensitive(run):
    out = run(["1", "  ABEBE ", "Tadesse2026", *LOGOUT_EXIT])
    assert "Welcome, Abebe Kebede." in out
    assert "=== Abebe Kebede (Patient, Adama) ===" in out


def test_signup_validates_every_answer_and_logs_in(run, accounts):
    out = run([
        "2",
        "admin", "ab", "abebe", "Hawassa_HC",       # reserved, short, taken, ok
        "4", "3",                                   # bad type, Health Center
        "x", "hawassa health center 1",             # too short, ok
        "atlantis", "hawa",                         # unknown town, unique prefix
        "12345", "0912 34 56 78",                   # bad phone, ok
        "password", "hawassa_hc99", "Clinic2026",   # weak passwords, then ok
        "Clinic2027",                               # repeat does not match
        "Clinic2026", "Clinic2026",
        *LOGOUT_EXIT,
    ])
    assert "'admin' is reserved" in out
    assert "a username is 3-20 characters" in out
    assert "the username 'abebe' is already taken." in out
    assert "choose a number from 1 to 3." in out
    assert "an organization name must be 3 to 80 characters long." in out
    assert "'atlantis' is not a town in the list" in out
    assert "enter an Ethiopian mobile number" in out
    assert "include at least one digit; this password is too common." in out
    assert "do not include your username." in out
    assert "The two passwords do not match." in out
    assert "Account created. Welcome, Hawassa Health Center 1!" in out
    assert "=== Hawassa Health Center 1 (Health Center, Hawassa) ===" in out
    account = accounts.get("hawassa_hc")
    assert (account.role, account.phone) == ("health_center", "+251912345678")


def test_signup_can_be_cancelled(run, accounts):
    out = run(["2", "selam", "cancel", "0"])
    assert "Cancelled." in out
    assert not accounts.exists("selam")


def test_patient_menu_has_no_admin_options(run):
    out = run([*PATIENT, "7", *LOGOUT_EXIT])
    assert "Register a doctor" not in out
    assert "type one of the numbers shown: 1, 2, 3, 4, 5, 6, 0." in out


def test_end_of_input_exits_cleanly(monkeypatch, capsys, engine, activity_log, accounts):
    def eof(_prompt=""):
        raise EOFError
    monkeypatch.setattr("builtins.input", eof)
    run_cli(engine=engine, activity_log=activity_log, accounts=accounts)
    assert "Goodbye!" in capsys.readouterr().out


# --------------------------------------------------------------- user side

def test_browse_by_specialty_nearest_first_and_profile(run):
    out = run([*PATIENT, "1", "1", "pedi", "9", "1", *LOGOUT_EXIT])
    lines = out.splitlines()
    first = next(i for i, line in enumerate(lines) if "Pediatrics doctors nearest to Adama" in line)
    assert "Dr. Dawit Bekele | Pediatrics | Bishoftu" in lines[first + 1]
    assert "Dr. Selam Tesfaye | Pediatrics | Hawassa" in lines[first + 2]
    assert "NOT VERIFIED" in lines[first + 3]
    assert "type a number from 1 to 3." in out
    assert "km by road from Adama" in out
    assert "Next free hour from 08:00: 08:00" in out


def test_search_by_name_and_license(run):
    out = run([
        *PATIENT,
        "1", "2", "s", "SELAM", "",                  # too short, then 2 results
        "1", "2", "zzz",
        "1", "3", "moh-1", "moh-2015-00231",
        *LOGOUT_EXIT,
    ])
    assert "type at least 2 characters." in out
    assert "Doctors matching 'selam'" in out
    assert out.count("Dr. Selam Tesfaye |") == 2
    assert "No doctors found." in out
    assert "a license number is MOH-year-5 digits" in out
    assert "Dr. Dawit Bekele  (MOH-2015-00231)" in out


def test_request_flow_validates_and_confirms(run, engine):
    out = run([
        *PATIENT, "2",
        "astrology", "3",                    # unknown specialty, Pediatrics
        "bis",                               # town by prefix
        "4", "emergency",                    # bad urgency, by name
        "25", "9:10", "2pm",                 # start
        "1pm", "2:15pm",                     # before start, too short
        "3pm",
        "maybe", "y",
        "3",
        *LOGOUT_EXIT,
    ])
    assert "'astrology' is not a specialty in the list" in out
    assert "choose a number from 1 to 3." in out
    assert "the hour must be from 0 to 23." in out
    assert "minutes must be :00, :15, :30 or :45." in out
    assert "the end time must be after the start time." in out
    assert "a request must be at least 30 minutes long." in out
    assert "Doctors:  2 verified, nearest 0 km away" in out
    assert "Fee:      about 500–600 ETB" in out
    assert "answer y (yes) or n (no)." in out
    assert "Request REQ-00001 submitted. It is number 1 in the queue." in out
    assert "WAITING: number 1 in the queue" in out
    request = engine.request_info("REQ-00001")[0]
    assert (request.requester, request.owner, request.town) == ("Patient", "abebe", "Bishoftu")
    assert (request.start, request.end, request.urgency) == (14, 15, 0)


def test_request_uses_home_town_by_default_and_can_be_declined(run, engine):
    out = run([*PATIENT, "2", "cardiology", "", "3", "9", "10", "n", *LOGOUT_EXIT])
    assert "Where:    Adama" in out
    assert "Request not submitted." in out
    assert engine.pending_requests() == []


def test_unreachable_specialty_warns(run, engine):
    engine.register_doctor(Doctor("MOH-2020-11111", "Dr. Far Away", "Oncology", "Nowhere", 500,
                                  verified=True))
    out = run([*PATIENT, "2", "oncology", "", "3", "9", "10", "n", *LOGOUT_EXIT])
    assert "so this request will probably not be matched." in out


def test_my_requests_shows_every_status(run, engine):
    _submit(engine, "R-BOOK", "abebe")
    engine.process_next_request()
    _submit(engine, "R-NONE", "abebe", specialty="Cardiology", town="Mekelle", start=9, end=10)
    engine.find_doctor("MOH-2012-00045").schedule.insert(9, 10)
    engine.find_doctor("MOH-2018-01120").schedule.insert(9, 10)
    engine.process_next_request()
    _submit(engine, "R-WAIT", "abebe", urgency=2, start=16, end=17)
    _submit(engine, "R-OTHER", "selam", urgency=0, start=17, end=18)

    out = run([*PATIENT, "3", *LOGOUT_EXIT])
    assert "Your requests: 1 booked, 1 not matched, 1 waiting." in out
    assert "BOOKED: Dr. Dawit Bekele (Bishoftu, 0 km away), fee 500 ETB." in out
    assert "NOT MATCHED: All matching doctors are booked" in out
    assert "is free from 10:00; you can request that time." in out
    assert "WAITING: number 2 in the queue" in out
    assert "R-OTHER" not in out


def test_cancel_waiting_and_booked_requests(run, engine):
    _submit(engine, "R1", "abebe")
    engine.process_next_request()
    _submit(engine, "R2", "abebe", start=9, end=10)
    out = run([
        *PATIENT,
        "4", "3", "2", "n",
        "4", "2", "y",
        "4", "1", "y",
        "4",
        "3",
        *LOGOUT_EXIT,
    ])
    assert "type a number from 1 to 2." in out
    assert "Nothing cancelled." in out
    assert "Request R2 cancelled and removed from the queue." in out
    assert "Request R1 cancelled; the doctor's time slot is free again." in out
    assert "You have no waiting or booked requests to cancel." in out
    assert "WITHDRAWN: you cancelled it before it was processed." in out
    assert "CANCELLED: the booking was cancelled." in out
    assert engine.find_doctor("MOH-2015-00231").schedule.in_order() == []


def test_rate_only_own_visited_requests_once(run, engine):
    out_before = run([*PATIENT, "5", *LOGOUT_EXIT])
    assert "You can rate a doctor after they have visited you" in out_before

    _submit(engine, "R1", "abebe")
    engine.process_next_request()
    assert "You can rate a doctor after they have visited you" in run([*PATIENT, "5", *LOGOUT_EXIT])
    engine.mark_visited("R1")
    out = run([*PATIENT, "5", "1", "4.5", "5", "5", "3", *LOGOUT_EXIT])
    assert "give a whole number of stars from 1 (poor) to 5 (excellent)." in out
    assert "Dr. Dawit Bekele's average rating is now 4.6/5." in out
    assert "You can rate a doctor after they have visited you" in out
    assert "VISITED: Dr. Dawit Bekele" in out and "You rated 5 star(s)." in out


def test_doctor_accounts_are_sent_to_the_web_app(run, accounts):
    accounts.create("drselam", "Selam2026x", "doctor", name="Dr. Selam Tesfaye")
    out = run(["1", "drselam", "Selam2026x", "0"])
    assert "Doctor accounts use the web app" in out


def test_my_account_change_password_town_and_phone(run, accounts):
    out = run([
        *PATIENT, "6",
        "1", "wrong",                                         # wrong current password
        "1", "Tadesse2026", "short", "NewPass2027", "NewPass2027",
        "2", "hawassa",
        "3", "123", "0711223344",
        "0", *LOGOUT_EXIT,
    ])
    assert "The current password is wrong." in out
    assert "use 8 to 64 characters" in out
    assert "Password changed." in out
    assert "Town changed to Hawassa." in out
    assert "Phone number changed to +251711223344." in out
    assert accounts.authenticate("abebe", "NewPass2027") is not None


# -------------------------------------------------------------- admin side

def _doctor_signup(accounts, username="drkassa", license_number="MOH-2020-00077",
                   submitted="2026-12-22T09:00:00"):
    return accounts.create(
        username, "Kassa2026x", "doctor", name="Dr. Kassa Alemu", town="Adama",
        phone="+251911000333", license=license_number,
        application={"specialty": "Neurology", "languages": ["Amharic", "English"],
                     "rate": 800, "status": "pending", "note": "",
                     "submitted": submitted, "reviewed": None, "reviewed_by": None})


def test_admin_reviews_doctor_signups_instead_of_registering(run, engine, accounts):
    out = run([*ADMIN, "1", "0", "0"])
    assert "Register a doctor" not in out
    assert "No doctors are waiting for review." in out

    _doctor_signup(accounts)
    _doctor_signup(accounts, "drabel", "MOH-2020-00088", "2026-12-22T11:00:00")
    out = run([
        *ADMIN,
        "1", "9", "1", "1", "n",                     # bad number; approve but not checked
        "1", "1", "1", "y",                          # approve after checking
        "1", "1", "2", "short", "License not found in the MOH records",
        "1",
        *LOGOUT_EXIT,
    ])
    assert "type a number from 1 to 2." in out
    assert "Not approved. Check the license first" in out
    assert "Verified Dr. Kassa Alemu (MOH-2020-00077)." in out
    doctor = engine.find_doctor("MOH-2020-00077")
    assert doctor.verified and (doctor.specialty, doctor.town, doctor.rate) == ("Neurology", "Adama", 800)
    assert engine.search_doctors("neuro")[0] is doctor
    assert "tell the doctor why, in 10 to 300 characters." in out
    assert accounts.get("drabel").application["note"] == "License not found in the MOH records."
    assert engine.find_doctor("MOH-2020-00088") is None
    assert out.count("No doctors are waiting for review.") == 1


def test_admin_remove_doctor_cancels_patient_bookings(run, engine):
    _submit(engine, "R1", "abebe")
    engine.process_next_request()
    out = run([
        *ADMIN,
        "2", "moh-2015-00231", "n",
        "2", "moh-2015-00231", "y",
        "2", "moh-2015-00231", "cancel",
        "9",
        "0",
        *PATIENT, "3", *LOGOUT_EXIT,
    ])
    assert "Warning: 1 booking(s) will be cancelled" in out
    assert "Nothing removed." in out
    assert "Removed Dr. Dawit Bekele (MOH-2015-00231)." in out
    assert "no doctor is registered with license MOH-2015-00231." in out
    assert "REMOVED Dr. Dawit Bekele (MOH-2015-00231)" in out
    assert "CANCELLED Dr. Dawit Bekele 14:00–15:00 (Bishoftu)" in out
    assert "CANCELLED: the booking was cancelled." in out
    assert engine.find_doctor("MOH-2015-00231") is None


def test_admin_update_keeps_values_on_enter(run, engine):
    out = run([
        *ADMIN,
        "3", "MOH-2015-00231", "", "neurology", "mars", "", "", "abc", "550", "",
        "3", "MOH-2015-00231", "", "", "", "", "", "",
        *LOGOUT_EXIT,
    ])
    assert "'mars' is not a town in the list" in out
    assert "Updated Dr. Dawit Bekele (MOH-2015-00231): specialty, rate." in out
    assert "Nothing changed." in out
    assert engine.find_doctor("MOH-2015-00231").specialty == "Neurology"


def test_admin_queue_process_profile_cancel_accounts(run, engine):
    _submit(engine, "R1", "abebe")
    _submit(engine, "R2", None, urgency=2, start=9, end=10, requester="Clinic")
    out = run([
        *ADMIN,
        "6",
        "5", "5", "5",
        "7", "moh-2015-00231",
        "8", "moh-2015-00231", "3", "1", "y",
        "8", "moh-2015-00231", "1", "y",
        "8", "moh-2015-00231",
        "10",
        *LOGOUT_EXIT,
    ])
    assert "Request queue: 2 waiting" in out
    assert "R1  Pediatrics in Bishoftu, 14:00–15:00, Emergency | Abebe Kebede (abebe, Patient)" in out
    assert "R2  Pediatrics in Bishoftu, 09:00–10:00, Routine | Clinic (sample data)" in out
    assert "BOOKED Dr. Dawit Bekele (MOH-2015-00231) in Bishoftu (0 km) | 14:00–15:00 | 500 ETB" in out
    assert "Route: Bishoftu" in out
    assert "The request queue is empty." in out
    assert "Booked:     09:00–10:00, 14:00–15:00" in out
    assert "type a number from 1 to 2." in out
    assert "Cancelled booking 09:00–10:00 for Dr. Dawit Bekele." in out
    assert "Dr. Dawit Bekele has no bookings to cancel." in out
    assert "User accounts (2):" in out
    assert "abebe" in out and "+251911223344" in out
    assert "password_hash" not in out and "salt" not in out


# ------------------------------------------------------------------ helpers

def test_build_default_engine_loads_real_data(activity_log):
    engine = build_default_engine(activity_log=activity_log)
    assert len(engine.doctor_table) > 0
    assert not min_heap.is_empty(engine.request_heap)


def test_format_log_event_readable():
    doc = Doctor(license_number="MOH-1", name="Dr. Selam Tesfaye", specialty="Pediatrics",
                 town="Bishoftu", rate=500)
    text = format_log_event(
        {"type": "booking", "doctor": doc, "start": 14, "end": 15, "distance_km": 0})
    assert text == "BOOKED Dr. Selam Tesfaye 14:00–15:00 (Bishoftu, 0 km)"
    assert format_log_event({"type": "removal", "doctor": doc}) == "REMOVED Dr. Selam Tesfaye (MOH-1)"
