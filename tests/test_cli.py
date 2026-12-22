"""Scripted CLI tests using monkeypatch and shared fixtures.

Owner: Zufan Fekadie
"""

import pytest

from hakimlink import cli
from hakimlink.auth import AdminStore, make_record
from hakimlink.cli import build_default_engine, format_log_event, run_cli
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie

ADMIN_USER = "admin"
ADMIN_PASSWORD = "secret123"


@pytest.fixture(scope="module")
def admin_store():
    return AdminStore([make_record(ADMIN_USER, ADMIN_PASSWORD)])


def _make_engine(sample_doctors, town_graph, activity_log):
    engine = MatchingEngine(
        request_heap=min_heap.create_heap(),
        specialty_trie=Trie(),
        doctor_table=HashTable(),
        activity_log=activity_log,
    )
    for d in sample_doctors:
        doc = Doctor(
            license_number=d["license"],
            name=d["name"],
            specialty=d["specialty"],
            town=d["town"],
            rate=d["rate"],
            languages=d["languages"],
            verified=d["verified"],
            rating=d["rating"],
        )
        assert engine.register_doctor(doc)
    return engine


def _feed_inputs(monkeypatch, inputs):
    """Feed answers to input() and to the password prompt, in order."""
    it = iter(inputs)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(it))
    monkeypatch.setattr(cli, "_read_password", lambda _prompt="": next(it))


ADMIN_LOGIN = ["2", ADMIN_USER, ADMIN_PASSWORD]
EXIT_FROM_MENU = ["0", "0"]          # log out, then exit


def _run(monkeypatch, capsys, engine, activity_log, admin_store, inputs):
    _feed_inputs(monkeypatch, inputs)
    run_cli(engine=engine, activity_log=activity_log, admin_store=admin_store)
    return capsys.readouterr().out


# ------------------------------------------------------------------ login

def test_login_menu_rejects_bad_choice_then_exits(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, ["9", "cancel", "0"])
    assert out.count("Invalid input: choose one of: 1, 2, 0.") == 2
    assert "Goodbye!" in out


def test_admin_login_wrong_password_three_times_returns_to_start(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "2", "admin", "wrong1", "nobody", ADMIN_PASSWORD, "", "",
        "0",
    ])
    assert out.count("Wrong username or password.") == 2
    assert "Username and password are both required." in out
    assert "Too many failed attempts" in out
    assert "=== HakimLink: Admin ===" not in out


def test_admin_login_succeeds_after_one_mistake(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "2", "admin", "wrong1", ADMIN_USER, ADMIN_PASSWORD,
        *EXIT_FROM_MENU,
    ])
    assert "2 attempt(s) left." in out
    assert "Welcome, admin." in out
    assert "=== HakimLink: Admin ===" in out


def test_no_admin_accounts(monkeypatch, capsys, sample_doctors, town_graph, activity_log):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, AdminStore(), ["2", "0"])
    assert "No admin accounts exist" in out


def test_user_menu_has_no_admin_options(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "1", "5", *EXIT_FROM_MENU,
    ])
    assert "=== HakimLink: User ===" in out
    assert "Register doctor" not in out
    assert "Invalid input: choose one of: 1, 2, 3, 4, 0." in out


def test_end_of_input_exits_cleanly(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)

    def eof(_prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", eof)
    run_cli(engine=engine, activity_log=activity_log, admin_store=admin_store)
    assert "Goodbye!" in capsys.readouterr().out


# ------------------------------------------------------------ admin actions

def test_admin_register_reprompts_every_bad_field(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        *ADMIN_LOGIN,
        "1",
        "MOH-NEW-1", "MOH-2015-00231", "moh-2020-00077",  # bad format, duplicate, ok
        "", "D4wit", "Dr. Kassa Alemu",                     # empty, digit, ok
        "Neuro1ogy", "neurology",                           # digit, ok (respelled)
        "Paris", "adama",                                   # unknown town, ok
        "Amharic,,English", "amharic, English",             # empty item, ok
        "-50", "abc", "800",                                # bad rates, ok
        "maybe", "",                                        # bad y/n, default yes
        "4", "Kassa",
        *EXIT_FROM_MENU,
    ])
    assert "a license number looks like MOH-2019-04517" in out
    assert "license MOH-2015-00231 is already registered." in out
    assert "a name may contain only letters" in out
    assert "unknown town 'Paris'" in out
    assert "the rate must be greater than 0." in out
    assert "the rate must be a number" in out
    assert "answer y or n." in out
    assert "Registered Dr. Kassa Alemu (MOH-2020-00077)." in out
    assert "Dr. Kassa Alemu (MOH-2020-00077) | Neurology | Adama" in out
    doctor = engine.find_doctor("MOH-2020-00077")
    assert doctor.languages == ["Amharic", "English"]
    assert doctor.verified is True


