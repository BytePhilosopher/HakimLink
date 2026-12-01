# HakimLink

A freelance doctor marketplace for Ethiopia, built with data structures implemented from scratch.
Course project for CoSc 2092 Data Structures and Algorithms, Addis Ababa University (Section Two).

> **Status:** placeholder scaffold. Nothing is implemented yet.

## Layout

| Path | Component | Owner |
|---|---|---|
| `hakimlink/structures/hash_table.py` | Hash Table, doctor registry | Kedist Eyasu |
| `hakimlink/structures/graph.py` | Weighted Graph + Dijkstra | Lawgaw Sefineh |
| `hakimlink/structures/min_heap.py` | Min-Heap priority queue | Natnael Endale |
| `hakimlink/structures/trie.py` | Trie prefix search | Semira Bereka |
| `hakimlink/structures/interval_tree.py` | AVL Interval Tree schedules | Simretemedhn Sisay |
| `hakimlink/matching.py` | Matching engine | Solomon Tsega |
| `tests/`, `benchmarks/` | Tests and performance experiments | Yostina Abera |
| `hakimlink/cli.py`, `hakimlink/data_loader.py`, `hakimlink/structures/linked_list.py` | CLI, JSON loading, activity log | Zufan Fekadie |
| `data/` | Sample doctors, towns (15+), requests | — |

## Run

```bash
pip install -r requirements.txt
python main.py      # CLI (not yet implemented)
pytest              # tests (not yet implemented)
```
