# HakimLink: How Every Feature Works

HakimLink matches patients, clinics and health centers in Ethiopia with the nearest free licensed doctor. Emergencies are served first. Every core feature runs on a data structure we wrote ourselves.

This document goes through the system one feature at a time. For each feature it covers:

- **How it works**: the steps and the data structures behind them.
- **Validation**: which inputs are checked, and the rule for each.
- **Edge cases**: unusual situations and what the system does in each one.

Section 3 explains searching and sorting.

---

## 1. Architecture at a glance

```
           ┌──────────── Command-line app (cli.py) ───────────┐
 people ──►│                                                   ├──► MatchingEngine (matching.py)
           └──────── Web app: React UI ──► Flask JSON API ─────┘        │
                                   (web/__init__.py)                   │
                                                                       ▼
   Hash Table · Weighted Graph + Dijkstra · Min-Heap · Trie · AVL Interval Tree · Doubly Linked List
                                                                       │
                                                                       ▼
      data/state.json (doctors, requests, bookings, log) · data/users.json (accounts) · notifications.json
```

| Data structure | File | What it stores |
|---|---|---|
| Hash Table (separate chaining, rehash above load factor 0.75) | `structures/hash_table.py` | The doctor registry keyed by license, accounts keyed by username, request status and outcomes, and the town graph's adjacency lists |
| Weighted Graph + Dijkstra | `structures/graph.py` | 15 towns and 16 roads (km). Gives the distance by road from a town to every other town |
| Min-Heap | `structures/min_heap.py` | The request queue, ordered by (urgency, arrival, id). Dijkstra also uses it |
| Trie | `structures/trie.py` | Prefix search on specialties and on doctors' names |
| AVL Interval Tree | `structures/interval_tree.py` | Each doctor's bookings: overlap checks and the next free time slot |
| Bounded Doubly Linked List | `structures/linked_list.py` | The activity log (latest 100 events) |

The command-line app and the web app share **one engine, one rule set and one state file**. A request made in one app shows up in the other.

---

## 2. Features

### 2.1 Loading the data (`data_loader.py`)

**How it works.** On the first start, the engine is built from three files:

- `towns.json` is loaded into the graph.
- `doctors.json` is checked, then every doctor is added to the Hash Table, the specialty Trie and the name Trie.
- `requests.json` is checked, then every request is pushed onto the Min-Heap.

**Validation**

| File | Rule |
|---|---|
| any | Must be valid JSON. Otherwise the error is `Invalid JSON in <file>` |
| doctors | Must be a list of objects. `license`, `name`, `specialty` and `town` must be non-empty strings. `rate` must be a number > 0. `rating`, if present, must be from 0 to 5. Licenses must be unique (checked with `HashTable.register`) |
| towns | Must be an object with `towns` (a list of non-empty strings) and `roads` (a list of objects with `from`, `to` and `km > 0`) |
| requests | Must be a list of objects. `request_id` must be a non-empty string or an integer. `specialty` and `town` must be non-empty. `urgency` must be 0, 1 or 2. `0 ≤ start < end`. `arrival_time ≥ 0`, if present |

**Edge cases**

- `True`/`False` never counts as a number, because `bool` is excluded everywhere. Without this, `urgency: true` would pass as 1.
- An error message points to the bad record by its position, e.g. `Doctor[7]: 'rate' must be > 0`.
- A road to a town that is not in the list, or a road from a town to itself, is refused by `graph.add_road`.
- A doctor whose town is not in the graph still loads. Dijkstra cannot reach that town, so the doctor is never matched.

### 2.2 Accounts: sign-up, login, password (`auth.py`, `validation.py`)

**How it works.**

- Accounts are stored in a Hash Table keyed by username, so a login is one O(1) lookup.
- Passwords are never stored. Each account keeps a random 16-byte salt and a **PBKDF2-SHA256 hash** (100,000 iterations).
- Login recomputes the hash and compares it with `hmac.compare_digest`, which takes the same time whether the hash matches or not.
- The account file is written to a temporary file, then swapped in with `os.replace`. A crash cannot leave half a file.

