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
## Dijkstra Scaling: Heap-Based vs Naive
### Objective
The objective of this experiment was to evaluate how our heap-based Dijkstra algorithm performs as the size of a weighted, connected, sparse graph increases. It also compares our implementation with a naive Dijkstra algorithm that finds the minimum-distance unvisited vertex using a linear scan.
### Experimental Method

I generated connected sparse graphs containing 15, 100, 500, 1,000, and 5,000 towns. Each graph contained approximately twice as many roads as towns (E ≈ 2V). A spanning tree was generated first to guarantee that every town was reachable.

I measured both algorithms in milliseconds using three repetitions and selected the median execution time. Graph generation and loading were excluded from the measured execution time.

### Benchmark Results

| Vertices (V)   | Edges (E)   | Heap-based Dijkstra (ms)   | Naive Dijkstra (ms) |
|---:              |---:               |---:                 |---:|
| 15               | 30              | 0.3083               | 0.1864 |
| 100              | 200             | 1.5025               | 1.9726 |
| 500              | 1,000           | 6.7155               | 37.7792 |
| 1,000            | 2,000           | 24.5373              | 84.6041 |
| 5,000            | 10,000          | 78.6161              | 2,331.9177 |

The naive algorithm was slightly faster on the smallest graph because the heap has some additional overhead. However, as the graph grows, heap-based Dijkstra becomes significantly faster. At 5,000 vertices, our implementation is approximately 29.7 times faster than the naive implementation.

### Complexity Analysis

Our heap-based Dijkstra implementation has an expected time complexity of O((V + E) log V), while the naive implementation has a time complexity of O(V² + E), because it repeatedly scans the unvisited vertices to find the minimum-distance vertex.

The normalized execution time, T(V)/((V + E) log₂ V), stayed within a relatively narrow range for our heap-based implementation across the tested graph sizes, supporting the expected scaling behavior.

We use an adjacency list because it requires O(V + E) memory, compared with O(V²) memory for an adjacency matrix. Since our road network is sparse, an adjacency list is more memory-efficient.

### Conclusion and Practical Consideration

The experiment demonstrates that using a Min-Heap improves Dijkstra's performance for larger sparse graphs. Since Dijkstra may run for every doctor or service-location request, we could cache shortest-distance results for frequently used source towns. The cache should be invalidated whenever towns or road distances change.

Overall, the experiment supports using an adjacency-list graph with a Min-Heap for the HakimLink road-network implementation.

**Author:** Lawgaw Sefineh  
**Component:** Dijkstra Scaling  
**Branch:** feature/phase3-lawgaw
