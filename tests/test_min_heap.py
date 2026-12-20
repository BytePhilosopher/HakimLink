"""Tests for min_heap.

Owner: Natnael Endale / Yostina Abera
"""

import random

import pytest

from hakimlink.structures.min_heap import (
    EMERGENCY,
    ROUTINE,
    URGENT,
    create_heap,
    extract_min,
    insert,
    is_empty,
    peek,
    request_priority,
)


def test_empty_heap_operations():
    heap = create_heap()
    assert is_empty(heap) is True
    assert len(heap) == 0

    with pytest.raises(IndexError):
        peek(heap)

    with pytest.raises(IndexError):
        extract_min(heap)


def test_single_element():
    heap = create_heap()
    insert(heap, 42)

    assert is_empty(heap) is False
    assert len(heap) == 1
    assert peek(heap) == 42

    assert extract_min(heap) == 42
    assert is_empty(heap) is True
    assert len(heap) == 0

    with pytest.raises(IndexError):
        peek(heap)


def test_equal_urgency_served_fifo():
    heap = create_heap()
    insert(heap, request_priority(URGENT, 30, "req-3"))
    insert(heap, request_priority(URGENT, 10, "req-1"))
    insert(heap, request_priority(URGENT, 20, "req-2"))

    ordered = [extract_min(heap) for _ in range(len(heap))]
    assert ordered == [
        (URGENT, 10, "req-1"),
        (URGENT, 20, "req-2"),
        (URGENT, 30, "req-3"),
    ]


def test_equal_urgency_and_arrival_tiebreaks_by_request_id():
    heap = create_heap()
    insert(heap, request_priority(ROUTINE, 5, "req-b"))
    insert(heap, request_priority(ROUTINE, 5, "req-a"))
    insert(heap, request_priority(ROUTINE, 5, "req-c"))

    assert [extract_min(heap)[2] for _ in range(3)] == ["req-a", "req-b", "req-c"]


def test_emergency_jumps_ahead_of_routine_and_urgent():
    heap = create_heap()
    insert(heap, request_priority(ROUTINE, 1, "req-routine-early"))
    insert(heap, request_priority(URGENT, 2, "req-urgent"))
    insert(heap, request_priority(EMERGENCY, 100, "req-emergency-late"))
    insert(heap, request_priority(ROUTINE, 0, "req-routine-earliest"))

    assert peek(heap) == (EMERGENCY, 100, "req-emergency-late")

    result = [extract_min(heap) for _ in range(len(heap))]
    assert result == [
        (EMERGENCY, 100, "req-emergency-late"),
        (URGENT, 2, "req-urgent"),
        (ROUTINE, 0, "req-routine-earliest"),
        (ROUTINE, 1, "req-routine-early"),
    ]


def test_random_inserts_come_out_sorted():
    rng = random.Random(2092)
    values = [rng.randint(-500, 500) for _ in range(250)]

    heap = create_heap()
    for val in values:
        insert(heap, val)

    assert len(heap) == len(values)

    extracted = []
    while not is_empty(heap):
        top = peek(heap)
        popped = extract_min(heap)
        assert popped == top
        extracted.append(popped)

    assert extracted == sorted(values)
    assert len(heap) == 0


def test_duplicate_keys_and_boundary_orders():
    heap = create_heap()
    for val in [10, 9, 8, 7, 7, 6, 5, 5, 1, 0, -3]:
        insert(heap, val)

    extracted = [extract_min(heap) for _ in range(len(heap))]
    assert extracted == [-3, 0, 1, 5, 5, 6, 7, 7, 8, 9, 10]


def test_dijkstra_comparable_tuple_keys():
    heap = create_heap()
    insert(heap, (145.5, "Hawassa"))
    insert(heap, (0.0, "Addis Ababa"))
    insert(heap, (99.0, "Adama"))
    insert(heap, (99.0, "Abomsa"))

    ordered = [extract_min(heap) for _ in range(len(heap))]
    assert ordered == [
        (0.0, "Addis Ababa"),
        (99.0, "Abomsa"),
        (99.0, "Adama"),
        (145.5, "Hawassa"),
    ]


def test_request_priority_validation():
    assert request_priority(0, 1, "r1") == (EMERGENCY, 1, "r1")
    assert request_priority(1, 2, "r2") == (URGENT, 2, "r2")
    assert request_priority(2, 3, "r3") == (ROUTINE, 3, "r3")

    for bad in (-1, 3, True, False, "Emergency", None):
        with pytest.raises(ValueError):
            request_priority(bad, 0, "r0")


def test_insert_bubbles_all_the_way_to_root():
    heap = create_heap()
    for val in [10, 20, 30, 40, 50, 60, 70]:
        insert(heap, val)

    insert(heap, 1)
    assert peek(heap) == 1
    assert [extract_min(heap) for _ in range(len(heap))] == [1, 10, 20, 30, 40, 50, 60, 70]


# ------------------------------------------------------- build_heap (heapify)

from hakimlink.structures.min_heap import build_heap  # noqa: E402


def _is_min_heap(heap):
    return all(
        heap[(i - 1) // 2] <= heap[i] for i in range(1, len(heap))
    )


def test_build_heap_empty_and_single():
    assert build_heap([]) == []
    assert build_heap([5]) == [5]


def test_build_heap_does_not_modify_input():
    items = [5, 3, 1]
    build_heap(items)
    assert items == [5, 3, 1]


@pytest.mark.parametrize("n", [2, 3, 10, 101, 1000])
def test_build_heap_gives_valid_heap_and_sorted_extraction(n):
    rng = random.Random(n)
    items = [rng.randint(0, 50) for _ in range(n)]   # duplicates included
    heap = build_heap(items)
    assert _is_min_heap(heap)
    assert [extract_min(heap) for _ in range(n)] == sorted(items)


def test_build_heap_on_request_priorities():
    entries = [(2, 0, "a"), (0, 3, "d"), (1, 1, "b"), (0, 2, "c")]
    heap = build_heap(entries)
    assert [extract_min(heap)[2] for _ in range(4)] == ["c", "d", "b", "a"]
