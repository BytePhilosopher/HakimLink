# HakimLink

A freelance doctor marketplace for Ethiopia, built with data structures implemented from scratch.
Course project for CoSc 2092 Data Structures and Algorithms, Addis Ababa University (Section Two).

> **Status:** placeholder scaffold. Nothing is implemented yet.

## Layout

| Path | Component | Owner |
|---|---|---|
| `hakimlink/structures/hash_table.py` | Hash Table, doctor registry | Kedist Eyasu |
| `hakimlink/structures/graph.py` | Weighted Graph + Dijkstra | Lawgaw Sefineh |
<=========================================
## Weighted Graph and Dijkstra's Shortest Path
### 1. Overview
The Weighted Graph module manages Ethiopian towns and the road connections between them. Each town is represented as a vertex, while each road is represented as an edge with a distance in kilometers as its weight.
This module is used by HakimLink to calculate the shortest road distance between towns, helping the system identify suitable nearby doctors based on road distance.
### 2. Files
| File | Responsibility |
|---|---|
| `hakimlink/structures/graph.py` | Implements graph operations and Dijkstra's shortest-path algorithm |
| `data/towns.json` | Stores the initial list of towns and road connections |

### 3. Main Operations
- `add_town(town)` – Adds a new town to the graph.
- `add_road(a, b, km)` – Adds a road between two towns with its distance in kilometers.
- `remove_road(a, b)` – Removes the road connection between two towns.
- `neighbors(town)` – Returns all towns directly connected to a given town and their road distances.
- `dijkstra(source)` – Calculates the shortest distance from a source town to every other town.
### 4. Data Structures and Algorithm
**Custom HashTable:** Stores towns and their adjacency lists. Each town is associated with a list of neighboring towns and their road distances.
**Weighted Graph:** Represents towns as vertices and roads as weighted edges.
**Dijkstra's Algorithm:** Calculates the shortest road distances from a selected source town to all reachable towns.
**Custom MinHeap:** Used by Dijkstra's algorithm to efficiently select the town with the smallest tentative distance.
### 5. Data Representation
The graph uses an adjacency-list representation.
Example:
```python
"Mekelle": [
    ("Adigrat", 115),
    ("Axum", 100)
]
```
This means Mekelle has road connections to Adigrat and Axum with the specified sample distances.
### 6. Initial Data
The `towns.json` file contains at least 15 Ethiopian towns and their initial road connections.
The road distances are preliminary approximate sample values for the student prototype and should be verified before being treated as actual road measurements.
### 7. Testing
The following cases will be tested:
1. Distance from a town to itself should be zero.
2. An unreachable town should have an infinite distance.
3. A graph containing only one town should work correctly.
4. Dijkstra should return the correct shortest distance when multiple routes exist.
5. An unknown source town should be handled appropriately.
6. Adding and removing roads should update the graph correctly.
### 8. Complexity
For an adjacency-list graph using a binary MinHeap, Dijkstra's algorithm has a typical time complexity of:
\[
O((V+E)\log V)
\]
Where:
- \(V\) = Number of towns (vertices).
- \(E\) = Number of road connections (edges).
### 9. Limitations
- Road distances are approximate sample data.
- The prototype does not use live traffic information.
- The system does not calculate real-time travel duration.
- Available destinations depend on the towns and roads included in the dataset.
====================================>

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
