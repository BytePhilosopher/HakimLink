from hakimlink.structures.hash_table import HashTable
import pytest


def test_empty_table():
    h = HashTable()
    assert len(h) == 0
    assert not h.contains("L1")


def test_missing_key():
    h = HashTable()
    assert h.get("L1") is None
    assert not h.remove("L1")


def test_forced_collisions():
    h = HashTable(8)
    # A, I, Q all land in bucket 1 (65, 73, 81 are all 1 mod 8)
    h.put("A", 1)
    h.put("I", 2)
    h.put("Q", 3)

    assert h.get("A") == 1
    assert h.get("I") == 2
    assert h.get("Q") == 3

    assert h.remove("I")
    assert h.get("I") is None
    assert h.get("A") == 1
    assert h.get("Q") == 3
    assert len(h) == 2


def test_rehash_keeps_all_entries():
    h = HashTable(4)
    for i in range(50):
        h.put("L" + str(i), i)
    assert h._capacity > 4
    assert len(h) == 50
    for i in range(50):
        assert h.get("L" + str(i)) == i


def test_duplicate_key_rejected():
    h = HashTable()
    assert h.register("L1", "Dr A")
    assert not h.register("L1", "Dr B")
    assert h.get("L1") == "Dr A"
    assert len(h) == 1


def test_update_existing_key():
    h = HashTable()
    h.put("L1", "Dr A")
    h.put("L1", "Dr B")
    assert h.get("L1") == "Dr B"
    assert len(h) == 1

def test_invalid_capacity():
    with pytest.raises(ValueError):
        HashTable(0)

def test_stats():
    h = HashTable(8)
    h.put("A", 1)
    h.put("I", 2)   # same bucket as "A"
    h.put("B", 3)
    s = h.stats()
    assert s["capacity"] == 8
    assert s["size"] == 3
    assert s["load_factor"] == 3 / 8
    assert s["longest_chain"] == 2
    assert s["avg_chain_length"] == 1.5