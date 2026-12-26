# Trie Defense Notes

## What HakimLink stores and why

A Trie is a character-by-character tree. HakimLink inserts lower-case doctor
names and specialties. Each node maps child characters to nodes and has a set
of license numbers when a complete stored word ends there. Words with shared
prefixes reuse the same nodes.

The matching engine uses the Trie for exact specialty lookup and for finding
doctor names or specialties that begin with user-entered text. It makes
prefix descent proportional to the prefix length rather than scanning every
stored word.

A hash table is useful for exact keys, but a hash of the full word does not
provide a way to find all words sharing an arbitrary prefix. A hash-table-only
solution must scan all words and test `startswith` (or maintain a separate
prefix index). The Trie follows the prefix characters directly.

## Public methods and complexity

Let L be a word length, m the prefix length, S the number of Trie nodes visited
under the prefix (including nonterminal nodes), W the sum of character lengths
of the returned words, and R the total number of license entries copied into
the result. For a limited search, use S_k, W_k, and R_k for the work done before
the first k results are collected. h is the maximum depth below the located
prefix node.

| Method | Behavior and time | Auxiliary/output space |
|---|---|---|
| `Trie()` | Create an empty root: O(1) | O(1) |
| `insert(word, license)` | Case-insensitive; create/follow L character nodes and add the license: O(L) average set work | Up to O(L) new nodes |
| `search_exact(word)` | Case-insensitive; follow the exact path and return a copied license set, or a new empty `set()`: O(L + r), where r is the number of licenses returned | O(r) for the returned set |
| `search_prefix(prefix, limit=None)` | Case-insensitive; missing prefix returns `{}`. Unlimited: O(m + S + W + R). With positive limit k: O(m + S_k + W_k + R_k), then stop at k terminal words. Non-positive limit returns `{}`. | O(m + h) traversal path/stack plus O(k + W_k + R_k) returned dictionary/sets; omit k for unlimited search |
| `delete(word, license)` | Case-insensitive; remove one license and prune empty nodes on unwind: O(L) average set work | O(L) recursive call stack |

`search_prefix` does not have a general O(m + k) bound based only on the number
of results k. It may inspect nonterminal nodes before finding results, and it
must construct each returned key and copy each returned license set. With a
limit, it may still inspect many nodes if matches are sparse or occur late.
Duplicate insertions do not duplicate a license because the terminal stores a
set.

## Hand trace: insertion, search, and backtracking

Insert `car`, `card`, `cards`, `care`, `cart`, and `cat`, each with its own
license. The relevant shape is:

```text
root
└── c
    └── a
        ├── r  [car]
        │   ├── d  [card]
        │   │   └── s  [cards]
        │   ├── e  [care]
        │   └── t  [cart]
        └── t  [cat]
```

For `search_prefix("CA")`, the method lowercases the prefix and descends to
node `a`. The shared mutable path starts as `['c', 'a']`. Descending through
`r` reaches terminal `car`; then DFS visits `d`, reaches `card`, and reaches
`cards`. When the `d` frame is exhausted, it pops `d` from the path before
visiting sibling `e`, so the next key is `care`, not a key containing `d`.
After the `r` frame ends, DFS backtracks to `ca` and visits sibling `t` to
collect `cat`. The full word string is joined from the path only at terminal
nodes.

The stack holds child iterators. Each iterator remembers where to resume among
siblings. Descending appends one character to the shared path. When a child
frame is exhausted, the method pops the last character to restore its parent's
path. A leaf has no child frame, so its character is popped immediately.

## Worst cases and `limit`

- A new unrelated word of length L requires up to L new nodes; a chain can make
  Trie height proportional to the longest word.
- Exact search is O(L + r) when the match or a missing character near the end
  is reached.
- An empty or short prefix can put nearly the whole Trie in the matching
  subtree. Unlimited search then visits those nodes and pays W + R to construct
  keys and copy license sets.
- `limit=k` returns at most k words and stops as soon as the kth terminal is
  collected. It limits output, not necessarily nodes visited: a sparse subtree
  can require traversing far before finding k matches. `limit=0` and negative
  limits return `{}`. `None` means no result limit.
- Results follow Trie child insertion/traversal order; they are not guaranteed
  alphabetical. Each returned license set is independent of the internal set.

## Three live coding modifications

### 1. Count words beginning with a prefix

Add `count_prefix(prefix)`: descend m characters, return 0 if the path is
missing, then iteratively visit the subtree and increment once per node with a
non-empty license set. Do not create word strings or copy license sets.
Complexity is O(m + S) time and O(h) stack. This counts distinct stored words,
not licenses. For O(m) query time, maintain a descendant-word counter at each
node, incrementing only when a terminal changes from empty to non-empty and
decrementing when its last license is removed.

### 2. Limit the number of results

`search_prefix(prefix, limit=k)` already implements this change. Return `{}` at
zero/negative limits, collect at terminal nodes, and break immediately after
k result words. Explain that this caps the output but does not guarantee O(k)
node visits.

### 3. Return results alphabetically

For unlimited results, sort the collected keys and rebuild the dictionary:

```python
return {word: results[word] for word in sorted(results)}
```

Sorting adds O(k log k) string comparisons (comparison cost depends on shared
characters), after the traversal. If `limit` must mean the alphabetically
first k words, sorting only after the current early stop is insufficient:
either collect/sort all matches and slice, or traverse children in sorted
character order and stop at k.

## Likely defense questions

**Why use an explicit stack instead of recursion?** It avoids Python recursion
depth limits and keeps the DFS traversal state explicit.

**Why store iterators on the stack?** Each frame resumes its node's child
dictionary at the next sibling; the algorithm does not store a copied path for
every pending node.

**Why use one mutable path?** A single character list is extended on descent and
backtracked on frame completion. Full result strings are made only at terminal
nodes.

**Why copy the license sets?** Callers can mutate a returned set without
changing the Trie.

**Does `limit=k` guarantee only k nodes are visited?** No. It limits matching
words returned; nonterminal or sparse branches may require more visits.

**Does prefix search return alphabetical results?** No. The current child
dictionaries preserve insertion order; alphabetical output is a separate
modification.

## Draft for final report section 4.4

### Before and after the Phase 4 implementation

The same B4 workload (fixed seeds, parameters and 5 median repeats) was run
against the Git version, the pre-correction Phase 4 version, and the corrected
shared-path implementation:

```text
python -m benchmarks.bench_trie --repeats 5
```

Result-count measurements (milliseconds):

| k | Git baseline | Pre-correction | Corrected | Corrected vs Git | Corrected vs pre-correction |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.23 | 0.48 | 0.24 | 4.3% slower | 50.0% faster |
| 10 | 0.84 | 2.96 | 1.43 | 70.2% slower | 51.7% faster |
| 100 | 8.97 | 25.00 | 19.02 | 112.0% slower | 23.9% faster |
| 1,000 | 98.73 | 259.41 | 171.40 | 73.6% slower | 33.9% faster |
| 10,000 | 1,457.97 | 3,249.18 | 2,063.39 | 41.5% slower | 36.5% faster |

The shared-path correction improves large-k performance by 33.9% at k=1,000
and 36.5% at k=10,000 relative to the pre-correction implementation. It still
does not beat the Git baseline: the remaining regressions are 73.6% and 41.5%,
respectively. This confirms that eliminating per-node path tuples helps, but
the iterative Python traversal and required result construction/copying remain
costly when output is large. Do not claim that the optimization beats the
original Trie on this benchmark.
