"""Performance experiments for the Phase 3 report: every structure vs. its naive alternative.

One runner for the whole team. Part A is the four core comparisons from the
proposal (§3.2); part B calls each owner's `bench_<component>.py`; part C
measures memory. Every number is the median of `--repeats` runs.

| Part | Experiment            | Ours           | Naive              | Owner |
|------|-----------------------|----------------|--------------------|-------|
| A    | License lookup        | HashTable      | NaiveRegistry      | Yostina |
| A    | Prefix search         | Trie           | NaivePrefixSearch  | Yostina |
| A    | Request triage        | min_heap       | NaiveQueue         | Yostina |
| A    | Booking conflict      | IntervalTree   | NaiveSchedule      | Yostina |
| B    | Hash Table            | inserts, rehash spikes, chains          | Kedist |
| B    | Dijkstra scaling      | heap Dijkstra  | array-scan Dijkstra | Lawgaw |
| B    | Min-Heap              | build_heap, larger triage               | Natnael |
| B    | Trie                  | m and k separately, node count          | Semira |
| B    | Interval Tree         | free slot worst case, height            | Simretemedhn |
| B    | Activity log          | DoublyLinkedList | list.insert(0, x) | Zufan |
| B    | Matching engine       | per-request cost and per-step split     | Solomon |
| C    | Memory                | bytes per item, ours vs naive           | Yostina |

Usage (from the repository root):

    python -m benchmarks.benchmark                                  # full run, a few minutes
    python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots
    python -m benchmarks.benchmark --quick                          # tiny sizes, seconds

Owner: Yostina Abera
"""

import argparse
import math
import platform
import random
from pathlib import Path

from benchmarks import (
    bench_graph,
    bench_hash_table,
    bench_interval_tree,
    bench_linked_list,
    bench_matching,
    bench_min_heap,
    bench_trie,
)
from benchmarks.common import allocated_bytes, loglog_slope, median_ms
from data.generate import generate_doctors, generate_requests
from hakimlink.naive import NaivePrefixSearch, NaiveQueue, NaiveRegistry, NaiveSchedule
from hakimlink.structures import graph, min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.interval_tree import IntervalTree
from hakimlink.structures.trie import Trie

DEFAULT_SIZES = [100, 500, 1000, 5000, 10000, 50000]
QUERIES = 1000
NAIVE_TRIAGE_LIMIT = 10000        # the naive queue is O(n^2): 50,000 would take minutes
TOWNS_FILE = Path(__file__).resolve().parent.parent / "data" / "towns.json"


# ============================================================ part A: core

def bench_lookup(doctors, rng, repeats):
    real, naive = HashTable(), NaiveRegistry()
    for d in doctors:
        real.register(d["license"], d)
        naive.register(d["license"], d)
    keys = [rng.choice(doctors)["license"] for _ in range(QUERIES)]

    def run(structure):
        return lambda: [structure.get(k) for k in keys]

    return median_ms(run(real), repeats), median_ms(run(naive), repeats)


def bench_prefix(doctors, rng, repeats):
    real, naive = Trie(), NaivePrefixSearch()
    for d in doctors:
        real.insert(d["name"], d["license"])
        naive.insert(d["name"], d["license"])
    # "Dr. " is shared by every name, so use the first 3 letters after it.
    prefixes = [rng.choice(doctors)["name"][:7] for _ in range(QUERIES)]

    def run(structure):
        return lambda: [structure.search_prefix(p) for p in prefixes]

    return median_ms(run(real), repeats), median_ms(run(naive), repeats)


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

    naive_ms = median_ms(naive, min(repeats, 3)) if n <= NAIVE_TRIAGE_LIMIT else None
    return median_ms(real, repeats), naive_ms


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

    return median_ms(run(real), repeats), median_ms(run(naive), repeats)


def bench_dijkstra(repeats):
    graph.load_graph(str(TOWNS_FILE))
    sources = list(graph.towns)

    def run_uncached():
        graph.clear_cache()
        return [graph.dijkstra(source) for source in sources]

    return median_ms(run_uncached, repeats) / len(sources)


CORE = [
    ("License lookup", "HashTable", "O(1) vs O(n) per lookup"),
    ("Prefix search", "Trie", "O(m + k) vs O(n·m) per search"),
    ("Request triage", "Min-Heap", "O(n log n) vs O(n²) for n requests"),
    ("Booking conflict", "Interval Tree", "O(log n) vs O(n) per check"),
]


