# Interval Tree Defense Sheet

## What it stores and why

The interval tree stores half-open `[start, end)` doctor booking intervals. It is an AVL-balanced binary search tree ordered by `(start, end)`, with `max_end` in every node. It is better than scanning every booking for overlap and free-slot operations because AVL height stays logarithmic and `max_end` lets overlap checks prune subtrees that end before the query.

## Public functions and costs

| Function | Cost | Why |
|---|---|---|
| `contains(start, end)` | O(log n) time, O(1) extra space | One BST comparison per level by `(start, end)`. |
| `insert(start, end)` | O(log n) time, O(log n) recursion space | Search and insert, then update and rebalance ancestors. |
| `delete(start, end)` | O(log n) time, O(log n) recursion space | Search and replace a two-child node by its successor, then rebalance. |
| `overlaps(start, end)` | O(log n) time, O(1) extra space | One search path plus `left.max_end > start` pruning. |
| `all_overlaps(start, end)` | O(log n + k) time, O(k) output space | Prune irrelevant subtrees and collect only the k overlaps. |
| `next_free_slot(after, duration)` | O(n) worst case, O(log n + j) practice, O(n) stack space | One iterative in-order walk; j is the number of conflicts visited. |
| `in_order()` | O(n) time, O(n) result space | Standard left-node-right recursion. |

## Small hand trace

Insert bookings `(9,10)`, `(10,11)`, `(11,12)`.

1. Start with `t = 9`, duration `1`.
2. `(9,10)` conflicts, so `t = 10`.
3. `(10,11)` conflicts, so `t = 11`.
4. `(11,12)` conflicts, so `t = 12`.
5. The walk ends and returns `12`.

Insert `(9,10)`, `(12,13)`, then search duration `2` from `9`: `(9,10)` moves `t` to `10`; `(12,13)` starts at `12 >= 10 + 2`, so the gap `[10,12)` fits and `10` is returned.

## Worst case

The interval tree itself is AVL-balanced, so a search or insert is O(log n). `next_free_slot` is O(n) worst case when the candidate overlaps enough intervals or must walk the whole ordered sequence. A single long booking may also block a large range. It happens in this app when a doctor has many consecutive or overlapping appointments.

## Three live modifications

1. Treat intervals as closed `[start,end]`: change the overlap condition from `a < d and c < b` to `a <= d and c <= b`, and explain the half-open test changes.
2. List every booking overlapping a range: reuse `_collect`, but add one range-pruning condition to `in_order` or `_collect`.
3. Explain and trace a left-left, right-right, left-right or right-left AVL rotation, including `update()` and `rebalance()`.