**Roles**

- `patient`, `clinic` and `health_center` are created by the normal sign-up.
- `doctor` is created by doctor sign-up in the web app only.
- `admin` is created only on the command line: `python -m hakimlink.auth create-admin USERNAME`.

**Validation**

| Field | Rule |
|---|---|
| Username | 3–20 characters. Starts with a letter, then letters, digits or `_`. Stored in lowercase. Reserved names (`admin`, `root`, `support`, …) cannot be used at sign-up. Must not be taken already |
| Password | 8–64 characters, at least one letter and one digit, no spaces, must not contain the username, must not be one of the 16 common passwords (`password1`, `ethiopia1`, …). Typed twice. **Case-sensitive** |
| Person name | 2–60 characters: letters, spaces and `. ' -`. At least 2 letters, and no two punctuation marks in a row. Stored in Title Case |
| Organization name | 3–80 characters: letters, digits, spaces and `. ' & -`. At least 3 letters |
| Phone | Ethiopian mobile only: `09…` (Ethio Telecom) or `07…` (Safaricom), in the form `0911223344`, `251…` or `+251…`. Spaces, dashes and brackets are ignored. Always stored as `+2519XXXXXXXX` |
| Town | Must be a town in the graph (see `pick`, §3.6) |

**Edge cases**

- **All password problems are reported together**: `password_problems()` returns the full list, not just the first problem.
- **An unknown username takes as long as a wrong password.** The system computes a hash anyway, so the timing does not reveal which usernames exist.
- **Login lockout (web):** after 5 failed attempts, that username is locked for 60 seconds and gets HTTP 429 *"Try again in N seconds"*. A successful login resets the counter.
- **Login limit (CLI):** after 3 failed attempts, the app goes back to the start screen.
- **Changing the password:** the current password must be correct, and the new password must be different from it and pass all the rules.
- **`create-admin` on an existing username:** if the user is an admin, the password is changed. If the user is not an admin, the command refuses.
- **A damaged `users.json`** (not a list, a duplicate username, an unknown role, or a missing hash) stops the app with a clear error. It is never silently overwritten.

### 2.3 Doctor sign-up and admin verification (`registration.py`, web API)

**How it works.**

1. A doctor signs up with their name, license, specialty, town, phone, hourly rate, languages and a password.
2. The account starts as **pending**. The doctor is *not* in the registry yet, so patients cannot be matched to them.
3. An admin checks the license with the Ministry of Health. Then the admin either:
   - **approves** it: the doctor is added to the registry (Hash Table + both Tries) as verified, or
   - **rejects** it with a reason. The doctor can fix the details and resend.
4. If an admin later removes an approved doctor, the account becomes **removed**.

Each decision sends the doctor a notification.

**Validation**

| Field | Rule |
|---|---|
| License | `MOH-YYYY-NNNNN`. The year must be from 1950 to this year. The serial cannot be `00000`. Spaces are removed and the license is stored in upper case. No two accounts may hold the same license |
| Doctor name | Same rules as a person's name. Any `Dr`, `Dr.` or `Doctor` the doctor types first is removed, then `Dr.` is added, so the name is always shown as `Dr. Abebe Kebede` |
| Specialty | Must be a specialty that is already offered. The admin edit form can create a new one: 3–40 characters, letters and `& / -` |
| Rate | A whole number of birr from 100 to 10,000. Commas and an `ETB` suffix are accepted |
| Languages | At least one, all chosen from the 10-language list. Stored in the list's order |
| Confirmation | The box *"the license is mine and the details are true"* must be ticked |
| Approval | The admin must tick `license_checked`. Otherwise the API returns 400 |
| Rejection reason | 10–300 characters. A full stop is added if the reason does not end with `.`, `!` or `?` |

**Edge cases**

