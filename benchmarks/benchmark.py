"""Performance experiments: each structure vs. its naive alternative.

Dataset sizes: 100, 500, 1,000, 5,000 doctors (proposal §3.2).

| Experiment         | Real structure | Naive baseline     | What is timed                          |
|--------------------|----------------|--------------------|----------------------------------------|
| License lookup     | HashTable      | NaiveRegistry      | QUERIES lookups by license number      |
| Prefix search      | Trie           | NaivePrefixSearch  | QUERIES name prefixes (3 letters)      |
| Request triage     | min_heap       | NaiveQueue         | insert n requests, then extract all n  |
| Booking conflict   | IntervalTree   | NaiveSchedule      | QUERIES overlap checks on n bookings   |

Dijkstra is timed on its own: the naive alternative (enumerating every path)
is exponential and not worth running.

Usage (from the repository root):

    python -m benchmarks.benchmark
    python -m benchmarks.benchmark --sizes 100 500 --repeats 5
    python -m benchmarks.benchmark --markdown benchmarks/results.md

Owner: Yostina Abera
"""

import argparse
import random
import time
from pathlib import Path

from data.generate import generate_doctors, generate_requests
from hakimlink.naive import NaivePrefixSearch, NaiveQueue, NaiveRegistry, NaiveSchedule
from hakimlink.structures import graph, min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures.trie import Trie

DEFAULT_SIZES = [100, 500, 1000, 5000]
QUERIES = 1000
TOWNS_FILE = Path(__file__).resolve().parent.parent / "data" / "towns.json"


def best_time(fn, repeats):
    """Best (lowest) wall time of `repeats` runs, in milliseconds.

    The minimum is the least affected by other programs running.
    """
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best * 1000


# ------------------------------------------------------------- experiments
# Each returns (real_ms, naive_ms). Building the structure is NOT timed;
# only the operation being compared is.

def bench_lookup(doctors, rng, repeats):
    real, naive = HashTable(), NaiveRegistry()
    for d in doctors:
        real.register(d["license"], d)
        naive.register(d["license"], d)
    keys = [rng.choice(doctors)["license"] for _ in range(QUERIES)]

    def run(structure):
        return lambda: [structure.get(k) for k in keys]

    return best_time(run(real), repeats), best_time(run(naive), repeats)


def bench_prefix(doctors, rng, repeats):
    real, naive = Trie(), NaivePrefixSearch()
    for d in doctors:
        real.insert(d["name"], d["license"])
        naive.insert(d["name"], d["license"])
    # "Dr. " is shared by every name, so use the first 3 letters after it.
    prefixes = [rng.choice(doctors)["name"][:7] for _ in range(QUERIES)]

    def run(structure):
        return lambda: [structure.search_prefix(p) for p in prefixes]

    return best_time(run(real), repeats), best_time(run(naive), repeats)


def bench_triage(n, seed, repeats):
    entries = [
        min_heap.request_priority(r["urgency"], r["arrival_time"], r["request_id"])
        for r in generate_requests(n, seed=seed)
    ]

    def real():
        heap = min_heap.create_heap()
        for e in entries:
            min_heap.insert(heap, e)
        while not min_heap.is_empty(heap):
            min_heap.extract_min(heap)

    def naive():
        q = NaiveQueue()
        for e in entries:
            q.insert(e)
        while not q.is_empty():
            q.extract_min()

    return best_time(real, repeats), best_time(naive, repeats)


def bench_conflict(n, rng, repeats):
    # n one-hour bookings with one-hour gaps: [0,1), [2,3), [4,5), ...
    real, naive = IntervalTree(), NaiveSchedule()
    for i in range(n):
        real.insert(2 * i, 2 * i + 1)
        naive.insert(2 * i, 2 * i + 1)
    queries = []
    for _ in range(QUERIES):
        start = rng.uniform(0, 2 * n)
        queries.append((start, start + 0.5))

    def run(structure):
        return lambda: [structure.overlaps(s, e) for s, e in queries]

    return best_time(run(real), repeats), best_time(run(naive), repeats)


def bench_dijkstra(repeats):
    graph.load_graph(str(TOWNS_FILE))
    sources = list(graph.towns)
    return best_time(lambda: [graph.dijkstra(s) for s in sources], repeats) / len(sources)


# ----------------------------------------------------------------- report

EXPERIMENTS = [
    ("License lookup", "HashTable", "O(1) vs O(n)"),
    ("Prefix search", "Trie", "O(m + k) vs O(n·m)"),
    ("Request triage", "Min-Heap", "O(n log n) vs O(n²) for n requests"),
    ("Booking conflict", "Interval Tree", "O(log n + k) vs O(n)"),
]


def run_all(sizes, repeats, seed):
    """Return {experiment_name: {n: (real_ms, naive_ms)}}."""
    results = {name: {} for name, _, _ in EXPERIMENTS}
    for n in sizes:
        print(f"  n = {n} ...", flush=True)
        rng = random.Random(seed)
        doctors = generate_doctors(n, seed=seed)
        results["License lookup"][n] = bench_lookup(doctors, rng, repeats)
        results["Prefix search"][n] = bench_prefix(doctors, rng, repeats)
        results["Request triage"][n] = bench_triage(n, seed, repeats)
        results["Booking conflict"][n] = bench_conflict(n, rng, repeats)
    return results


def format_markdown(results, sizes, repeats, dijkstra_ms):
    lines = [
        "# HakimLink benchmark results",
        "",
        f"Best of {repeats} runs, times in milliseconds. "
        f"Lookup, prefix and conflict rows time {QUERIES} queries each.",
        "",
    ]
    for name, structure, complexity in EXPERIMENTS:
        lines += [
            f"## {name}: {structure} vs naive ({complexity})",
            "",
            "| n | Ours (ms) | Naive (ms) | Speed-up |",
            "|---:|---:|---:|---:|",
        ]
        for n in sizes:
            real_ms, naive_ms = results[name][n]
            speedup = naive_ms / real_ms if real_ms > 0 else float("inf")
            lines.append(f"| {n:,} | {real_ms:.2f} | {naive_ms:.2f} | {speedup:.1f}× |")
        lines.append("")
    lines += [
        "## Dijkstra (no naive baseline)",
        "",
        f"Average time for one `dijkstra(source)` call over the town network "
        f"(V = {len(graph.towns)}): **{dijkstra_ms:.3f} ms**.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Benchmark HakimLink structures vs naive baselines.")
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES,
                        help="dataset sizes (default: 100 500 1000 5000)")
    parser.add_argument("--repeats", type=int, default=3, help="runs per measurement; best is kept (default 3)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--markdown", help="also write the results table to this file")
    args = parser.parse_args(argv)

    print("Running benchmarks:")
    results = run_all(args.sizes, args.repeats, args.seed)
    dijkstra_ms = bench_dijkstra(args.repeats)
    report = format_markdown(results, args.sizes, args.repeats, dijkstra_ms)
    print()
    print(report)

    if args.markdown:
        Path(args.markdown).write_text(report, encoding="utf-8")
        print(f"Saved to {args.markdown}")


if __name__ == "__main__":
    main()
