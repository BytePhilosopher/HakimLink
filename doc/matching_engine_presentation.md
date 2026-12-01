# Matching Engine

**Presenter:** Solomon Tsega  
**Component:** `hakimlink/matching.py`  
**Phase:** 2 — Data Structure and Algorithm Implementation

This guide explains the matching engine contribution and provides study and
presentation material. The matching engine is the coordinator: the heap,
trie, hash table, graph, interval tree, and activity log are separate team
components that it calls through their public operations.

## 1. Purpose

When a patient or clinic submits a service request, HakimLink should process
urgent requests first and select an appropriate doctor. A doctor must:

1. Match the requested specialty.
2. Be verified.
3. Be reachable from the requester's town in the road graph.
4. Have no booking that overlaps the requested time.

Among doctors who meet those conditions, the engine chooses the shortest road
distance. Ties go to the higher rating, then the alphabetically earlier
license number. That final tie-break makes the result deterministic.

## 2. The workflow

```text
Request min-heap
      │ extract_min()
      ▼
Read specialty, town and requested interval
      │
      ├── Trie: exact specialty → candidate license numbers
      ├── Graph: Dijkstra from request town → road distances
      └── Hash table: license number → doctor profile
                     │ keep verified, reachable doctors with schedules
                     ▼
       Rank by (distance ascending, rating descending, license ascending)
                     │
                     ▼
       Interval tree: check overlap, then insert booking
                     │
                     ├── success → booking result + activity log entry
                     └── all busy → ask nearest schedule for next free slot
```

`MatchingEngine.process_next_request()` performs this workflow. If the heap is
empty, it returns `None`. If a request is malformed or no suitable doctor is
found, it returns a `MatchResult` with a reason. A successful result has
`matched == True`, the doctor, distance, requested slot, and fee estimate. If
all suitable doctors are busy, the result carries `suggested_doctor`, an
`alternative_slot` when the schedule can provide one, and a reason; it does
not mark the request as booked.

## 3. Data structures

| Structure | Matching engine uses it for | Expected operation |
|---|---|---|
| Min-heap | Select the next request by urgency and arrival order | `extract_min()` |
| Trie | Find license numbers for an exact specialty | `search_exact(specialty)` |
| Hash table | Retrieve each profile by license number | `get(license_number)` |
| Weighted graph | Find road distances from the request town | `dijkstra(origin)` |
| Interval tree | Detect conflicts and reserve the chosen slot | `overlaps(start, end)`, `insert(start, end)` |
| Bounded linked list | Keep a recent booking event | `add_head(event)` |

The engine does not recreate these structures or scan every doctor in the
registry. It uses the trie to produce a candidate set, then looks up those
candidate profiles in the hash table. The graph calculates distances once for
the request, and each candidate's own schedule checks availability.

## 4. Ranking logic

The candidate list is sorted by this key:

```python
(distance_km, -rating, str(license_number))
```

Python sorts ascending, so the negative rating puts larger ratings first after
distance ties. The license string is the last tie-break. For example:

| Rank | Doctor | Road distance | Rating | Ranking reason |
|---:|---|---:|---:|---|
| 1 | MOH-021 | 42 km | 4.8 | Same nearest distance and higher rating |
| 2 | MOH-013 | 42 km | 4.1 | Same distance, lower rating |
| 3 | MOH-008 | 67 km | 5.0 | Farther away; distance is the primary criterion |

If distance and rating are both equal, license number breaks the tie.

## 5. Implementation

Open [`hakimlink/matching.py`](../hakimlink/matching.py) while reading these
notes.

### `MatchResult`

This frozen dataclass is the output contract for one processed request. It
keeps a successful booking distinct from a suggestion. `matched` is true only
when `doctor` is populated. For an unbooked request with conflicts,
`suggested_doctor` identifies whose schedule supplied the suggestion.

### `MatchingEngine.__init__`

The constructor receives the dependencies instead of creating them. This
dependency injection lets the CLI or integration layer connect the actual
team implementations and also makes the engine easier to test with small fake
structures.

### `process_next_request`

This is the main algorithm. It extracts one request, checks that required
fields exist, gets specialty candidates and graph distances, retrieves and
filters doctor profiles, sorts eligible candidates, and checks schedules in
rank order. Once a free schedule is found, it inserts the requested interval,
creates a result, records an activity event, and returns immediately.

The booking is inserted only after the candidate has passed the overlap check.
If all candidates overlap, no interval is inserted. Instead, the engine asks
the nearest candidate's schedule for a next-free-slot suggestion.

### Small integration helpers

Methods beginning with `_` keep the workflow readable and adapt to common
operation names or data representations. `_value` reads either dictionaries
or objects. `_distance` treats missing and infinite distances as unreachable.
The overlap and insert helpers check for the schedule operations the proposal
specifies. The engine does not own profile validation or the internals of any
team structure.

The module also exposes a convenience function named
`process_next_request(...)`, for callers that do not want to keep a
`MatchingEngine` object.

## 6. Complexity

Let `R` be queued requests, `c` the number of specialty candidates, `V` towns,
`E` roads, and `B` the number of bookings in one doctor's schedule.

- Extracting the request: **O(log R)** for a binary min-heap.
- Trie exact lookup: **O(m)** to follow a specialty of length `m` (plus the
  cost of returning its candidate identifiers).
- Profile retrieval: **O(c)** average total time for `c` hash-table lookups.
- Dijkstra: **O((V + E) log V)** with an adjacency-list graph and min-heap.
- Candidate sort: **O(c log c)**.
- Schedule checks: up to **O(c log B)** if interval overlap checks are
  logarithmic; inserting a booking is **O(log B)** in an AVL interval tree.

Combined, the proposal's expected bound is
**O(log R + m + c + (V + E) log V + c log c + c log B)**, under those
structure assumptions. The implementation delegates these costs to the
teammates' structures; the exact measured cost depends on their final APIs and
implementations. Candidate sorting is the engine's own explicit ranking step.

## 7. Walkthrough example

Suppose an emergency request asks for Pediatrics in Bishoftu from 14:00 to
15:00.

1. The heap returns the highest-priority request. The engine itself does not
   choose urgency ordering; it trusts the heap's ordering.
2. The specialty trie returns pediatrician license numbers.
3. Dijkstra computes road distances from Bishoftu to towns in the network.
4. The hash table retrieves each candidate's profile. Unverified doctors and
   doctors with no finite route are removed.
5. Remaining doctors are ranked by distance, then rating, then license.
6. The interval tree checks the requested hour. If the first doctor is busy,
   the engine tries the next doctor in rank order.
7. The first free doctor receives the interval. The engine returns a booking
   result and adds a booking event to the recent activity log.
8. If everyone is busy, the request remains unbooked and the result may
   suggest the nearest candidate's next free slot.

Intervals are expected to be half-open `[start, end)`, as stated in the
proposal. Thus a booking ending at 15:00 and another beginning at 15:00 do not
overlap. The interval tree owns that boundary rule.
