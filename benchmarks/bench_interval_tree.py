"""Performance experiments for the Interval Tree (doctor schedules).

Four experiments, each with a run function that returns {n: ...}:

| Function         | What it measures                                   | Returns                    |
|------------------|----------------------------------------------------|----------------------------|
| run              | QUERIES overlap checks on n bookings, tree vs list | {n: (ours_ms, naive_ms)}   |
| run_free_slot    | next_free_slot on a fully booked day (j = n)       | {n: ours_ms}               |
| run_free_slot_typical | next_free_slot on a sparse day (j is tiny)    | {n: ours_ms}               |
| run_height       | tree height vs log2(n), sorted and random inserts  | {n: (sorted_h, random_h)}  |

Usage (from the repository root):

    python -m benchmarks.bench_interval_tree
    python -m benchmarks.bench_interval_tree --sizes 100 1000 10000 --repeats 5

Owner: Simretemedhn Sisay
"""

import argparse
import math
import random
import statistics
import time
import tracemalloc

from hakimlink.naive import NaiveSchedule
from hakimlink.structures.interval_tree import IntervalTree

DEFAULT_SIZES = [100, 500, 1000, 5000, 10000, 50000]
QUERIES = 1000


def median_time(fn, repeats):
    """Median wall time of `repeats` runs, in milliseconds."""
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times) * 1000


# ------------------------------------------------ 1. overlap check: tree vs list

def run(sizes=DEFAULT_SIZES, repeats=5, seed=1):
    """QUERIES overlap checks against n bookings. Returns {n: (ours_ms, naive_ms)}.

    Bookings are [0,1), [2,3), [4,5), ... so queries are a mix of hits and misses.
    Building the structures is not timed.
    """
    results = {}
    for n in sizes:
        rng = random.Random(seed)
        tree, naive = IntervalTree(), NaiveSchedule()
        for i in range(n):
            tree.insert(2 * i, 2 * i + 1)
            naive.insert(2 * i, 2 * i + 1)
        queries = []
        for _ in range(QUERIES):
            start = rng.uniform(0, 2 * n)
            queries.append((start, start + 0.5))

        ours = median_time(lambda: [tree.overlaps(s, e) for s, e in queries], repeats)
        base = median_time(lambda: [naive.overlaps(s, e) for s, e in queries], repeats)
        results[n] = (ours, base)
    return results


# ------------------------------------- 2. next_free_slot: worst case (fully booked)

def run_free_slot(sizes=DEFAULT_SIZES, repeats=5):
    """Worst case: n back-to-back one-hour bookings [0,1), [1,2), ..., [n-1,n).

    next_free_slot(0, 1) has to hop over every booking, so the loop runs j = n
    times. Each hop is one all_overlaps call (O(log n + k), k = 1 here).
    Returns {n: ours_ms}.
    """
    results = {}
    for n in sizes:
        tree = IntervalTree()
        for i in range(n):
            tree.insert(i, i + 1)
        assert tree.next_free_slot(0, 1) == n          # sanity: free slot is after the last one
        results[n] = median_time(lambda: tree.next_free_slot(0, 1), repeats)
    return results


def run_free_slot_typical(sizes=DEFAULT_SIZES, repeats=5, seed=1):
    """Typical case: sparse bookings with gaps, so the first or second try is free.

    Returns {n: ours_ms} for QUERIES next_free_slot calls.
    """
    results = {}
    for n in sizes:
        rng = random.Random(seed)
        tree = IntervalTree()
        for i in range(n):
            tree.insert(3 * i, 3 * i + 1)             # 1-hour booking, 2-hour gap
        queries = [rng.uniform(0, 3 * n) for _ in range(QUERIES)]
        results[n] = median_time(lambda: [tree.next_free_slot(q, 1) for q in queries], repeats)
    return results


# ------------------------------------------------------- 3. height vs log2(n)

def run_height(sizes=DEFAULT_SIZES, seed=1):
    """Tree height after n sorted inserts and after n random inserts.

    Returns {n: (sorted_height, random_height)}. An AVL tree never goes above
    1.44 * log2(n + 2); a plain BST fed sorted data would have height n.
    """
    results = {}
    for n in sizes:
        sorted_tree = IntervalTree()
        for i in range(n):
            sorted_tree.insert(i, i + 1)
        rng = random.Random(seed)
        random_tree = IntervalTree()
        for start in rng.sample(range(10 * n), n):
            random_tree.insert(start, start + 1)
        results[n] = (sorted_tree.root.height, random_tree.root.height)
    return results


# --------------------------------------------------------- 4. space (bonus)

def run_memory(sizes=(1000, 10000), seed=1):
    """Bytes per booking for the tree and for the plain list, using tracemalloc.

    Returns {n: (tree_bytes_per_booking, list_bytes_per_booking)}.
    """
    results = {}
    for n in sizes:
        measured = []
        for make in (IntervalTree, NaiveSchedule):
            tracemalloc.start()
            before = tracemalloc.get_traced_memory()[0]
            structure = make()
            for i in range(n):
                structure.insert(2 * i, 2 * i + 1)
            after = tracemalloc.get_traced_memory()[0]
            tracemalloc.stop()
            measured.append((after - before) / n)
        results[n] = tuple(measured)
    return results


# -------------------------------------------------------------------- report

def print_report(sizes, repeats):
    print(f"\nInterval Tree experiments (median of {repeats} runs)\n")

    print("1. Overlap check, 1000 queries: tree vs list")
    print(f"{'n':>8} {'tree ms':>10} {'list ms':>10} {'speed-up':>9}")
    for n, (ours, naive) in run(sizes, repeats).items():
        print(f"{n:>8} {ours:>10.2f} {naive:>10.2f} {naive / ours:>8.1f}x")

    print("\n2. next_free_slot, fully booked day (j = n)")
    print(f"{'n':>8} {'ms':>10} {'ms / n':>12} {'ms / (n log2 n)':>17}")
    for n, ms in run_free_slot(sizes, repeats).items():
        print(f"{n:>8} {ms:>10.2f} {ms / n:>12.6f} {ms / (n * math.log2(n)):>17.7f}")

    print("\n3. next_free_slot, sparse day (1000 queries)")
    print(f"{'n':>8} {'ms':>10}")
    for n, ms in run_free_slot_typical(sizes, repeats).items():
        print(f"{n:>8} {ms:>10.2f}")

    print("\n4. Height vs log2(n)")
    print(f"{'n':>8} {'sorted':>7} {'random':>7} {'log2 n':>8} {'1.44 log2(n+2)':>15}")
    for n, (sorted_h, random_h) in run_height(sizes).items():
        print(f"{n:>8} {sorted_h:>7} {random_h:>7} {math.log2(n):>8.2f} {1.44 * math.log2(n + 2):>15.2f}")

    print("\n5. Memory per booking (bytes)")
    for n, (tree_b, list_b) in run_memory().items():
        print(f"  n={n}: tree {tree_b:.0f}, list {list_b:.0f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    print_report(args.sizes, args.repeats)