# HakimLink

HakimLink is a freelance doctor marketplace for Ethiopia, built on data structures implemented from scratch in Python. It matches patient and clinic requests to the nearest available licensed doctor, serving emergencies first.

It is the course project for **CoSc 2092 Data Structures and Algorithms**, Section Two, Department of Computer Science, Addis Ababa University.

## Project status (Phase 3)

| Component | Data structure | Status |
|---|---|---|
| Doctor registry | Hash Table (separate chaining, rehashing) | Done |
| Road network and distances | Weighted Graph + Dijkstra | Done |
| Request triage | Min-Heap priority queue | Done |
| Name and specialty search | Trie | Done |
| Doctor schedules | AVL Interval Tree | Done |
| Activity log | Doubly Linked List | Done |
| JSON loading and validation | — | Done |
| Command-line menu | — | Done (all options work) |
| Matching engine | Combines all six structures | Done |
| Naive baselines, sample-data generator, shared test fixtures | — | Done |
| Benchmarks and complexity report | — | Done ([results](benchmarks/results.md), [report](doc/phase3_report.md)) |

257 tests pass (`pytest`), including end-to-end matching runs on the sample data and on 1,000 generated doctors. Test results and the performance analysis are in [doc/phase3_report.md](doc/phase3_report.md).

## Getting started

Requires Python 3.

```bash
git clone https://github.com/BytePhilosopher/HakimLink.git
cd HakimLink
pip install -r requirements.txt
pytest                      # run the test suite
python main.py              # open the menu
python data/generate.py --doctors 500 --requests 200   # regenerate sample data (seeded)
python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots
python -m benchmarks.benchmark --quick                 # fast smoke run of every experiment
```

Run commands from the project root. The menu also opens with `python -m hakimlink.cli` or `python hakimlink/cli.py`. Press `0`, Ctrl+C or Ctrl+D to exit.

The menu loads `data/doctors.json`, `data/towns.json` and `data/requests.json` at startup and opens on a login screen:

- **User** (no password): 1) Search doctors by license number or by name/specialty prefix, 2) Submit a request, 3) View a doctor's schedule and next free slot, 4) Rate a doctor.
- **Admin** (username and password, 3 attempts): 1) Register doctor, 2) Remove doctor, 3) Update doctor, 4) Search doctors, 5) Process next request, 6) View a doctor's schedule, 7) Cancel a booking, 8) Reports (pending queue, a doctor's schedule, recent activity).

The default admin account is `admin` / `hakimlink2026`. Change its password, or add another admin, with `python -m hakimlink.auth USERNAME`. Accounts are stored in `data/admins.json` as salted PBKDF2 hashes, never as plain text.

Every prompt checks its input: a bad answer prints the reason and asks again, and typing `cancel` returns to the menu. Times are typed as `14`, `14.5` or `14:30`. New license numbers must look like `MOH-2019-04517`. Towns must be in the road network, and a request's specialty must be offered by at least one registered doctor.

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
  models.py            Doctor and Request records
  matching.py          Matching engine
  naive.py             Naive list-based baselines for benchmarks and cross-checks
  auth.py              Admin accounts: HashTable of usernames, salted password hashes
  cli.py               Login screen, user and admin menus, input validation
data/                  Sample towns (15), doctors (100), requests (50), admins.json; generate.py makes more
tests/                 Unit tests, one file per component; shared fixtures in conftest.py
benchmarks/            benchmark.py runs every experiment; bench_<component>.py per owner;
                       results.md and plots/ hold the latest results
doc/                   Phase 3 report (single report: tests + complexity + performance), test output, task list, matching presentation notes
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
graph.clear()                       # remove every town and road

from hakimlink.structures import min_heap
heap = min_heap.create_heap()
min_heap.insert(heap, item); min_heap.extract_min(heap); min_heap.peek(heap)
min_heap.build_heap(items)          # new heap from a list in O(n)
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

from hakimlink.matching import MatchingEngine
engine = MatchingEngine.from_files("data/doctors.json", "data/towns.json",
                                   "data/requests.json", activity_log=log)
engine.register_doctor(doctor)            # False if the license exists
engine.find_doctor(license)               # Doctor or None
engine.search_doctors("pedi")             # name, first name, surname or specialty prefix
engine.update_doctor(license, rate=700)   # name, specialty, town, rate, languages, verified
engine.remove_doctor(license)             # deletes from table and tries; bookings logged as cancelled
engine.submit_request(request); engine.pending_requests(); engine.next_request_id()
result = engine.process_next_request()    # MatchResult, or None if the queue is empty
engine.doctor_schedule(license); engine.next_free_slot(license, after, duration)
engine.cancel_booking(license, start, end)
engine.rate_doctor(license, stars)        # 1-5, returns the new average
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
