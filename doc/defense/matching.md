# Matching Engine: Defense Sheet

## What it stores and why

The engine connects the request heap, specialty and name tries, doctor Hash
Table, road graph, and each doctor's interval tree. It keeps a second Hash
Table keyed by `(specialty.casefold(), town.casefold())`; each value is that
town's doctors ordered by rating descending and license ascending. This index
lets a request visit the nearest towns first and avoid sorting all specialty
candidates every time. Its extra space is `O(n)` doctor references, in addition
to the main registry and tries.

## Public operations and costs

| Operation | Effect | Cost |
|---|---|---|
| `register_doctor` | Adds the profile to the registry, tries, and town group | Average `O(1)` table work, plus trie-key lengths and `O(g)` group insertion |
| `update_doctor` | Validates profile fields and reindexes changed name, specialty, or town | Trie work proportional to changed key lengths; `O(g)` group adjustment |
| `remove_doctor` | Removes profile and indexes; releases its bookings | Average `O(1)` registry work, trie-key lengths, and `O(g + B)` group/booking work |
| `search_doctors` | Finds name or specialty prefixes and sorts profiles by name | Trie `O(m + k)`, then `O(k log k)` result ordering |
| `submit_request` | Adds request by urgency, arrival, ID, and sequence | `O(log R)` |
| `pending_requests` | Returns queue order without consuming the heap | `O(R log R)` on a heap copy |
| `process_next_request` | Selects and books a reachable, verified doctor; returns the road route | Cold graph search `O((V+E)logV)`, cached lookup `O(V)` to copy distances, then `O(V log V + q log B + l)`; worst schedule scan has `q = c`, `l` is route length |
| `cancel_booking` | Removes an exact interval and updates request status | `O(log B)` schedule work plus average `O(1)` table work |

Here `g` is the size of one specialty/town group, `k` is the number of prefix
results, `c` is the number of doctors in the requested specialty, `q` is the
number actually checked before booking, `V` is towns, `E` is roads, and `B` is
one doctor's bookings. Each engine has its own `Graph`; cached search results
use `O(V^2)` space in the worst case if every town is used as a source. A road
change clears that graph's cache. `rate_doctor` reorders that doctor's group after a
successful rating update; invalid ratings leave the index unchanged.

## Hand trace

Suppose Dijkstra returns these reachable distance tiers for a Pediatrics
request from Bishoftu:

| Town distance | Doctors by rating | Schedule result |
|---:|---|---|
| Bishoftu, 0 km | Dr. A (4.8), Dr. B (4.2) | A is busy; B is free |
| Addis Ababa, 52 km | Dr. C (4.9) | Not visited |

The engine checks the Bishoftu group in rating order, skips A's conflict, and
books B. It does not look up the farther tier. If two towns have equal road
distance, it checks each town's best available doctor and applies rating then
license as the tie-breaker across that whole distance tier.

## Worst case and live modifications

The worst matching case is a request whose `c` verified specialty candidates
are all reachable and booked. The engine checks all `c` schedules, then asks
the nearest candidate for a suggested slot. `overlaps` is logarithmic in that
doctor's booking count; `next_free_slot` can scan a fully booked day.

Practise these small changes:

1. Rank by rating before distance: change distance-tier traversal to gather
   candidates globally and compare `(-rating, distance, license)`.
2. Add a maximum travel distance: skip tiers beyond the limit and return a
   distinct reason when no doctor is within range.
3. Reject requests outside working hours: validate the interval before adding
   the request to the heap.

For the Bishoftu request, the booking result and API include
`["Bishoftu", "Addis Ababa", "Adama"]`; the CLI prints the same route. The
distance and route come from one cached Dijkstra search, and graph road changes
invalidate cached paths.