- **Approving a license that is already in the registry** (e.g. a doctor from the sample data) updates that existing entry and links it to the account. It does not create a duplicate.
- **Approving or rejecting a sign-up that is not pending** returns 409 *"This sign-up is already approved."*
- **An unknown username** returns 404.
- **An approved doctor cannot resend their application** (409). They must ask an admin to edit their profile.
- **Doctor accounts on the CLI** see a message telling them to use the web app.
- **Reset demo data:** approved doctors who are not in the sample files go back to *pending*, with a note explaining why.

### 2.4 Requesting a doctor (submit)

**How it works.**

- The web app has a 4-step form: kind of doctor → how urgent → where and when → check and send. The CLI asks the same questions.
- Before anything is sent, a **preview** (`POST /api/requests/review`) shows how many verified doctors can reach the town, the nearest one, and the fee range (`rate × hours` for each doctor).
- On send, the engine gives the request:
  - a new ID (`REQ-00051`), skipping any ID that is already used,
  - an arrival time later than every earlier request,
  - the owner's account type as the requester.
- The engine then pushes `(urgency, arrival, id, sequence, request)` onto the **Min-Heap**.

**Validation**

| Field | Rule |
|---|---|
| Specialty | Must be one of the specialties offered |
| Town | Must be a town in the graph |
| Urgency | `0` Emergency, `1` Urgent or `2` Routine |
| Start time | `9`, `9:30`, `14:00`, `2pm` or `2:30pm`. Minutes must be `:00`, `:15`, `:30` or `:45`. With am/pm the hour must be 1–12. Otherwise the hour must be 0–23 |
| End time | Same formats. `24:00` (midnight) is also allowed. Must be after the start. The request must last **30 minutes to 12 hours** |
| Role | Only patient, clinic and health-center accounts may send requests. Admins and doctors get 403 |

**Edge cases**

- `12am` becomes 0:00 and `12pm` becomes 12:00. The code uses `hours % 12 + (12 if pm)`.
- **A visit that would end after midnight** is stopped by the web form before it is sent. The server would refuse it as well.
- **No doctor can reach the town.** The preview warns about this but still allows the request to be sent. It will come back as *not matched* with a clear reason.
- **A server error on a field** takes the web form back to the earliest step that has a problem, and shows the error under that field.
- **Emergencies skip the wait.** With automatic matching on, an emergency wakes the matcher at once instead of waiting for the next 10-second round.
- **Two requests with the same priority** never compare the `Request` objects themselves. The `sequence` counter makes every heap entry unique.

### 2.5 The matching engine (`matching.py`): the core algorithm

`process_next_request()` works in these steps:

1. **Triage.** Take the smallest entry off the Min-Heap: the most urgent request, then the earliest, then the lowest ID. Requests the owner has withdrawn are skipped as they come out (*lazy deletion*).
2. **Who can treat this?** Look up the specialty in the specialty Trie with `search_exact`. This gives a set of license numbers.
3. **How far is each doctor?** Run Dijkstra on the request's engine-owned Graph. It returns distances and caches them by source; its predecessor map reconstructs the route.
4. **Find candidates efficiently.** The engine keeps doctors grouped by normalized `(specialty, town)`, with each town's group ordered by rating then license.
5. **Visit distance tiers.** Check town groups from nearest to farthest. For each equal-distance tier, compare free doctors by **rating ↓, license ↑**. Stop at the first tier with a free doctor; do not sort all `c` specialty candidates. Distance is the primary ranking key.
6. **Book.** Ask the selected doctor's Interval Tree `overlaps(start, end)`. If free, insert the interval, compute **fee = rate × hours**, get the shortest route, and log a *booking* event.
7. **No one free?** Return *not matched*, together with the **next free slot** of the nearest verified candidate (`next_free_slot`). This is only a suggestion; nothing is booked.

**Possible outcomes**

| Result | Reason given |
|---|---|
| Booked | doctor, distance, shortest route, time, fee |
| Not matched | *No doctor matches the requested specialty.* |
| Not matched | *Unknown request town 'X'.* |
| Not matched | *No verified doctor is reachable from the request town.* |
| Not matched | *All matching doctors are booked for the requested time.* plus a suggested doctor and time |
| `None` | the queue is empty |

