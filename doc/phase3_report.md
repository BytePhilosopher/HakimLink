# HakimLink — Phase 3: Integration and Complexity Analysis

CoSc 2092 Data Structures and Algorithms, Section Two, Addis Ababa University. Instructor: Mr. Nesredin.

Team: Kedist Eyasu, Lawgaw Sefineh, Natnael Endale, Semira Bereka, Simretemedhn Sisay, Solomon Tsega, Yostina Abera, Zufan Fekadie.

This is the single Phase 3 report: it covers every component, the test results and the performance analysis.

| Deliverable | Where |
|---|---|
| Working prototype | `python main.py` (section 1) |
| Test results | Section 5: **203 tests, all pass**. Raw output in [test_results.txt](test_results.txt) |
| Complexity analysis and performance report | Sections 2–4 and 6 |
| Raw benchmark tables and charts | [../benchmarks/results.md](../benchmarks/results.md) and `benchmarks/plots/`, written by `python -m benchmarks.benchmark` |

## 1. Functional demonstration

The CLI loads 100 doctors, 15 towns with their roads, and 50 queued requests from `data/`. Every menu option calls the matching engine, and the engine uses the six structures:

| Menu option | Engine call | Structures used |
|---|---|---|
| 1 Register doctor | `register_doctor` | Hash Table (duplicate license rejected), two Tries (name, specialty) |
| 2 Search doctor | `find_doctor` / `search_doctors` | Hash Table (exact license); Tries (prefix of name, first name, surname or specialty) |
| 3 Submit request | `submit_request` | Min-Heap |
| 4 Process next request | `process_next_request` | Heap → Trie → Dijkstra on the Graph → Hash Table → Interval Trees → Linked List |
| 5 View schedule | `doctor_schedule`, `next_free_slot` | Interval Tree |
| 6 Cancel booking | `cancel_booking` | Interval Tree, Linked List |
| 7 Reports | `pending_requests` + activity log | Min-Heap (copy), Interval Tree, Linked List |
| 8 Update doctor | `update_doctor` | Hash Table, Tries (old name and specialty removed, new ones inserted) |
| 9 Rate doctor | `rate_doctor` | Hash Table |

**Demo script** (real output from `python main.py`, menu text removed):

```
2  pedi                         -> 6 doctor(s) found:
                                   - Dr. Bekele Worku (MOH-2021-00097) | Pediatrics | Adama | Rating: 3.4 | 1500 ETB/hr
                                   ...
3  REQ-DEMO, Patient, Bishoftu, Pediatrics, urgency 0, 14–15, arrival 0
4                               -> BOOKED Dr. Bekele Worku (MOH-2021-00097) in Adama (144 km) | 14:00–15:00 | 1500 ETB
3  REQ-DEMO2, Clinic, Adama, Pediatrics, urgency 0, 14–15, arrival 0
4                               -> BOOKED Dr. Genet Tesfaye (MOH-2013-00009) in Debre Birhan (224 km) | 14:00–15:00 | 550 ETB
5  MOH-2021-00097               -> Schedule: 14:00–15:00. Next free 1-hour slot from 08:00: 08:00
6  MOH-2021-00097 14 15         -> Cancelled booking 14:00–15:00 for MOH-2021-00097.
9  MOH-2021-00097 5             -> New average rating: 4.20
7                               -> Total pending: 50 (Emergencies first) ... Recent activity:
                                   - CANCELLED Dr. Bekele Worku 14:00–15:00 (Adama)
                                   - BOOKED Dr. Genet Tesfaye 14:00–15:00 (Adama, 224 km)
                                   - BOOKED Dr. Bekele Worku 14:00–15:00 (Bishoftu, 144 km)
```

What it shows:
- The new Emergency jumps ahead of the 50 queued requests.
- The nearest pediatrician to Bishoftu is in Adama: 144 km by road through Addis Ababa, found by Dijkstra.
- For the second request, the Adama doctor is 0 km away but already booked from 14 to 15. The Interval Tree reports the conflict, so the engine books the next nearest doctor instead.
- The cancellation and both bookings appear in the activity log, newest first.

How these behaviours are checked automatically is in section 5.

## 2. Theoretical analysis

n = stored items, k = reported results, m = key or prefix length, V = towns, E = roads, R = pending requests, c = candidate doctors for a specialty, B = bookings of one doctor.

