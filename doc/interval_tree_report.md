### Interval Tree (doctor schedules): Simretemedhn Sisay

**Operations and Big-O** (n = bookings of one doctor, k = bookings that overlap the query, j = number of "hops" in `next_free_slot`)

| Operation | Time | Why |
|---|---|---|
| `insert`, `delete`, `contains` | O(log n) | one root-to-leaf path, then at most O(log n) rotations back up |
| `overlaps` | O(log n) | follows **one** path: go left only if `left.max_end > start`, else right |
| `all_overlaps` | O(log n + k) | same pruning with `max_end`, plus the k answers |
| `next_free_slot` | O(j · (log n + k)) | each hop is one `all_overlaps`; `t` only moves forward |
| `in_order` | O(n) | visits every node once |

Space: **O(n)**. Each node holds `start`, `end`, `max_end`, `height` and two child links. The recursion depth is the tree height, O(log n). The AVL rule keeps `|height(left) − height(right)| ≤ 1`, so the height never goes above 1.44·log₂(n + 2).

**Experiment.** Everything is in `benchmarks/bench_interval_tree.py` (`python -m benchmarks.bench_interval_tree`).
- *Overlap check:* 1,000 `overlaps` queries against n bookings `[0,1), [2,3), [4,5), …`, tree against `NaiveSchedule` (an unsorted list scanned in full).
- *`next_free_slot` worst case:* n back-to-back bookings `[0,1), [1,2), …, [n−1,n)` and a call `next_free_slot(0, 1)`. The first free hour is after the last booking, so j = n. For contrast, a sparse day (1-hour booking every 3 hours), 1,000 calls.
- *Height:* n sorted inserts and n random inserts.
- *Space:* `tracemalloc` bytes per booking.
- Sizes n = 100, 500, 1,000, 5,000, 10,000, 50,000. Median of 5 runs. Building the structures is not timed.
- Machine: **<fill in your own: CPU, RAM, Python version>**. The numbers below were produced on an Intel Xeon 2.3 GHz, 1 core, Python 3.12.3. Re-run on your laptop and replace the tables before submitting.

**Results**

*Overlap check (1,000 queries), tree vs list*

| n | Tree (ms) | List (ms) | Speed-up |
|---:|---:|---:|---:|
| 100 | 0.40 | 2.01 | 5.0× |
| 500 | 0.55 | 9.92 | 17.9× |
| 1,000 | 0.62 | 19.62 | 31.7× |
| 5,000 | 0.86 | 97.61 | 113× |
| 10,000 | 1.07 | 198.74 | 186× |
| 50,000 | 1.62 | 1,033.45 | 639× |

Log–log slope from n = 100 to 50,000: tree **0.23**, list **1.00**.

*`next_free_slot`, fully booked day (j = n)*

| n | Time (ms) | ms / n | ms / (n log₂ n) |
|---:|---:|---:|---:|
| 100 | 0.08 | 0.00076 | 0.000115 |
| 1,000 | 1.03 | 0.00103 | 0.000103 |
| 10,000 | 13.03 | 0.00130 | 0.000098 |
| 50,000 | 74.49 | 0.00149 | 0.000095 |

Log–log slope: **1.10**. On a sparse day (1,000 calls) the time only goes from 1.35 ms (n = 100) to 4.52 ms (n = 50,000).

*Height*

| n | Sorted inserts | Random inserts | log₂ n | AVL limit 1.44·log₂(n+2) |
|---:|---:|---:|---:|---:|
| 1,000 | 10 | 12 | 9.97 | 14.35 |
| 10,000 | 14 | 16 | 13.29 | 19.13 |
| 50,000 | 16 | 19 | 15.61 | 22.48 |

*Space:* about 183 bytes per booking for the tree and 122 for the plain list at n = 10,000.

**Theory vs measured**
- **Overlap check matches O(log n).** n grew 500× and the tree's time grew only 4×; the list grew 514×, which is the linear behaviour O(n) predicts. The tree grew a bit more than log₂ n alone predicts (2.35× from n = 100 to 50,000). The reason is not the algorithm: a bigger tree no longer fits in the CPU cache, and each step in Python is an attribute lookup on an object. At small n the fixed cost of 1,000 Python function calls hides the difference (5× at n = 100).
- **`next_free_slot` is O(n log n) in the worst case, not O(n).** Each of the n hops runs an `all_overlaps` call that costs O(log n). The measured data fits n log n better: ms/n keeps rising (×1.9 from n = 100 to 50,000, close to the 2.35× growth of log₂ n), while ms/(n log₂ n) stays almost flat (0.000115 → 0.000095). The log–log slope of 1.10 is "slightly above linear", as expected for n log n. This worst case happens only on a fully booked day. With real data a doctor has a limited number of bookable hours, so j is small and the call costs about O(log n).
- **Height matches the AVL guarantee.** Even for sorted inserts, where a plain BST would have height n, the height is within 1–2 levels of log₂ n and always below the 1.44·log₂(n+2) limit. The unit test checks the limit after every one of 10,000 random inserts and deletes.
- **Space is O(n), but the constant is larger than the list's** (183 vs 122 bytes), because every node also stores `max_end`, `height` and two pointers. This is the price paid for O(log n) queries.

**Bottleneck and a feasible improvement**
1. *`next_free_slot` on a fully booked day:* instead of calling `all_overlaps` at every hop, find the first gap in a single in-order walk, or keep each node's largest gap in the subtree (like `max_end`). Then the first free slot is found in O(log n).
2. *Memory:* adding `__slots__` to `Node` cut memory from 183 to 143 bytes per booking (−22%) in our test, with no change in behaviour.
3. *`all_overlaps` and `in_order` are recursive.* Recursion depth is only O(log n) thanks to AVL (at most about 25 for 50,000 bookings), so there is no stack risk.