def test_admin_cancel_word_abandons_register(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    before = len(engine.doctor_table)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        *ADMIN_LOGIN, "1", "MOH-2020-00077", "cancel", *EXIT_FROM_MENU,
    ])
    assert "Cancelled. Back to the menu." in out
    assert len(engine.doctor_table) == before


def test_admin_remove_doctor_with_confirmation(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    engine.find_doctor("MOH-2015-00231").schedule.insert(14, 15)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        *ADMIN_LOGIN,
        "2", "MOH-0000-00000", "moh-2015-00231", "n",       # unknown, then decline
        "2", "MOH-2015-00231", "perhaps", "y",              # bad answer, then remove
        "2", "MOH-2015-00231", "cancel",                    # already gone
        "8", "",
        *EXIT_FROM_MENU,
    ])
    assert "no doctor is registered with license MOH-0000-00000." in out
    assert "Nothing removed." in out
    assert "This doctor has 1 booking(s)" in out
    assert "Removed Dr. Dawit Bekele (MOH-2015-00231)." in out
    assert "no doctor is registered with license MOH-2015-00231." in out
    assert "REMOVED Dr. Dawit Bekele (MOH-2015-00231)" in out
    assert "CANCELLED Dr. Dawit Bekele 14:00–15:00 (Bishoftu)" in out
    assert engine.find_doctor("MOH-2015-00231") is None


def test_admin_process_cancel_and_reports(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "1", "2", "2", "Bishoftu", "Pediatrics", "0", "14", "15", "0",   # user submits
        *ADMIN_LOGIN,
        "5",
        "6", "MOH-2015-00231",
        "8", "nope", "",                                  # bad license, then skip
        "7", "MOH-2015-00231", "3", "1",                  # bad booking number, then 1
        "7", "MOH-2015-00231",                            # nothing left to cancel
        "8", "",
        *EXIT_FROM_MENU,
    ])
    assert "Request REQ-00001 queued: Pediatrics in Bishoftu, 14:00–15:00, Emergency." in out
    assert "BOOKED Dr. Dawit Bekele (MOH-2015-00231) in Bishoftu (0 km) | 14:00–15:00 | 500 ETB" in out
    assert "no doctor is registered with license NOPE." in out
    assert "Invalid input: choose one of: 1." in out
    assert "Cancelled booking 14:00–15:00 for MOH-2015-00231." in out
    assert "Dr. Dawit Bekele has no bookings to cancel." in out
    assert "CANCELLED Dr. Dawit Bekele 14:00–15:00 (Bishoftu)" in out
    assert "{'type':" not in out


def test_admin_update_validates_and_keeps_values(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        *ADMIN_LOGIN,
        "3", "MOH-2015-00231",
        "",                     # name kept
        "Neurology",
        "Mars", "",             # bad town, then kept
        "",                     # languages kept
        "abc", "550",
        "",                     # verified kept
        "3", "MOH-2015-00231", "", "", "", "", "", "",
        *EXIT_FROM_MENU,
    ])
    assert "unknown town 'Mars'" in out
    assert "the rate must be a number" in out
    assert "Updated Dr. Dawit Bekele (MOH-2015-00231): specialty, rate." in out
    assert "Nothing changed." in out
    assert engine.find_doctor("MOH-2015-00231").specialty == "Neurology"
    assert engine.search_doctors("neuro")[0].license_number == "MOH-2015-00231"


# ------------------------------------------------------------- user actions

def test_user_search_rate_and_schedule(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    engine.find_doctor("MOH-2015-00231").schedule.insert(8, 9)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "1",
        "1", "", "MOH-2015-00231",            # empty search, then exact license
        "1", "dr. sel",                       # name prefix
        "1", "zzz",                           # no match
        "4", "MOH-2015-00231", "9", "4.5", "five", "5",
        "3", "MOH-2015-00231",
        *EXIT_FROM_MENU,
    ])
    assert "type at least one character." in out
    assert "License match:" in out
    assert "2 doctor(s) found:" in out
    assert "No matching doctors found." in out
    assert out.count("give a whole number of stars from 1 to 5.") == 3
    assert "new average rating: 4.60" in out
    assert "Next free 1-hour slot from 08:00: 09:00" in out


