"""Trie experiments: separate the m (prefix length) and k (result count) costs.

A prefix search costs O(m + k): m steps down the tree, then a walk over the
subtree that holds the k results. (Strictly, the walk visits every node in
that subtree, so the second term is the subtree size, which is at least k.) The core benchmark grows n, and k grows
with it, so these experiments hold one of the two fixed.

| Function             | What it measures                                   | Returns |
|----------------------|----------------------------------------------------|---------|
| run_prefix_length    | 1,000 searches for whole words of length m, k = 1  | {m: (trie_ms, naive_ms)} |
| run_result_count     | 100 searches, m = 2, k matching words varies       | {k: (trie_ms, naive_ms)} |
| run_nodes            | trie nodes vs total characters of the names        | {n: (nodes, chars)} |

Usage:  python -m benchmarks.bench_trie

Owner: Semira Bereka
"""

import argparse
import random
import string

from benchmarks.common import median_ms
from data.generate import generate_doctors
from hakimlink.naive import NaivePrefixSearch
from hakimlink.structures.trie import Trie

WORDS = 5000
M_VALUES = [4, 8, 16, 32, 64]
K_VALUES = [1, 10, 100, 1000, 10000]
NODE_SIZES = [100, 1000, 5000]


def _random_word(rng, length, alphabet=string.ascii_lowercase):
    return "".join(rng.choice(alphabet) for _ in range(length))


def _build(words):
    trie, naive = Trie(), NaivePrefixSearch()
    for i, word in enumerate(words):
        trie.insert(word, f"L{i}")
        naive.insert(word, f"L{i}")
    return trie, naive


def run_prefix_length(m_values=M_VALUES, n=WORDS, repeats=5, seed=1):
    """Search for whole stored words of length m, so k = 1 and nothing hangs below.

    A separate set of n random words of length m is built for each m. The
    query is a complete stored word, so the walk below the prefix visits a
    single node and the measured time is the m steps down the tree.
    """
    rng = random.Random(seed)
    results = {}
    for m in m_values:
        words = list({_random_word(rng, m) for _ in range(n)})
        trie, naive = _build(words)
        queries = [rng.choice(words) for _ in range(1000)]
        results[m] = (
            median_ms(lambda: [trie.search_prefix(q) for q in queries], repeats),
            median_ms(lambda: [naive.search_prefix(q) for q in queries], repeats),
        )
    return results


def run_result_count(k_values=K_VALUES, noise=5000, repeats=5, seed=2):
    """k words start with "qz", plus `noise` words that do not; search "qz"."""
    rng = random.Random(seed)
    others = string.ascii_lowercase.replace("q", "")
    noise_words = [rng.choice(others) + _random_word(rng, 9) for _ in range(noise)]
    results = {}
    for k in k_values:
        matching = [f"qz{i:05d}" + _random_word(rng, 3) for i in range(k)]
        trie, naive = _build(noise_words + matching)
        assert len(trie.search_prefix("qz")) == k
        results[k] = (
            median_ms(lambda: [trie.search_prefix("qz") for _ in range(100)], repeats),
            median_ms(lambda: [naive.search_prefix("qz") for _ in range(100)], repeats),
        )
    return results


def _count_nodes(node):
    count, stack = 0, [node]
    while stack:
        current = stack.pop()
        count += 1
        stack.extend(current.children.values())
    return count


def run_nodes(sizes=NODE_SIZES, seed=3):
    """Trie nodes needed for n doctor names vs the total characters in them."""
    results = {}
    for n in sizes:
        trie = Trie()
        chars = 0
        for d in generate_doctors(n, seed=seed):
            trie.insert(d["name"], d["license"])
            chars += len(d["name"])
        results[n] = (_count_nodes(trie.root) - 1, chars)   # minus the empty root
    return results


def print_report(repeats):
    print(f"\nTrie experiments (median of {repeats} runs)\n")
    print("1. Prefix length m (k = 1), 1,000 searches over 5,000 words")
    print(f"{'m':>4} {'trie ms':>9} {'list ms':>9}")
    for m, (t, nv) in run_prefix_length(repeats=repeats).items():
        print(f"{m:>4} {t:>9.2f} {nv:>9.2f}")
    print("\n2. Number of results k (m = 2), 100 searches")
    print(f"{'k':>6} {'trie ms':>9} {'list ms':>9}")
    for k, (t, nv) in run_result_count(repeats=repeats).items():
        print(f"{k:>6} {t:>9.2f} {nv:>9.2f}")
    print("\n3. Nodes vs characters (doctor names)")
    for n, (nodes, chars) in run_nodes().items():
        print(f"  n={n}: {nodes} nodes for {chars} characters ({nodes / chars:.0%})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repeats", type=int, default=5)
    print_report(parser.parse_args().repeats)
