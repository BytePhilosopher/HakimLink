"""Matching engine experiment: cost of one process_next_request(), and where it goes.

For n doctors (generated, seeded) and R = 500 queued requests:

| Function  | What it measures                                              | Returns |
|-----------|---------------------------------------------------------------|---------|
| run       | average time of one process_next_request() over all R         | {n: (ms_per_request, avg_candidates, booked_share)} |
| run_steps | the same work split into the six steps of the matching flow   | {n: {step: ms_per_request}} |

Cost model (proposal §5.2):
O(log R + m + c + (V + E) log V + c log c + c log B), c = candidates.
With 15 specialties, c is about 0.9 n / 15, so the c terms grow with n,
while Dijkstra (V = 15 towns) stays constant.

Usage:  python -m benchmarks.bench_matching

Owner: Solomon Tsega
"""

import argparse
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
    graph.load_graph(str(TOWNS_FILE))
    engine = MatchingEngine(min_heap.create_heap(), Trie(), HashTable())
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


def run_steps(sizes=DEFAULT_SIZES, requests=REQUESTS):
    """Repeat the engine's steps one by one with a timer around each.

    Same calls, same order as process_next_request(); bookings are made, so
    schedules fill up exactly as in a real run.
    """
    results = {}
    for n in sizes:
        engine = build_engine(n, requests)
        spent = dict.fromkeys(STEPS, 0.0)
        clock = time.perf_counter
        for _ in range(requests):
            t0 = clock()
            request = min_heap.extract_min(engine.request_heap)[-1]
            t1 = clock()
            ids = engine.specialty_trie.search_exact(request.specialty)
            t2 = clock()
            distances = graph.dijkstra(request.town)
            t3 = clock()
            doctors = [engine.doctor_table.get(i) for i in ids]
            t4 = clock()
            ranked = sorted(
                (distances.get(d.town, inf), -d.rating, d.license_number, d)
                for d in doctors if d.verified and distances.get(d.town, inf) != inf
            )
            t5 = clock()
            for _dist, _r, _l, doctor in ranked:
                if not doctor.schedule.overlaps(request.start, request.end):
                    doctor.schedule.insert(request.start, request.end)
                    break
            t6 = clock()
            for step, (a, b) in zip(STEPS, [(t0, t1), (t1, t2), (t2, t3),
                                            (t3, t4), (t4, t5), (t5, t6)]):
                spent[step] += b - a
        results[n] = {step: total * 1000 / requests for step, total in spent.items()}
    return results


def print_report(sizes, repeats):
    print(f"\nMatching engine (median of {repeats} runs, {REQUESTS} requests each)\n")
    print(f"{'n':>7} {'ms/request':>11} {'candidates c':>13} {'booked':>7}")
    for n, (ms, c, booked) in run(sizes, repeats).items():
        print(f"{n:>7} {ms:>11.3f} {c:>13.0f} {booked:>7.0%}")
    print("\nTime per request by step (ms)")
    print(f"{'n':>7} " + " ".join(f"{s:>15}" for s in STEPS))
    for n, steps in run_steps(sizes).items():
        print(f"{n:>7} " + " ".join(f"{steps[s]:>15.4f}" for s in STEPS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print_report(args.sizes, args.repeats)
