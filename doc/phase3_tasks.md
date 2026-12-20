# Phase 3: Integration and Complexity Analysis — Team Tasks

**What we submit**

1. A working prototype: `python main.py` runs every menu option on real data.
2. Test results: the `pytest` output plus a short summary.
3. A complexity analysis and performance report: `doc/phase3_report.md`, with the tables in `benchmarks/results.md`.
4. An 8–10 minute presentation with a live demo.

**Status: every task below is done** except the optional coverage run. 203 tests pass.

| Deliverable | Where |
|---|---|
| Working prototype | `python main.py` (all menu options, options 8–9 added for update and rating) |
| Test results | [test_summary.md](test_summary.md), full output in [test_results.txt](test_results.txt) |
| Complexity and performance report | [phase3_report.md](phase3_report.md), numbers in [../benchmarks/results.md](../benchmarks/results.md), charts in `benchmarks/plots/` |
| Per-component write-ups | [interval_tree_report.md](interval_tree_report.md), [dijkstra_report.md](dijkstra_report.md), [matching_engine_presentation.md](matching_engine_presentation.md) |

Before the presentation, everyone should re-run `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots` on the laptop used for the demo, so the numbers on the slides come from that machine.

## Rules for everyone

- Branch name: `feature/phase3-<your-name>`. Open a PR into `main` and get one teammate to review it.
- Put your experiment in its own file, `benchmarks/bench_<component>.py`, with a `run(sizes, repeats)` function that returns `{n: (ours_ms, naive_ms)}` (or just `ours_ms`). Yostina adds it to the main runner. Don't edit `benchmarks/benchmark.py` yourself; that avoids merge conflicts. Shared helpers (median timing, `tracemalloc` memory, log–log slope) are in `benchmarks/common.py`.
- Use the shared fixtures in `tests/conftest.py` for your tests. Run `pytest` before you push.
- Write your section of the report (template at the bottom), about half a page, and send it to Yostina.
- Be ready to explain your component's Big-O for 45–60 seconds, and to answer questions about it.

## Tasks by member

### Solomon Tsega: matching engine API for the CLI, and the end-to-end benchmark

**Code: the engine methods the CLI needs** (`hakimlink/matching.py`)
- [x] `search_doctors(prefix)`: names and specialties via the Tries, profiles from the Hash Table. Return a list sorted by name, with specialty, town and rating. Coordinate with Semira on the name trie.
- [x] `find_doctor(license)`: Hash Table lookup.
- [x] `pending_requests()`: the queue in priority order, without emptying the heap (work on a copy).
- [x] `doctor_schedule(license)`: `schedule.in_order()`.
- [x] Tests for each method in `tests/test_matching.py`.
- [x] **Do this first, so Zufan can connect the menu.**

**Experiment**
- [x] Time one `process_next_request()` call for 100, 500, 1,000 and 5,000 doctors.
- [x] Break the time down by step: heap, trie, Dijkstra, hash lookups, sort, interval checks. Show which step dominates.
- [x] Compare with the cost formula `O(log R + m + c + (V+E) log V + c log c + c log B)`.

**Presentation:** the matching flow, and the live "Process next request" demo together with Zufan.

### Zufan Fekadie: connect the CLI (the working prototype)

**Code** (`hakimlink/cli.py`, `main.py`)
- [x] At startup, build the engine with `MatchingEngine.from_files("data/doctors.json", "data/towns.json", "data/requests.json", activity_log=log)`.
- [x] Connect options 1–6:
  - Register: validate the input, then `register_doctor`.
  - Search: `search_doctors`.
  - Submit: build a `Request`, then `submit_request`.
  - Process: print the booking confirmation (doctor, town, km, slot, fee in ETB), or the reason and the suggested slot.
  - View schedule.
  - Cancel.
