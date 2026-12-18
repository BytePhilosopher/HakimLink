"""Tests for the naive baselines, plus cross-checks against the real structures.

The cross-checks run the same operations on a naive version and on our real
structure and require identical answers. That verifies the baseline is a fair
comparison and gives each real structure a second, independent test.

Owner: Yostina Abera
"""

import random

import pytest

from hakimlink.naive import NaivePrefixSearch, NaiveQueue, NaiveRegistry, NaiveSchedule
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures.trie import Trie


# ------------------------------------------------------------ NaiveRegistry

class TestNaiveRegistry:
    def test_empty(self):
        reg = NaiveRegistry()
        assert len(reg) == 0
        assert reg.get("MOH-1") is None
        assert not reg.contains("MOH-1")
        assert reg.remove("MOH-1") is False

    def test_put_get_overwrite(self):
        reg = NaiveRegistry()
        reg.put("MOH-1", "a")
        reg.put("MOH-1", "b")
        assert reg.get("MOH-1") == "b"
        assert len(reg) == 1

    def test_register_rejects_duplicate(self):
        reg = NaiveRegistry()
        assert reg.register("MOH-1", "a") is True
        assert reg.register("MOH-1", "b") is False
        assert reg.get("MOH-1") == "a"

    def test_remove(self):
        reg = NaiveRegistry()
        reg.put("MOH-1", "a")
        assert reg.remove("MOH-1") is True
        assert reg.get("MOH-1") is None
        assert len(reg) == 0


# -------------------------------------------------------- NaivePrefixSearch

class TestNaivePrefixSearch:
    def test_empty(self):
        s = NaivePrefixSearch()
        assert s.search_exact("Cardiology") == set()
        assert s.search_prefix("Card") == {}

    def test_case_insensitive_prefix(self):
        s = NaivePrefixSearch()
        s.insert("Cardiology", "MOH-1")
        s.insert("Cardiac Surgery", "MOH-2")
        s.insert("Dermatology", "MOH-3")
        assert s.search_prefix("CARD") == {"cardiology": {"MOH-1"}, "cardiac surgery": {"MOH-2"}}

    def test_same_word_several_licenses(self):
        s = NaivePrefixSearch()
        s.insert("Dr. Selam Tesfaye", "MOH-1")
        s.insert("Dr. Selam Tesfaye", "MOH-2")
        s.insert("Dr. Selam Tesfaye", "MOH-2")   # duplicate pair ignored
        assert s.search_exact("dr. selam tesfaye") == {"MOH-1", "MOH-2"}

    def test_delete(self):
        s = NaivePrefixSearch()
        s.insert("Pediatrics", "MOH-1")
        assert s.delete("Pediatrics", "MOH-1") is True
        assert s.delete("Pediatrics", "MOH-1") is False
        assert s.search_exact("Pediatrics") == set()


# --------------------------------------------------------------- NaiveQueue

class TestNaiveQueue:
    def test_empty_raises(self):
        q = NaiveQueue()
        assert q.is_empty()
        with pytest.raises(IndexError):
            q.extract_min()
        with pytest.raises(IndexError):
            q.peek()

    def test_emergency_first_then_arrival_order(self):
        q = NaiveQueue()
        q.insert((2, 0, "routine-early"))
        q.insert((1, 1, "urgent"))
        q.insert((2, 2, "routine-late"))
        q.insert((0, 3, "emergency"))
        order = [q.extract_min()[2] for _ in range(4)]
        assert order == ["emergency", "urgent", "routine-early", "routine-late"]

    def test_peek_does_not_remove(self):
        q = NaiveQueue()
        q.insert((1, 0, "a"))
        assert q.peek() == (1, 0, "a")
        assert len(q) == 1


# ------------------------------------------------------------ NaiveSchedule

class TestNaiveSchedule:
    def test_back_to_back_do_not_conflict(self):
        s = NaiveSchedule()
        s.insert(14, 15)
        assert not s.overlaps(15, 16)
        assert not s.overlaps(13, 14)

    def test_overlap_and_all_overlaps(self):
        s = NaiveSchedule()
        for start, end in [(9, 10), (11, 12), (14, 15)]:
            s.insert(start, end)
        assert s.overlaps(9.5, 11.5)
        assert s.all_overlaps(9.5, 11.5) == [(9, 10), (11, 12)]

    def test_duplicate_insert_rejected(self):
        s = NaiveSchedule()
        assert s.insert(9, 10) is True
        assert s.insert(9, 10) is False
        assert len(s) == 1

    def test_invalid_interval(self):
        s = NaiveSchedule()
        with pytest.raises(ValueError):
            s.insert(10, 10)
        with pytest.raises(ValueError):
            s.next_free_slot(9, 0)

    def test_next_free_slot_skips_chain(self):
        s = NaiveSchedule()
        s.insert(9, 10)
        s.insert(10, 11)
        assert s.next_free_slot(9, 1) == 11
        assert s.next_free_slot(8, 1) == 8


# ----------------------------------------- cross-checks: naive == real structure

def test_registry_matches_hash_table(make_doctors):
    doctors = make_doctors(300, seed=3)
    naive, real = NaiveRegistry(), HashTable()
    for doc in doctors:
        assert naive.register(doc["license"], doc) == real.register(doc["license"], doc)
    assert len(naive) == len(real)

    removed = [d["license"] for d in doctors[::7]]
    for lic in removed:
        assert naive.remove(lic) == real.remove(lic)
    for doc in doctors:
        assert naive.get(doc["license"]) == real.get(doc["license"])
    assert naive.get("MOH-0000-00000") is real.get("MOH-0000-00000") is None


def test_prefix_search_matches_trie(make_doctors):
    doctors = make_doctors(300, seed=5)
    naive, real = NaivePrefixSearch(), Trie()
    for doc in doctors:
        for word in (doc["name"], doc["specialty"]):
            naive.insert(word, doc["license"])
            real.insert(word, doc["license"])

    for prefix in ["", "d", "Dr. S", "card", "PEDI", "zzz", "Dr. Selam Tesfaye"]:
        assert naive.search_prefix(prefix) == real.search_prefix(prefix), prefix
    for specialty in ["Cardiology", "pediatrics", "Unknown"]:
        assert naive.search_exact(specialty) == real.search_exact(specialty)


def test_queue_matches_min_heap(make_requests):
    requests = make_requests(400, seed=9)
    naive, heap = NaiveQueue(), min_heap.create_heap()
    for req in requests:
        entry = min_heap.request_priority(req["urgency"], req["arrival_time"], req["request_id"])
        naive.insert(entry)
        min_heap.insert(heap, entry)

    while not min_heap.is_empty(heap):
        assert naive.extract_min() == min_heap.extract_min(heap)
    assert naive.is_empty()


def test_schedule_matches_interval_tree():
    rng = random.Random(11)
    naive, real = NaiveSchedule(), IntervalTree()
    for _ in range(200):
        start = rng.randint(0, 500)
        end = start + rng.randint(1, 6)
        assert naive.insert(start, end) == real.insert(start, end)
    assert naive.in_order() == real.in_order()

    for _ in range(300):
        start = rng.randint(0, 510)
        end = start + rng.randint(1, 6)
        assert naive.overlaps(start, end) == real.overlaps(start, end)
        assert naive.all_overlaps(start, end) == sorted(real.all_overlaps(start, end))
        assert naive.next_free_slot(start, end - start) == real.next_free_slot(start, end - start)

    for start, end in naive.in_order()[::3]:
        assert naive.delete(start, end) == real.delete(start, end)
    assert naive.in_order() == real.in_order()
