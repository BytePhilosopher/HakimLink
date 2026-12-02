# HakimLink

HakimLink is a freelance doctor marketplace for Ethiopia, built on data structures implemented from scratch in Python. It matches patient and clinic requests to the nearest available licensed doctor, serving emergencies first.

It is the course project for **CoSc 2092 Data Structures and Algorithms**, Section Two, Department of Computer Science, Addis Ababa University.

## Project status (Phase 2)

| Component | Data structure | Status |
|---|---|---|
| Doctor registry | Hash Table (separate chaining, rehashing) | Done |
| Road network and distances | Weighted Graph + Dijkstra | Done; tests pending |
| Request triage | Min-Heap priority queue | Done |
| Name and specialty search | Trie | Done |
| Doctor schedules | AVL Interval Tree | Done |
| Activity log | Doubly Linked List | Done |
| JSON loading and validation | — | Done |
| Command-line menu | — | Skeleton |
| Matching engine | Combines all six structures | In review (PR #2) |
| Benchmarks against naive versions | — | Planned |

74 unit tests pass on `main`.

## Getting started

Requires Python 3.

```bash
git clone https://github.com/BytePhilosopher/HakimLink.git
cd HakimLink
pip install -r requirements.txt
pytest                      # run the test suite
python main.py              # open the menu
```

Run commands from the project root. The menu also opens with `python -m hakimlink.cli` or `python hakimlink/cli.py`. Press `0`, Ctrl+C or Ctrl+D to exit.

In this version the menu's Reports option works. The other options wait for the matching engine.

## Project structure

```
hakimlink/
  structures/
    hash_table.py      Hash Table: doctor registry keyed by license number
    graph.py           Weighted Graph and Dijkstra's shortest path
    min_heap.py        Min-Heap priority queue
    trie.py            Trie for prefix search
    interval_tree.py   AVL Interval Tree for bookings
    linked_list.py     Bounded Doubly Linked List for the activity log
  data_loader.py       Loads and validates the JSON data files
  matching.py          Matching engine (in review)
  cli.py               Menu-driven command-line interface
data/                  Sample towns (15), doctors and requests
tests/                 Unit tests, one file per component
benchmarks/            Performance comparisons (planned)
main.py                Entry point: starts the CLI
```

## How it works

When a request is processed, the matching engine:

1. Takes the most urgent request from the **Min-Heap** (Emergency, then Urgent, then Routine).
2. Finds doctors with the requested specialty in the **Trie**.
3. Loads their profiles from the **Hash Table**.
4. Ranks them by road distance using **Dijkstra** on the **Weighted Graph**.
5. Books the nearest doctor whose **Interval Tree** shows no conflict, or suggests the next free slot.
6. Records the booking in the **Doubly Linked List** activity log.

## API reference

Times are numbers in hours (`14.5` = 14:30).

```python
from hakimlink.structures.hash_table import HashTable
table = HashTable()
table.put(key, value); table.get(key); table.remove(key); table.contains(key)
table.register(key, value)          # False if the key already exists

from hakimlink.structures import graph
graph.load_graph("data/towns.json") # {"towns": [...], "roads": [{"from", "to", "km"}]}
graph.add_town(town); graph.add_road(a, b, km); graph.remove_road(a, b)
graph.neighbors(town)               # [(town, km), ...]
graph.dijkstra(source)              # {town: km}; unreachable = float("inf")

from hakimlink.structures import min_heap
heap = min_heap.create_heap()
min_heap.insert(heap, item); min_heap.extract_min(heap); min_heap.peek(heap)
min_heap.request_priority(urgency, arrival_time, request_id)
# Use extract_min, never heap.pop(): pop() removes the last item, not the minimum.

from hakimlink.structures.trie import Trie
trie = Trie()                       # case-insensitive
trie.insert(word, license); trie.delete(word, license)
trie.search_exact(word)             # set of licenses
trie.search_prefix(prefix)          # {word: set_of_licenses}

from hakimlink.structures.interval_tree import IntervalTree
schedule = IntervalTree()           # half-open [start, end)
schedule.insert(start, end); schedule.delete(start, end)
schedule.overlaps(start, end); schedule.all_overlaps(start, end)
schedule.next_free_slot(after, duration)   # second argument is a duration
schedule.in_order()

from hakimlink.structures.linked_list import DoublyLinkedList
log = DoublyLinkedList(capacity=100)
log.add_head(event); log.remove_tail(); list(log)   # newest first
```

## Contributing

- Work on a branch named `feature/<component>` and open a pull request into `main`.
- Reuse the existing modules. Don't duplicate a structure, loader or validation.
- Use only the project's own data structures: no `heapq`, `collections` or third-party data-structure libraries.
- Add tests in `tests/test_<component>.py`, covering empty structures, duplicate keys and boundary cases.
- Import project modules by their full package path (`from hakimlink.structures.graph import ...`), not `from structures...`. The short form breaks `pytest`.

## Team

| Member | Component |
|---|---|
| Kedist Eyasu | Hash Table |
| Lawgaw Sefineh | Weighted Graph + Dijkstra |
| Natnael Endale | Min-Heap |
| Semira Bereka | Trie |
| Simretemedhn Sisay | Interval Tree |
| Solomon Tsega | Matching engine |
| Yostina Abera | Testing, benchmarks and naive baselines |
| Zufan Fekadie | Doubly Linked List, data loading, CLI |

Instructor: Mr. Nesredin.

## Limitations

HakimLink is an academic prototype. License verification is simulated, town distances are approximate, and there is no payment integration or live traffic data.
