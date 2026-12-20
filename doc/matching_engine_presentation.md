# Matching Engine — Study and Presentation Notes

**Contributor:** Solomon Tsega
**Code:** `hakimlink/models.py`, `hakimlink/matching.py`
**Branch base:** canonical `BytePhilosopher/HakimLink` `main`

## What this component does

The matching engine connects the structures built by the rest of the team. It
does not implement another heap, trie, hash table, graph, schedule tree, or
activity list. For one queued service request it:

1. Extracts the minimum-priority heap item, which contains
   `(urgency, arrival_time, request_id, sequence, request)`.
2. Uses the specialty trie to find candidate license numbers.
3. Uses the shared graph module's Dijkstra result to get road distances.
4. Looks up each profile in the hash table and excludes missing, unverified,
   and unreachable doctors.
5. Sorts candidates by distance ascending, rating descending, then license.
6. Checks each candidate's interval tree in that order and books the first
   available doctor.
7. Logs a confirmed booking. If every candidate is busy, it returns a free
   slot suggestion for the nearest candidate without making a booking.

If the heap is empty, `process_next_request()` returns `None`. Other outcomes
are represented by `MatchResult`; `matched` is true only for a confirmed
booking.

## The real structure APIs used

The implementation follows the current team `main` APIs:

```python
from hakimlink.structures import graph, min_heap

priority = min_heap.request_priority(req.urgency, req.arrival_time, req.request_id)
min_heap.insert(heap, (*priority, req))
request = min_heap.extract_min(heap)[-1]      # entry ends with the Request
licenses = specialty_trie.search_exact(req.specialty)
doctor = doctor_table.get(license_number)  # None if absent
distances = graph.dijkstra(req.town)       # unreachable town -> float("inf")
busy = doctor.schedule.overlaps(req.start, req.end)
doctor.schedule.insert(req.start, req.end)
slot = doctor.schedule.next_free_slot(req.start, req.end - req.start)
activity_log.add_head(event)
```

The graph is a shared module, not an injected graph object. All appointment
times are numbers of hours, so the fee is `rate * (end - start)`. The
interval tree uses half-open intervals `[start, end)`: a booking from 14 to 15
does not conflict with one from 15 to 16.

## Reading the code

### `models.py`

`Doctor` stores the profile, verification state, rating data, and an
`IntervalTree` schedule. `add_rating()` accepts integer stars from 1 to 5 and
updates the running average. `Request` stores urgency, arrival order,
specialty, town, and a numeric start/end interval. Its validation rejects an
invalid urgency or non-positive interval.

### `MatchingEngine.submit_request`

This method calls the heap owner's `request_priority()` and inserts
`(urgency, arrival_time, str(request_id), sequence, request)`. The heap orders
requests by urgency, arrival time and request ID. The ID is stored as a string
so integer and string IDs can be mixed, and `sequence` (an insertion counter)
makes every entry unique, so the heap never has to compare two `Request`
objects (which would raise `TypeError`). The engine takes the request from the
last position after extraction.

### `MatchingEngine.process_next_request`

This method extracts exactly one request and coordinates all subsequent
lookups. It sorts a candidate tuple `(distance, -rating, license, doctor)`;
the negative rating makes a higher rating sort earlier. It checks schedules
in rank order and mutates only the first free schedule. On success it creates
a result and adds one event to the shared activity log. On an all-busy result,
it calls `next_free_slot(start, duration)` and leaves every schedule unchanged.

### `MatchingEngine.rate_doctor`

This method retrieves a profile by license, raises `KeyError` for an unknown
license, and delegates rating validation and averaging to `Doctor.add_rating`.

## Example to explain

An Emergency request asks for Pediatrics in Bishoftu from hour 14 to hour 15.
The heap gives it priority over Urgent and Routine requests. The trie returns
pediatrician license numbers. Dijkstra calculates road distances from
Bishoftu. The hash table supplies profiles. The engine removes unverified or
unreachable candidates, then sorts the rest. If the nearest doctor is booked,
the engine tries the next doctor. If all schedules conflict, the nearest
doctor's interval tree might suggest hour 15; the request is still unbooked.

## Complexity

