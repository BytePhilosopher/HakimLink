# HakimLink benchmark results

Median of 5 runs, times in milliseconds. Machine: Intel(R) Core(TM) i5-1030NG7 CPU @ 1.10GHz, Darwin, Python 3.14.3. Regenerate with `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots`.

The charts use log–log axes: a straight line with slope 1 is O(n), slope 2 is O(n²), flat is O(1).

## A. Core comparisons: our structure vs a plain list

1,000 queries per row for lookup, prefix and conflict; triage inserts n requests and then extracts all of them. The naive queue is skipped above n = 10,000 (O(n²): it would take minutes).

### A1. License lookup: HashTable vs naive (O(1) vs O(n) per lookup)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 2.56 | 4.27 | 1.7× |
| 500 | 1.92 | 14.75 | 7.7× |
| 1,000 | 1.83 | 31.44 | 17.2× |
| 5,000 | 1.88 | 176.33 | 94.0× |
| 10,000 | 1.95 | 426.30 | 219.1× |
| 50,000 | 1.87 | 2,119.67 | 1132.3× |

Log–log slope: ours **-0.04**, naive **1.02** (0 = constant, 1 = linear, 2 = quadratic).

![License lookup: HashTable vs list](plots/core_license_lookup.svg)

### A2. Prefix search: Trie vs naive (O(m + k) vs O(n·m) per search)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 12.74 | 6.61 | 0.5× |
| 500 | 30.37 | 31.96 | 1.1× |
| 1,000 | 48.34 | 63.97 | 1.3× |
| 5,000 | 75.42 | 303.85 | 4.0× |
| 10,000 | 106.29 | 747.52 | 7.0× |
| 50,000 | 795.46 | 8,954.45 | 11.3× |

Log–log slope: ours **0.60**, naive **1.13** (0 = constant, 1 = linear, 2 = quadratic).

![Prefix search: Trie vs list](plots/core_prefix_search.svg)

### A3. Request triage: Min-Heap vs naive (O(n log n) vs O(n²) for n requests)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.20 | 0.48 | 2.4× |
| 500 | 1.37 | 11.60 | 8.4× |
| 1,000 | 2.96 | 46.74 | 15.8× |
| 5,000 | 22.60 | 1,353.28 | 59.9× |
| 10,000 | 43.16 | 5,078.42 | 117.7× |
| 50,000 | 358.12 | — | — |

Log–log slope: ours **1.20**, naive **2.02** (0 = constant, 1 = linear, 2 = quadratic).

![Request triage: Min-Heap vs list](plots/core_request_triage.svg)

### A4. Booking conflict: Interval Tree vs naive (O(log n) vs O(n) per check)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.88 | 4.35 | 5.0× |
| 500 | 1.17 | 21.40 | 18.2× |
| 1,000 | 1.42 | 43.14 | 30.4× |
| 5,000 | 1.85 | 283.66 | 153.5× |
| 10,000 | 1.99 | 468.27 | 235.6× |
| 50,000 | 5.12 | 2,789.67 | 544.7× |

Log–log slope: ours **0.26**, naive **1.04** (0 = constant, 1 = linear, 2 = quadratic).

![Booking conflict: Interval Tree vs list](plots/core_booking_conflict.svg)

### A5. Dijkstra on the real network

Average time of one `dijkstra(source)` call over the 15-town network: **0.057 ms** (see B2 for larger graphs).

## B1. Hash Table: amortized insert, rehashing, chains (Kedist)

| n | Insert all (ms) | µs per put | Rehashes |
|---:|---:|---:|---:|
| 100 | 0.60 | 6.03 | 5 |
| 1,000 | 5.82 | 5.82 | 8 |
| 10,000 | 55.28 | 5.53 | 11 |
| 50,000 | 431.45 | 8.63 | 14 |
| 100,000 | 757.35 | 7.57 | 15 |

Log–log slope of the total: **1.04** (1 = O(1) per put on average).

![Hash Table: time per put stays flat](plots/hash_inserts.svg)

Slowest single puts while inserting 100,000 keys: each is a rehash (the table doubles when size/capacity > 0.75).

| Put number | Time (µs) | Capacity after |
|---:|---:|---:|
| 6,145 | 12,331 | 16,384 |
| 12,289 | 26,285 | 32,768 |
| 24,577 | 54,678 | 65,536 |
| 49,153 | 131,521 | 131,072 |
| 69,992 | 8,123 | 131,072 |
| 98,305 | 219,343 | 262,144 |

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
| 15 | 30 | 0.07 | 0.07 | 1.0× | 0.40 µs |
| 100 | 200 | 0.62 | 1.17 | 1.9× | 0.31 µs |
| 500 | 1,000 | 4.85 | 24.35 | 5.0× | 0.36 µs |
| 1,000 | 2,000 | 9.99 | 74.03 | 7.4× | 0.33 µs |
| 5,000 | 10,000 | 61.23 | 2,344.41 | 38.3× | 0.33 µs |

