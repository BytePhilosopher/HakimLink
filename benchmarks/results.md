# HakimLink benchmark results

Median of 5 runs, times in milliseconds. Machine: Intel(R) Core(TM) i5-1030NG7 CPU @ 1.10GHz, Darwin, Python 3.14.3. Regenerate with `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots`.

The charts use log–log axes: a straight line with slope 1 is O(n), slope 2 is O(n²), flat is O(1).

## A. Core comparisons: our structure vs a plain list

1,000 queries per row for lookup, prefix and conflict; triage inserts n requests and then extracts all of them. The naive queue is skipped above n = 10,000 (O(n²): it would take minutes).

### A1. License lookup: HashTable vs naive (O(1) vs O(n) per lookup)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 2.85 | 3.77 | 1.3× |
| 500 | 1.95 | 14.37 | 7.4× |
| 1,000 | 1.96 | 31.39 | 16.0× |
| 5,000 | 1.84 | 175.92 | 95.9× |
| 10,000 | 2.32 | 415.53 | 179.2× |
| 50,000 | 1.88 | 2,702.75 | 1434.3× |

Log–log slope: ours **-0.04**, naive **1.07** (0 = constant, 1 = linear, 2 = quadratic).

![License lookup: HashTable vs list](plots/core_license_lookup.svg)

### A2. Prefix search: Trie vs naive (O(m + k) vs O(n·m) per search)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 12.09 | 6.42 | 0.5× |
| 500 | 29.17 | 31.40 | 1.1× |
| 1,000 | 47.70 | 64.11 | 1.3× |
| 5,000 | 81.49 | 356.63 | 4.4× |
| 10,000 | 139.84 | 776.62 | 5.6× |
| 50,000 | 352.36 | 7,075.38 | 20.1× |

Log–log slope: ours **0.53**, naive **1.11** (0 = constant, 1 = linear, 2 = quadratic).

![Prefix search: Trie vs list](plots/core_prefix_search.svg)

### A3. Request triage: Min-Heap vs naive (O(n log n) vs O(n²) for n requests)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.20 | 0.48 | 2.4× |
| 500 | 1.37 | 11.54 | 8.4× |
| 1,000 | 3.00 | 47.51 | 15.8× |
| 5,000 | 21.72 | 1,445.22 | 66.6× |
| 10,000 | 41.75 | 5,312.28 | 127.2× |
| 50,000 | 411.82 | — | — |

Log–log slope: ours **1.21**, naive **2.04** (0 = constant, 1 = linear, 2 = quadratic).

![Request triage: Min-Heap vs list](plots/core_request_triage.svg)

### A4. Booking conflict: Interval Tree vs naive (O(log n) vs O(n) per check)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.86 | 4.32 | 5.0× |
| 500 | 1.20 | 21.16 | 17.6× |
| 1,000 | 1.33 | 42.44 | 32.0× |
| 5,000 | 2.06 | 244.61 | 118.5× |
| 10,000 | 4.82 | 476.92 | 99.0× |
| 50,000 | 2.67 | 2,621.22 | 981.7× |

Log–log slope: ours **0.24**, naive **1.04** (0 = constant, 1 = linear, 2 = quadratic).

![Booking conflict: Interval Tree vs list](plots/core_booking_conflict.svg)

### A5. Dijkstra on the real network

Average time of one `dijkstra(source)` call over the 15-town network: **0.061 ms** (see B2 for larger graphs).

## B1. Hash Table: amortized insert, rehashing, chains (Kedist)

| n | Insert all (ms) | µs per put | Rehashes |
|---:|---:|---:|---:|
| 100 | 0.66 | 6.64 | 5 |
| 1,000 | 6.22 | 6.22 | 8 |
| 10,000 | 58.30 | 5.83 | 11 |
| 50,000 | 378.73 | 7.57 | 14 |
| 100,000 | 734.03 | 7.34 | 15 |

Log–log slope of the total: **1.02** (1 = O(1) per put on average).

![Hash Table: time per put stays flat](plots/hash_inserts.svg)