Let `R` be pending requests, `c` specialty candidates, `m` specialty length,
`V` towns, `E` roads, and `B` bookings in a doctor's schedule.

- Heap extraction: `O(log R)`.
- Trie exact lookup: `O(m)` plus returning the matching licenses.
- Hash table profile lookups: `O(c)` average total.
- Dijkstra: `O((V + E) log V)` with the project's adjacency list and heap.
- Candidate ranking: `O(c log c)`.
- Schedule checks: up to `O(c log B)` under the interval tree's expected
  overlap-check bound; successful insertion is `O(log B)`.

The combined expected bound is
`O(log R + m + c + (V + E) log V + c log c + c log B)`. The engine's own
ranking costs `O(c log c)`; other costs depend on the team's data structures.

## Suggested 8–10 minute presentation

**0:00–1:00 — Purpose.** Explain the need to route urgent service requests to
verified, reachable, available doctors and identify your scope as integration.

**1:00–2:00 — Structure flow.** Walk through heap → trie → graph/hash table →
ranking → interval tree → activity log. Point out the APIs are the actual
team APIs, not local reimplementations.

**2:00–5:30 — Code walkthrough.** Show `Doctor` and `Request`, then
`submit_request`, `process_next_request`, and `rate_doctor`. Explain the heap
tuple, ranking key, when schedule insertion occurs, and why a suggestion is
not a booking.

**5:30–7:00 — Live tests/demo.** Run the matching tests. Demonstrate emergency
ordering, a nearest busy doctor followed by a free doctor, and the all-busy
slot suggestion.

**7:00–8:30 — Correctness and complexity.** Explain filtering, deterministic
tie-breaking, half-open intervals, and the complexity assumptions above.

**8:30–9:30 — Progress.** Report what is implemented, actual test results, and
remaining work. The CLI builds everything with `MatchingEngine.from_files(...)`
and every menu option calls the engine. Show the per-step benchmark (B7 in
`benchmarks/results.md`): with many doctors the hash lookups of all c
candidates dominate, not Dijkstra.

## Questions to prepare for

**Why is the request stored with a priority tuple?**
The heap compares urgency, arrival time, and request ID. The insertion
sequence comes next, so two requests with identical keys are served in the
order they were submitted and the `Request` object itself is never compared.

**Why is distance before rating?**
That follows the proposal's matching rule: nearest road distance is primary;
rating and license make ties reproducible.

**What prevents double-booking?**
The engine asks that doctor's interval tree about the requested half-open
interval and inserts only after `overlaps()` returns false.

**What if the town is unreachable?**
Dijkstra returns infinity for it, and the engine excludes that doctor.

**What if every schedule is busy?**
No booking is inserted. The result includes the nearest candidate and a
next-free-slot suggestion using the requested duration.

**What happens with no pending request?**
The heap raises `IndexError` on `extract_min`; the engine catches that exact
empty-heap condition and returns `None`.

## Progress report

- Implemented the `Doctor` and `Request` models, including numeric-hour request
  validation, a per-doctor interval tree, and average-rating updates.
- Implemented heap-based request submission and matching through the real
  trie, hash table, graph module, interval tree, and activity log APIs.
- Added matching tests for empty queue, urgency ordering, specialty misses,
  unreachable doctors, busy nearest doctor, ranking ties, all-busy suggestions,
  fee calculation, logging, and ratings.
- Added `register_doctor`, `cancel_booking` (logged to the activity log),
  `MatchingEngine.from_files` and `Doctor.from_record` / `Request.from_record`
  so the CLI can build the engine straight from the validated JSON files.
- A request from a town that is not in the graph now returns a `MatchResult`
  with a reason instead of raising.
- Phase 3: `find_doctor`, `search_doctors` (name, first name, surname or
  specialty prefix, through a second trie of names), `update_doctor` (re-indexes
  both tries), `pending_requests`, `doctor_schedule`, `next_free_slot` and
  `next_arrival_time` for the CLI; heap entries made tie-safe.
- `benchmarks/bench_matching.py`: cost of one request for 100 to 10,000
  doctors, split into the six steps.
- `python -m pytest -q`: **all tests pass** (whole project, including end-to-end
  matching runs in `tests/test_integration.py`).