def test_user_submit_reprompts_bad_fields(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log, admin_store
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    out = _run(monkeypatch, capsys, engine, activity_log, admin_store, [
        "1",
        "2",
        "4", "1",                             # requester: bad, Patient
        "Atlantis", "adama",                  # town
        "Astrology", "cardiology",            # specialty
        "3", "2",                             # urgency
        "25", "9:75", "9:30",                 # start
        "9", "9.5", "10:30",                  # end must be after start
        "2", "3", "Adama", "Cardiology", "2", "11", "12",
        *EXIT_FROM_MENU,
    ])
    assert "choose one of: 1, 2, 3." in out
    assert "unknown town 'Atlantis'" in out
    assert "no doctor offers 'Astrology'" in out
    assert "choose one of: 0, 1, 2." in out
    assert "the start time must be between 00:00 and 23:59." in out
    assert "minutes must be from 00 to 59." in out
    assert out.count("the end time must be after the start (09:30).") == 2
    pending = engine.pending_requests()
    assert [r.request_id for r in pending] == ["REQ-00001", "REQ-00002"]
    assert [r.arrival_time for r in pending] == [0, 1]
    assert (pending[0].requester, pending[0].town, pending[0].specialty) == (
        "Patient", "Adama", "Cardiology")
    assert (pending[0].start, pending[0].end) == (9.5, 10.5)
    assert pending[1].requester == "Health Center"


# ------------------------------------------------------------------ helpers

def test_build_default_engine_loads_real_data(activity_log):
    engine = build_default_engine(activity_log=activity_log)
    assert len(engine.doctor_table) > 0
    assert not min_heap.is_empty(engine.request_heap)


def test_format_log_event_readable():
    doc = Doctor(
        license_number="MOH-1",
        name="Dr. Selam Tesfaye",
        specialty="Pediatrics",
        town="Bishoftu",
        rate=500,
    )
    text = format_log_event(
        {"type": "booking", "doctor": doc, "start": 14, "end": 15, "distance_km": 0}
    )
    assert text == "BOOKED Dr. Selam Tesfaye 14:00–15:00 (Bishoftu, 0 km)"
    assert format_log_event({"type": "removal", "doctor": doc}) == (
        "REMOVED Dr. Selam Tesfaye (MOH-1)")


@pytest.mark.parametrize("raw, expected", [
    ("14", 14.0), ("9", 9.0), ("14.5", 14.5), ("14:30", 14.5), ("0", 0.0), ("23:45", 23.75),
])
def test_parse_hour_accepts(raw, expected):
    assert cli.parse_hour(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "-1", "24", "14:60", "1:5", "14.", "100"])
def test_parse_hour_rejects(raw):
    with pytest.raises(ValueError):
        cli.parse_hour(raw)


def test_parse_hour_allows_24_only_for_end():
    assert cli.parse_hour("24", allow_24=True) == 24
    with pytest.raises(ValueError):
        cli.parse_hour("24:30", allow_24=True)


@pytest.mark.parametrize("raw", ["MOH-1", "MOH-19-04517", "MOH-1949-00001", "MOH-2999-00001",
                                 "ABC-2019-04517", "MOH-2019-0451"])
def test_parse_new_license_rejects(raw):
    with pytest.raises(ValueError):
        cli.parse_new_license(raw)


def test_parse_new_license_normalises_case():
    assert cli.parse_new_license(" moh-2019-04517 ") == "MOH-2019-04517"


@pytest.mark.parametrize("raw", ["0", "-5", "nan", "inf", "100001", "", "1e9"])
def test_parse_rate_rejects(raw):
    with pytest.raises(ValueError):
        cli.parse_rate(raw)


def test_parse_name_collapses_spaces_and_rejects_symbols():
    assert cli.parse_doctor_name("  Dr.   Abebe  Kebede ") == "Dr. Abebe Kebede"
    for bad in ("A", "Dr. 5", "Abebe@Kebede", ".."):
        with pytest.raises(ValueError):
            cli.parse_doctor_name(bad)