Slowest single puts while inserting 100,000 keys: each is a rehash (the table doubles when size/capacity > 0.75).

| Put number | Time (µs) | Capacity after |
|---:|---:|---:|
| 6,145 | 12,028 | 16,384 |
| 12,289 | 26,360 | 32,768 |
| 24,577 | 57,986 | 65,536 |
| 49,153 | 116,845 | 131,072 |
| 69,992 | 7,714 | 131,072 |
| 98,305 | 216,098 | 262,144 |

| n | Load factor | Longest chain | Average chain (non-empty buckets) |
|---:|---:|---:|---:|
| 100 | 0.39 | 2 | 1.54 |
| 1,000 | 0.49 | 3 | 1.19 |
| 10,000 | 0.61 | 6 | 1.73 |
| 50,000 | 0.38 | 4 | 1.29 |
| 100,000 | 0.38 | 5 | 1.42 |

## B2. Dijkstra scaling: heap vs array scan (Lawgaw)

Random connected sparse graphs, E ≈ 2V (`tests/graph_generator.py`).

| V | E | Heap Dijkstra (ms) | Naive (ms) | Speed-up | heap ms / ((V+E) log₂ V) |
|---:|---:|---:|---:|---:|---:|
| 15 | 30 | 0.07 | 0.07 | 1.0× | 0.39 µs |
| 100 | 200 | 0.65 | 1.00 | 1.5× | 0.33 µs |
| 500 | 1,000 | 3.66 | 18.77 | 5.1× | 0.27 µs |
| 1,000 | 2,000 | 7.96 | 77.00 | 9.7× | 0.27 µs |
| 5,000 | 10,000 | 61.12 | 2,346.10 | 38.4× | 0.33 µs |

Log–log slope: heap **1.16**, naive **1.79**.

![Dijkstra: heap vs array scan](plots/dijkstra.svg)

## B3. Min-Heap: heapify and larger triage (Natnael)

| n | build_heap (ms) | n inserts, arrival order (ms) | n inserts, descending (ms) |
|---:|---:|---:|---:|
| 1,000 | 0.43 | 0.41 | 1.50 |
| 10,000 | 4.52 | 5.06 | 24.47 |
| 50,000 | 33.67 | 30.37 | 141.15 |
| 100,000 | 55.56 | 44.23 | 276.85 |

![Building a heap of n requests](plots/heap_build.svg)