| Structure | Operation in HakimLink | Time | Naive alternative | Space |
|---|---|---|---|---|
| Hash Table (chaining, ×2 at load 0.75) | register / find doctor by license | O(1) average, O(n) worst; rehash O(n), amortized O(1) | list scan O(n) | O(n) |
| Weighted Graph + Dijkstra | road distance from the request town | O((V + E) log V) | array-scan Dijkstra O(V² + E) | O(V + E) |
| Min-Heap | submit / take most urgent request | insert and extract O(log R); `build_heap` O(R) | unsorted list: extract O(R) | O(R) |
| Trie | search by name or specialty prefix | O(m + k) | scan every word O(n·m) | O(total characters) |
| Interval Tree (AVL, `max_end`) | conflict check / book / cancel | O(log B); all overlaps O(log B + k) | list scan O(B) | O(B) |
| Interval Tree | next free slot | O(j·log B), j = bookings skipped; worst case j = B gives O(B log B) | O(j·B) | — |
| Doubly Linked List (bounded) | log an event, drop the oldest | O(1) | `list.insert(0, x)` O(L) | O(L) |
| Matching engine | one `process_next_request` | O(log R + m + c + (V + E) log V + c log c + c log B) | — | O(c + V) per request |

Why the less obvious bounds hold:
- **Interval Tree `overlaps` follows one path.** At each node it goes left only if the left subtree's `max_end` is after the query's start; otherwise nothing on the left can overlap, so it goes right. `all_overlaps` may visit both sides and costs O(log B + k).
- **AVL balance.** The height stays at most 1.44·log₂(n + 2), even for sorted input, so every root-to-leaf path and every recursion is O(log n) deep. After a rotation, `max_end` is recomputed for the two nodes that moved.
- **Rehashing.** The table doubles when size / capacity > 0.75. Copying n entries costs O(n), but the next rehash only comes after the size has doubled again, so copying adds fewer than 2 moves per insert on average: O(1) amortized.
- **Dijkstra.** Each road is relaxed at most once in each direction, and each relaxation can push one heap entry: O(E) heap operations of O(log V) each, plus O(V) extractions.
- **Adjacency list.** The road network is sparse (E ≈ 2V), so an adjacency list needs O(V + E) memory, where a matrix would need O(V²).

## 3. Experimental method

- One runner, `python -m benchmarks.benchmark`, times every structure against its naive version. Each owner's experiment is in `benchmarks/bench_<component>.py`. Shared helpers are in `benchmarks/common.py`.
- Each number is the **median of 5 runs** (3 for the slow naive queue). Building the structures is not timed, only the operation being compared.
- Sizes: 100, 500, 1,000, 5,000, 10,000 and 50,000 (up to 100,000 where the operation is cheap). Data comes from the seeded generator, so runs can be repeated.
- **Memory:** `tracemalloc` measures the bytes the structure holds per item. CPython's tuple free lists are emptied first, so reused tuples are counted.
- **Test inputs:**
  - Dijkstra: random connected graphs (`tests/graph_generator.py`). A random spanning tree comes first, so every town is reachable; then extra roads are added until E ≈ 2V.
  - Interval Tree: bookings `[0,1), [2,3), …` for the conflict checks; back-to-back `[0,1), [1,2), …` for the free-slot worst case; one booking every 3 hours for a sparse day.
  - Hash Table: real-format license numbers (`MOH-2019-000123`).
- **Growth rate:** the **log–log slope** is fitted by least squares. A slope of about 0 means constant, 1 linear, a little above 1 n log n, and 2 quadratic.
- Machine: Intel Core i5-1030NG7 @ 1.10 GHz (laptop), macOS, Python 3.14.3. The full run takes about 12 minutes.

## 4. Results, compared with theory

### 4.1 License lookup: Hash Table — matches O(1)
1,000 lookups took 1.7 ms at n = 100 and 6.0 ms at n = 50,000. The list scan rose from 3.1 ms to 3,906 ms (**656× slower** at 50,000).
- **Slopes:** 0.18 for the table and 1.12 for the list.
- **Why the table isn't perfectly flat:** a 50,000-entry table no longer fits in the CPU cache, so each bucket access costs more. That is a hardware effect, not more work.
- **Inserts** (B1): the time per insert stays between 8.6 and 11.6 µs from 100 to 100,000 keys (slope of the total 1.01), so the cost is O(1) amortized.
- **Rehash spikes:** the slowest single inserts are exactly the rehashes, at put 3,073, 6,145, 12,289 and so on (0.75 × capacity + 1). Each costs about twice the previous one, up to 332 ms. Because the size doubles each time, the total copying stays below 2n.
- **Chains:** the average chain is 1.2–1.7 and the longest is at most 6, so the polynomial string hash spreads license numbers evenly.

![License lookup](../benchmarks/plots/core_license_lookup.svg)