def run_core(sizes, repeats, seed):
    """Return {experiment_name: {n: (real_ms, naive_ms)}}."""
    results = {name: {} for name, _, _ in CORE}
    for n in sizes:
        print(f"  core n = {n} ...", flush=True)
        rng = random.Random(seed)
        doctors = generate_doctors(n, seed=seed)
        results["License lookup"][n] = bench_lookup(doctors, rng, repeats)
        results["Prefix search"][n] = bench_prefix(doctors, rng, repeats)
        results["Request triage"][n] = bench_triage(n, seed, repeats)
        results["Booking conflict"][n] = bench_conflict(n, rng, repeats)
    return results


# ========================================================= formatting helpers

def _ms(value, digits=2):
    return "—" if value is None else f"{value:,.{digits}f}"


def _slope_text(xs, ys):
    slope = loglog_slope(xs, ys)
    return "—" if slope is None else f"{slope:.2f}"


def _pairs_table(data, x_name, ours, naive, unit="ms"):
    """Markdown rows for {x: (ours, naive)} plus log-log slopes."""
    lines = [
        f"| {x_name} | {ours} ({unit}) | {naive} ({unit}) | Speed-up |",
        "|---:|---:|---:|---:|",
    ]
    for x, (a, b) in data.items():
        speedup = f"{b / a:.1f}×" if (a and b) else "—"
        lines.append(f"| {x:,} | {_ms(a)} | {_ms(b)} | {speedup} |")
    xs = list(data)
    lines += [
        "",
        f"Log–log slope: {ours.lower()} **{_slope_text(xs, [v[0] for v in data.values()])}**, "
        f"{naive.lower()} **{_slope_text(xs, [v[1] for v in data.values()])}** "
        "(0 = constant, 1 = linear, 2 = quadratic).",
        "",
    ]
    return lines


class Report:
    """Collects markdown lines and (optionally) writes one SVG chart per experiment."""

    def __init__(self, plots_dir):
        self.lines = []
        self.plots_dir = Path(plots_dir) if plots_dir else None
        if self.plots_dir:
            self.plots_dir.mkdir(parents=True, exist_ok=True)

    def add(self, *lines):
        self.lines.extend(lines)

    def chart(self, filename, title, x_label, series, y_label="time (ms)"):
        if not self.plots_dir:
            return
        from benchmarks.plot import line_chart
        path = self.plots_dir / filename
        line_chart(path, title, x_label, y_label, series)
        self.lines += [f"![{title}](plots/{filename})", ""]

    def chart_pairs(self, filename, title, x_label, data, ours, naive):
        self.chart(filename, title, x_label, {
            ours: [(x, v[0]) for x, v in data.items()],
            naive: [(x, v[1]) for x, v in data.items()],
        })


# ============================================================ the sections

def section_core(report, sizes, repeats, seed):
    results = run_core(sizes, repeats, seed)
    report.add("## A. Core comparisons: our structure vs a plain list", "",
               f"{QUERIES:,} queries per row for lookup, prefix and conflict; triage inserts "
               f"n requests and then extracts all of them. The naive queue is skipped above "
               f"n = {NAIVE_TRIAGE_LIMIT:,} (O(n²): it would take minutes).", "")
    for i, (name, structure, complexity) in enumerate(CORE, start=1):
        report.add(f"### A{i}. {name}: {structure} vs naive ({complexity})", "")
        report.add(*_pairs_table(results[name], "n", "Ours", "Naive"))
        slug = name.lower().replace(" ", "_")
        report.chart_pairs(f"core_{slug}.svg", f"{name}: {structure} vs list", "n",
                           results[name], structure, "Naive list")
    report.add("### A5. Dijkstra on the real network", "",
               f"Average time of one `dijkstra(source)` call over the 15-town network: "
               f"**{bench_dijkstra(repeats):.3f} ms** (see B2 for larger graphs).", "")


