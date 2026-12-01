"""Tests for bounded DoublyLinkedList.

Owner: Zufan Fekadie
"""

import pytest

from hakimlink.structures.linked_list import DoublyLinkedList


def test_empty_list():
    dll = DoublyLinkedList(capacity=5)
    assert len(dll) == 0
    assert list(dll) == []
    assert dll.remove_tail() is None


def test_invalid_capacity():
    with pytest.raises(ValueError):
        DoublyLinkedList(0)
    with pytest.raises(ValueError):
        DoublyLinkedList(-3)


def test_capacity_one_eviction():
    dll = DoublyLinkedList(capacity=1)
    dll.add_head("first")
    assert len(dll) == 1
    assert list(dll) == ["first"]

    dll.add_head("second")
    assert len(dll) == 1
    assert list(dll) == ["second"]


def test_iteration_and_eviction_order():
    dll = DoublyLinkedList(capacity=3)
    for item in ["e1", "e2", "e3"]:
        dll.add_head(item)

    # Newest first
    assert len(dll) == 3
    assert list(dll) == ["e3", "e2", "e1"]

    # Adding e4 should evict e1 (oldest)
    dll.add_head("e4")
    assert len(dll) == 3
    assert list(dll) == ["e4", "e3", "e2"]


def test_remove_tail_sequence():
    dll = DoublyLinkedList(capacity=4)
    dll.add_head("a")
    dll.add_head("b")
    dll.add_head("c")

    assert dll.remove_tail() == "a"
    assert len(dll) == 2
    assert list(dll) == ["c", "b"]

    assert dll.remove_tail() == "b"
    assert dll.remove_tail() == "c"
    assert dll.remove_tail() is None
    assert len(dll) == 0
