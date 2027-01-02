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

343 tests pass (`pytest`), including end-to-end matching runs on the sample data and on 1,000 generated doctors. Test results and the performance analysis are in [doc/phase3_report.md](doc/phase3_report.md).

## Getting started

Requires Python 3.

```bash
git clone https://github.com/BytePhilosopher/HakimLink.git
cd HakimLink
pip install -r requirements.txt   # pytest and Flask
pytest                      # run the test suite
python main.py --web        # web app: open http://127.0.0.1:5000
python main.py              # command-line app
python main.py --reset      # put doctors and requests back to the sample data (accounts kept)
python data/generate.py --doctors 500 --requests 200   # regenerate sample data (seeded)
python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots
python -m benchmarks.benchmark --quick                 # fast smoke run of every experiment
```

Run commands from the project root. In the command-line app, press `0`, Ctrl+C or Ctrl+D to exit.

**Saved data.** The first start builds the state from the sample files (`data/doctors.json`, `data/towns.json`, `data/requests.json`). After that, every change is written to `data/state.json`: each request with its status and match result, every doctor with their bookings and ratings, and the activity log. A restart carries on where you left off, and the web and command-line apps share the same file, so a request made in one shows up in the other. Accounts are in `data/users.json`. `python main.py --reset`, or **Reset demo data** on the admin dashboard, returns doctors and requests to the sample data. `state.json` is runtime data and is not committed.

**Web app** (`python main.py --web`). It is kept simple for people with no technical background: short plain words, no explanations to read, every specialty explained in everyday language (Cardiology: heart and blood pressure), times in am/pm. Users get a home page with a big **Request a doctor** button, their requests in progress and the kinds of doctor; a four-step request form (kind of doctor, how urgent, where and when, then check and send) that shows the number of doctors, the closest one and the price range before anything is sent; and *My requests*, where each request has a progress tracker (sent, finding a doctor, doctor booked), the doctor and cost once booked, star ratings and cancelling. The page refreshes by itself every 10 seconds. Doctors sign up with their license, wait for an admin to verify it, then see their visits (patient, phone, time, fee) and press **Mark as visited** afterwards; patients can rate a doctor only after that. They can also browse doctors as cards. Admins get a dashboard with the waiting line (most urgent first), **Match next request** and **Match everyone waiting** buttons, recent activity, all requests filtered by status, **doctor sign-up verification** (doctors register themselves; an admin approves after checking the license with the Ministry of Health, or rejects with a reason), doctor editing and removal, booking cancellation, the activity log and the account list. Forms show each error next to its field and keep what was typed. Every change is sent with a CSRF token, and logins lock for a minute after five failures.

The web front end is a React app styled with Tailwind CSS (`frontend/`), talking to a JSON API in Flask (`hakimlink/web/`). The built app is committed in `hakimlink/web/dist/`, so `python main.py --web` works without Node. To change the front end you need Node 20 or later:

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 with live reload; run `python main.py --web` alongside it for the API
npm run build    # rebuild hakimlink/web/dist/ before committing
```

**Command-line app** (`python main.py`). It opens on a start screen: **Log in**, **Create an account** or **Exit**.

**Accounts.** Sign-up creates a **Patient**, **Clinic** or **Health Center** account with a username, name, home town, Ethiopian mobile number and password. The account type is used as the requester of every request, so it is never asked again. Accounts are saved in `data/users.json` as salted PBKDF2 password hashes, never as plain text. Admin accounts cannot be created by sign-up: the default admin is `admin` / `hakimlink2026`, and `python -m hakimlink.auth create-admin USERNAME` adds an admin or changes an admin's password.

**User menu:** 1) Find a doctor (browse a specialty nearest-first by road from your town, search by name, or look up a license), 2) Request a doctor (a summary with the number of doctors, the nearest distance and the fee range is shown before you confirm), 3) My requests (waiting with queue position, booked with doctor, distance and fee, not matched with a suggested time, withdrawn or cancelled), 4) Cancel a request, 5) Rate a doctor (once per booking of yours), 6) My account (change password, town or phone).

**Admin menu:** 1) Review doctor sign-ups (doctors register themselves in the web app), 2) Remove a doctor, 3) Update a doctor, 4) Find a doctor, 5) Process the next request, 6) Request queue, 7) Doctor profile and schedule, 8) Cancel a booking, 9) Activity log, 10) User accounts.

**Input.** Answers are lowercased and trimmed before they are checked, so case never matters, except in passwords, which are case-sensitive. A bad answer says what is wrong and asks again; `cancel` at any question returns to the menu. Lists accept a number, a name, or the first letters of a name (`hawa` for Hawassa). Rules:

| Input | Rule |
|---|---|
| Username | 3-20 characters, starts with a letter, then letters, digits or `_`; reserved names such as `admin` are refused |
| Password | 8-64 characters, a letter and a digit, no spaces, not containing the username, not a common password; typed twice |
| Phone | Ethiopian mobile: `0911223344`, `0711223344` or `+251911223344` |
| Time | `9`, `9:30`, `14:00`, `2pm`, `2:30pm`; 15-minute steps; a request lasts 30 minutes to 12 hours |
| License | `MOH-2019-04517` (year 1950 to this year) |
| Hourly rate | whole ETB from 100 to 10,000 |
| Stars | whole number 1-5 |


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
  auth.py              Accounts and roles: HashTable of usernames, salted password hashes
  validation.py        Input parsers (times, phone, license, names, passwords, list choices)
  cli.py               Command-line app: start screen, sign-up/login, user and admin menus
  storage.py           Saves and loads the whole state as data/state.json
  web/                 Flask JSON API (__init__.py) and the built React app (dist/)
frontend/              React + Tailwind CSS source for the web app (Vite); src/pages, src/components
data/                  Sample towns (15), doctors (100), requests (50), users.json (accounts), state.json (saved state, created on first run); generate.py makes more
tests/                 Unit tests, one file per component; shared fixtures in conftest.py
benchmarks/            benchmark.py runs every experiment; bench_<component>.py per owner;
                       results.md and plots/ hold the latest results
doc/                   Phase 3 report (single report: tests + complexity + performance), test output, task list, matching presentation notes
main.py                Entry point: CLI by default, --web for the web app, --reset
```

