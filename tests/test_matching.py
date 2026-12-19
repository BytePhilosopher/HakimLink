"""Matching tests using the real heap, trie, hash table, graph and schedules."""

import pytest

from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures import min_heap
from hakimlink.structures.trie import Trie


def make_request(request_id="REQ-1", urgency=0, town="Bishoftu",
                 specialty="Pediatrics", start=14, end=15, arrival_time=1):
    return Request(
        request_id=request_id,
        requester="Patient",
        town=town,
        specialty=specialty,
        urgency=urgency,
        start=start,
        end=end,
        arrival_time=arrival_time,
    )


def make_doctor(license_number, town, *, rating=0, verified=True,
                bookings=(), rate=600, specialty="Pediatrics"):
    schedule = IntervalTree()
    for start, end in bookings:
        schedule.insert(start, end)
    return Doctor(
        license_number=license_number,
        name=f"Dr. {license_number}",
        specialty=specialty,
        town=town,
        rate=rate,
        verified=verified,
        schedule=schedule,
        rating=rating,
    )


def make_engine(requests, doctors, activity_log=None):
    heap = min_heap.create_heap()
    trie = Trie()
    table = HashTable()
    for doctor in doctors:
        assert table.register(doctor.license_number, doctor)
        trie.insert(doctor.specialty, doctor.license_number)
    engine = MatchingEngine(heap, trie, table, activity_log)
    for request in requests:
        engine.submit_request(request)
    return engine, heap, table


def test_empty_request_heap_returns_none():
    engine, _, _ = make_engine([], [])
    assert engine.process_next_request() is None


def test_emergency_is_processed_before_routine(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    routine = make_request("routine", urgency=2, start=9, end=10)
    emergency = make_request("emergency", urgency=0, start=11, end=12)
    engine, _, _ = make_engine([routine, emergency], [doctor])

    result = engine.process_next_request()

    assert result.request.request_id == "emergency"
    assert result.matched


def test_no_doctor_with_requested_specialty(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu", specialty="Cardiology")
    engine, _, _ = make_engine([make_request()], [doctor])

    result = engine.process_next_request()

    assert not result.matched
    assert "specialty" in result.reason


def test_unreachable_doctor_is_not_selected(town_graph):
    doctor = make_doctor("MOH-1", "Unconnected Town")
    engine, _, _ = make_engine([make_request()], [doctor])

    result = engine.process_next_request()

    assert not result.matched
    assert "reachable" in result.reason


def test_nearest_busy_doctor_is_skipped_and_next_is_booked(town_graph):
    nearest = make_doctor("MOH-1", "Bishoftu", bookings=[(14, 15)])
    next_nearest = make_doctor("MOH-2", "Addis Ababa")
    engine, _, _ = make_engine([make_request()], [nearest, next_nearest])

    result = engine.process_next_request()

    assert result.doctor is next_nearest
    assert result.distance_km == 52
    assert next_nearest.schedule.in_order() == [(14, 15)]


def test_ranking_uses_distance_then_rating_then_license(town_graph):
    nearest_lower_rating = make_doctor("MOH-1", "Bishoftu", rating=4.0)
    nearest_rating_tie_late_id = make_doctor("MOH-3", "Bishoftu", rating=4.8)
    nearest_rating_tie_early_id = make_doctor("MOH-2", "Bishoftu", rating=4.8)
    farther_high_rating = make_doctor("MOH-0", "Addis Ababa", rating=5.0)
    engine, _, _ = make_engine(
        [make_request()],
        [nearest_lower_rating, nearest_rating_tie_late_id,
         nearest_rating_tie_early_id, farther_high_rating],
    )

    result = engine.process_next_request()

    assert result.doctor is nearest_rating_tie_early_id


def test_all_busy_suggests_free_slot_using_duration(town_graph):
    doctor = make_doctor(
        "MOH-1", "Bishoftu", bookings=[(14, 15), (16, 17)]
    )
    engine, _, _ = make_engine([make_request()], [doctor])

    result = engine.process_next_request()

    assert not result.matched
    assert result.suggested_doctor is doctor
    assert result.alternative_slot == 15
    assert doctor.schedule.in_order() == [(14, 15), (16, 17)]


def test_fee_uses_numeric_duration_and_success_is_logged(town_graph, activity_log):
    doctor = make_doctor("MOH-1", "Bishoftu", rate=600)
    engine, _, _ = make_engine(
        [make_request(start=14, end=16)], [doctor], activity_log
    )

    result = engine.process_next_request()

    assert result.fee_etb == 1200
    assert len(activity_log) == 1
    assert next(iter(activity_log))["doctor"] is doctor


def test_rate_doctor_updates_average_and_validates_license_and_stars(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([], [doctor])

    assert engine.rate_doctor("MOH-1", 5) == 5
    assert engine.rate_doctor("MOH-1", 3) == 4
    with pytest.raises(ValueError):
        engine.rate_doctor("MOH-1", 6)
    with pytest.raises(KeyError):
        engine.rate_doctor("missing", 4)
