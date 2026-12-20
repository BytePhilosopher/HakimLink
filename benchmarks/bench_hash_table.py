"""Hash Table experiments: amortized insert cost, rehash spikes, chains, memory.

| Function     | What it measures                                        | Returns |
|--------------|---------------------------------------------------------|---------|
| run          | time to insert n keys into an empty table               | {n: (total_ms, us_per_put, rehashes)} |
| run_spikes   | the slowest single puts while inserting n keys          | [(i, us, capacity_after)] |
| run_chains   | chain lengths after n inserts                           | {n: (load_factor, longest, average)} |
| run_memory   | bytes per entry, HashTable vs NaiveRegistry             | {n: (table_bytes, naive_bytes)} |

Usage:  python -m benchmarks.bench_hash_table

Owner: Kedist Eyasu
"""

import argparse
import time

from benchmarks.common import allocated_bytes, median_ms
from data.generate import generate_doctors
from hakimlink.naive import NaiveRegistry
from hakimlink.structures.hash_table import HashTable

DEFAULT_SIZES = [100, 1000, 10000, 50000, 100000]


def _keys(n):
    # Same format as real license numbers; sequence number keeps them unique.
    return [f"MOH-{2005 + i % 20}-{i + 1:06d}" for i in range(n)]


def _rehashes(n, start_capacity=8):
    """Number of times the table doubles while n keys are inserted."""
    count, capacity = 0, start_capacity
    for size in range(1, n + 1):
        if size / capacity > 0.75:
            capacity *= 2
            count += 1
    return count


def run(sizes=DEFAULT_SIZES, repeats=5):
    """Insert n keys into a new table (default capacity 8, so it rehashes)."""
    results = {}
    for n in sizes:
        keys = _keys(n)

        def build():
            table = HashTable()
            for key in keys:
                table.put(key, key)

        total = median_ms(build, repeats)
        results[n] = (total, total * 1000 / n, _rehashes(n))
    return results


def run_spikes(n=100000, top=6):
    """Time every single put; return the slowest ones.

    The slow puts are exactly the ones that trigger a rehash: they copy the
    whole table, O(n), but happen only after the size doubles, so the
    average per put stays O(1).
    """
    table = HashTable()
    timings = []
    for i, key in enumerate(_keys(n)):
        t0 = time.perf_counter()
        table.put(key, key)
        timings.append((time.perf_counter() - t0) * 1e6)
    slowest = sorted(range(n), key=lambda i: timings[i], reverse=True)[:top]
    result = []
    for i in sorted(slowest):
        size = i + 1                      # table size after this put
        capacity = 8
        while size / capacity > 0.75:     # the capacity the table had grown to
            capacity *= 2
        result.append((size, timings[i], capacity))
    return result


def run_chains(sizes=DEFAULT_SIZES):
    """Load factor and chain lengths after inserting n real-format license numbers."""
    results = {}
    for n in sizes:
        table = HashTable()
        for key in _keys(n):
            table.put(key, key)
        s = table.stats()
        results[n] = (s["load_factor"], s["longest_chain"], s["avg_chain_length"])
    return results


def run_memory(sizes=(1000, 10000)):
    """Bytes per doctor for the structure itself (the doctor records are shared)."""
    results = {}
    for n in sizes:
        doctors = generate_doctors(n, seed=1)
        measured = []
        for make in (HashTable, NaiveRegistry):
            def build(make=make):
                structure = make()
                for d in doctors:
                    structure.put(d["license"], d)
                return structure
            measured.append(allocated_bytes(build) / n)
        results[n] = tuple(measured)
    return results


def print_report(sizes, repeats):
    print(f"\nHash Table experiments (median of {repeats} runs)\n")
    print("1. Insert n keys into an empty table")
    print(f"{'n':>8} {'total ms':>10} {'µs/put':>8} {'rehashes':>9}")
    for n, (ms, us, rehashes) in run(sizes, repeats).items():
        print(f"{n:>8} {ms:>10.2f} {us:>8.2f} {rehashes:>9}")
    print("\n2. Slowest single puts (n = 100,000): these are the rehashes")
    for size, us, capacity in run_spikes():
        print(f"  put #{size:>6}: {us:8.0f} µs  -> capacity {capacity}")
    print("\n3. Chains")
    for n, (lf, longest, avg) in run_chains(sizes).items():
        print(f"  n={n}: load {lf:.2f}, longest {longest}, average {avg:.2f}")
    print("\n4. Memory per doctor (bytes)")
    for n, (table_b, naive_b) in run_memory().items():
        print(f"  n={n}: HashTable {table_b:.0f}, list {naive_b:.0f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    print_report(args.sizes, args.repeats)
