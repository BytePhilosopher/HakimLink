"""Scripted CLI tests using monkeypatch and shared fixtures.

Owner: Zufan Fekadie
"""

from hakimlink.cli import build_default_engine, format_log_event, run_cli
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie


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
    it = iter(inputs)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(it))


def test_cli_register_search_and_bad_input(monkeypatch, capsys, sample_doctors, town_graph, activity_log):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    _feed_inputs(
        monkeypatch,
        [
            "99",  # invalid menu choice
            "1", "MOH-NEW-1", "Dr. Kassa", "Neurology", "Adama", "-50",  # bad rate
            "1", "MOH-NEW-1", "Dr. Kassa", "Neurology", "Adama", "800", "y",
            "2", "Neuro",
            "0",
        ],
    )
    run_cli(engine=engine, activity_log=activity_log)
    out = capsys.readouterr().out
    assert "Invalid choice" in out
    assert "Error:" in out
    assert "Registered Dr. Kassa (MOH-NEW-1)." in out
    assert "Dr. Kassa (MOH-NEW-1) | Neurology | Adama" in out


def test_cli_submit_process_view_cancel_and_reports(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    _feed_inputs(
        monkeypatch,
        [
            "3", "REQ-CLI-1", "Clinic A", "Bishoftu", "Pediatrics", "0", "14", "15", "1",
            "4",
            "5", "MOH-2015-00231",
            "7", "",  # reports, skip doctor schedule prompt
            "6", "MOH-2015-00231", "14", "15",
            "7", "",
            "0",
        ],
    )
    run_cli(engine=engine, activity_log=activity_log)
    out = capsys.readouterr().out

    assert "Request REQ-CLI-1 queued" in out
    assert "BOOKED Dr. Dawit Bekele (MOH-2015-00231) in Bishoftu (0 km) | 14:00–15:00 | 500 ETB" in out
    assert "14:00–15:00" in out
    assert "Cancelled booking 14:00–15:00 for MOH-2015-00231." in out
    assert "CANCELLED Dr. Dawit Bekele 14:00–15:00 (Bishoftu)" in out
    assert "{'type':" not in out


def test_build_default_engine_loads_real_data(activity_log):
    engine = build_default_engine(activity_log=activity_log)
    assert len(engine.doctor_table) > 0
    assert not min_heap.is_empty(engine.request_heap)


def test_format_log_event_readable(sample_doctors):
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


def test_cli_license_search_update_rate_and_free_slot(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    engine.find_doctor("MOH-2015-00231").schedule.insert(8, 9)
    _feed_inputs(
        monkeypatch,
        [
            "2", "MOH-2015-00231",                                # exact license
            "2", "dr. sel",                                       # name prefix
            "8", "MOH-2015-00231", "", "Neurology", "", "550", "",  # update
            "8", "MOH-2015-00231", "", "", "", "abc",             # bad rate
            "9", "MOH-2015-00231", "5",
            "9", "MOH-2015-00231", "9",                           # bad stars
            "5", "MOH-2015-00231",
            "0",
        ],
    )
    run_cli(engine=engine, activity_log=activity_log)
    out = capsys.readouterr().out

    assert "License match:" in out
    assert "2 doctor(s) found:" in out
    assert "Updated Dr. Dawit Bekele (MOH-2015-00231): specialty, rate." in out
    assert engine.find_doctor("MOH-2015-00231").specialty == "Neurology"
    assert engine.search_doctors("neuro")[0].license_number == "MOH-2015-00231"
    assert "Expected a number" in out
    assert "New average rating: 4.60" in out
    assert "stars must be an integer" in out
    assert "Next free 1-hour slot from 08:00: 09:00" in out


def test_cli_submit_without_arrival_uses_next_arrival_time(
    monkeypatch, capsys, sample_doctors, town_graph, activity_log
):
    engine = _make_engine(sample_doctors, town_graph, activity_log)
    _feed_inputs(
        monkeypatch,
        [
            "3", "R1", "Patient", "Adama", "Cardiology", "2", "9", "10", "",
            "3", "R2", "Patient", "Adama", "Cardiology", "2", "11", "12", "",
            "0",
        ],
    )
    run_cli(engine=engine, activity_log=activity_log)

    assert [r.request_id for r in engine.pending_requests()] == ["R1", "R2"]
    assert [r.arrival_time for r in engine.pending_requests()] == [0, 1]