### 4.2 Road distances: Dijkstra — matches O((V + E) log V)
On random sparse graphs (E = 2V), the heap version's time divided by (V + E) log₂ V stays almost constant: 0.43–0.59 µs from V = 15 to 5,000. That constant ratio is what the formula predicts.
- **Slopes:** 1.16 for the heap version and 1.79 for the array-scan version (close to 2, i.e. V²).
- **At 5,000 towns:** 88 ms against 3,786 ms (43× faster).
- **At 15 towns:** the two are equal (0.10 ms), because the heap's overhead cancels out its advantage. On the real network one call takes 0.13 ms.

![Dijkstra](../benchmarks/plots/dijkstra.svg)

### 4.3 Triage: Min-Heap — matches O(n log n) vs O(n²)
Inserting n requests and then extracting all of them:

| | Log–log slope | Expected |
|---|---:|---|
| Heap | 1.12–1.16 | a little above 1, i.e. n log n |
| Unsorted list | 2.04–2.12 | O(n²) |

At 10,000 requests the heap takes 66 ms and the list 10.3 s (155× faster). The list was not run at 50,000, because it would take minutes.

**`build_heap`** is O(n): 76 ms for 100,000 requests. Inserting the same requests one by one in **descending** order (the worst case, where every insert climbs to the root) takes 420 ms, 5.5× slower. In **arrival order**, one-by-one inserts cost the same as `build_heap`. That isn't a contradiction: with random urgencies, an insert moves up only about one level on average. O(n log n) is the worst case, not the typical one.

![Triage](../benchmarks/plots/core_request_triage.svg)

### 4.4 Prefix search: Trie — O(m + k) holds, but k and Python's constant factors dominate
- **Search by name prefix (A2):** only 20× faster than the list at 50,000 doctors, and *slower* at n = 100 (0.5×). The trie's slope is 0.41, not 0. That doesn't contradict O(m + k): the prefixes are 7 characters ("Dr. Abe") and the generator uses 32 first names, so k (the number of results) grows with n.
- **m alone (B4):** whole-word searches with k = 1 go from 2.4 ms (m = 4) to 12.3 ms (m = 64) per 1,000 searches, so the cost grows with m. The list's time does not change with m (slope 0.01), because its cost is set by the 5,000 words it scans.
- **k alone (B4):** the trie's slope is 0.96, linear in k as predicted. But for k ≥ 1,000 the trie is **2.5–3× slower than the list scan**. The trie builds each result word one character at a time in recursive Python and copies a set at every node. The list scan uses `str.startswith`, which runs in C.
- **The lesson:** Big-O describes growth. When k is large, the output-dependent part of O(m + k) dominates, and its constant factor decides which approach is faster.
- **Memory:** 5,000 doctor names need 3,937 trie nodes for 82,124 characters, so shared prefixes are stored once. The generator has only 704 different names, which is why the node count levels off.

![Trie, growing k](../benchmarks/plots/trie_k.svg)

### 4.5 Booking conflicts: Interval Tree — matches O(log n)
1,000 conflict checks took 1.0 ms with 100 bookings and 4.6 ms with 50,000. The list rose from 5.6 ms to 4,478 ms (973× slower).
- **Slopes:** 0.26 for the tree and 1.09 for the list.
- **Height:** even when bookings are inserted in sorted order (the case that makes a plain BST degrade to a list), the height is 16 for 50,000 bookings. log₂ n is 15.6 and the AVL limit is 22.5.
- **`next_free_slot`, worst case:** on a fully booked day it measured **O(n log n), not O(n)**. The slope is 1.08, and ms / (n log₂ n) stays at 307–404. Each of the n hops is an O(log n) overlap search, so this matches the j·log B bound from section 2. This case needs a doctor booked back-to-back all day.
- **`next_free_slot`, sparse day:** with one booking every 3 hours, 1,000 calls took 3.8 ms with 100 bookings and 7.1 ms with 50,000. There, j is 0 or 1 and each call is O(log n).
- **Recursion:** `all_overlaps` and `in_order` are recursive. Because of the AVL height, the depth is at most about 25 for 50,000 bookings, so there is no risk to the stack.

![Next free slot](../benchmarks/plots/interval_free_slot.svg)

### 4.6 Activity log: Doubly Linked List — matches O(1)
Adding n events at the head and then removing n from the tail:

| | Log–log slope | Per operation |
|---|---:|---|
| Linked list | 1.05 | O(1) |
| `list.insert(0, x)` | 1.81 | O(n) |

At 100,000 events the linked list is 52× faster. Below about 1,000 events the Python list is faster (0.3–0.9×), because shifting a short array in C is cheaper than creating Python node objects. The activity log holds 100 events, so in the app itself either choice would be fast enough. The O(1) guarantee matters for larger logs.

