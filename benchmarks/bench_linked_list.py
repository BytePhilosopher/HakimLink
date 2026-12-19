"""Benchmark: bounded DoublyLinkedList vs. Python list insert(0, x) + pop().

Usage:
    python -m benchmarks.bench_linked_list

Owner: Zufan Fekadie
"""

import time

from hakimlink.structures.linked_list import DoublyLinkedList

DEFAULT_SIZES = [100, 500, 1000, 5000, 10000, 50000, 100000]


def _best_time_ms(fn, repeats):
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def _run_doubly_linked_list(n):
    log = DoublyLinkedList(capacity=n)
    for i in range(n):
        log.add_head(i)
    for _ in range(n):
        log.remove_tail()


def _run_naive_list(n):
    log = []
    for i in range(n):
        log.insert(0, i)
    for _ in range(n):
        log.pop()


def run(sizes=DEFAULT_SIZES, repeats=3):
    """Return {n: (ours_ms, naive_ms)} for bounded activity-log operations."""
    results = {}
    for n in sizes:
        ours_ms = _best_time_ms(lambda count=n: _run_doubly_linked_list(count), repeats)
        naive_ms = _best_time_ms(lambda count=n: _run_naive_list(count), repeats)
        results[n] = (ours_ms, naive_ms)
    return results


if __name__ == "__main__":
    table = run()
    print("| Events (n) | DoublyLinkedList (ms) | Naive list (ms) | Speedup |")
    print("|---:|---:|---:|---:|")
    for n, (ours_ms, naive_ms) in table.items():
        speedup = naive_ms / ours_ms if ours_ms > 0 else float("inf")
        print(f"| {n} | {ours_ms:.3f} | {naive_ms:.3f} | {speedup:.2f}x |")