def section_hash_table(report, quick, repeats):
    sizes = [100, 1000, 5000] if quick else bench_hash_table.DEFAULT_SIZES
    report.add("## B1. Hash Table: amortized insert, rehashing, chains (Kedist)", "")
    inserts = bench_hash_table.run(sizes, repeats)
    report.add("| n | Insert all (ms) | µs per put | Rehashes |", "|---:|---:|---:|---:|")
    for n, (ms, us, rehashes) in inserts.items():
        report.add(f"| {n:,} | {_ms(ms)} | {us:.2f} | {rehashes} |")
    report.add("", f"Log–log slope of the total: **{_slope_text(list(inserts), [v[0] for v in inserts.values()])}** "
               "(1 = O(1) per put on average).", "")
    report.chart("hash_inserts.svg", "Hash Table: time per put stays flat", "n",
                 {"µs per put": [(n, v[1]) for n, v in inserts.items()]}, "µs per put")
    spikes = bench_hash_table.run_spikes(5000 if quick else 100000)
    report.add("Slowest single puts while inserting "
               f"{5000 if quick else 100000:,} keys: each is a rehash (the table doubles when size/capacity > 0.75).", "",
               "| Put number | Time (µs) | Capacity after |", "|---:|---:|---:|")
    for size, us, capacity in spikes:
        report.add(f"| {size:,} | {us:,.0f} | {capacity:,} |")
    report.add("", "| n | Load factor | Longest chain | Average chain (non-empty buckets) |",
               "|---:|---:|---:|---:|")
    for n, (load, longest, average) in bench_hash_table.run_chains(sizes).items():
        report.add(f"| {n:,} | {load:.2f} | {longest} | {average:.2f} |")
    report.add("")


def section_graph(report, quick, repeats):
    sizes = [15, 100, 300] if quick else [15, 100, 500, 1000, 5000]
    report.add("## B2. Dijkstra scaling: heap vs array scan (Lawgaw)", "",
               "Random connected sparse graphs, E ≈ 2V (`tests/graph_generator.py`).", "")
    data = bench_graph.run(sizes, repeats)
    graph.load_graph(str(TOWNS_FILE))          # the benchmark replaced the shared graph
    report.add("| V | E | Heap Dijkstra (ms) | Naive (ms) | Speed-up | heap ms / ((V+E) log₂ V) |",
               "|---:|---:|---:|---:|---:|---:|")
    for v, (ours, naive) in data.items():
        e = 2 * v
        report.add(f"| {v:,} | {e:,} | {_ms(ours)} | {_ms(naive)} | {naive / ours:.1f}× | "
                   f"{ours / ((v + e) * math.log2(v)) * 1000:.2f} µs |")
    xs = list(data)
    report.add("", f"Log–log slope: heap **{_slope_text(xs, [v[0] for v in data.values()])}**, "
               f"naive **{_slope_text(xs, [v[1] for v in data.values()])}**.", "")
    report.chart_pairs("dijkstra.svg", "Dijkstra: heap vs array scan", "towns V",
                       data, "Heap Dijkstra", "Naive O(V²)")


def section_min_heap(report, quick, repeats):
    build_sizes = [1000, 5000] if quick else bench_min_heap.BUILD_SIZES
    triage_sizes = [1000, 2000] if quick else bench_min_heap.TRIAGE_SIZES
    report.add("## B3. Min-Heap: heapify and larger triage (Natnael)", "")
    build = bench_min_heap.run_build(build_sizes, repeats)
    report.add("| n | build_heap (ms) | n inserts, arrival order (ms) | n inserts, descending (ms) |",
               "|---:|---:|---:|---:|")
    for n, (b, r, d) in build.items():
        report.add(f"| {n:,} | {_ms(b)} | {_ms(r)} | {_ms(d)} |")
    report.add("")
    report.chart("heap_build.svg", "Building a heap of n requests", "n", {
        "build_heap": [(n, v[0]) for n, v in build.items()],
        "inserts (descending)": [(n, v[2]) for n, v in build.items()],
    })
    triage = bench_min_heap.run_triage(triage_sizes, repeats)
    report.add(*_pairs_table(triage, "n", "Heap", "Naive"))