- [x] Reports: pending queue, one doctor's schedule, recent activity log.
- [x] Print log events as readable lines, e.g. `BOOKED Dr. Selam Tesfaye 14:00–15:00 (Bishoftu, 0 km)`. Don't print raw dicts.
- [x] Bad input must never crash the menu: show an error and return to the menu.
- [x] CLI tests in `tests/test_cli.py` that feed scripted input through `monkeypatch`.

**Experiment**
- [x] Doubly Linked List vs naive: `add_head` + `remove_tail` against a Python list's `insert(0, x)` + `pop()`, for logs of 100 to 100,000 events. The list should show O(1) vs O(n).

**Presentation:** run the live demo (register, search, submit, process, cancel, reports).

### Kedist Eyasu: Hash Table analysis and profile update

**Code**
- [x] `update_doctor(license, **changes)` in the engine or the registry. If the name or specialty changes, re-index the Tries (`trie.delete` the old entry, then `insert` the new one). Coordinate with Semira and Solomon.
- [x] A `stats()` helper on `HashTable`: capacity, load factor, longest chain and average chain length.

**Experiment**
- [x] Insert 100 → 100,000 keys and record the time of each `put`. Show the rehash spikes and that the amortized cost stays O(1).
- [x] Report the longest and average chain length at each size, to show the hash function spreads keys well.
- [x] Space: memory per doctor using `tracemalloc` (Yostina provides the helper).

**Presentation:** O(1) average vs O(n) worst case, and rehashing.

### Lawgaw Sefineh: Dijkstra scaling

**Code**
- [x] Remove the "placeholder — not yet implemented / TODO" text at the top of `hakimlink/structures/graph.py`. It's wrong now and examiners will notice.
- [x] A graph generator for experiments: random connected sparse graphs with V = 15, 100, 500, 1,000, 5,000 and E ≈ 2V. Save it as a test-data helper, not under `data/`.

**Experiment**
- [x] Time `dijkstra` against V and E. Divide by `(V+E) log V` and show the ratio stays roughly constant.
- [x] Optional: compare with a naive Dijkstra that scans an array for the minimum, which is O(V²).
- [x] Note in the report: Dijkstra runs on every request. With only 15 towns we could cache the result per town; explain the trade-off.

**Presentation:** the graph, Dijkstra, and why we use an adjacency list instead of a matrix (O(V+E) vs O(V²) memory).

### Natnael Endale: Min-Heap, heapify and tie safety

**Code**
- [x] `build_heap(items)`: bottom-up heapify in O(n). The proposal mentions heapify, but we don't have it yet.
- [x] Fix the tie crash. If two requests share urgency, arrival_time and request_id, the heap compares the `Request` objects and raises `TypeError`. A mix of int and str ids also crashes. Fix it in `min_heap` or `submit_request` (agree with Solomon) and add tests.

**Experiment**
- [x] `build_heap` (O(n)) vs n × `insert` (O(n log n)) for n = 1,000 → 100,000.
- [x] Extend the triage experiment to 10,000 and 50,000 requests: heap O(n log n) vs naive O(n²).

**Presentation:** heap order, sift up/down, and why the request tuple gives Emergency → Urgent → Routine, then arrival order.

### Semira Bereka: Trie search in the app, and Trie analysis

**Code**
- [x] Name trie in the engine. `register_doctor` must also insert the doctor's name. Remove the name on delete or rename (with Kedist).
- [x] Case-insensitive search that works for "Abe", "pedi" and "Dr. S".
- [x] Tests: empty prefix, no match, two doctors with the same name, deleting one of them.

**Experiment**
- [x] Separate the costs: time against prefix length m with k fixed, and time against k (number of results) with m fixed. This explains why our benchmark shows only ~10× speed-up: k grows with n, and that part can't be avoided.
- [x] Space: number of trie nodes vs total characters, to show the savings from shared prefixes.

**Presentation:** O(m + k), and why a hash table can't do prefix search.

### Simretemedhn Sisay: Interval Tree analysis