**Edge cases**

- **Bookings are half-open `[start, end)`.** A 14:00–15:00 booking and a 15:00–16:00 booking do **not** clash, so the same doctor can do back-to-back visits.
- **Two requests for the same doctor at the same time:** the first one processed (the higher priority) gets that doctor. The second one goes to the next-nearest free doctor.
- **The doctor is in the patient's own town:** the distance is 0 km, and the notification says *"in your town"*.
- **Equal-distance towns:** consider all doctors in that tier before selecting; rating and then license break ties. A farther doctor never beats a free doctor in a nearer tier.
- **Automatic matching** runs in a background thread every 10 seconds (`--match-every`; `0` turns it off). It *waits a little on purpose*, so that the heap order, not the order of arrival, decides who gets a scarce doctor. If one round fails, the error is logged and the thread keeps going.
- **One lock (`RLock`)** wraps every API call and every matching round, so two of them can never change the engine at the same time.

### 2.6 Tracking, cancelling and rating requests

**Statuses:** `waiting → booked → visited`. Other endings: `not matched`, `withdrawn` (cancelled while still waiting) and `cancelled` (cancelled after it was booked).

**How it works**

- *My requests* shows each request with a progress tracker, its place in the queue, the doctor and the fee. The page reloads every 10 s.
- **Cancel while waiting:** the request is marked `withdrawn` in O(1). It stays in the heap and is skipped when it reaches the top, which avoids an O(n) search of the heap.
- **Cancel after booking:** the interval is deleted from the doctor's tree, so that time is free again. The request becomes `cancelled` and the doctor is notified.
- **Mark as visited** is done by the booked doctor only: `booked → visited`. The time stays in the doctor's schedule because the doctor used it.
- **Rating:** 1–5 stars, **once per request**, and **only after the visit**. The doctor's average is updated as a running mean.

**Validation and edge cases**

| Situation | Result |
|---|---|
| Cancelling someone else's request | 404 *"No such request"*. The API does not say whether that request exists |
| Cancelling a request that is not matched, withdrawn, cancelled or visited | 409 *"only waiting or booked requests can be cancelled"* |
| Cancelling a visit that already took place (admin) | 409 *"This visit already took place"* |
| Rating while the request is still `booked` | 409 *"you can rate the doctor after the visit"* |
| Rating twice | 409 *"You already rated the doctor for request …"* |
| Stars of 0, 6, `3.5`, `abc` or `True` | Refused: stars must be a whole number from 1 to 5 |
| A doctor marking another doctor's visit | 404 *"This visit is not one of yours"* |
| Marking the same visit twice | 409 *"already marked as done"* |
| A doctor loaded with an average rating but no individual ratings | The old average is counted as one rating, so one new vote does not replace it completely |

### 2.7 Finding doctors

**Ways to search**

- by specialty, nearest first
- by name (first name, surname or full name), prefix allowed
- by exact license number

All of them are explained in §3.

**Who can see what**

- Doctors cannot browse the doctor list (403).
- A doctor can open only their own profile (403 for any other).
- Admins see doctor profiles without distances.

A profile shows the doctor's bookings and their **next free hour from 8:00**.

### 2.8 Admin tools

| Tool | How it works | Checks and edge cases |
|---|---|---|
| Dashboard | Request counts by status, the first 12 requests in the queue (in heap order), the last 8 activity events, and the number of sign-ups waiting | — |
| Matching | Done automatically by the background matcher (§2.5). The web dashboard has no match buttons. The CLI keeps *Process the next request* | Empty queue → *"The request queue is empty."* |
| Update doctor | Only the fields that actually changed are applied. The web form always keeps the doctor verified. A changed name or specialty is **re-indexed**: the old key is deleted from the Trie and the new one inserted | Every value is checked *before* anything changes, so a bad field leaves the doctor untouched. Unknown field → error. Rate must be > 0. Languages must be a list. `verified` must be a bool. Specialty keeps the existing capitalisation (`cardiology` → `Cardiology`) |
| Remove doctor | Deleted from the Hash Table and both Tries. Each of the doctor's bookings becomes a *cancellation* event, and each affected owner is notified. The doctor's account becomes *removed* | Requests still waiting are not tied to any doctor, so they stay in the queue and are matched to someone else. Past results still show the doctor's name, using a saved snapshot |
| Cancel booking (CLI only; removed from the web admin) | Deletes the exact interval `[start, end)` | `start` and `end` must be numbers (not bool). A booking that does not exist → 404. A visit that already took place → 409 |
| Requests list | Newest first, with a status filter | Unknown status → 404 |
| Activity log | Newest first, latest 100 events | Event 101 pushes out the oldest one in O(1) |
| Reset demo data | Deletes `state.json` and rebuilds from the sample files. **Accounts are kept** | Notifications are cleared. Doctors approved since then go back to pending |

