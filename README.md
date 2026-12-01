# HakimLink

A freelance doctor marketplace for Ethiopia, built with data structures implemented from scratch.
Course project for CoSc 2092 Data Structures and Algorithms, Addis Ababa University (Section Two).

> **Status:** placeholder scaffold. Nothing is implemented yet.

## Layout

| Path | Component | Owner |
|---|---|---|
| `hakimlink/structures/hash_table.py` | Hash Table, doctor registry | Kedist Eyasu |
| `hakimlink/structures/graph.py` | Weighted Graph + Dijkstra | Lawgaw Sefineh |
| `hakimlink/structures/min_heap.py` | Min-Heap priority queue | Natnael Endale |
| `hakimlink/structures/trie.py` | Trie prefix search | Semira Bereka |
| `hakimlink/structures/interval_tree.py` | AVL Interval Tree schedules | Simretemedhn Sisay |
| `hakimlink/matching.py` | Matching engine | Solomon Tsega |
| `tests/`, `benchmarks/` | Tests and performance experiments | Yostina Abera |
| `hakimlink/cli.py`, `hakimlink/data_loader.py`, `hakimlink/structures/linked_list.py` | CLI, JSON loading, activity log | Zufan Fekadie |
| `data/` | Sample doctors, towns (15+), requests | — |

## Run

```bash
pip install -r requirements.txt
python main.py      # CLI (not yet implemented)
pytest              # tests (not yet implemented)
```

## Phase 2: Task Assignments

**Goal:** working implementations of the core data structures, each with unit tests.
No UI is needed at this stage.

**Rules for everyone**
- Work on your own branch (`feature/<component>`) and open a PR into `main`.
- Write your own unit tests in `tests/test_<component>.py`. Cover empty structures, duplicate keys and boundary conditions.
- Use only the structures we wrote ourselves. No `heapq`, `collections` or third-party DS libraries. Plain Python lists are allowed where the proposal uses them, e.g. the heap array.
- Keep the method names below so the integration work can rely on them.
- Write 3–5 lines for the progress report: what you finished, your test results, and any problems.

### Kedist Eyasu: Hash Table
File: `hakimlink/structures/hash_table.py`
- [ ] `HashTable` with separate chaining and our own string hash function
- [ ] `put(key, value)`, `get(key)`, `remove(key)`, `contains(key)`, `__len__`
- [ ] Double the table and rehash when load factor > 0.75
- [ ] Reject duplicate license numbers when registering a doctor
- [ ] Tests: empty table, missing key, forced collisions (small capacity), rehash keeps all entries, duplicate key, update existing key

### Lawgaw Sefineh: Weighted Graph + Dijkstra
File: `hakimlink/structures/graph.py`, `data/towns.json`
- [ ] `TownGraph` (adjacency list stored in our own `HashTable`)
- [ ] `add_town(town)`, `add_road(a, b, km)`, `remove_road(a, b)`, `neighbors(town)`
- [ ] `dijkstra(source)` that returns distances to every town, using our `MinHeap`
- [ ] Fill `data/towns.json` with at least 15 Ethiopian towns and approximate road distances
- [ ] Tests: source to itself = 0, unreachable town = infinity, single-town graph, a known shortest path, unknown town

### Natnael Endale: Min-Heap Priority Queue
File: `hakimlink/structures/min_heap.py`
- [ ] Array-based `MinHeap`: `insert(item)`, `extract_min()`, `peek()`, `is_empty()`, `__len__`
- [ ] `sift_up` / `sift_down`; works with any comparable key (Dijkstra needs this)
- [ ] Request priority `(urgency, arrival_time, request_id)`: Emergency=0, Urgent=1, Routine=2
- [ ] Tests: extract/peek on empty heap, single element, equal urgency served first-in-first-out, Emergency jumps ahead of Routine, random inserts come out sorted

### Semira Bereka: Trie
File: `hakimlink/structures/trie.py`
- [ ] `Trie` with `insert(word, license)`, `search_exact(word)`, `search_prefix(prefix)`, `delete(word, license)`
- [ ] Case-insensitive; one word can hold several license numbers
- [ ] Remove empty nodes after a delete
- [ ] Tests: empty trie, empty prefix, no match, shared prefixes ("Card" / "Cardiology"), two doctors with the same name, delete then search, deleting a word that doesn't exist

### Simretemedhn Sisay: Interval Tree (AVL)
File: `hakimlink/structures/interval_tree.py`
- [ ] `IntervalTree` node: `start, end, max_end, height, left, right`; half-open `[start, end)`
- [ ] `insert(start, end)`, `delete(start, end)` with AVL rotations that keep `max_end` correct
- [ ] `overlaps(start, end)` → bool, `all_overlaps(start, end)` → list, `next_free_slot(after, duration)`
- [ ] Tests: back-to-back bookings (14:00–15:00 then 15:00–16:00) don't conflict, partial and full overlap, delete then rebook, tree stays balanced after sorted inserts, empty schedule

### Solomon Tsega: Models + Matching Engine
Files: `hakimlink/models.py` (new), `hakimlink/matching.py`
- [ ] `Doctor` and `Request` classes (fields as in proposal §4.2; doctor holds `schedule`, `verified`, ratings)
- [ ] `MatchingEngine.submit_request(req)` and `process_next_request()` following proposal §5.2
- [ ] Ranking: road distance, then higher rating, then license number
- [ ] `rate_doctor(license, stars)` updates the average rating
- [ ] Tests: no doctors with that specialty, unreachable town, nearest doctor busy so the next one is booked, tie-breaking, everyone busy so the engine suggests a free slot
- [ ] Integrate other members' modules as they merge

### Yostina Abera: Naive Baselines, Test Data & Test Infrastructure
Files: `hakimlink/naive.py` (new), `data/generate.py` (new), `tests/conftest.py` (new), `benchmarks/benchmark.py`
- [ ] Naive versions to compare against: linear-search registry, list-scan prefix search, unsorted-list queue, list-based conflict check
- [ ] Data generator for 100 / 500 / 1,000 / 5,000 sample doctors (Ethiopian names, specialties, towns)
- [ ] Shared pytest fixtures in `conftest.py` (sample doctors, small graph, sample requests)
- [ ] Benchmark script outline that times our structures against the naive versions
- [ ] Review everyone's tests for missing edge cases; put together the test results for the progress report

### Zufan Fekadie: Doubly Linked List + Data Loading + CLI Skeleton
Files: `hakimlink/structures/linked_list.py`, `hakimlink/data_loader.py`, `hakimlink/cli.py`
- [ ] Bounded `DoublyLinkedList(capacity)`: `add_head(event)`, `remove_tail()`, iterate newest first, `__len__`
- [ ] Remove the oldest event automatically when over capacity
- [ ] `load_doctors`, `load_towns`, `load_requests` from JSON, with input validation (urgency 0–2, start < end, rate > 0, ...)
- [ ] Basic menu loop in `cli.py` (options only; connect it to the engine once the engine is merged)
- [ ] Tests: empty list, capacity 1, eviction order, iteration order, bad JSON / invalid records rejected

### Presentation (8–10 min, live demo)
Suggested presenters (2–4), one per technical area:
1. **Natnael:** Min-Heap triage demo
2. **Semira:** Trie prefix search demo
3. **Simretemedhn:** Interval Tree conflict detection demo
4. **Yostina:** unit tests run plus progress review (done / challenges / remaining)

The instructor may ask anyone about any part, so every member should be able to explain their own component and its complexity.