**Code**
- [x] Tests for cancellation (`delete`) followed by rebooking.
- [x] A test that the tree's height stays ≤ 1.44 log₂(n+2) after 10,000 random inserts and deletes. This proves the AVL balance.

**Experiment**
- [x] Overlap check, tree vs list, up to 50,000 bookings.
- [x] `next_free_slot` worst case: n back-to-back bookings, so j = n. Show it becomes O(n), and explain when that happens in practice (a fully booked day).
- [x] Measure the height of the tree against log₂ n.

**Presentation:** max_end pruning, the AVL rotations, and half-open intervals.

### Yostina Abera: test results, performance report, final report

**Code**
- [x] Extend `benchmarks/benchmark.py` into one runner that calls every `bench_<component>.py`. Add a `tracemalloc` memory helper for everyone.
- [x] Plots on log–log axes, ours vs naive, one per experiment: `benchmarks/plots/*.svg`. Drawn by `benchmarks/plot.py` in plain Python, so no matplotlib install is needed.
- [x] Larger sizes: 10,000 and 50,000 on top of 100, 500, 1,000 and 5,000. Use 5+ repeats and report the median.

**Test results**
- [x] Run `pytest -v` and save the output.
- [ ] Optional: coverage with `pytest --cov=hakimlink` (needs `pip install pytest-cov`; not done).
- [x] Write a one-page test summary: the number of tests per component and the edge cases covered (collisions, equal priorities, unreachable towns, back-to-back bookings, empty searches, cancellation).

**Report**
- [x] Assemble `doc/phase3_report.md` from everyone's sections:
  - the theoretical table (proposal §5.3)
  - the measured tables and plots
  - theory vs measurement, including the log–log slopes (≈1 means linear, ≈2 means quadratic)
  - limitations and improvements

**Presentation:** the experimental results and the comparison with theory.

## Report sections each owner writes (template)

```
### <Component>
Operations and Big-O (time, space):
Experiment: what was timed, sizes, repeats, machine (CPU, Python version)
Results: table or plot
Theory vs measured: does it match? Explain any difference
  (constant factors, Python overhead, the output size k, rehash spikes, small n).
Bottleneck and a feasible improvement:
```

## Limitations and improvements (collected for the report and the last slide)

- Dijkstra runs again for every request. Cache the distances per town, or precompute all pairs once (V = 15).
- `graph.py` keeps one global graph, so the program can't hold two networks at once. Make it a class.
- `next_free_slot` is O(n) on a fully booked day.
- A Trie prefix search for a short prefix returns large k, so the result size dominates.
- Python's constant factors: the naive list scans use built-ins written in C, which hides part of our advantage at small n.
- Simulated license verification, approximate distances, and no persistence (bookings are lost on exit). Saving to JSON is a feasible improvement.

## Presentation plan (8–10 min)

| Time | Content (from the Phase 3 brief) | Who |
|---|---|---|
| 0:00–0:45 | Problem and architecture: CLI → engine → 6 structures | Solomon |
| 0:45–3:00 | 1. Functional demo on the sample data | Zufan (Solomon explains the matching) |
| 3:00–5:30 | 2. Theoretical analysis, ~25 s per structure | Kedist, Lawgaw, Natnael, Semira, Simretemedhn, Zufan (linked list) |
| 5:30–7:30 | 3–4. Experimental results and theory vs measured | Yostina (owners answer questions about their plot) |
| 7:30–8:30 | 5. Limitations and improvements | Lawgaw / Simretemedhn |
| 8:30–10:00 | Questions | Everyone |

## Order and dependencies

1. **First:** Solomon's engine API, Semira's name trie and Natnael's tie fix. The CLI depends on these.
2. **Then:** Zufan connects the CLI; Kedist's `update_doctor`.
3. **In parallel the whole time:** each owner's experiment file and report section.
4. **Last:** Yostina runs the full benchmark, builds the plots, and assembles the report and the test summary. Everyone does one rehearsal with the timer.
