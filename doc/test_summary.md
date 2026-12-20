# HakimLink — Test Results (Phase 3)

**203 tests, 203 passed, 0 failed** (`pytest`, Python 3.14.3, about 5 seconds).
The full output is in [test_results.txt](test_results.txt). To reproduce it, run `python -m pytest -v` from the project root.

All tests use the project's real structures. The shared fixtures in `tests/conftest.py` build the real `HashTable`, `Trie`, graph, heap, `IntervalTree` and `DoublyLinkedList`, and the graph is reloaded from `data/towns.json` for every test.

## Tests per component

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

## What the tests found during development

- **The matching tests could not run on `main`.** Their fixtures lived in `tests/conftest.py`, which had been removed by a revert. The fixtures were restored.
- **A request from an unknown town crashed the engine.** `dijkstra` raises for a town that is not in the graph. The engine now returns an unmatched result with a reason.
- **Two requests with identical priority crashed the heap.** With equal (urgency, arrival_time, request_id), Python compared the `Request` objects and raised `TypeError`. A mix of integer and string IDs crashed too. Heap entries now carry an insertion sequence number, and the ID is stored as a string.
- **Search by first name did not work.** Only the full name ("Dr. Abebe Kebede") was in the trie, so "Abe" found nothing. Each part of the name is now indexed as well.
- **A benchmark under-reported memory.** CPython reuses freed tuples without a new allocation, so `tracemalloc` missed them. The helper now empties those free lists before measuring. A test guards this.

## Not covered

- Test coverage was not measured. `pytest-cov` is not installed; `pip install pytest-cov` and `pytest --cov=hakimlink` would add it.
- Interactive terminal behaviour (Ctrl+C) is only checked by hand.
