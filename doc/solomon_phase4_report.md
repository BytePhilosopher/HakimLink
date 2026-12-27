# Matching Engine report section for Yostina

## Overview

For each request the engine removes the highest-priority heap entry, looks up
the specialty in the Trie, obtains road distances, and checks verified
doctors' schedules. The selected profile comes from the Hash Table. Results
prefer the nearest town, then the highest rating, then the lexically smaller
license. Each engine owns its town `Graph`; Dijkstra distances are cached by
source and `shortest_path` supplies the route to the booking result. Booking
writes one interval and one activity event. A no-match result can suggest the
nearest doctor's next free slot.

## 4.7 Matching: removing the full candidate sort

The former implementation loaded every specialty candidate from the registry
and sorted `c` tuples by `(distance, -rating, license)`, costing
`O(c + c log c)` before schedule checks. The new engine stores doctors in a
Hash Table keyed by normalized `(specialty, town)` and keeps each town group
ordered by `(-rating, license)`. For each request it sorts the reachable town
distance tiers (`O(V log V)`), looks up groups in distance order, and stops
after the nearest tier containing a free doctor. It checks same-distance towns
together so the rating and license tie-breakers stay deterministic.

On a cold request source, the expected cost is
`O(log R + m + c + (V + E) log V + V log V + q log B + l)`, where `q` is the
number of doctor schedules checked before booking and `l` is the returned
route length. A cached Dijkstra result reduces the graph search to an `O(V)`
distance-map copy. If every candidate is busy, `q = c`. The Trie exact-search
result still contributes `O(c)` because it returns a copy of the matching
license set. The new index uses `O(n)` additional doctor references; graph
cache space is `O(V^2)` in the worst case. Adding a profile to a town group
takes `O(g)`; ratings, specialty, town, registration and removal keep the
group ordered and consistent.

### B7 step comparison

Three 500-request runs (seed 42). The before column runs the previous full
registry lookup and candidate sort; after runs the indexed, distance-tier
engine path. Times are median milliseconds per request from the same local
benchmark run; both paths clear the graph cache before each request so this
comparison isolates the candidate lookup, sort and schedule-check change.

| Doctors | Hash lookups before | After | Sort before | After | Interval checks before | After |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.0451 | 0.0660 | 0.0203 | 0.0131 | 0.0160 | 0.0184 |
| 500 | 0.1424 | 0.0167 | 0.0436 | 0.0120 | 0.0087 | 0.0077 |
| 1,000 | 0.3255 | 0.0145 | 0.1020 | 0.0127 | 0.0101 | 0.0074 |
| 5,000 | 1.5996 | 0.0156 | 0.6036 | 0.0125 | 0.0139 | 0.0082 |
| 10,000 | 2.8944 | 0.0149 | 1.2217 | 0.0138 | 0.0149 | 0.0096 |

At 10,000 doctors, measured profile lookup fell from 2.8944 ms to 0.0149 ms,
sorting fell from 1.2217 ms to 0.0138 ms, and interval checks fell from
0.0149 ms to 0.0096 ms. The full matching call measured 0.179 ms per request
at that size. At 100 doctors, profile lookup and interval checks had small
fixed-overhead regressions; the gain appears as candidate counts grow. Yostina
should regenerate final B7 numbers on the demo laptop after all improvements
merge.

The matched route is returned in `MatchResult.route`, included in the saved
request outcome and JSON API response, and printed by the CLI.