| n | Heap (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1,000 | 3.75 | 51.89 | 13.8× |
| 5,000 | 18.82 | 1,290.45 | 68.6× |
| 10,000 | 41.51 | 5,332.52 | 128.5× |
| 50,000 | 300.50 | — | — |

Log–log slope: heap **1.12**, naive **2.01** (0 = constant, 1 = linear, 2 = quadratic).

## B4. Trie: prefix length m vs number of results k (Semira)

1,000 searches for whole stored words of length m (k = 1).

| m | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 4 | 2.92 | 404.30 | 138.5× |
| 8 | 4.34 | 419.90 | 96.7× |
| 16 | 3.18 | 342.24 | 107.7× |
| 32 | 4.13 | 300.83 | 72.8× |
| 64 | 7.58 | 366.66 | 48.4× |

Log–log slope: trie **0.27**, naive **-0.08** (0 = constant, 1 = linear, 2 = quadratic).

100 searches for the prefix "qz" (m = 2) when k stored words start with it.

| k | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1 | 0.39 | 41.14 | 104.6× |
| 10 | 1.75 | 32.15 | 18.4× |
| 100 | 17.48 | 34.23 | 2.0× |
| 1,000 | 217.15 | 98.97 | 0.5× |
| 10,000 | 2,594.11 | 941.76 | 0.4× |

Log–log slope: trie **0.97**, naive **0.32** (0 = constant, 1 = linear, 2 = quadratic).

![Trie: cost grows with the number of results k](plots/trie_k.svg)

| Doctors | Trie nodes | Characters in the names | Nodes / characters |
|---:|---:|---:|---:|
| 100 | 740 | 1,645 | 45% |
| 1,000 | 3,158 | 16,451 | 19% |
| 5,000 | 3,937 | 82,161 | 5% |

## B5. Interval Tree: free-slot worst case and height (Simretemedhn)

Discussion: `doc/phase3_report.md`, section 4.5.

| n bookings | next_free_slot, fully booked (ms) | ms / (n log₂ n) × 10⁶ |
|---:|---:|---:|
| 100 | 0.20 | 300.8 |
| 500 | 1.53 | 341.6 |
| 1,000 | 2.86 | 287.1 |
| 5,000 | 18.31 | 298.1 |
| 10,000 | 34.14 | 256.9 |
| 50,000 | 176.65 | 226.3 |

Log–log slope: **1.08**.

![next_free_slot on a fully booked day](plots/interval_free_slot.svg)

| n | Height, sorted inserts | Height, random inserts | log₂ n | AVL limit 1.44·log₂(n+2) |
|---:|---:|---:|---:|---:|
| 100 | 7 | 8 | 6.6 | 9.6 |
| 500 | 9 | 11 | 9.0 | 12.9 |
| 1,000 | 10 | 12 | 10.0 | 14.4 |
| 5,000 | 13 | 15 | 12.3 | 17.7 |
| 10,000 | 14 | 16 | 13.3 | 19.1 |
| 50,000 | 16 | 19 | 15.6 | 22.5 |

## B6. Activity log: DoublyLinkedList vs list.insert(0, x) (Zufan)

n events added at the head, then n removed from the tail.

| n | Linked list (ms) | Python list (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.07 | 0.02 | 0.3× |
| 500 | 0.35 | 0.20 | 0.6× |
| 1,000 | 0.68 | 0.60 | 0.9× |
| 5,000 | 4.00 | 12.97 | 3.2× |
| 10,000 | 9.15 | 46.32 | 5.1× |
| 50,000 | 40.65 | 862.16 | 21.2× |
| 100,000 | 73.59 | 3,456.09 | 47.0× |

Log–log slope: linked list **1.02**, python list **1.77** (0 = constant, 1 = linear, 2 = quadratic).

![Activity log: linked list vs Python list](plots/linked_list.svg)

## B7. Matching engine: one process_next_request() (Solomon)

500 generated requests over n generated doctors and the 15-town network.

| Doctors n | ms per request | Candidates c | Booked |
|---:|---:|---:|---:|
| 100 | 0.218 | 7 | 88% |
| 500 | 0.309 | 34 | 100% |
| 1,000 | 0.341 | 68 | 100% |
| 5,000 | 1.315 | 334 | 100% |
| 10,000 | 2.829 | 666 | 100% |

Time per request by step (ms):

| Doctors n | heap | trie | dijkstra | hash lookups | sort | interval checks |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.0047 | 0.0035 | 0.0728 | 0.0154 | 0.0070 | 0.0060 |
| 500 | 0.0056 | 0.0064 | 0.0805 | 0.0817 | 0.0280 | 0.0059 |
| 1,000 | 0.0056 | 0.0077 | 0.0776 | 0.1513 | 0.0523 | 0.0046 |
| 5,000 | 0.0063 | 0.0265 | 0.0831 | 0.7826 | 0.3009 | 0.0053 |
| 10,000 | 0.0074 | 0.0397 | 0.0799 | 1.4801 | 0.6593 | 0.0067 |

![Matching: time per request by step](plots/matching_steps.svg)

## C. Memory: bytes per item (n = 10,000)

Measured with `tracemalloc`: memory held by the structure itself; the doctor records it points to are shared and not counted.

| Structure | Ours (bytes/item) | Naive (bytes/item) |
|---|---:|---:|
| Registry (HashTable vs list of pairs) | 109 | 73 |
| Name search (Trie vs list of pairs) | 235 | 130 |
| Request queue (heap vs list) | 8 | 8 |
| Schedule (IntervalTree vs list) | 183 | 136 |
