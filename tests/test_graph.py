"""Tests for graph.

Owner: Yostina Abera
"""

import json
import math
import random
from pathlib import Path

import pytest

from hakimlink.structures import graph

TOWNS_FILE = Path(__file__).resolve().parent.parent / "data" / "towns.json"
INF = float("inf")


@pytest.fixture(autouse=True)
def fresh_graph():
    graph.default_graph.clear()


def build(towns, roads):
    for town in towns:
        graph.add_town(town)
    for a, b, km in roads:
        graph.add_road(a, b, km)


# ---------- add_town ----------

def test_add_town_returns_true_then_false_for_duplicate():
    assert graph.add_town("Adama") is True
    assert graph.add_town("Adama") is False
    assert graph.towns == ["Adama"]
    assert graph.neighbors("Adama") == []


@pytest.mark.parametrize("bad", ["", "   ", None, 42])
def test_add_town_rejects_invalid_names(bad):
    with pytest.raises(ValueError):
        graph.add_town(bad)


# ---------- add_road ----------

def test_add_road_is_undirected():
    build(["A", "B"], [("A", "B", 10)])
    assert graph.neighbors("A") == [("B", 10)]
    assert graph.neighbors("B") == [("A", 10)]


def test_add_road_twice_updates_distance_without_duplicating():
    build(["A", "B"], [("A", "B", 10), ("A", "B", 7)])
    assert graph.neighbors("A") == [("B", 7)]
    assert graph.neighbors("B") == [("A", 7)]


def test_add_road_accepts_zero_and_float_distances():
    build(["A", "B", "C"], [("A", "B", 0), ("B", "C", 2.5)])
    assert graph.neighbors("B") == [("A", 0), ("C", 2.5)]


def test_add_road_requires_both_towns():
    graph.add_town("A")
    with pytest.raises(ValueError):
        graph.add_road("A", "Missing", 5)
    with pytest.raises(ValueError):
        graph.add_road("Missing", "A", 5)


def test_add_road_rejects_self_loop():
    graph.add_town("A")
    with pytest.raises(ValueError):
        graph.add_road("A", "A", 5)


@pytest.mark.parametrize("km", [-1, INF, float("nan"), "10", None, True])
def test_add_road_rejects_invalid_distance(km):
    build(["A", "B"], [])
    with pytest.raises(ValueError):
        graph.add_road("A", "B", km)
    assert graph.neighbors("A") == []


# ---------- remove_road ----------

def test_remove_road_removes_both_directions():
    build(["A", "B", "C"], [("A", "B", 1), ("A", "C", 2)])
    assert graph.remove_road("B", "A") is True
    assert graph.neighbors("A") == [("C", 2)]
    assert graph.neighbors("B") == []


def test_remove_missing_road_returns_false():
    build(["A", "B"], [])
    assert graph.remove_road("A", "B") is False


def test_remove_road_requires_both_towns():
    graph.add_town("A")
    with pytest.raises(ValueError):
        graph.remove_road("A", "Missing")


# ---------- neighbors ----------

def test_neighbors_unknown_town_raises():
    with pytest.raises(ValueError):
        graph.neighbors("Nowhere")


def test_neighbors_returns_a_copy():
    build(["A", "B"], [("A", "B", 1)])
    graph.neighbors("A").append(("Z", 99))
    assert graph.neighbors("A") == [("B", 1)]


# ---------- dijkstra ----------

def test_dijkstra_unknown_source_raises():
    with pytest.raises(ValueError):
        graph.dijkstra("Nowhere")


def test_dijkstra_single_town():
    graph.add_town("A")
    assert graph.dijkstra("A") == {"A": 0}


def test_dijkstra_prefers_shorter_multi_hop_path():
    # Direct A-C is 10, but A-B-C is 3.
    build(["A", "B", "C"], [("A", "C", 10), ("A", "B", 1), ("B", "C", 2)])
    assert graph.dijkstra("A") == {"A": 0, "B": 1, "C": 3}


def test_dijkstra_unreachable_towns_are_infinite():
    build(["A", "B", "Island"], [("A", "B", 4)])
    result = graph.dijkstra("A")
    assert result["B"] == 4
    assert result["Island"] == INF
    assert graph.dijkstra("Island") == {"A": INF, "B": INF, "Island": 0}


def test_dijkstra_reflects_road_updates_and_removals():
    build(["A", "B", "C"], [("A", "B", 5), ("B", "C", 5), ("A", "C", 20)])
    assert graph.dijkstra("A")["C"] == 10

    graph.add_road("A", "C", 3)
    assert graph.dijkstra("A")["C"] == 3

    graph.remove_road("A", "C")
    assert graph.dijkstra("A")["C"] == 10

    graph.remove_road("B", "C")
    assert graph.dijkstra("A")["C"] == INF


