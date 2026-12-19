"""Shared pytest fixtures.

Every fixture builds the REAL structures from main (HashTable, Trie, graph,
min_heap, IntervalTree, DoublyLinkedList) so tests exercise the same code the
application uses. Each fixture is function-scoped: every test gets a fresh copy.

Owner: Yostina Abera
"""

from pathlib import Path

import pytest

from data.generate import generate_doctors, generate_requests
from hakimlink.structures import graph as graph_module
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures.linked_list import DoublyLinkedList
from hakimlink.structures.trie import Trie

ROOT = Path(__file__).resolve().parent.parent
TOWNS_FILE = ROOT / "data" / "towns.json"


# ---------------------------------------------------------------- doctors

@pytest.fixture
def sample_doctors():
    """Six hand-written doctors with known values, for predictable assertions.

    Includes: two doctors with the same name, two pediatricians in different
    towns, and one unverified doctor.
    """
    return [
        {"license": "MOH-2019-04517", "name": "Dr. Selam Tesfaye", "specialty": "Pediatrics",
         "town": "Hawassa", "languages": ["Amharic", "English"], "rate": 600, "rating": 4.8, "verified": True},
        {"license": "MOH-2015-00231", "name": "Dr. Dawit Bekele", "specialty": "Pediatrics",
         "town": "Bishoftu", "languages": ["Amharic"], "rate": 500, "rating": 4.2, "verified": True},
        {"license": "MOH-2018-01120", "name": "Dr. Hana Girma", "specialty": "Cardiology",
         "town": "Addis Ababa", "languages": ["Amharic", "Afaan Oromo"], "rate": 1200, "rating": 4.9, "verified": True},
        {"license": "MOH-2021-07788", "name": "Dr. Selam Tesfaye", "specialty": "Dermatology",
         "town": "Adama", "languages": ["Amharic"], "rate": 700, "rating": 3.9, "verified": True},
        {"license": "MOH-2012-00045", "name": "Dr. Yonas Haile", "specialty": "Cardiology",
         "town": "Mekelle", "languages": ["Tigrinya", "Amharic"], "rate": 1000, "rating": 4.5, "verified": True},
        {"license": "MOH-2023-09901", "name": "Dr. Meron Alemu", "specialty": "Pediatrics",
         "town": "Jimma", "languages": ["Afaan Oromo"], "rate": 450, "rating": 4.0, "verified": False},
    ]


@pytest.fixture
def registry(sample_doctors):
    """HashTable of sample doctors keyed by license number."""
    table = HashTable()
    for doc in sample_doctors:
        assert table.register(doc["license"], doc)
    return table


@pytest.fixture
def name_trie(sample_doctors):
    """Trie of doctor names -> license numbers."""
    trie = Trie()
    for doc in sample_doctors:
        trie.insert(doc["name"], doc["license"])
    return trie


@pytest.fixture
def specialty_trie(sample_doctors):
    """Trie of specialties -> license numbers."""
    trie = Trie()
    for doc in sample_doctors:
        trie.insert(doc["specialty"], doc["license"])
    return trie


@pytest.fixture
def make_doctors():
    """Factory for larger generated datasets: make_doctors(500, seed=1)."""
    return generate_doctors


@pytest.fixture
def make_requests():
    """Factory for generated requests: make_requests(100, seed=1)."""
    return generate_requests


# ------------------------------------------------------------------ towns

@pytest.fixture
def town_graph():
    """The graph module loaded fresh from data/towns.json.

    graph.py keeps one shared graph, so it is reloaded for every test to
    undo any roads a previous test added or removed.
    """
    graph_module.load_graph(str(TOWNS_FILE))
    return graph_module


@pytest.fixture
def towns_file():
    return TOWNS_FILE


# --------------------------------------------------------------- requests

@pytest.fixture
def sample_requests():
    """Four requests in arrival order. The emergency arrives last on purpose."""
    return [
        {"request_id": "REQ-1", "requester": "Patient", "specialty": "Cardiology",
         "town": "Adama", "urgency": 2, "start": 9, "end": 10, "arrival_time": 0},
        {"request_id": "REQ-2", "requester": "Clinic", "specialty": "Pediatrics",
         "town": "Hawassa", "urgency": 1, "start": 10, "end": 11, "arrival_time": 1},
        {"request_id": "REQ-3", "requester": "Patient", "specialty": "Dermatology",
         "town": "Addis Ababa", "urgency": 2, "start": 11, "end": 12, "arrival_time": 2},
        {"request_id": "REQ-4", "requester": "Patient", "specialty": "Pediatrics",
         "town": "Bishoftu", "urgency": 0, "start": 14, "end": 15, "arrival_time": 3},
    ]


@pytest.fixture
def request_heap(sample_requests):
    """Min-heap of (urgency, arrival_time, request_id, request) entries."""
    heap = min_heap.create_heap()
    for req in sample_requests:
        priority = min_heap.request_priority(req["urgency"], req["arrival_time"], req["request_id"])
        min_heap.insert(heap, (*priority, req))
    return heap


# -------------------------------------------------------------- schedules

@pytest.fixture
def empty_schedule():
    return IntervalTree()


@pytest.fixture
def busy_schedule():
    """Bookings 09–10, 11–12 and 14–15 (times are hours)."""
    tree = IntervalTree()
    for start, end in [(9, 10), (11, 12), (14, 15)]:
        tree.insert(start, end)
    return tree


# ------------------------------------------------------------ activity log

@pytest.fixture
def activity_log():
    return DoublyLinkedList(capacity=5)