def section_trie(report, quick, repeats):
    report.add("## B4. Trie: prefix length m vs number of results k (Semira)", "")
    m_data = bench_trie.run_prefix_length(n=500 if quick else bench_trie.WORDS, repeats=repeats)
    report.add("1,000 searches for whole stored words of length m (k = 1).", "")
    report.add(*_pairs_table(m_data, "m", "Trie", "Naive"))
    k_values = [1, 10, 100] if quick else bench_trie.K_VALUES
    k_data = bench_trie.run_result_count(k_values, noise=500 if quick else 5000, repeats=repeats)
    report.add("100 searches for the prefix \"qz\" (m = 2) when k stored words start with it.", "")
    report.add(*_pairs_table(k_data, "k", "Trie", "Naive"))
    report.chart_pairs("trie_k.svg", "Trie: cost grows with the number of results k",
                       "results k", k_data, "Trie", "Naive list")
    report.add("| Doctors | Trie nodes | Characters in the names | Nodes / characters |",
               "|---:|---:|---:|---:|")
    for n, (nodes, chars) in bench_trie.run_nodes([100, 1000] if quick else bench_trie.NODE_SIZES).items():
        report.add(f"| {n:,} | {nodes:,} | {chars:,} | {nodes / chars:.0%} |")
    report.add("")


def section_interval_tree(report, quick, repeats):
    sizes = [100, 1000] if quick else bench_interval_tree.DEFAULT_SIZES
    report.add("## B5. Interval Tree: free-slot worst case and height (Simretemedhn)", "",
               "Discussion: `doc/phase3_report.md`, section 4.5.", "")
    free = bench_interval_tree.run_free_slot(sizes, repeats)
    report.add("| n bookings | next_free_slot, fully booked (ms) | ms / (n log₂ n) × 10⁶ |", "|---:|---:|---:|")
    for n, ms in free.items():
        report.add(f"| {n:,} | {_ms(ms)} | {ms / (n * math.log2(n)) * 1e6:.1f} |")
    report.add("", f"Log–log slope: **{_slope_text(list(free), list(free.values()))}**.", "")
    report.chart("interval_free_slot.svg", "next_free_slot on a fully booked day", "bookings n",
                 {"next_free_slot": list(free.items())})
    report.add("| n | Height, sorted inserts | Height, random inserts | log₂ n | AVL limit 1.44·log₂(n+2) |",
               "|---:|---:|---:|---:|---:|")
    for n, (h_sorted, h_random) in bench_interval_tree.run_height(sizes).items():
        report.add(f"| {n:,} | {h_sorted} | {h_random} | {math.log2(n):.1f} | {1.44 * math.log2(n + 2):.1f} |")
    report.add("")


def section_linked_list(report, quick, repeats):
    sizes = [100, 1000, 5000] if quick else bench_linked_list.DEFAULT_SIZES
    report.add("## B6. Activity log: DoublyLinkedList vs list.insert(0, x) (Zufan)", "",
               "n events added at the head, then n removed from the tail.", "")
    data = bench_linked_list.run(sizes, repeats)
    report.add(*_pairs_table(data, "n", "Linked list", "Python list"))
    report.chart_pairs("linked_list.svg", "Activity log: linked list vs Python list", "events n",
                       data, "DoublyLinkedList", "list.insert(0, x)")


def section_matching(report, quick, repeats):
    sizes = [100, 500] if quick else bench_matching.DEFAULT_SIZES
    requests = 50 if quick else bench_matching.REQUESTS
    report.add("## B7. Matching engine: one process_next_request() (Solomon)", "",
               f"{requests} generated requests over n generated doctors and the 15-town network.", "")
    totals = bench_matching.run(sizes, repeats, requests)
    report.add("| Doctors n | ms per request | Candidates c | Booked |", "|---:|---:|---:|---:|")
    for n, (ms, c, booked) in totals.items():
        report.add(f"| {n:,} | {ms:.3f} | {c:.0f} | {booked:.0%} |")
    steps = bench_matching.run_steps(sizes, requests)
    report.add("", "Time per request by step (ms):", "",
               "| Doctors n | " + " | ".join(bench_matching.STEPS) + " |",
               "|---:|" + "---:|" * len(bench_matching.STEPS))
    for n, row in steps.items():
        report.add(f"| {n:,} | " + " | ".join(f"{row[s]:.4f}" for s in bench_matching.STEPS) + " |")
    report.add("")
    report.chart("matching_steps.svg", "Matching: time per request by step", "doctors n", {
        "hash lookups": [(n, row["hash lookups"]) for n, row in steps.items()],
        "Dijkstra": [(n, row["dijkstra"]) for n, row in steps.items()],
        "sort": [(n, row["sort"]) for n, row in steps.items()],
    })
    graph.load_graph(str(TOWNS_FILE))