def test_dijkstra_zero_weight_edges():
    build(["A", "B", "C"], [("A", "B", 0), ("B", "C", 0)])
    assert graph.dijkstra("A") == {"A": 0, "B": 0, "C": 0}


def test_dijkstra_is_symmetric():
    build(
        ["A", "B", "C", "D"],
        [("A", "B", 3), ("B", "C", 4), ("C", "D", 1), ("A", "D", 9)],
    )
    for u in graph.towns:
        dist_u = graph.dijkstra(u)
        for v in graph.towns:
            assert dist_u[v] == graph.dijkstra(v)[u]


def floyd_warshall(towns, roads):
    """Naive O(n^3) all-pairs reference used to check Dijkstra."""
    dist = {u: {v: (0 if u == v else INF) for v in towns} for u in towns}
    for a, b, km in roads:
        dist[a][b] = dist[b][a] = km  # later duplicates overwrite, like add_road
    for k in towns:
        for i in towns:
            for j in towns:
                if dist[i][k] + dist[k][j] < dist[i][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
    return dist


@pytest.mark.parametrize("seed", range(5))
def test_dijkstra_matches_floyd_warshall_on_random_graphs(seed):
    rng = random.Random(seed)
    towns = [f"T{i}" for i in range(12)]
    roads = []
    for _ in range(25):
        a, b = rng.sample(towns, 2)
        roads.append((a, b, rng.randint(0, 100)))

    build(towns, roads)
    expected = floyd_warshall(towns, roads)

    for source in towns:
        assert graph.dijkstra(source) == expected[source]


# ---------- load_graph with the real data ----------

def test_load_graph_real_data():
    assert graph.load_graph(TOWNS_FILE) is True

    data = json.loads(TOWNS_FILE.read_text(encoding="utf-8"))
    assert sorted(graph.towns) == sorted(data["towns"])
    assert ("Bishoftu", 52) in graph.neighbors("Addis Ababa")
    assert ("Addis Ababa", 52) in graph.neighbors("Bishoftu")


def test_load_graph_real_distances_from_addis():
    graph.load_graph(TOWNS_FILE)
    dist = graph.dijkstra("Addis Ababa")

    assert dist["Addis Ababa"] == 0
    assert dist["Hawassa"] == 279          # direct beats 92 + 220 via Adama
    assert dist["Shashemene"] == 92 + 197  # only reachable through Adama
    assert dist["Jimma"] == 349            # direct beats 115 + 254 via Ambo
    assert dist["Gondar"] == 580 + 168
    assert dist["Axum"] == 132 + 267 + 409 + 115 + 126
    assert all(math.isfinite(d) for d in dist.values())


def test_load_graph_replaces_previous_graph():
    build(["Old"], [])
    graph.load_graph(TOWNS_FILE)
    assert "Old" not in graph.towns
    with pytest.raises(ValueError):
        graph.neighbors("Old")


def test_load_graph_rejects_road_to_unknown_town(tmp_path):
    bad = tmp_path / "towns.json"
    bad.write_text(json.dumps({
        "towns": ["A"],
        "roads": [{"from": "A", "to": "B", "km": 5}],
    }))
    with pytest.raises(ValueError):
        graph.load_graph(bad)


def test_load_graph_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        graph.load_graph(tmp_path / "nope.json")


def test_graph_instances_are_isolated():
    first = graph.Graph()
    second = graph.Graph()
    first.add_town("A")

    assert first.towns == ["A"]
    assert second.towns == []


def test_shortest_path_reconstructs_real_route_and_cache_invalidates():
    road_graph = graph.Graph()
    road_graph.load(TOWNS_FILE)

    distance, route = road_graph.shortest_path("Bishoftu", "Adama")
    assert distance == 144
    assert route == ["Bishoftu", "Addis Ababa", "Adama"]

    road_graph.add_road("Bishoftu", "Adama", 3)
    assert road_graph.shortest_path("Bishoftu", "Adama") == (
        3,
        ["Bishoftu", "Adama"],
    )

    assert road_graph.remove_road("Bishoftu", "Adama") is True
    assert road_graph.shortest_path("Bishoftu", "Adama") == (
        144,
        ["Bishoftu", "Addis Ababa", "Adama"],
    )


def test_shortest_path_unreachable_town_returns_infinity_and_empty_route():
    road_graph = graph.Graph()
    road_graph.add_town("A")
    road_graph.add_town("Island")

    assert road_graph.shortest_path("A", "Island") == (INF, [])
