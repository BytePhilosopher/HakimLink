# HakimLink benchmark results

Median of 5 runs, times in milliseconds. Machine: Intel(R) Core(TM) i5-1030NG7 CPU @ 1.10GHz, Darwin, Python 3.14.3. Regenerate with `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots`.

The charts use log–log axes: a straight line with slope 1 is O(n), slope 2 is O(n²), flat is O(1).

## A. Core comparisons: our structure vs a plain list

1,000 queries per row for lookup, prefix and conflict; triage inserts n requests and then extracts all of them. The naive queue is skipped above n = 10,000 (O(n²): it would take minutes).

### A1. License lookup: HashTable vs naive (O(1) vs O(n) per lookup)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 1.72 | 3.10 | 1.8× |
| 500 | 2.10 | 17.93 | 8.5× |
| 1,000 | 2.20 | 50.76 | 23.1× |
| 5,000 | 2.42 | 179.07 | 74.0× |
| 10,000 | 2.88 | 503.07 | 174.7× |
| 50,000 | 5.96 | 3,905.84 | 655.8× |

Log–log slope: ours **0.18**, naive **1.12** (0 = constant, 1 = linear, 2 = quadratic).

![License lookup: HashTable vs list](plots/core_license_lookup.svg)

### A2. Prefix search: Trie vs naive (O(m + k) vs O(n·m) per search)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 13.70 | 7.45 | 0.5× |
| 500 | 40.86 | 40.64 | 1.0× |
| 1,000 | 56.91 | 74.85 | 1.3× |
| 5,000 | 82.73 | 339.16 | 4.1× |
| 10,000 | 108.61 | 832.13 | 7.7× |
| 50,000 | 219.03 | 4,434.12 | 20.2× |

Log–log slope: ours **0.41**, naive **1.02** (0 = constant, 1 = linear, 2 = quadratic).

![Prefix search: Trie vs list](plots/core_prefix_search.svg)

### A3. Request triage: Min-Heap vs naive (O(n log n) vs O(n²) for n requests)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.22 | 0.52 | 2.4× |
| 500 | 1.52 | 12.86 | 8.5× |
| 1,000 | 3.17 | 55.87 | 17.6× |
| 5,000 | 41.58 | 1,577.19 | 37.9× |
| 10,000 | 41.01 | 5,823.61 | 142.0× |
| 50,000 | 260.38 | — | — |

Log–log slope: ours **1.16**, naive **2.04** (0 = constant, 1 = linear, 2 = quadratic).

![Request triage: Min-Heap vs list](plots/core_request_triage.svg)

### A4. Booking conflict: Interval Tree vs naive (O(log n) vs O(n) per check)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.98 | 5.58 | 5.7× |
| 500 | 1.35 | 25.20 | 18.6× |
| 1,000 | 1.43 | 44.38 | 31.0× |
| 5,000 | 6.20 | 553.93 | 89.3× |
| 10,000 | 2.02 | 492.27 | 244.1× |
| 50,000 | 4.60 | 4,478.48 | 973.0× |

Log–log slope: ours **0.26**, naive **1.09** (0 = constant, 1 = linear, 2 = quadratic).

![Booking conflict: Interval Tree vs list](plots/core_booking_conflict.svg)

### A5. Dijkstra on the real network

Average time of one `dijkstra(source)` call over the 15-town network: **0.127 ms** (see B2 for larger graphs).

## B1. Hash Table: amortized insert, rehashing, chains (Kedist)

| n | Insert all (ms) | µs per put | Rehashes |
|---:|---:|---:|---:|
| 100 | 0.92 | 9.18 | 5 |
| 1,000 | 9.96 | 9.96 | 8 |
| 10,000 | 85.89 | 8.59 | 11 |
| 50,000 | 580.84 | 11.62 | 14 |
| 100,000 | 956.48 | 9.56 | 15 |

Log–log slope of the total: **1.01** (1 = O(1) per put on average).

![Hash Table: time per put stays flat](plots/hash_inserts.svg)

Slowest single puts while inserting 100,000 keys: each is a rehash (the table doubles when size/capacity > 0.75).

| Put number | Time (µs) | Capacity after |
|---:|---:|---:|
| 3,073 | 8,991 | 8,192 |
| 6,145 | 19,661 | 16,384 |
| 12,289 | 32,385 | 32,768 |
| 24,577 | 56,160 | 65,536 |
| 49,153 | 129,105 | 131,072 |
| 98,305 | 331,837 | 262,144 |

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
| 15 | 30 | 0.10 | 0.11 | 1.1× | 0.59 µs |
| 100 | 200 | 0.87 | 1.86 | 2.1× | 0.43 µs |
| 500 | 1,000 | 6.12 | 29.99 | 4.9× | 0.46 µs |
| 1,000 | 2,000 | 12.89 | 124.38 | 9.7× | 0.43 µs |
| 5,000 | 10,000 | 88.15 | 3,785.99 | 42.9× | 0.48 µs |

Log–log slope: heap **1.16**, naive **1.79**.

![Dijkstra: heap vs array scan](plots/dijkstra.svg)

## B3. Min-Heap: heapify and larger triage (Natnael)