### 2.9 Notifications

- A notification is sent whenever **something happens to a request that its owner did not do**: matched, not matched, cancelled by staff, visit done, doctor assigned, registration approved or rejected.
- The web app polls every 5 s, **only while the tab is visible**. A new notification pops up as a toast.

**Edge cases**

- Each user keeps at most 50 notifications. Older ones are dropped.
- A damaged `notifications.json` only loses old messages. It is reset and never stops the app.
- Notification IDs sent to *mark as read* must be a list of integers, or left out to mean "all".
- Sample-data requests have no owner, so no one is notified about them.

### 2.10 Saving state (`storage.py`)

**How it works.**

- After **every change**, the engine saves itself to `data/state.json`: doctors with their bookings and ratings, every request with its status and result, ratings per request, and the activity log.
- Saving is atomic: write to a temporary file, then `os.replace`.
- On start-up, waiting requests are pushed back onto the heap. All other requests are restored without being queued.

**Edge cases**

- `version` must be 1. Otherwise the error is *"unsupported or damaged state file"*.
- Invalid JSON, or a missing or wrong field, gives a clear `ValueError` naming the file.
- A booked or visited request with no doctor is refused as damaged.
- A request matched to a doctor who was later removed still shows that doctor, using a **read-only snapshot**.

### 2.11 Web security and error handling

- **CSRF:** every POST, PUT or DELETE must send the session's token in an `X-CSRF-Token` header. Otherwise the API returns 403 *"Your session expired"*.
  - Only `GET /api/session` creates the token. This stops two requests sent together on a first visit from overwriting each other's token.
  - The token is renewed at login and logout.
- **Session cookie:** signed, `HttpOnly`, `SameSite=Lax`.
- **Role checks** on every endpoint: 401 if not logged in, 403 for the wrong role.
- **A session whose account no longer exists** is logged out.
- **Consistent error format:**
  - `400 {"errors": {field: message}}` for invalid input. The web form shows each message next to its field and keeps what was typed.
  - `{"error": message}` for 401, 403, 404, 409 and 429.
- A request body that is not a JSON object → 400.
- An unknown `/api/...` path → JSON 404.
- **Missing front-end build** → 503 with instructions for building it.
- **The server cannot be reached** → the web app shows *"Cannot reach the HakimLink server. Is it running?"*
- **A failed background refresh** keeps the data already on screen.
- **Phone privacy:** the doctor no longer sees a patient's phone number once that visit is cancelled.

### 2.12 Command-line app rules

**Input handling**

- Every answer is lowercased, trimmed, and its spaces collapsed, so case never matters. Passwords are the exception.
- An invalid answer prints *what is wrong* and asks again. It does not crash or go back to the menu.
- Typing `cancel` at any question returns to the menu.
- Passwords are read with `getpass`, so they are not shown on screen.

**Errors and exiting**

- Any `ValueError` or `KeyError` from the engine is shown as `Error: …`, and the app returns to the menu.
- `0`, Ctrl+C or Ctrl+D (EOF) exits cleanly with *"Goodbye!"*.

**Display**

- Long result lists show the first 15 and say *"first 15 of N"*.
- Pressing Enter keeps the current value when an admin edits a doctor.