def section_memory(report, quick):
    n = 1000 if quick else 10000
    doctors = generate_doctors(n, seed=7)
    entries = [min_heap.request_priority(r["urgency"], r["arrival_time"], r["request_id"])
               for r in generate_requests(n, seed=7)]

    def fill(make, add):
        def build():
            structure = make()
            for item in doctors:
                add(structure, item)
            return structure
        return build

    rows = [
        ("Registry (HashTable vs list of pairs)",
         fill(HashTable, lambda s, d: s.put(d["license"], d)),
         fill(NaiveRegistry, lambda s, d: s.put(d["license"], d))),
        ("Name search (Trie vs list of pairs)",
         fill(Trie, lambda s, d: s.insert(d["name"], d["license"])),
         fill(NaivePrefixSearch, lambda s, d: s.insert(d["name"], d["license"]))),
        ("Request queue (heap vs list)",
         lambda: min_heap.build_heap(entries),
         lambda: list(entries)),
    ]
    report.add("## C. Memory: bytes per item (n = {:,})".format(n), "",
               "Measured with `tracemalloc`: memory held by the structure itself; the doctor "
               "records it points to are shared and not counted.", "",
               "| Structure | Ours (bytes/item) | Naive (bytes/item) |", "|---|---:|---:|")
    def schedule(make):
        def build():
            structure = make()
            for i in range(n):
                structure.insert(2 * i, 2 * i + 1)
            return structure
        return build

    rows.append(("Schedule (IntervalTree vs list)", schedule(IntervalTree), schedule(NaiveSchedule)))
    for label, ours, naive in rows:
        report.add(f"| {label} | {allocated_bytes(ours) / n:,.0f} | {allocated_bytes(naive) / n:,.0f} |")
    report.add("")


SECTIONS = {
    "core": None,                 # handled separately (it takes --sizes)
    "hash": section_hash_table,
    "graph": section_graph,
    "heap": section_min_heap,
    "trie": section_trie,
    "interval": section_interval_tree,
    "linked_list": section_linked_list,
    "matching": section_matching,
    "memory": None,
}


def machine_description():
    """CPU name if the OS can tell us, else the architecture."""
    import subprocess
    cpu = ""
    try:
        if platform.system() == "Darwin":
            cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                                 capture_output=True, text=True, timeout=5).stdout.strip()
        elif platform.system() == "Linux":
            with open("/proc/cpuinfo", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("model name"):
                        cpu = line.split(":", 1)[1].strip()
                        break
    except (OSError, subprocess.SubprocessError):
        pass
    return f"{cpu or platform.processor() or platform.machine()}, {platform.system()}, Python {platform.python_version()}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Benchmark HakimLink structures vs naive baselines.")
    parser.add_argument("--sizes", type=int, nargs="+", default=None,
                        help="core dataset sizes (default: 100 500 1000 5000 10000 50000)")
    parser.add_argument("--repeats", type=int, default=5, help="runs per measurement; the median is kept (default 5)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--quick", action="store_true", help="tiny sizes everywhere, for a smoke test")
    parser.add_argument("--only", nargs="+", choices=list(SECTIONS), help="run only these sections")
    parser.add_argument("--markdown", help="also write the report to this file")
    parser.add_argument("--plots", help="write SVG charts to this directory")
    args = parser.parse_args(argv)

    sizes = args.sizes or ([100, 500, 1000] if args.quick else DEFAULT_SIZES)
    chosen = args.only or list(SECTIONS)
    report = Report(args.plots)
    report.add(
        "# HakimLink benchmark results", "",
        f"Median of {args.repeats} runs, times in milliseconds. Machine: {machine_description()}. "
        "Regenerate with `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots`.", "",
        "The charts use log–log axes: a straight line with slope 1 is O(n), slope 2 is O(n²), flat is O(1).", "",
    )

    print("Running benchmarks:", flush=True)
    if "core" in chosen:
        section_core(report, sizes, args.repeats, args.seed)
    for name in chosen:
        section = SECTIONS[name]
        if section is not None:
            print(f"  {name} ...", flush=True)
            section(report, args.quick, args.repeats)
    if "memory" in chosen:
        print("  memory ...", flush=True)
        section_memory(report, args.quick)

    text = "\n".join(report.lines)
    print()
    print(text)
    if args.markdown:
        Path(args.markdown).write_text(text, encoding="utf-8")
        print(f"Saved to {args.markdown}")


if __name__ == "__main__":
    main()
