# HakimLink

A freelance doctor marketplace for Ethiopia, built with data structures implemented from scratch.
Course project for CoSc 2092 Data Structures and Algorithms, Addis Ababa University (Section Two).

> **Status (Phase 2):** Hash Table, Weighted Graph + Dijkstra, Min-Heap, Trie and Interval Tree are merged into `main`.
> Matching engine (PR #2) and Linked List / Data Loader / CLI (PR #5) are in review. 64 tests pass on `main`.

## Layout

| Path | Component | Owner | Status |
|---|---|---|---|
| `hakimlink/structures/hash_table.py` | Hash Table, doctor registry | Kedist Eyasu | ✅ merged |
| `hakimlink/structures/graph.py` | Weighted Graph + Dijkstra | Lawgaw Sefineh | ✅ merged (tests missing) |
| `hakimlink/structures/min_heap.py` | Min-Heap priority queue | Natnael Endale | ✅ merged |
| `hakimlink/structures/trie.py` | Trie prefix search | Semira Bereka | ✅ merged |
| `hakimlink/structures/interval_tree.py` | AVL Interval Tree schedules | Simretemedhn Sisay | ✅ merged |
| `hakimlink/models.py`, `hakimlink/matching.py` | Doctor/Request models, matching engine | Solomon Tsega | 🔄 PR #2, changes requested |
| `hakimlink/naive.py`, `data/generate.py`, `tests/conftest.py`, `benchmarks/` | Naive baselines, test data, benchmarks | Yostina Abera | ✅ done (branch `feature/yostina-baselines-benchmarks`) |
| `hakimlink/structures/linked_list.py`, `hakimlink/data_loader.py`, `hakimlink/cli.py` | Activity log, JSON loading, CLI | Zufan Fekadie | 🔄 PR #5, changes requested |
| `data/` | Sample doctors (100), towns (15), requests (50) | — | ✅ done |

## Run

```bash
pip install -r requirements.txt
python main.py      # CLI (not yet connected)
pytest              # run all tests
```

## API Reference (what is actually on `main`)

**Use these exact calls. Don't write wrappers or fallbacks for APIs we don't have.**
If you need something that doesn't exist, add it to the owner's module in a PR. Don't copy it into your own file.

Times everywhere are **numbers in hours** (e.g. `14` = 14:00, `14.5` = 14:30). Not `datetime`.

### Hash Table: class
```python
from hakimlink.structures.hash_table import HashTable

table = HashTable()
table.put(key, value)        # insert or overwrite
table.register(key, value)   # insert only if new -> False if key already exists (use for licenses)
table.get(key)               # value, or None if missing
table.remove(key)            # True / False
table.contains(key)          # True / False
len(table)
```

### Weighted Graph: module of functions (one shared graph)
```python
from hakimlink.structures import graph

graph.load_graph("data/towns.json")   # format: {"towns": [...], "roads": [{"from", "to", "km"}]}
graph.add_town(town)
graph.add_road(a, b, km)
graph.remove_road(a, b)
graph.neighbors(town)                 # [(town, km), ...]
graph.dijkstra(source)                # {town: km}; unreachable = float("inf"); unknown source -> ValueError
```

### Min-Heap: module of functions over a plain list
```python
from hakimlink.structures import min_heap

heap = min_heap.create_heap()                  # []
min_heap.insert(heap, item)
min_heap.extract_min(heap)                     # IndexError if empty
min_heap.peek(heap)                            # IndexError if empty
min_heap.is_empty(heap)
min_heap.request_priority(urgency, arrival_time, request_id)   # -> (urgency, arrival_time, request_id)
```
⚠️ `heap` is a plain Python list. **Never call `heap.pop()`.** That removes the *last* item, not the minimum.
Request entries in the heap: `(*min_heap.request_priority(u, t, id), request)`, so the request object is the last element.

### Trie: class
```python
from hakimlink.structures.trie import Trie

trie = Trie()                  # case-insensitive
trie.insert(word, license)
trie.search_exact(word)        # set of licenses (empty set if none)
trie.search_prefix(prefix)     # {word: set_of_licenses}
trie.delete(word, license)
```

### Interval Tree: class (one per doctor)
```python
from hakimlink.structures.interval_tree import IntervalTree

schedule = IntervalTree()               # half-open [start, end): 14–15 and 15–16 do NOT overlap
schedule.insert(start, end)
schedule.delete(start, end)
schedule.overlaps(start, end)           # bool
schedule.all_overlaps(start, end)       # [(start, end), ...]
schedule.next_free_slot(after, duration)   # ⚠️ second argument is a DURATION, not an end time
schedule.in_order()                     # sorted [(start, end), ...]
```

### Doubly Linked List: class (PR #5)
```python
from hakimlink.structures.linked_list import DoublyLinkedList

log = DoublyLinkedList(capacity=100)   # create ONCE and share it between the engine and the CLI
log.add_head(event)                    # evicts the oldest event when over capacity
log.remove_tail()
list(log)                              # newest first
```

## Weighted Graph and Dijkstra's Shortest Path

The graph module stores Ethiopian towns as vertices and roads as weighted edges (km).
HakimLink uses it to find the road distance from a requester's town to every doctor's town.

- **Storage:** adjacency list kept in our own `HashTable`, e.g. `"Mekelle": [("Adigrat", 115), ("Axum", 100)]`.
- **Dijkstra:** uses our own Min-Heap to pick the town with the smallest tentative distance. Complexity is O((V + E) log V).
- **Data:** `data/towns.json` has 15 towns. Distances are approximate sample values for the prototype, not verified road measurements, and there is no live traffic.
- **Tests to add** (`tests/test_graph.py` is still empty): town to itself = 0, unreachable town = ∞, single-town graph, correct path when several routes exist, unknown source town, add/remove road.

## Phase 2: Task Assignments

**Goal:** working implementations of the core data structures, each with unit tests.
No UI is needed at this stage.

**Rules for everyone**
- Work on your own branch (`feature/<component>`) and open a PR into `main`.
- **Reuse existing code.** Import from the modules above. Don't re-implement or duplicate a structure, a loader or a validation that already exists.
- Code against the **real** API in the reference above, not a guessed one. If an import or call fails, fix the call; don't add a fallback.
- Write your own unit tests in `tests/test_<component>.py`. Cover empty structures, duplicate keys and boundary conditions.
- Use only the structures we wrote ourselves. No `heapq`, `collections` or third-party DS libraries. Plain Python lists are allowed where the proposal uses them, e.g. the heap array.
- Set your real name in git (`git config user.name "..."`). Individual contributions are graded.
- Write 3–5 lines for the progress report: what you finished, your test results, and any problems.

### Kedist Eyasu: Hash Table ✅
File: `hakimlink/structures/hash_table.py`
- [x] `HashTable` with separate chaining and our own string hash function
- [x] `put`, `get`, `remove`, `contains`, `register`, `__len__`
- [x] Double the table and rehash when load factor > 0.75
- [x] Reject duplicate license numbers (`register`)
- [x] Tests (7)

### Lawgaw Sefineh: Weighted Graph + Dijkstra ✅ (tests remaining)
File: `hakimlink/structures/graph.py`, `data/towns.json`
- [x] Adjacency list stored in our own `HashTable`
- [x] `add_town`, `add_road`, `remove_road`, `neighbors`, `load_graph`
- [x] `dijkstra(source)` using our Min-Heap
- [x] `data/towns.json` with 15 Ethiopian towns
- [ ] **Tests in `tests/test_graph.py`** (see the list in the graph section above)

### Natnael Endale: Min-Heap Priority Queue ✅
File: `hakimlink/structures/min_heap.py`
- [x] Array-based heap as functions: `create_heap`, `insert`, `extract_min`, `peek`, `is_empty`
- [x] `sift_up` / `sift_down`; works with any comparable key (used by Dijkstra)
- [x] `request_priority(urgency, arrival_time, request_id)`: Emergency=0, Urgent=1, Routine=2
- [x] Tests (10)

### Semira Bereka: Trie ✅
File: `hakimlink/structures/trie.py`
- [x] `insert`, `search_exact`, `search_prefix`, `delete`
- [x] Case-insensitive; one word can hold several license numbers
- [x] Remove empty nodes after a delete
- [x] Tests (9)

### Simretemedhn Sisay: Interval Tree (AVL) ✅
File: `hakimlink/structures/interval_tree.py`
- [x] AVL node with `start, end, max_end, height, left, right`; half-open `[start, end)`
- [x] `insert`, `delete` with rotations that keep `max_end` correct
- [x] `overlaps`, `all_overlaps`, `next_free_slot(after, duration)`, `in_order`
- [x] Tests (38)

### Solomon Tsega: Models + Matching Engine 🔄 PR #2
Files: `hakimlink/models.py` (new), `hakimlink/matching.py`
- [x] First version of `process_next_request()` flow
- [ ] Call the real APIs directly: `min_heap.extract_min(heap)` (not `heap.pop()`), `trie.search_exact`, `HashTable.get`, `graph.dijkstra`; remove the `getattr` fallbacks
- [ ] Unpack heap entries `(urgency, arrival_time, request_id, request)`
- [ ] `next_free_slot(start, end - start)`: the second argument is the duration
- [ ] Fee = `rate * (end - start)` (times are hours)
- [ ] `Doctor` and `Request` classes in `models.py`; `submit_request(req)`; `rate_doctor(license, stars)`
- [ ] Tests in `tests/test_matching.py`: no doctors with that specialty, unreachable town, nearest doctor busy so the next one is booked, tie-breaking, everyone busy so a free slot is suggested, empty queue
- [ ] Remove `doc/Project Proposal.pdf` from the PR

### Yostina Abera: Naive Baselines, Test Data & Test Infrastructure ✅ (review remaining)
Files: `hakimlink/naive.py`, `data/generate.py`, `tests/conftest.py`, `benchmarks/benchmark.py`, `tests/test_naive.py`, `tests/test_generate.py`, `tests/test_benchmark.py`
- [x] Naive versions with the same method names as the real structures: `NaiveRegistry`, `NaivePrefixSearch`, `NaiveQueue`, `NaiveSchedule`
- [x] Cross-check tests: naive and real structures must give identical answers on generated data
- [x] Data generator for any size with a fixed seed; output passes `data_loader`; filled `data/doctors.json` (100) and `data/requests.json` (50)
- [x] Shared pytest fixtures in `conftest.py` that build the **real** structures: `sample_doctors`, `registry`, `name_trie`, `specialty_trie`, `town_graph`, `request_heap`, `busy_schedule`, `activity_log`, `make_doctors`, `make_requests`
- [x] Benchmark for 100 / 500 / 1,000 / 5,000 doctors; results in `benchmarks/results.md`
- [ ] Review everyone's tests for missing edge cases; put together the test results for the progress report

```bash
python data/generate.py --doctors 500 --requests 200        # regenerate sample data (seeded)
python -m benchmarks.benchmark --markdown benchmarks/results.md
```

### Zufan Fekadie: Doubly Linked List + Data Loading + CLI Skeleton 🔄 PR #5
Files: `hakimlink/structures/linked_list.py`, `hakimlink/data_loader.py`, `hakimlink/cli.py`
- [x] Bounded `DoublyLinkedList(capacity)`: `add_head`, `remove_tail`, newest-first iteration, `__len__`, with tests
- [x] `load_doctors`, `load_requests` with validation, with tests
- [x] Basic menu loop in `cli.py`
- [ ] `load_towns`: accept only the `{"towns", "roads"}` format and reuse `graph.load_graph` instead of a second loader
- [ ] `load_doctors`: reject duplicate licenses using `HashTable.register`
- [ ] Activity log: create once, share with the engine, record only bookings and cancellations (not menu clicks)
- [ ] Re-commit with your real git name (commits currently show "Your Name")

### Presentation (8–10 min, live demo)
Suggested presenters (2–4), one per technical area:
1. **Natnael:** Min-Heap triage demo
2. **Semira:** Trie prefix search demo
3. **Simretemedhn:** Interval Tree conflict detection demo
4. **Yostina:** unit tests run plus progress review (done / challenges / remaining)

The instructor may ask anyone about any part, so every member should be able to explain their own component and its complexity.
