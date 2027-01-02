"""Matching engine experiment: cost of one process_next_request(), and where it goes.

For n doctors (generated, seeded) and R = 500 queued requests:

| Function  | What it measures                                              | Returns |
|-----------|---------------------------------------------------------------|---------|
| run       | average time of one process_next_request() over all R         | {n: (ms_per_request, avg_candidates, booked_share)} |
| run_steps | the same work split into the six steps of the matching flow   | {n: {step: ms_per_request}} |

Current cost model:
O(log R + m + c + (V + E) log V + V log V + q log B), where q is the
number of doctor schedules checked before booking. The trie lookup returns c
licenses; the engine then walks distance-ordered town groups and stops at the
first distance tier with a free doctor.

Usage:  python -m benchmarks.bench_matching

Owner: Solomon Tsega
"""

import argparse
import statistics
import time
from math import inf
from pathlib import Path

from benchmarks.common import median_ms
from data.generate import generate_doctors, generate_requests
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph, min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie

DEFAULT_SIZES = [100, 500, 1000, 5000, 10000]
REQUESTS = 500
TOWNS_FILE = Path(__file__).resolve().parent.parent / "data" / "towns.json"
STEPS = ["heap", "trie", "dijkstra", "hash lookups", "sort", "interval checks"]


def build_engine(n, requests=REQUESTS, seed=42):
    road_graph = graph.Graph()
    road_graph.load(str(TOWNS_FILE))
    engine = MatchingEngine(
        min_heap.create_heap(), Trie(), HashTable(), road_graph=road_graph
    )
    for record in generate_doctors(n, seed=seed):
        engine.register_doctor(Doctor.from_record(record))
    for record in generate_requests(requests, seed=seed):
        engine.submit_request(Request.from_record(record))
    return engine


def run(sizes=DEFAULT_SIZES, repeats=3, requests=REQUESTS):
    results = {}
    for n in sizes:
        engines = [build_engine(n, requests) for _ in range(max(1, repeats))]
        outcomes = []

        def process_all():
            engine = engines.pop()
            outcomes.clear()
            while True:
                result = engine.process_next_request()
                if result is None:
                    return
                outcomes.append(result)

        total = median_ms(process_all, repeats)
        candidates = _average_candidates(n, requests)
        booked = sum(r.matched for r in outcomes) / len(outcomes)
        results[n] = (total / requests, candidates, booked)
    return results


def _average_candidates(n, requests):
    engine = build_engine(n, requests)
    counts = [len(engine.specialty_trie.search_exact(r.specialty))
              for r in engine.pending_requests()]
    return sum(counts) / len(counts)


def run_steps(sizes=DEFAULT_SIZES, requests=REQUESTS, repeats=3):
    """Measure the actual engine steps while processing the request queue."""
    results = {}
    for n in sizes:
        samples = {step: [] for step in STEPS}
        for _ in range(repeats):
            engine = build_engine(n, requests)
            spent = dict.fromkeys(STEPS, 0.0)
            for _ in range(requests):
                engine.graph.clear_cache()
                timings = {}
                engine.process_next_request(timings=timings)
                for step in STEPS:
                    spent[step] += timings.get(step, 0.0) / 1000
            for step, total in spent.items():
                samples[step].append(total * 1000 / requests)
        results[n] = {step: statistics.median(values)
                      for step, values in samples.items()}
    return results


def run_legacy_steps(sizes=DEFAULT_SIZES, requests=REQUESTS, repeats=3):
    """Measure the pre-Phase-4 lookup-and-sort path on the same machine."""
    results = {}
    for n in sizes:
        samples = {step: [] for step in STEPS}
        for _ in range(repeats):
            engine = build_engine(n, requests)
            spent = dict.fromkeys(STEPS, 0.0)
            clock = time.perf_counter
            for _ in range(requests):
                engine.graph.clear_cache()
                t0 = clock()
                request = min_heap.extract_min(engine.request_heap)[-1]
                t1 = clock()
                ids = engine.specialty_trie.search_exact(request.specialty)
                t2 = clock()
                distances = engine.graph.dijkstra(request.town)
                t3 = clock()
                doctors = [engine.doctor_table.get(license) for license in ids]
                t4 = clock()
                ranked = sorted(
                    (distances.get(doctor.town, inf), -doctor.rating,
                     doctor.license_number, doctor)
                    for doctor in doctors
                    if doctor is not None and doctor.verified
                    and distances.get(doctor.town, inf) != inf
                )
                t5 = clock()
                for _distance, _rating, _license, doctor in ranked:
                    if not doctor.schedule.overlaps(request.start, request.end):
                        doctor.schedule.insert(request.start, request.end)
                        break
                t6 = clock()
                boundaries = (t0, t1, t2, t3, t4, t5, t6)
                for step, start, end in zip(STEPS, boundaries, boundaries[1:]):
                    spent[step] += end - start
            for step, total in spent.items():
                samples[step].append(total * 1000 / requests)
        results[n] = {step: statistics.median(values)
                      for step, values in samples.items()}
    return results


def print_report(sizes, repeats):
    print(f"\nMatching engine (median of {repeats} runs, {REQUESTS} requests each)\n")
    print(f"{'n':>7} {'ms/request':>11} {'candidates c':>13} {'booked':>7}")
    for n, (ms, c, booked) in run(sizes, repeats).items():
        print(f"{n:>7} {ms:>11.3f} {c:>13.0f} {booked:>7.0%}")
    before = run_legacy_steps(sizes)
    after = run_steps(sizes)
    print("\nMatching step medians (ms/request; same machine and generated data)")
    print(f"{'n':>7} {'lookups before':>15} {'lookups after':>14} "
          f"{'sort before':>13} {'sort after':>12} "
          f"{'interval before':>16} {'interval after':>15}")
    for n in sizes:
        print(f"{n:>7} {before[n]['hash lookups']:>15.4f} "
              f"{after[n]['hash lookups']:>14.4f} {before[n]['sort']:>13.4f} "
              f"{after[n]['sort']:>12.4f} {before[n]['interval checks']:>16.4f} "
              f"{after[n]['interval checks']:>15.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print_report(args.sizes, args.repeats)
