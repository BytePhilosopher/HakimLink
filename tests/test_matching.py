"""Matching tests using the real heap, trie, hash table, graph and schedules."""

from pathlib import Path

import pytest

from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph as graph_module
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures import min_heap
from hakimlink.structures.trie import Trie

TOWNS_FILE = Path(__file__).resolve().parent.parent / "data" / "towns.json"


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


def make_engine(requests, doctors, activity_log=None, road_graph=None):
    if road_graph is None:
        road_graph = graph_module.Graph()
        road_graph.load(TOWNS_FILE)
    heap = min_heap.create_heap()
    trie = Trie()
    table = HashTable()
    for doctor in doctors:
        assert table.register(doctor.license_number, doctor)
        trie.insert(doctor.specialty, doctor.license_number)
    engine = MatchingEngine(heap, trie, table, activity_log, road_graph=road_graph)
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
    assert result.route == ["Bishoftu", "Addis Ababa"]
    assert next_nearest.schedule.in_order() == [(14, 15)]


def test_matching_does_not_check_farther_tier_after_a_free_nearest_doctor(town_graph):
    nearest = make_doctor("MOH-1", "Bishoftu")
    farther = make_doctor("MOH-2", "Adama", rating=5.0)

    def should_not_check_schedule(*_args):
        raise AssertionError("matching should stop at the nearest free distance tier")

    farther.schedule.overlaps = should_not_check_schedule
    engine, _, _ = make_engine([make_request()], [nearest, farther])

    assert engine.process_next_request().doctor is nearest


def test_matching_uses_its_own_graph_and_returns_shortest_route(town_graph):
    road_graph = graph_module.Graph()
    road_graph.add_town("Home")
    road_graph.add_town("Clinic")
    road_graph.add_road("Home", "Clinic", 7)
    doctor = make_doctor("MOH-1", "Clinic")
    engine, _, _ = make_engine(
        [make_request(town="Home")], [doctor], road_graph=road_graph
    )

    result = engine.process_next_request()

    assert result.distance_km == 7
    assert result.route == ["Home", "Clinic"]
    with pytest.raises(ValueError, match="Home"):
        town_graph.dijkstra("Home")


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


