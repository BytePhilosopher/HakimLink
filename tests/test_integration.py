"""End-to-end: data files -> data_loader -> models -> MatchingEngine.

Runs every sample request through the real structures and checks the
invariants that must hold however the data is generated.

Owner: Yostina Abera
"""

from pathlib import Path

from data.generate import main as generate
from hakimlink.matching import MatchingEngine
from hakimlink.structures.linked_list import DoublyLinkedList

DATA = Path(__file__).resolve().parent.parent / "data"


def _process_all(engine):
    results = []
    while True:
        result = engine.process_next_request()
        if result is None:
            return results
        results.append(result)


def _check_invariants(engine, results, expected_requests):
    assert len(results) == expected_requests

    # The heap serves requests in (urgency, arrival_time, request_id) order.
    keys = [(r.request.urgency, r.request.arrival_time, r.request.request_id) for r in results]
    assert keys == sorted(keys)

    for result in results:
        if result.matched:
            doctor = result.doctor
            assert doctor.verified
            assert doctor.specialty.lower() == result.request.specialty.lower()
            assert result.fee_etb == doctor.rate * (result.end - result.start)
            assert doctor.schedule.overlaps(result.start, result.end)
        else:
            assert result.reason

    # No doctor is ever double-booked.
    for result in results:
        if result.matched:
            bookings = result.doctor.schedule.in_order()
            for (s1, e1), (s2, e2) in zip(bookings, bookings[1:]):
                assert e1 <= s2


def test_sample_data_files_end_to_end():
    log = DoublyLinkedList(capacity=1000)
    engine = MatchingEngine.from_files(
        str(DATA / "doctors.json"), str(DATA / "towns.json"),
        str(DATA / "requests.json"), activity_log=log,
    )

    results = _process_all(engine)

    _check_invariants(engine, results, expected_requests=50)
    assert any(r.matched for r in results)
    assert len(log) == sum(r.matched for r in results)


def test_large_generated_dataset_end_to_end(tmp_path):
    generate(["--doctors", "1000", "--requests", "300", "--seed", "8", "--out", str(tmp_path)])
    engine = MatchingEngine.from_files(
        str(tmp_path / "doctors.json"), str(DATA / "towns.json"),
        str(tmp_path / "requests.json"),
    )

    results = _process_all(engine)

    _check_invariants(engine, results, expected_requests=300)
    assert engine.process_next_request() is None