Log–log slope: heap **1.17**, naive **1.79**.

![Dijkstra: heap vs array scan](plots/dijkstra.svg)

## B3. Min-Heap: heapify and larger triage (Natnael)

| n | build_heap (ms) | n inserts, arrival order (ms) | n inserts, descending (ms) |
|---:|---:|---:|---:|
| 1,000 | 0.47 | 0.42 | 2.30 |
| 10,000 | 4.86 | 4.64 | 20.85 |
| 50,000 | 26.54 | 23.15 | 138.96 |
| 100,000 | 60.09 | 48.28 | 285.02 |

![Building a heap of n requests](plots/heap_build.svg)

| n | Heap (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1,000 | 3.03 | 47.57 | 15.7× |
| 5,000 | 19.98 | 1,612.75 | 80.7× |
| 10,000 | 40.86 | 5,195.06 | 127.1× |
| 50,000 | 256.24 | — | — |

Log–log slope: heap **1.13**, naive **2.06** (0 = constant, 1 = linear, 2 = quadratic).

## B4. Trie: prefix length m vs number of results k (Semira)

1,000 searches for whole stored words of length m (k = 1).

| m | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 4 | 1.34 | 347.15 | 259.4× |
| 8 | 4.35 | 347.71 | 79.9× |
| 16 | 3.00 | 264.66 | 88.3× |
| 32 | 6.17 | 416.38 | 67.5× |
| 64 | 8.13 | 435.12 | 53.5× |

Log–log slope: trie **0.57**, naive **0.09** (0 = constant, 1 = linear, 2 = quadratic).

100 searches for the prefix "qz" (m = 2) when k stored words start with it.

| k | Trie (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 1 | 0.37 | 59.62 | 160.2× |
| 10 | 1.98 | 35.88 | 18.1× |
| 100 | 26.19 | 53.54 | 2.0× |
| 1,000 | 305.81 | 144.07 | 0.5× |
| 10,000 | 2,561.69 | 837.99 | 0.3× |

Log–log slope: trie **0.99**, naive **0.29** (0 = constant, 1 = linear, 2 = quadratic).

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
| 100 | 0.17 | 256.8 |
| 500 | 1.15 | 256.6 |
| 1,000 | 2.41 | 241.9 |
| 5,000 | 14.77 | 240.4 |
| 10,000 | 27.72 | 208.6 |
| 50,000 | 153.89 | 197.2 |

Log–log slope: **1.09**.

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
| 100 | 0.05 | 0.01 | 0.3× |
| 500 | 0.24 | 0.13 | 0.5× |
| 1,000 | 0.49 | 0.40 | 0.8× |
| 5,000 | 2.63 | 7.79 | 3.0× |
| 10,000 | 5.03 | 29.69 | 5.9× |
| 50,000 | 26.35 | 715.69 | 27.2× |
| 100,000 | 52.67 | 2,845.89 | 54.0× |

Log–log slope: linked list **1.02**, python list **1.80** (0 = constant, 1 = linear, 2 = quadratic).

![Activity log: linked list vs Python list](plots/linked_list.svg)

## B7. Matching engine: one process_next_request() (Solomon)

500 generated requests over n generated doctors and the 15-town network.

| Doctors n | ms per request | Candidates c | Booked |
|---:|---:|---:|---:|
| 100 | 0.144 | 7 | 88% |
| 500 | 0.208 | 34 | 100% |
| 1,000 | 0.296 | 68 | 100% |
| 5,000 | 1.128 | 334 | 100% |
| 10,000 | 2.367 | 666 | 100% |

Time per request by step (ms):

| Doctors n | heap | trie | dijkstra | hash lookups | sort | interval checks |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.0038 | 0.0024 | 0.0625 | 0.0138 | 0.0056 | 0.0050 |
| 500 | 0.0041 | 0.0035 | 0.0634 | 0.0644 | 0.0203 | 0.0039 |
| 1,000 | 0.0046 | 0.0055 | 0.0687 | 0.1368 | 0.0439 | 0.0037 |
| 5,000 | 0.0063 | 0.0254 | 0.0752 | 0.7221 | 0.2705 | 0.0055 |
| 10,000 | 0.0091 | 0.0428 | 0.0889 | 1.5816 | 0.7314 | 0.0090 |

![Matching: time per request by step](plots/matching_steps.svg)

## C. Memory: bytes per item (n = 10,000)

Measured with `tracemalloc`: memory held by the structure itself; the doctor records it points to are shared and not counted.

| Structure | Ours (bytes/item) | Naive (bytes/item) |
|---|---:|---:|
| Registry (HashTable vs list of pairs) | 109 | 73 |
| Name search (Trie vs list of pairs) | 235 | 130 |
| Request queue (heap vs list) | 8 | 8 |
| Schedule (IntervalTree vs list) | 183 | 136 |