def test_unknown_request_town_returns_reason_instead_of_crashing(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([make_request(town="Atlantis")], [doctor])

    result = engine.process_next_request()

    assert not result.matched
    assert "Unknown request town" in result.reason
    assert doctor.schedule.in_order() == []


def test_unverified_doctor_is_never_booked(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu", verified=False)
    engine, _, _ = make_engine([make_request()], [doctor])

    result = engine.process_next_request()

    assert not result.matched
    assert doctor.schedule.in_order() == []


def test_back_to_back_request_is_booked_with_same_doctor(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu", bookings=[(13, 14)])
    engine, _, _ = make_engine([make_request(start=14, end=15)], [doctor])

    result = engine.process_next_request()

    assert result.doctor is doctor
    assert doctor.schedule.in_order() == [(13, 14), (14, 15)]


def test_register_doctor_adds_to_table_and_trie_and_rejects_duplicates():
    engine, _, table = make_engine([], [])
    doctor = make_doctor("MOH-1", "Bishoftu", specialty="Cardiology")

    assert engine.register_doctor(doctor) is True
    assert engine.register_doctor(make_doctor("MOH-1", "Adama")) is False
    assert table.get("MOH-1") is doctor
    assert engine.specialty_trie.search_exact("cardiology") == {"MOH-1"}


def test_cancel_booking_frees_slot_and_is_logged(town_graph, activity_log):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([make_request()], [doctor], activity_log)
    engine.process_next_request()

    assert engine.cancel_booking("MOH-1", 14, 15) is True
    assert engine.cancel_booking("MOH-1", 14, 15) is False
    assert doctor.schedule.in_order() == []
    assert [event["type"] for event in activity_log] == ["cancellation", "booking"]
    with pytest.raises(KeyError):
        engine.cancel_booking("missing", 14, 15)


def test_models_from_loader_records(sample_doctors, sample_requests):
    doctor = Doctor.from_record(sample_doctors[0])
    assert doctor.license == "MOH-2019-04517"
    assert doctor.verified and doctor.rating == 4.8
    assert doctor.languages == ["Amharic", "English"]

    request = Request.from_record(sample_requests[3])
    assert (request.request_id, request.urgency, request.start, request.end) == ("REQ-4", 0, 14, 15)
    assert Request.from_record({**sample_requests[0], "arrival_time": None}).arrival_time == 0


# ------------------------------------------------ Phase 3: engine API for the CLI

def make_named_engine():
    doctors = [
        make_doctor("MOH-1", "Bishoftu", specialty="Pediatrics", rating=4.5),
        make_doctor("MOH-2", "Adama", specialty="Cardiology", rating=4.0),
        make_doctor("MOH-3", "Hawassa", specialty="Pediatrics", rating=3.5),
    ]
    doctors[0].name = "Dr. Selam Tesfaye"
    doctors[1].name = "Dr. Abebe Kebede"
    doctors[2].name = "Dr. Selam Tesfaye"        # same name, different doctor
    heap, trie, table = min_heap.create_heap(), Trie(), HashTable()
    road_graph = graph_module.Graph()
    road_graph.load(TOWNS_FILE)
    engine = MatchingEngine(heap, trie, table, road_graph=road_graph)
    for doctor in doctors:
        assert engine.register_doctor(doctor)
    return engine, doctors


def test_search_doctors_by_name_or_specialty_prefix_case_insensitive():
    engine, (selam, abebe, selam2) = make_named_engine()

    assert engine.search_doctors("Abe") == [abebe]
    assert engine.search_doctors("pedi") == [selam, selam2]
    assert engine.search_doctors("Dr. S") == [selam, selam2]
    assert engine.search_doctors("CARD") == [abebe]


def test_search_doctors_empty_prefix_and_no_match():
    engine, _ = make_named_engine()

    assert engine.search_doctors("") == []
    assert engine.search_doctors("   ") == []
    assert engine.search_doctors("zzz") == []


def test_find_doctor_and_doctor_schedule():
    engine, (selam, _, _) = make_named_engine()
    selam.schedule.insert(9, 10)

    assert engine.find_doctor("MOH-1") is selam
    assert engine.find_doctor("missing") is None
    assert engine.doctor_schedule("MOH-1") == [(9, 10)]
    assert engine.next_free_slot("MOH-1", 9, 1) == 10
    with pytest.raises(KeyError):
        engine.doctor_schedule("missing")


def test_update_doctor_reindexes_name_specialty_and_matching_group(town_graph):
    engine, (selam, _, selam2) = make_named_engine()

    engine.update_doctor(
        "MOH-1", name="Dr. Selam Girma", specialty="Neurology",
        town="Adama", rate=900,
    )

    assert (selam.name, selam.specialty, selam.rate) == ("Dr. Selam Girma", "Neurology", 900)
    assert engine.search_doctors("Dr. Selam T") == [selam2]   # the other Selam is untouched
    assert engine.search_doctors("Dr. Selam G") == [selam]
    assert engine.specialty_trie.search_exact("Pediatrics") == {"MOH-3"}
    assert engine.specialty_trie.search_exact("Neurology") == {"MOH-1"}
    engine.submit_request(make_request("updated-profile", specialty="Neurology"))
    result = engine.process_next_request()
    assert result.doctor is selam
    assert result.distance_km > 0


def test_update_doctor_rejects_bad_input_without_changing_anything():
    engine, (selam, _, _) = make_named_engine()

    with pytest.raises(KeyError):
        engine.update_doctor("missing", rate=100)
    with pytest.raises(ValueError):
        engine.update_doctor("MOH-1", license_number="X")
    with pytest.raises(ValueError):
        engine.update_doctor("MOH-1", name="Dr. New", rate=-5)
    assert selam.name == "Dr. Selam Tesfaye"
    assert engine.search_doctors("Dr. New") == []


def test_rating_reorders_specialty_town_index_and_invalid_rating_keeps_it(town_graph):
    first = make_doctor("MOH-1", "Bishoftu", rating=2.0)
    second = make_doctor("MOH-2", "Bishoftu", rating=3.0)
    engine, _, _ = make_engine([], [first, second])

    with pytest.raises(ValueError):
        engine.rate_doctor("MOH-1", 7)
    assert engine.rate_doctor("MOH-1", 5) == 3.5
    engine.submit_request(make_request())

    assert engine.process_next_request().doctor is first


def test_pending_requests_in_priority_order_without_emptying_queue():
    requests = [
        make_request("R-routine", urgency=2, arrival_time=0),
        make_request("R-urgent", urgency=1, arrival_time=1),
        make_request("R-emergency", urgency=0, arrival_time=2),
    ]
    engine, heap, _ = make_engine(requests, [])

    order = [r.request_id for r in engine.pending_requests()]

    assert order == ["R-emergency", "R-urgent", "R-routine"]
    assert len(heap) == 3
    assert engine.next_arrival_time() == 3


def test_identical_priorities_and_mixed_id_types_do_not_crash(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    same_a = make_request("dup", urgency=1, arrival_time=5, start=9, end=10)
    same_b = make_request("dup", urgency=1, arrival_time=5, start=11, end=12)
    int_id = make_request(7, urgency=1, arrival_time=5, start=13, end=14)
    engine, _, _ = make_engine([same_a, same_b, int_id], [doctor])

    results = [engine.process_next_request() for _ in range(3)]

    assert all(result.matched for result in results)
    # Ids compare as strings ("7" < "dup"); identical entries keep submission order.
    assert [r.request for r in results] == [int_id, same_a, same_b]
    assert engine.process_next_request() is None


# ------------------------------------------------------------ remove_doctor

def test_remove_doctor_clears_table_both_tries_and_logs_bookings(town_graph, activity_log):
    doctor = make_doctor("MOH-1", "Bishoftu", bookings=[(9, 10), (14, 15)])
    other = make_doctor("MOH-2", "Adama")
    engine, _, table = make_engine([], [], activity_log)
    engine.register_doctor(doctor)
    engine.register_doctor(other)

    assert engine.remove_doctor("MOH-1") is doctor
    assert table.get("MOH-1") is None
    assert engine.specialty_trie.search_exact("pediatrics") == {"MOH-2"}
    assert engine.search_doctors("Dr. MOH-1") == []
    assert [event["type"] for event in activity_log] == [
        "removal", "cancellation", "cancellation"]
    with pytest.raises(KeyError):
        engine.remove_doctor("MOH-1")


def test_removed_doctor_is_never_matched_and_queue_is_kept(town_graph):
    near = make_doctor("MOH-1", "Bishoftu")
    far = make_doctor("MOH-2", "Adama")
    engine, _, _ = make_engine([make_request()], [], None)
    engine.register_doctor(near)
    engine.register_doctor(far)

    engine.remove_doctor("MOH-1")
    result = engine.process_next_request()
    assert result.doctor is far


def test_remove_last_doctor_of_a_specialty_prunes_the_trie():
    engine, _, _ = make_engine([], [])
    engine.register_doctor(make_doctor("MOH-1", "Adama", specialty="Oncology"))
    engine.remove_doctor("MOH-1")
    assert engine.specialty_trie.search_prefix("onc") == {}
    assert engine.specialty_trie.root.children.get("o") is None


def test_next_request_id_follows_submissions():
    engine, _, _ = make_engine([make_request("A"), make_request("B")], [])
    assert engine.next_request_id() == "REQ-00003"


# ------------------------------------------------------- request tracking

from hakimlink import matching as matching_module  # noqa: E402


def owned_request(request_id, owner="abebe", **kwargs):
    request = make_request(request_id, **kwargs)
    request.owner = owner
    return request


def test_status_moves_from_waiting_to_booked_and_is_listed_per_owner(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine(
        [owned_request("R1"), owned_request("R2", owner="selam", start=9, end=10)], [doctor])

    assert engine.queue_position("R1") == 1
    assert [info[1] for info in engine.requests_for("abebe")] == [matching_module.WAITING]
    engine.process_next_request()
    request, status, outcome = engine.request_info("R1")
    assert status == matching_module.BOOKED and outcome.doctor is doctor
    assert engine.queue_position("R1") is None
    assert engine.queue_position("R2") == 1
    assert engine.requests_for("nobody") == []


def test_withdrawn_request_is_skipped_lazily(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, heap, _ = make_engine(
        [owned_request("R1", urgency=0), owned_request("R2", urgency=2, start=9, end=10)],
        [doctor])

    assert engine.withdraw_request("R1", owner="abebe") == matching_module.WITHDRAWN
    assert len(heap) == 2                                    # still in the array
    assert [r.request_id for r in engine.pending_requests()] == ["R2"]
    assert engine.process_next_request().request.request_id == "R2"
    assert engine.process_next_request() is None
    with pytest.raises(ValueError, match="withdrawn"):
        engine.withdraw_request("R1")


def test_withdrawing_a_booked_request_frees_the_slot(town_graph, activity_log):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([owned_request("R1")], [doctor], activity_log)
    engine.process_next_request()

    assert engine.withdraw_request("R1", owner="abebe") == matching_module.CANCELLED
    assert doctor.schedule.in_order() == []
    assert engine.request_info("R1")[1] == matching_module.CANCELLED


def test_only_the_owner_can_withdraw_or_rate(town_graph):
    engine, _, _ = make_engine([owned_request("R1")], [make_doctor("MOH-1", "Bishoftu")])
    with pytest.raises(KeyError):
        engine.withdraw_request("R1", owner="selam")
    engine.process_next_request()
    with pytest.raises(KeyError):
        engine.rate_request("R1", 5, owner="selam")
    with pytest.raises(KeyError):
        engine.request_info("missing")


def test_rate_request_once_and_only_after_the_visit(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu", rating=4)
    engine, _, _ = make_engine([owned_request("R1")], [doctor])
    with pytest.raises(ValueError, match="waiting"):
        engine.rate_request("R1", 5)
    engine.process_next_request()
    with pytest.raises(ValueError, match="after the visit"):
        engine.rate_request("R1", 5)
    engine.mark_visited("R1")
    assert engine.rate_request("R1", 5, owner="abebe") == 4.5
    assert engine.rating_for("R1") == 5
    with pytest.raises(ValueError, match="already rated"):
        engine.rate_request("R1", 5)


def test_admin_cancel_and_doctor_removal_mark_the_request_cancelled(town_graph):
    a = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine(
        [owned_request("R1"), owned_request("R2", start=9, end=10)], [a])
    engine.process_next_request()
    engine.process_next_request()

    engine.cancel_booking("MOH-1", 14, 15)
    assert engine.request_info("R1")[1] == matching_module.CANCELLED
    engine.remove_doctor("MOH-1")
    assert engine.request_info("R2")[1] == matching_module.CANCELLED


def test_unmatched_request_is_marked_not_matched(town_graph):
    engine, _, _ = make_engine([owned_request("R1", specialty="Oncology")], [])
    engine.process_next_request()
    assert engine.request_info("R1")[1] == matching_module.NOT_MATCHED


def test_doctors_near_orders_by_road_distance(town_graph):
    near = make_doctor("MOH-1", "Bishoftu")
    far = make_doctor("MOH-2", "Mekelle")
    other = make_doctor("MOH-3", "Bishoftu", specialty="Cardiology")
    engine, _, _ = make_engine([], [far, near, other])
    found = engine.doctors_near("pediatrics", "Addis Ababa")
    assert [doctor.license_number for _, doctor in found] == ["MOH-1", "MOH-2"]
    assert found[0][0] < found[1][0]
    assert engine.specialties() == {"Cardiology": 1, "Pediatrics": 2}
    with pytest.raises(ValueError):
        engine.doctors_near("pediatrics", "Nowhere")


def test_next_request_id_skips_ids_in_use():
    engine, _, _ = make_engine([make_request("REQ-00002")], [])
    assert engine.next_request_id() == "REQ-00003"
    engine2, _, _ = make_engine([make_request("X")], [])
    engine2.submit_request(make_request("REQ-00002"))
    assert engine2.next_request_id() == "REQ-00003"


def test_mark_visited_only_by_the_booked_doctor_and_only_once(town_graph, activity_log):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([owned_request("R1"), owned_request("R2", start=9, end=10)],
                               [doctor], activity_log)
    with pytest.raises(ValueError, match="waiting"):
        engine.mark_visited("R1")
    engine.process_next_request()
    with pytest.raises(KeyError):
        engine.mark_visited("R1", license_number="MOH-OTHER")
    engine.mark_visited("R1", license_number="MOH-1")
    assert engine.request_info("R1")[1] == matching_module.VISITED
    assert next(iter(activity_log))["type"] == "visit"
    with pytest.raises(ValueError, match="already marked"):
        engine.mark_visited("R1")
    with pytest.raises(ValueError, match="visited"):
        engine.withdraw_request("R1")
    assert [e[0].request_id for e in engine.requests_for_doctor("MOH-1")] == ["R1"]


def test_a_finished_visit_cannot_be_cancelled_and_survives_doctor_removal(town_graph):
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([owned_request("R1")], [doctor])
    outcome = engine.process_next_request()
    engine.mark_visited("R1")
    with pytest.raises(ValueError, match="already took place"):
        engine.cancel_booking("MOH-1", outcome.start, outcome.end)
    engine.remove_doctor("MOH-1")
    assert engine.request_info("R1")[1] == matching_module.VISITED


def test_visited_requests_survive_save_and_load(town_graph, tmp_path):
    from hakimlink import storage
    doctor = make_doctor("MOH-1", "Bishoftu")
    engine, _, _ = make_engine([owned_request("R1")], [doctor])
    outcome = engine.process_next_request()
    engine.mark_visited("R1")
    path = tmp_path / "state.json"
    storage.save_engine(engine, str(path))
    loaded = storage.load_engine(str(path))
    assert loaded.request_info("R1")[1] == matching_module.VISITED
    with pytest.raises(ValueError, match="already took place"):
        loaded.cancel_booking("MOH-1", outcome.start, outcome.end)