---

## 3. Searching and sorting

### 3.1 Exact lookup: the Hash Table (O(1) average)

```python
def _hash(self, key):            # polynomial string hash
    h = 0
    for ch in str(key):
        h = h * 31 + ord(ch)
    return h % self._capacity
```

**How it works**

- Each bucket holds a linked chain of `(key, value)` nodes (*separate chaining*).
- A lookup hashes the key, goes to its bucket, and walks the chain comparing keys.
- When `size / capacity > 0.75`, the capacity **doubles** and every node is placed again. This keeps the chains short, so lookup stays O(1) on average.
- `register()` adds a key only if it is new, which is how duplicate licenses and usernames are refused.

**Used for**

- finding a doctor by license
- logging in by username
- request status, outcome, owner and rating by request ID
- `(license, start, end)` → request ID, to find the request behind a booking
- the graph's adjacency lists

**Web shortcut:** if the search text is exactly a registered license (`MOH-2019-04517`), the API sends the profile straight away and skips the name search.

### 3.2 Prefix search: the Trie (O(m + k))

**Two Tries**

- The **specialty Trie** is keyed by specialty.
- The **name Trie** is keyed by the full name *and* each word of the name. `Dr. Abebe Kebede` is stored under `Dr. Abebe Kebede`, `Abebe` and `Kebede`.
- The title `Dr.` is not stored on its own, because every doctor would then match `dr`.

Each node stores the **set of licenses** for the words that end there. Everything is lowercased, so search is case-insensitive.

**Operations**

- `search_exact(word)`: walk m characters and return that node's license set. Matching uses this to find "all Cardiology doctors".
- `search_prefix(prefix)`: walk to the prefix's node, then collect every word below it. This costs O(m + k), where k is the size of the subtree. `abe` finds *Abebe* and *Abera*.
- `delete(word, license)`: remove the license and **prune** any nodes left empty. Updates and removals keep the Trie clean this way.

**Doctor search (`search_doctors`)**

1. Search both Tries with the prefix and **merge the license sets**. A set means a doctor who matches twice appears once.
2. Look up each license in the Hash Table.
3. Sort by name (case-insensitive), then by license.

**Search text rules:** 2–60 characters of letters, digits, spaces and `. ' & / -`. An empty prefix returns `[]`.

### 3.3 Distance search: Dijkstra on the graph (O((V + E) log V))

```
distances = {every town: ∞}, distances[source] = 0
heap = [(0, source)]
while heap:
    d, town = extract_min(heap)
    if d != distances[town]: continue          # stale entry: skip it (lazy deletion)
    for neighbour, km in neighbours(town):
        if d + km < distances[neighbour]:
            distances[neighbour] = d + km
            insert(heap, (d + km, neighbour))
```

- Roads are undirected: each road is stored in both towns' lists. Adding a road that already exists updates its length.
- Dijkstra reuses **our own Min-Heap**.
- A town with no road connection stays at `∞`. Doctors there are left out of browsing and of matching.
- An unknown source town raises `ValueError`. Matching turns that into *"Unknown request town"*, and browsing returns no distances.
- **One Dijkstra run per request** gives the distance to every doctor at once. We do not run one shortest-path search per doctor.

### 3.4 Priority search: the Min-Heap (O(log n))

- The heap is a list. The parent of `i` is `(i-1)//2` and its children are `2i+1` and `2i+2`.
- `insert` adds at the end and **sifts up**. `extract_min` moves the last item to the root and **sifts down**. `build_heap` builds a heap bottom-up in O(n).
- Python compares tuples one field at a time, so the order is `(urgency, arrival_time, request_id, sequence)`:
  - Emergency (0) comes before Urgent (1), which comes before Routine (2).
  - At the same urgency, the earlier arrival goes first.
  - Then the ID, then the insertion sequence, which guarantees no two entries are ever equal.
- **Queue view and queue position:** `pending_requests()` copies the heap and extracts from the copy, so the real queue is not changed. This costs O(R log R) and skips withdrawn requests.

