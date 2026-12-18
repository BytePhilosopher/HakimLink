"""Tests for the sample-data generator and the shared fixtures.

Owner: Yostina Abera
"""

import json

import pytest

from data.generate import (
    SPECIALTIES,
    generate_doctors,
    generate_requests,
    load_town_names,
    main,
)
from hakimlink.data_loader import load_doctors, load_requests
from hakimlink.structures import min_heap


# ------------------------------------------------------------- generator

@pytest.mark.parametrize("count", [0, 1, 100, 500, 1000, 5000])
def test_doctor_count_and_unique_licenses(count):
    doctors = generate_doctors(count)
    assert len(doctors) == count
    assert len({d["license"] for d in doctors}) == count


def test_same_seed_same_data_different_seed_different_data():
    assert generate_doctors(50, seed=1) == generate_doctors(50, seed=1)
    assert generate_doctors(50, seed=1) != generate_doctors(50, seed=2)
    assert generate_requests(50, seed=1) == generate_requests(50, seed=1)


def test_negative_count_rejected():
    with pytest.raises(ValueError):
        generate_doctors(-1)
    with pytest.raises(ValueError):
        generate_requests(-1)


def test_doctor_fields_are_valid():
    towns = set(load_town_names())
    for doc in generate_doctors(500, seed=4):
        assert doc["town"] in towns
        assert doc["specialty"] in SPECIALTIES
        assert doc["rate"] > 0
        assert 0 <= doc["rating"] <= 5
        assert "Amharic" in doc["languages"]
        assert isinstance(doc["verified"], bool)


def test_request_fields_are_valid():
    towns = set(load_town_names())
    requests = generate_requests(500, seed=4)
    for req in requests:
        assert req["town"] in towns
        assert req["urgency"] in (0, 1, 2)
        assert req["start"] < req["end"]
    # arrival_time is the arrival order
    assert [r["arrival_time"] for r in requests] == list(range(500))


def test_every_generated_town_is_reachable(town_graph):
    """Each town a doctor can be placed in must be reachable by Dijkstra."""
    distances = town_graph.dijkstra("Addis Ababa")
    for town in load_town_names():
        assert distances[town] != float("inf"), town


def test_output_passes_data_loader(tmp_path):
    """Generated files must load through Zufan's validating loader."""
    main(["--doctors", "200", "--requests", "80", "--seed", "3", "--out", str(tmp_path)])

    registry = load_doctors(str(tmp_path / "doctors.json"))
    assert len(registry) == 200
    requests = load_requests(str(tmp_path / "requests.json"))
    assert len(requests) == 80

    with open(tmp_path / "doctors.json", encoding="utf-8") as f:
        assert json.load(f) == generate_doctors(200, seed=3)


# -------------------------------------------------------- shared fixtures

def test_registry_fixture(registry, sample_doctors):
    assert len(registry) == len(sample_doctors)
    assert registry.get("MOH-2019-04517")["town"] == "Hawassa"


def test_trie_fixtures(name_trie, specialty_trie):
    assert name_trie.search_exact("Dr. Selam Tesfaye") == {"MOH-2019-04517", "MOH-2021-07788"}
    assert specialty_trie.search_exact("pediatrics") == {
        "MOH-2019-04517", "MOH-2015-00231", "MOH-2023-09901"}


def test_request_heap_serves_emergency_first(request_heap):
    order = [min_heap.extract_min(request_heap)[2] for _ in range(4)]
    assert order == ["REQ-4", "REQ-2", "REQ-1", "REQ-3"]


def test_town_graph_fixture_resets_between_tests(town_graph):
    # Removing a road here must not affect other tests (fixture reloads the file).
    town_graph.remove_road("Addis Ababa", "Bishoftu")
    assert town_graph.dijkstra("Addis Ababa")["Bishoftu"] > 52


def test_town_graph_fixture_is_fresh(town_graph):
    assert town_graph.dijkstra("Addis Ababa")["Bishoftu"] == 52


def test_busy_schedule_fixture(busy_schedule):
    assert busy_schedule.overlaps(9.5, 10.5)
    assert not busy_schedule.overlaps(10, 11)
    assert busy_schedule.next_free_slot(9, 1) == 10