## How it works

When a request is processed, the matching engine:

1. Takes the most urgent request from the **Min-Heap** (Emergency, then Urgent, then Routine).
2. Finds doctors with the requested specialty in the **Trie**.
3. Loads their profiles from the **Hash Table**.
4. Ranks them by road distance using **Dijkstra** on the engine's **Weighted Graph**.
5. Books the nearest doctor whose **Interval Tree** shows no conflict, or suggests the next free slot; bookings include the shortest road route.
6. Records the booking in the **Doubly Linked List** activity log.

## API reference

Times are numbers in hours (`14.5` = 14:30).

```python
from hakimlink.structures.hash_table import HashTable
table = HashTable()
table.put(key, value); table.get(key); table.remove(key); table.contains(key); table.items()
table.register(key, value)          # False if the key already exists

from hakimlink.structures.graph import Graph
road_graph = Graph()
road_graph.load("data/towns.json")   # {"towns": [...], "roads": [{"from", "to", "km"}]}
road_graph.add_town(town); road_graph.add_road(a, b, km); road_graph.remove_road(a, b)
road_graph.neighbors(town)           # [(town, km), ...]
road_graph.dijkstra(source)           # {town: km}; unreachable = float("inf")
road_graph.shortest_path(a, b)        # (km, [towns]); (inf, []) if unreachable
road_graph.clear()                    # remove towns, roads and cached paths

from hakimlink.structures import min_heap
heap = min_heap.create_heap()
min_heap.insert(heap, item); min_heap.extract_min(heap); min_heap.peek(heap)
min_heap.build_heap(items)          # new heap from a list in O(n)
min_heap.request_priority(urgency, arrival_time, request_id)
# Use extract_min, never heap.pop(): pop() removes the last item, not the minimum.

from hakimlink.structures.trie import Trie
trie = Trie()                       # case-insensitive
trie.insert(word, license); trie.delete(word, license)
trie.search_exact(word)             # copied set; set() if missing
trie.search_prefix(prefix, limit=None) # word -> copied license sets; None = all
trie.search_prefix(prefix, limit=20) # at most 20 words; {} if no matches or limit <= 0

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
engine.request_info(id); engine.requests_for(username); engine.queue_position(id)
engine.withdraw_request(id, owner)        # waiting: lazy deletion from the heap; booked: frees the slot
engine.rate_request(id, stars, owner)     # once per booked request
engine.doctors_near(specialty, town)      # [(km, doctor)], nearest first
engine.specialties(); engine.all_doctors()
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

HakimLink is an academic prototype. License verification is simulated, town distances are approximate, and there is no payment integration or live traffic data. Bookings are times within a single day (no calendar dates). The web app runs on Flask's development server for local demos; it is not set up for public hosting.
