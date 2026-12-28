"""Tests for interval_tree.

Owner: Simretemedhn Sisay
"""

import math
import random

import pytest

from hakimlink.structures.interval_tree import IntervalTree


def build(intervals):
    tree = IntervalTree()
    for start, end in intervals:
        tree.insert(start, end)
    return tree


def check(node):
    """Check AVL balance, height and max_end for every node.
    Returns (height, max_end) of the subtree."""
    if node is None:
        return 0, None

    left_h, left_max = check(node.left)
    right_h, right_max = check(node.right)

    assert abs(left_h - right_h) <= 1, "tree is not balanced"
    assert node.height == 1 + max(left_h, right_h), "height is wrong"

    expected = node.end
    if left_max is not None and left_max > expected:
        expected = left_max
    if right_max is not None and right_max > expected:
        expected = right_max
    assert node.max_end == expected, "max_end is wrong"

    return node.height, node.max_end


# ---------------- empty schedule ----------------

def test_empty_tree():
    tree = IntervalTree()
    assert len(tree) == 0
    assert tree.root is None
    assert tree.overlaps(0, 10) is False
    assert tree.all_overlaps(0, 10) == []
    assert tree.in_order() == []


def test_empty_tree_next_free_slot():
    assert IntervalTree().next_free_slot(9, 2) == 9


def test_delete_from_empty_tree():
    assert IntervalTree().delete(1, 2) is False


# ---------------- invalid input and duplicates ----------------

def test_invalid_intervals_rejected():
    tree = IntervalTree()
    with pytest.raises(ValueError):
        tree.insert(5, 5)
    with pytest.raises(ValueError):
        tree.insert(6, 5)
    with pytest.raises(ValueError):
        tree.overlaps(5, 5)
    with pytest.raises(ValueError):
        tree.all_overlaps(7, 3)


def test_duplicate_not_added_twice():
    tree = IntervalTree()
    assert tree.insert(14, 15) is True
    assert tree.insert(14, 15) is False
    assert len(tree) == 1


def test_same_start_different_end():
    tree = build([(10, 12), (10, 14)])
    assert tree.in_order() == [(10, 12), (10, 14)]
    check(tree.root)


def test_contains():
    tree = build([(10, 12), (10, 14)])
    assert tree.contains(10, 12) is True
    assert tree.contains(10, 13) is False
    assert IntervalTree().contains(1, 2) is False


# ---------------- back-to-back bookings ----------------

def test_back_to_back_do_not_conflict():
    tree = IntervalTree()
    tree.insert(14, 15)
    assert tree.overlaps(15, 16) is False   # starts when 14-15 ends
    assert tree.overlaps(13, 14) is False   # ends when 14-15 starts
    tree.insert(15, 16)
    assert len(tree) == 2


def test_fits_exactly_in_gap():
    tree = build([(10, 11), (12, 13)])
    assert tree.overlaps(11, 12) is False


# ---------------- partial and full overlaps ----------------

def test_partial_overlap_start():
    assert build([(14, 16)]).overlaps(13, 15) is True


def test_partial_overlap_end():
    assert build([(14, 16)]).overlaps(15, 17) is True


def test_new_contains_existing():
    assert build([(14, 15)]).overlaps(13, 17) is True


def test_new_inside_existing():
    assert build([(10, 18)]).overlaps(12, 13) is True


def test_identical_interval_overlaps():
    assert build([(14, 15)]).overlaps(14, 15) is True


def test_no_overlap_far_away():
    tree = build([(10, 11), (12, 13), (14, 15)])
    assert tree.overlaps(20, 21) is False
    assert tree.overlaps(0, 5) is False


def test_all_overlaps_only_matches():
    tree = build([(1, 3), (2, 6), (8, 10), (5, 7), (15, 18), (17, 19)])
    assert tree.all_overlaps(4, 9) == [(2, 6), (5, 7), (8, 10)]
    assert tree.all_overlaps(11, 14) == []


def test_long_early_interval_is_found():
    # (0, 100) is far left but overlaps (50, 60). max_end must lead us there.
    tree = build([(0, 100)] + [(s, s + 1) for s in range(200, 220)])
    assert tree.overlaps(50, 60) is True
    assert tree.all_overlaps(50, 60) == [(0, 100)]


# ---------------- delete and rebook ----------------

def test_delete_then_rebook_same_slot():
    tree = IntervalTree()
    tree.insert(14, 15)
    assert tree.delete(14, 15) is True
    assert tree.overlaps(14, 15) is False
    assert len(tree) == 0

    assert tree.insert(14, 15) is True
    assert tree.overlaps(14, 15) is True
    check(tree.root)


