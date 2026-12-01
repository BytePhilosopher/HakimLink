# HakimLink benchmark results

Best of 3 runs, times in milliseconds. Lookup, prefix and conflict rows time 1000 queries each.

## License lookup: HashTable vs naive (O(1) vs O(n))

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 1.60 | 2.75 | 1.7× |
| 500 | 1.61 | 13.55 | 8.4× |
| 1,000 | 1.61 | 28.71 | 17.8× |
| 5,000 | 1.88 | 154.24 | 82.2× |

## Prefix search: Trie vs naive (O(m + k) vs O(n·m))

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 11.89 | 16.73 | 1.4× |
| 500 | 30.57 | 79.87 | 2.6× |
| 1,000 | 46.33 | 163.39 | 3.5× |
| 5,000 | 81.17 | 843.29 | 10.4× |

## Request triage: Min-Heap vs naive (O(n log n) vs O(n²) for n requests)

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.20 | 0.46 | 2.2× |
| 500 | 1.38 | 10.61 | 7.7× |
| 1,000 | 3.04 | 44.16 | 14.5× |
| 5,000 | 20.09 | 1166.69 | 58.1× |

## Booking conflict: Interval Tree vs naive (O(log n + k) vs O(n))

| n | Ours (ms) | Naive (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.84 | 4.81 | 5.7× |
| 500 | 1.15 | 23.59 | 20.6× |
| 1,000 | 1.34 | 47.74 | 35.7× |
| 5,000 | 1.76 | 240.32 | 136.4× |

## Dijkstra (no naive baseline)

Average time for one `dijkstra(source)` call over the town network (V = 15): **0.061 ms**.
