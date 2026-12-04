"""Unit tests for the matching workflow using small structure doubles."""

from math import inf

import pytest

from hakimlink.matching import MatchingEngine, rate_doctor, submit_request
from hakimlink.models import Doctor, Request
from hakimlink.structures import min_heap


class Schedule:
    def __init__(self, bookings=()):
        self.bookings = list(bookings)

    def overlaps(self, start, end):
        return any(start < booked_end and booked_start < end
                   for booked_start, booked_end in self.bookings)

    def insert(self, start, end):
        if self.overlaps(start, end):
            raise AssertionError("overlapping booking inserted")
        self.bookings.append((start, end))

    def next_free_slot(self, after, duration):
        candidate = after
        for start, end in sorted(self.bookings):
            if candidate + duration <= start:
                break
            if candidate < end and candidate + duration > start:
                candidate = end
        return candidate


class Trie:
    def __init__(self, specialty_ids):
        self.specialty_ids = specialty_ids

    def search_exact(self, specialty):
        return self.specialty_ids.get(specialty, [])


class DoctorTable:
    def __init__(self, doctors):
        self.doctors = {doctor.license_number: doctor for doctor in doctors}

    def get(self, license_number):
        return self.doctors.get(license_number)


class Graph:
    def __init__(self, distances):
        self.distances = distances
        self.sources = []

    def dijkstra(self, source):
        self.sources.append(source)
        return self.distances


class ActivityLog:
    def __init__(self):
        self.events = []

    def add_head(self, event):
        self.events.insert(0, event)


@pytest.fixture
def heap_api(monkeypatch):
    """Provide the specified list-based heap API without owning its code."""

    def request_priority(urgency, arrival_time, request_id):
        return urgency, arrival_time, request_id

    def insert(heap, item):
        heap.append(item)

    def extract_min(heap):
        if not heap:
            raise IndexError("extract_min from empty heap")
        index = min(range(len(heap)), key=heap.__getitem__)
        return heap.pop(index)

    monkeypatch.setattr(min_heap, "request_priority", request_priority, raising=False)
    monkeypatch.setattr(min_heap, "insert", insert, raising=False)
    monkeypatch.setattr(min_heap, "extract_min", extract_min, raising=False)


def make_request(request_id="r1", urgency=0, town="Bishoftu",
                 specialty="Pediatrics", start=14.0, end=15.0,
                 arrival_time=1):
    return Request(request_id, "Patient", town, specialty, urgency,
                   arrival_time, start, end)


def make_doctor(license_number, town, distance, rating=0, verified=True,
                bookings=(), rate=600):
    doctor = Doctor(license_number, "Dr. " + license_number, "Pediatrics",
                    town, rate, verified, Schedule(bookings))
    doctor.ratings = ([int(rating)] if rating else [])
    return doctor, distance


def make_engine(request, doctors, specialty_ids=None, distances=None,
                activity_log=None):
    heap = []
    # The fixture patches the heap API; this helper is called only after it.
    submit_request(heap, request)
    by_town = {doctor.town: distance for doctor, distance in
               ((doctor, distance) for doctor, distance in doctors)}
    if distances is not None:
        by_town = distances
    trie_ids = specialty_ids or {
        request.specialty: [doctor.license_number for doctor, _ in doctors]
    }
    engine = MatchingEngine(
        heap,
        Trie(trie_ids),
        DoctorTable([doctor for doctor, _ in doctors]),
        Graph(by_town),
        activity_log,
    )
    return engine, heap


def test_empty_heap_returns_none(heap_api):
    engine = MatchingEngine([], Trie({}), DoctorTable([]), Graph({}))
    assert engine.process_next_request() is None


def test_submit_and_process_serves_emergency_before_routine(heap_api):
    routine = make_request("routine", urgency=2)
    emergency = make_request("emergency", urgency=0)
    heap = []
    submit_request(heap, routine)
    submit_request(heap, emergency)
    doctor, distance = make_doctor("MOH-1", "Bishoftu", 0)
    engine = MatchingEngine(heap, Trie({"Pediatrics": ["MOH-1"]}),
                            DoctorTable([doctor]), Graph({"Bishoftu": distance}))

    result = engine.process_next_request()

    assert result.request.request_id == "emergency"
    assert result.matched


def test_no_doctor_with_requested_specialty(heap_api):
    engine, _ = make_engine(make_request(), [], specialty_ids={"Pediatrics": []})
    result = engine.process_next_request()
    assert not result.matched
    assert "specialty" in result.reason


def test_unreachable_town_is_excluded(heap_api):
    doctor, _ = make_doctor("MOH-1", "Gondar", inf)
    engine, _ = make_engine(make_request(), [(doctor, inf)])
    result = engine.process_next_request()
    assert not result.matched
    assert "reachable" in result.reason


def test_nearest_busy_doctor_is_skipped_and_next_is_booked(heap_api):
    nearest, _ = make_doctor("MOH-1", "Adama", 10, bookings=[(14, 15)])
    next_nearest, _ = make_doctor("MOH-2", "Bishoftu", 20)
    engine, _ = make_engine(make_request(), [(nearest, 10), (next_nearest, 20)])

    result = engine.process_next_request()

    assert result.doctor is next_nearest
    assert result.distance_km == 20
    assert next_nearest.schedule.bookings == [(14.0, 15.0)]


def test_distance_then_rating_then_license_breaks_ties(heap_api):
    farther_high_rating, _ = make_doctor("MOH-0", "Hawassa", 25, rating=5)
    license_later, _ = make_doctor("MOH-2", "Adama", 10, rating=4)
    rating_lower, _ = make_doctor("MOH-3", "Adama", 10, rating=3)
    license_first, _ = make_doctor("MOH-1", "Adama", 10, rating=4)
    engine, _ = make_engine(make_request(), [
        (farther_high_rating, 25), (license_later, 10),
        (rating_lower, 10), (license_first, 10),
    ])

    result = engine.process_next_request()

    assert result.doctor is license_first


def test_everyone_busy_suggests_slot_with_correct_duration(heap_api):
    doctor, _ = make_doctor("MOH-1", "Adama", 10,
                            bookings=[(14, 15), (16, 17)])
    engine, _ = make_engine(make_request(), [(doctor, 10)])

    result = engine.process_next_request()

    assert not result.matched
    assert result.suggested_doctor is doctor
    assert result.alternative_slot == 15
    assert doctor.schedule.bookings == [(14, 15), (16, 17)]


def test_fee_uses_numeric_interval_duration_and_logs_booking(heap_api):
    doctor, _ = make_doctor("MOH-1", "Adama", 10, rate=600)
    request = make_request(start=14, end=16)
    log = ActivityLog()
    engine, _ = make_engine(request, [(doctor, 10)], activity_log=log)

    result = engine.process_next_request()

    assert result.fee_etb == 1200
    assert len(log.events) == 1
    assert log.events[0]["doctor"] is doctor


def test_rate_doctor_updates_average_and_validates_range():
    doctor = Doctor("MOH-1", "Dr. One", "Pediatrics", "Adama", 600)
    table = DoctorTable([doctor])
    assert rate_doctor(table, "MOH-1", 5) == 5
    assert rate_doctor(table, "MOH-1", 3) == 4
    with pytest.raises(ValueError):
        rate_doctor(table, "MOH-1", 6)
    with pytest.raises(KeyError):
        rate_doctor(table, "missing", 4)