| n | build_heap (ms) | n inserts, arrival order (ms) | n inserts, descending (ms) |
|---:|---:|---:|---:|
| 1,000 | 0.59 | 0.55 | 2.32 |
| 10,000 | 7.16 | 7.23 | 32.00 |
| 50,000 | 41.23 | 35.11 | 192.76 |
| 100,000 | 76.16 | 69.26 | 419.85 |

![Building a heap of n requests](plots/heap_build.svg)

| n | Heap (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1,000 | 5.40 | 76.36 | 14.1× |
| 5,000 | 29.60 | 2,201.70 | 74.4× |
| 10,000 | 66.10 | 10,263.55 | 155.3× |
| 50,000 | 428.98 | — | — |

Log–log slope: heap **1.12**, naive **2.12** (0 = constant, 1 = linear, 2 = quadratic).

## B4. Trie: prefix length m vs number of results k (Semira)

1,000 searches for whole stored words of length m (k = 1).

| m | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 4 | 2.40 | 460.90 | 192.0× |
| 8 | 4.28 | 603.86 | 141.1× |
| 16 | 5.41 | 605.55 | 111.9× |
| 32 | 6.48 | 488.94 | 75.5× |
| 64 | 12.25 | 528.00 | 43.1× |

Log–log slope: trie **0.53**, naive **0.01** (0 = constant, 1 = linear, 2 = quadratic).

100 searches for the prefix "qz" (m = 2) when k stored words start with it.

| k | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1 | 0.60 | 50.26 | 83.2× |
| 10 | 2.83 | 46.77 | 16.5× |
| 100 | 25.08 | 57.88 | 2.3× |
| 1,000 | 371.44 | 141.97 | 0.4× |
| 10,000 | 3,469.90 | 1,211.10 | 0.3× |

Log–log slope: trie **0.96**, naive **0.32** (0 = constant, 1 = linear, 2 = quadratic).

![Trie: cost grows with the number of results k](plots/trie_k.svg)

| Doctors | Trie nodes | Characters in the names | Nodes / characters |
|---:|---:|---:|---:|
| 100 | 713 | 1,625 | 44% |
| 1,000 | 3,032 | 16,390 | 18% |
| 5,000 | 3,937 | 82,124 | 5% |

## B5. Interval Tree: free-slot worst case and height (Simretemedhn)

Discussion: `doc/phase3_report.md`, section 4.5.

| n bookings | next_free_slot, fully booked (ms) | ms / (n log₂ n) × 10⁶ |
|---:|---:|---:|
| 100 | 0.27 | 400.3 |
| 500 | 1.81 | 404.1 |
| 1,000 | 3.88 | 389.7 |
| 5,000 | 20.63 | 335.8 |
| 10,000 | 42.35 | 318.7 |
| 50,000 | 239.47 | 306.8 |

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
| 100 | 0.06 | 0.02 | 0.3× |
| 500 | 0.31 | 0.17 | 0.6× |
| 1,000 | 0.66 | 0.57 | 0.9× |
| 5,000 | 3.49 | 11.31 | 3.2× |
| 10,000 | 8.15 | 44.08 | 5.4× |
| 50,000 | 35.24 | 1,047.21 | 29.7× |
| 100,000 | 81.22 | 4,200.16 | 51.7× |

Log–log slope: linked list **1.05**, python list **1.81** (0 = constant, 1 = linear, 2 = quadratic).

![Activity log: linked list vs Python list](plots/linked_list.svg)

## B7. Matching engine: one process_next_request() (Solomon)

500 generated requests over n generated doctors and the 15-town network.

| Doctors n | ms per request | Candidates c | Booked |
|---:|---:|---:|---:|
| 100 | 0.167 | 7 | 77% |
| 500 | 0.283 | 34 | 100% |
| 1,000 | 0.472 | 67 | 100% |
| 5,000 | 2.052 | 333 | 100% |
| 10,000 | 4.071 | 666 | 100% |

Time per request by step (ms):

| Doctors n | heap | trie | dijkstra | hash lookups | sort | interval checks |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.0148 | 0.0113 | 0.2171 | 0.0489 | 0.0235 | 0.0170 |
| 500 | 0.0153 | 0.0160 | 0.1840 | 0.1834 | 0.0597 | 0.0121 |
| 1,000 | 0.0248 | 0.0320 | 0.3087 | 0.5666 | 0.1996 | 0.0209 |
| 5,000 | 0.0278 | 0.1115 | 0.4152 | 3.2646 | 1.2284 | 0.0258 |
| 10,000 | 0.0238 | 0.1047 | 0.2195 | 3.6723 | 1.6192 | 0.0224 |

![Matching: time per request by step](plots/matching_steps.svg)

## C. Memory: bytes per item (n = 10,000)

Measured with `tracemalloc`: memory held by the structure itself; the doctor records it points to are shared and not counted.

| Structure | Ours (bytes/item) | Naive (bytes/item) |
|---|---:|---:|
| Registry (HashTable vs list of pairs) | 109 | 73 |
| Name search (Trie vs list of pairs) | 232 | 130 |
| Request queue (heap vs list) | 8 | 8 |
| Schedule (IntervalTree vs list) | 183 | 136 |
