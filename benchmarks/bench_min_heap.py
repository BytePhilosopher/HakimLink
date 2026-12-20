"""Min-Heap experiments: bottom-up heapify, and triage at larger sizes.

| Function    | What it measures                                         | Returns |
|-------------|----------------------------------------------------------|---------|
| run_build   | build_heap (O(n)) vs n x insert (O(n log n))             | {n: (build_ms, random_ms, descending_ms)} |
| run_triage  | insert n requests then extract all: heap vs unsorted list | {n: (heap_ms, naive_ms or None)} |

The naive queue is O(n^2), so it is skipped above `naive_limit`.

Usage:  python -m benchmarks.bench_min_heap

Owner: Natnael Endale
"""

import argparse

from benchmarks.common import median_ms
from data.generate import generate_requests
from hakimlink.naive import NaiveQueue
from hakimlink.structures import min_heap

BUILD_SIZES = [1000, 10000, 50000, 100000]
TRIAGE_SIZES = [1000, 5000, 10000, 50000]


def _entries(n, seed=42):
    return [
        min_heap.request_priority(r["urgency"], r["arrival_time"], r["request_id"])
        for r in generate_requests(n, seed=seed)
    ]


def run_build(sizes=BUILD_SIZES, repeats=5):
    """Returns {n: (build_heap_ms, inserts_random_ms, inserts_descending_ms)}.

    With requests in arrival order (random urgency) an insert rarely moves
    far up, so n inserts cost close to O(n) on average. In descending order
    every insert climbs to the root: the O(n log n) worst case.
    build_heap is O(n) for any order.
    """
    results = {}
    for n in sizes:
        entries = _entries(n)
        descending = sorted(entries, reverse=True)

        def by_inserts(items):
            heap = min_heap.create_heap()
            for entry in items:
                min_heap.insert(heap, entry)

        results[n] = (
            median_ms(lambda: min_heap.build_heap(descending), repeats),
            median_ms(lambda: by_inserts(entries), repeats),
            median_ms(lambda: by_inserts(descending), repeats),
        )
    return results


def run_triage(sizes=TRIAGE_SIZES, repeats=5, naive_limit=10000):
    results = {}
    for n in sizes:
        entries = _entries(n)

        def heap_run():
            heap = min_heap.create_heap()
            for entry in entries:
                min_heap.insert(heap, entry)
            while not min_heap.is_empty(heap):
                min_heap.extract_min(heap)

        def naive_run():
            queue = NaiveQueue()
            for entry in entries:
                queue.insert(entry)
            while not queue.is_empty():
                queue.extract_min()

        naive = median_ms(naive_run, min(repeats, 3)) if n <= naive_limit else None
        results[n] = (median_ms(heap_run, repeats), naive)
    return results


def print_report(repeats):
    print(f"\nMin-Heap experiments (median of {repeats} runs)\n")
    print("1. Build a heap of n requests")
    print(f"{'n':>8} {'build_heap':>11} {'inserts (random)':>17} {'inserts (desc.)':>16}")
    for n, (b, r, d) in run_build(repeats=repeats).items():
        print(f"{n:>8} {b:>11.2f} {r:>17.2f} {d:>16.2f}")
    print("\n2. Triage: insert n, then extract all")
    print(f"{'n':>8} {'heap ms':>10} {'list ms':>10}")
    for n, (h, nv) in run_triage(repeats=repeats).items():
        print(f"{n:>8} {h:>10.2f} {'—' if nv is None else f'{nv:.2f}':>10}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repeats", type=int, default=5)
    print_report(parser.parse_args().repeats)