def test_delete_missing_interval():
    tree = build([(1, 2), (3, 4)])
    assert tree.delete(1, 3) is False   # same start, different end
    assert tree.delete(9, 10) is False
    assert len(tree) == 2


def test_delete_leaf_and_nodes_with_children():
    tree = build([(10, 12), (5, 7), (20, 25), (3, 4), (7, 9), (15, 16), (30, 31)])
    tree.delete(3, 4)      # leaf
    check(tree.root)
    tree.delete(20, 25)    # has children
    check(tree.root)
    tree.delete(10, 12)    # root with two children
    check(tree.root)
    assert tree.in_order() == [(5, 7), (7, 9), (15, 16), (30, 31)]


def test_delete_updates_max_end():
    tree = build([(1, 2), (3, 100), (5, 6)])
    assert tree.root.max_end == 100
    tree.delete(3, 100)
    assert tree.root.max_end == 6


def test_delete_everything():
    intervals = [(i, i + 1) for i in range(30)]
    tree = build(intervals)
    for start, end in intervals:
        tree.delete(start, end)
        check(tree.root)
    assert tree.root is None
    assert len(tree) == 0


# ---------------- rotations (LL, RR, LR, RL) ----------------
# All four orders below must end with the same balanced shape.

def check_three_nodes(tree):
    root = tree.root
    assert (root.start, root.end) == (20, 25)
    assert (root.left.start, root.left.end) == (10, 15)
    assert (root.right.start, root.right.end) == (30, 35)
    assert root.height == 2
    assert root.max_end == 35
    check(root)


def test_rotation_ll():
    check_three_nodes(build([(30, 35), (20, 25), (10, 15)]))


def test_rotation_rr():
    check_three_nodes(build([(10, 15), (20, 25), (30, 35)]))


def test_rotation_lr():
    check_three_nodes(build([(30, 35), (10, 15), (20, 25)]))


def test_rotation_rl():
    check_three_nodes(build([(10, 15), (30, 35), (20, 25)]))


def test_rotation_keeps_max_end():
    tree = build([(30, 31), (20, 99), (10, 11)])   # LL rotation
    assert tree.root.max_end == 99
    assert tree.root.left.max_end == 11
    assert tree.root.right.max_end == 31


def test_rotation_after_delete():
    tree = build([(20, 25), (10, 15), (30, 35), (5, 6)])
    tree.delete(30, 35)   # left side too tall, so a rotation happens
    check(tree.root)
    assert tree.in_order() == [(5, 6), (10, 15), (20, 25)]


# ---------------- sorted inserts stay balanced ----------------

def test_sorted_ascending_inserts():
    tree = IntervalTree()
    for i in range(127):
        tree.insert(i * 2, i * 2 + 1)
        check(tree.root)                 # valid after every insert
    assert len(tree) == 127
    assert tree.root.height <= 8         # a plain BST would be 127 tall
    assert tree.root.max_end == 253


def test_sorted_descending_inserts():
    tree = IntervalTree()
    for i in range(200, 0, -1):
        tree.insert(i * 2, i * 2 + 1)
    check(tree.root)
    assert tree.root.height <= 11
    assert tree.root.max_end == 401


def test_sorted_inserts_with_growing_ends():
    tree = build([(i, 2 * i + 1) for i in range(100)])
    check(tree.root)
    assert tree.root.max_end == 199


def test_seven_sorted_inserts_give_height_three():
    tree = build([(i, i + 1) for i in range(7)])
    assert tree.root.height == 3


# ---------------- next_free_slot ----------------

def test_next_free_slot_free_immediately():
    tree = build([(9, 10)])
    assert tree.next_free_slot(10, 1) == 10   # back-to-back is fine
    assert tree.next_free_slot(5, 4) == 5     # [5, 9) ends when 9-10 starts


def test_next_free_slot_skips_one_booking():
    assert build([(9, 12)]).next_free_slot(9, 1) == 12


def test_next_free_slot_skips_chain():
    tree = build([(9, 10), (10, 11), (11, 12)])
    assert tree.next_free_slot(9, 1) == 12


def test_next_free_slot_uses_gap_if_big_enough():
    tree = build([(9, 10), (12, 13)])
    assert tree.next_free_slot(9, 2) == 10    # gap [10, 12) fits 2
    assert tree.next_free_slot(9, 3) == 13    # gap too small


def test_next_free_slot_long_booking_covers_short_one():
    tree = build([(9, 20), (10, 11)])
    assert tree.next_free_slot(9, 1) == 20


def test_next_free_slot_invalid_duration():
    tree = IntervalTree()
    with pytest.raises(ValueError):
        tree.next_free_slot(9, 0)
    with pytest.raises(ValueError):
        tree.next_free_slot(9, -1)