![Linked list](../benchmarks/plots/linked_list.svg)

### 4.7 Matching engine: the c terms dominate, not Dijkstra
One `process_next_request` takes 0.17 ms with 100 doctors and 4.1 ms with 10,000 (slope 0.72). The number of candidates c grows with n: with 15 specialties, c ≈ n / 15, reaching 666 at n = 10,000. The breakdown per request at 10,000 doctors:

| Step | ms | Term in the cost formula |
|---|---:|---|
| Hash Table lookups of all c candidates | 3.67 | O(c) |
| Sort the candidates | 1.62 | O(c log c) |
| Dijkstra (V = 15) | 0.22 | constant here |
| Trie, heap, interval checks | under 0.11 each | O(m), O(log R), O(log B) |

This matches the formula: V and E are fixed by the map, so only the c terms grow with the number of doctors. The real bottleneck is fetching and sorting every candidate in the specialty, even though usually the first or second one is free (see section 6).

![Matching steps](../benchmarks/plots/matching_steps.svg)

### 4.8 Memory: same O(n), larger constant

| Structure (n = 10,000) | Ours (bytes/item) | Naive (bytes/item) |
|---|---:|---:|
| Hash Table vs list of pairs | 109 | 73 |
| Trie vs list of (name, license) | 232 | 130 |
| Min-Heap vs list | 8 | 8 |
| Interval Tree vs list | 183 | 136 |

Every structure is linear in space, as predicted, but costs 1.3–1.8× the memory of a plain list:
- **Hash Table:** chain nodes, plus empty buckets (the load factor stays between 0.375 and 0.75, so many buckets are empty).
- **Trie:** each node is a Python object with a dict of children and a set of licenses.
- **Interval Tree:** each node also stores `max_end`, `height` and two links.
- **Min-Heap:** costs nothing extra, because it is an array.

That extra memory is the price of the speed-ups in 4.1–4.6.

### 4.9 Differences between runs
The laptop's timer is noisy. In the run in `results.md`, two points are out of line:
- The heap at n = 5,000 (A3) took as long as at n = 10,000.
- The tree at n = 5,000 (A4) took 6.2 ms, between neighbours of 1.4 and 2.0 ms.

An earlier run on the same machine gave 29 ms and 1.7 ms for those points, in line with their neighbours. Single points move with background load and CPU frequency changes. The fitted slopes changed by at most about 0.2 between runs, which is why the conclusions above use slopes rather than single points.

## 5. Test results

**203 tests, 203 passed, 0 failed** (`pytest`, Python 3.14.3, about 5 seconds).
The full output is in [test_results.txt](test_results.txt). To reproduce it, run `python -m pytest -v` from the project root.

All tests use the project's real structures. The shared fixtures in `tests/conftest.py` build the real `HashTable`, `Trie`, graph, heap, `IntervalTree` and `DoublyLinkedList`, and the graph is reloaded from `data/towns.json` for every test.

### Tests per component

| Component | File | Tests | Main edge cases covered |
|---|---|---:|---|
| Hash Table | `test_hash_table.py` | 8 | Empty table, missing key, forced collisions in one bucket, rehash keeps every entry, duplicate license rejected, update in place, invalid capacity, `stats()` chain lengths |
| Weighted Graph + Dijkstra | `test_graph.py` | 38 | Duplicate/invalid towns, self-loops, invalid distances, undirected roads, road update and removal, unreachable towns (∞), zero-weight edges, symmetry; Dijkstra cross-checked against Floyd–Warshall on random graphs |
| Min-Heap | `test_min_heap.py` | 18 | Empty heap, single item, equal urgency served first-come-first-served, full tie broken by request ID, Emergency jumps ahead, random inserts come out sorted, invalid urgency; `build_heap` on empty/duplicate/request data |
| Trie | `test_trie.py` | 10 | Empty trie, shared prefixes, two doctors with the same name, deleting one of them, delete keeps shared prefixes, missing word, empty prefix, no match |
| Interval Tree | `test_interval_tree.py` | 48 | Back-to-back bookings do not conflict, partial/containing/identical overlaps, all four AVL rotations, `max_end` after rotations and deletes, next free slot across chains and gaps, cancel then rebook, double cancel, height ≤ 1.44·log₂(n+2) after 10,000 random inserts and deletes |
| Doubly Linked List | `test_linked_list.py` | 5 | Empty list, invalid capacity, capacity 1, oldest entry evicted when full, newest-first order |
| Data loading | `test_data_loader.py` | 5 | Valid files, duplicate licenses, invalid fields, malformed JSON, missing file |
| Matching engine | `test_matching.py` | 22 | Empty queue, Emergency before Routine, no doctor with the specialty, unreachable doctor, unknown request town, unverified doctor never booked, nearest busy so next booked, tie-break distance → rating → license, all busy so a free slot is suggested (no booking made), fee = rate × hours, cancellation, rating; search by name, first name, surname or specialty; profile update re-indexes the tries; identical priorities and mixed int/str IDs do not crash |
| CLI | `test_cli.py` | 6 | Every menu option with scripted input, invalid menu choice, bad numbers and bad stars show an error instead of crashing, readable activity log |
| Integration | `test_integration.py` | 2 | All 50 sample requests and 300 requests over 1,000 generated doctors: served in priority order, only verified doctors with the right specialty, correct fees, **no doctor double-booked** |
| Naive baselines | `test_naive.py` | 20 | Each naive version tested, and cross-checked: naive and real structures give **identical answers** on generated data (registry, prefix search, queue, schedule) |
| Data generator and fixtures | `test_generate.py` | 18 | Unique licenses at 0 to 5,000 doctors, same seed gives the same data, every generated town reachable, output passes the loader |
| Benchmarks | `test_benchmark.py` | 3 | Whole runner works on tiny inputs and writes the report and charts; log–log slope helper; memory helper |