### 3.5 Time search: the AVL Interval Tree (O(log n))

- Nodes are ordered by `(start, end)` and kept balanced with AVL rotations (LL, RR, LR and RL cases).
- Each node also stores **`max_end`**: the latest end time anywhere in its subtree.
- `overlaps(s, e)` checks the current node, then **goes left only if `left.max_end > s`**. Otherwise no interval on the left can overlap. Only one path is followed, so the check costs O(log n).
- `all_overlaps` collects every clash, skipping whole subtrees the same way.
- `next_free_slot(after, duration)`:
  1. Try `t = after`.
  2. If `[t, t + duration)` clashes with any booking, jump `t` to the latest end among those clashes and try again.
  3. `t` only moves forward, so the loop always ends.

### 3.6 Choosing from a list: `pick()` (used by every town, specialty and role menu)

Answers are checked in this order:

1. **A number** → that item in the list. A number outside the list → *"choose a number from 1 to N"*.
2. **The exact name**, ignoring case.
3. **A unique prefix of 3 or more letters**: `hawa` → Hawassa.
   - If several items start with it, the error lists them all and asks for more letters.
   - Prefixes shorter than 3 letters are not accepted, to avoid accidental matches.

`pick_many` does the same for comma-separated answers (`1, 3` or `amharic, english`). It refuses empty parts and ignores duplicates.

### 3.7 Every sort order in the system

| Where | Sort key | Why |
|---|---|---|
| **Match candidates** | distance ↑, then rating ↓, then license ↑ | The nearest doctor first. Of two equally near doctors, the better-rated one wins. The license makes the result fully predictable |
| Browse by specialty (`doctors_near`) | same key as matching | The list shows doctors in the order they would be booked |
| Name search, all doctors | name (case-insensitive) ↑, then license ↑ | Alphabetical, with a fixed order for doctors who share a name |
| Specialty list | name ↑ | Shown alphabetically, with a count for each |
| Request queue | heap order (urgency, arrival, id) | The order in which requests will be served |
| My requests, admin requests | newest first | The latest request is the most relevant |
| Doctor's upcoming visits | start time ↑, then id | The day's plan in time order |
| Doctor's history | newest first | — |
| Doctor's schedule | in-order walk of the Interval Tree | Already sorted by `(start, end)`, so no extra sort is needed |
| Accounts | role (patient, clinic, health center, doctor, admin), then username | Grouped by role |
| Doctor sign-ups | submission time ↑ | Oldest first, so nobody waits too long. ISO timestamps sort correctly as text |
| Activity log | newest first | The head of the linked list is the newest event |

All sorts use Python's `list.sort` (Timsort, O(n log n), stable). Every key ends with a unique field (the license or ID), so two runs always give the same order.

### 3.8 Complexity summary

| Operation | Our structure | Naive list (`naive.py`) |
|---|---|---|
| Find a doctor by license | **O(1)** average | O(n) |
| Prefix search on names or specialties | **O(m + k)** | O(n · m) |
| Next request | **O(log n)** | O(n) |
| Does a booking clash? | **O(log n)** | O(n) |
| Add to the activity log, drop the oldest | **O(1)** | O(n) |
| Distances from one town | O((V + E) log V) | — |

`benchmarks/` measures each of these against the naive version. The results are in `benchmarks/results.md` and `doc/phase3_report.md`.

---

## 4. Known limitations

- Times are a single day in hours (0–24). There are no dates yet.
- `next_free_slot` has no upper limit, so a suggestion can fall after midnight (for example `24:30`).
- The login lockout is held in memory and resets when the server restarts.
- The Hash Table grows but never shrinks after deletions.
- A doctor's town is not checked against the graph when it is loaded. A misspelled town just makes that doctor unreachable.
- Withdrawn requests stay in the heap until they reach the top (this is the cost of lazy deletion).

## 5. Testing

`pytest`: **362 tests pass**. Each component has its own test file, plus end-to-end matching runs on the sample data and on 1,000 generated doctors. The tests cover the validation rules and edge cases listed in this document.