def test_next_free_slot_walk_finds_first_gap_in_one_pass():
    tree = build([(9, 11), (10, 12), (12, 15), (18, 19)])
    assert tree.next_free_slot(9, 3) == 15


def test_next_free_slot_nested_long_booking():
    tree = build([(9, 20), (10, 11), (12, 13)])
    assert tree.next_free_slot(9, 1) == 20


# ---------------- cancellation and rebooking ----------------

def test_cancel_middle_booking_then_rebook_overlapping_slot():
    tree = build([(9, 10), (10, 11), (11, 12)])
    assert tree.overlaps(10, 11) is True          # slot is taken
    assert tree.delete(10, 11) is True            # cancel it
    assert tree.overlaps(10, 11) is False         # now free again
    assert tree.overlaps(9, 10) is True           # neighbours untouched
    assert tree.overlaps(11, 12) is True
    # a different-length booking can now use the freed gap
    assert tree.insert(10, 11) is True
    check(tree.root)
    assert tree.in_order() == [(9, 10), (10, 11), (11, 12)]


def test_cancel_frees_space_for_next_free_slot():
    tree = build([(9, 10), (10, 11), (11, 12)])
    assert tree.next_free_slot(9, 1) == 12
    tree.delete(10, 11)
    assert tree.next_free_slot(9, 1) == 10         # the cancelled hour is offered
    assert tree.next_free_slot(9, 2) == 12         # gap is only 1 hour wide


def test_cancel_long_booking_frees_everything_it_covered():
    tree = build([(8, 20), (10, 11)])
    assert tree.overlaps(12, 13) is True
    tree.delete(8, 20)
    assert tree.overlaps(12, 13) is False
    assert tree.overlaps(10, 11) is True           # the short one is still there
    check(tree.root)


def test_cancel_wrong_end_does_not_free_slot():
    tree = build([(9, 11)])
    assert tree.delete(9, 10) is False             # not the stored interval
    assert tree.overlaps(9, 10) is True
    assert len(tree) == 1


def test_double_cancel_returns_false():
    tree = build([(9, 10)])
    assert tree.delete(9, 10) is True
    assert tree.delete(9, 10) is False
    assert len(tree) == 0


def test_repeated_cancel_and_rebook_cycles():
    tree = build([(i, i + 1) for i in range(20)])
    for _ in range(50):
        for i in (3, 7, 11, 19):
            assert tree.delete(i, i + 1) is True
            assert tree.overlaps(i, i + 1) is False
        for i in (3, 7, 11, 19):
            assert tree.insert(i, i + 1) is True
            assert tree.overlaps(i, i + 1) is True
        check(tree.root)
    assert len(tree) == 20
    assert tree.in_order() == [(i, i + 1) for i in range(20)]


def test_rebook_into_cancelled_slot_blocks_next_free_slot_again():
    tree = build([(9, 10), (10, 11)])
    tree.delete(9, 10)
    assert tree.next_free_slot(9, 1) == 9
    tree.insert(9, 10)
    assert tree.next_free_slot(9, 1) == 11


# ---------------- AVL height bound ----------------

def avl_bound(n):
    """Largest possible height of an AVL tree with n nodes: 1.44 log2(n + 2)."""
    return 1.44 * math.log2(n + 2)


def test_height_bound_after_10000_random_inserts_and_deletes():
    rng = random.Random(2026)
    tree = IntervalTree()
    stored = []
    ops = 0
    while ops < 10_000:
        # roughly 60% inserts, 40% deletes, so the tree grows and churns
        if not stored or rng.random() < 0.6:
            start = rng.randint(0, 100_000)
            end = start + rng.randint(1, 50)
            if tree.insert(start, end):
                stored.append((start, end))
        else:
            interval = stored.pop(rng.randrange(len(stored)))
            assert tree.delete(*interval) is True
        ops += 1
        if tree.root is not None:
            assert tree.root.height <= avl_bound(len(tree)), (
                f"height {tree.root.height} too big for n={len(tree)}"
            )
    assert len(tree) == len(stored)
    check(tree.root)                      # balance, heights and max_end all valid
    assert sorted(stored) == tree.in_order()


def test_height_bound_sorted_inserts_n_10000():
    tree = IntervalTree()
    for i in range(10_000):
        tree.insert(i, i + 1)
    assert tree.root.height <= avl_bound(10_000)
    assert tree.root.height >= math.log2(10_000)   # can't be shorter than a perfect tree


def test_height_stays_small_after_deleting_most_nodes():
    tree = build([(i, i + 1) for i in range(2_000)])
    for i in range(0, 2_000, 1):
        if i % 10 != 0:
            tree.delete(i, i + 1)
    assert len(tree) == 200
    assert tree.root.height <= avl_bound(200)
    check(tree.root)