### What the tests found during development

- **The matching tests could not run on `main`.** Their fixtures lived in `tests/conftest.py`, which had been removed by a revert. The fixtures were restored.
- **A request from an unknown town crashed the engine.** `dijkstra` raises for a town that is not in the graph. The engine now returns an unmatched result with a reason.
- **Two requests with identical priority crashed the heap.** With equal (urgency, arrival_time, request_id), Python compared the `Request` objects and raised `TypeError`. A mix of integer and string IDs crashed too. Heap entries now carry an insertion sequence number, and the ID is stored as a string.
- **Search by first name did not work.** Only the full name ("Dr. Abebe Kebede") was in the trie, so "Abe" found nothing. Each part of the name is now indexed as well.
- **A benchmark under-reported memory.** CPython reuses freed tuples without a new allocation, so `tracemalloc` missed them. The helper now empties those free lists before measuring. A test guards this.

### Not covered

- Test coverage was not measured. `pytest-cov` is not installed; `pip install pytest-cov` and `pytest --cov=hakimlink` would add it.
- Interactive terminal behaviour (Ctrl+C) is only checked by hand.

## 6. Bottlenecks and feasible improvements

| Bottleneck (measured) | Improvement | Expected effect |
|---|---|---|
| Matching fetches and sorts all c candidates (4.7) | Index doctors by (specialty, town) in the Hash Table; visit towns in Dijkstra order and stop at the first free doctor | O(c log c) becomes about O(V log V + doctors in the nearest towns) |
| Dijkstra runs again on every request | Cache the result per source town (15 towns); clear the cache when a road changes | The Dijkstra step becomes O(1) after the first request from each town |
| Trie prefix search slow for large k (4.4) | Store the whole word at the end node, walk the tree iteratively, return the result sets without copying them, and stop after the first page of results (e.g. 20) | Removes most of the per-node constant; the menu only shows one page anyway |
| `next_free_slot` is O(n log n) on a fully booked day (4.5) | Store the largest gap in each subtree (like `max_end`), or find the first gap in one in-order walk | O(log n), or O(n) |
| Memory 1.3–1.8× a plain list (4.8) | `__slots__` on node classes (measured −22% for the Interval Tree) | Less memory for every node-based structure |
| `graph.py` keeps one global graph | Turn it into a class | Several networks at once; tests no longer share state |
| Prototype limits | Simulated license check, approximate distances, no saving: bookings are lost on exit | Save the engine state to JSON on exit |

## 7. Who presents what (8–10 minutes)

| Time | Content | Presenter |
|---|---|---|
| 0:00–0:45 | Problem and architecture (CLI → engine → six structures) | Solomon |
| 0:45–3:00 | Live demo, using the script in section 1 | Zufan; Solomon explains the matching |
| 3:00–5:30 | Big-O of each structure, about 25 s each (section 2) | Kedist, Lawgaw, Natnael, Semira, Simretemedhn, Zufan |
| 5:30–7:30 | Measured results, comparison with theory and test results (sections 4–5) | Yostina, with each owner answering questions about their chart |
| 7:30–8:30 | Bottlenecks and improvements (section 6) | Lawgaw / Simretemedhn |
| 8:30–10:00 | Questions | Everyone |
