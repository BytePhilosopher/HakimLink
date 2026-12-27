"""Weighted undirected town graph and Dijkstra shortest paths."""

import json
import math

from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.min_heap import create_heap, extract_min, insert, is_empty


class Graph:
    """Adjacency-list graph with cached shortest-path results per source."""

    def __init__(self):
        self.graph = HashTable()
        self.towns = []
        self._shortest_paths = {}

    def add_town(self, town):
        if not isinstance(town, str) or not town.strip():
            raise ValueError("Town name must be a non-empty string")

        added = self.graph.register(town, [])
        if added:
            self.towns.append(town)
            self.clear_cache()
        return added

    def add_road(self, a, b, km):
        if not self.graph.contains(a) or not self.graph.contains(b):
            raise ValueError("Both towns must exist in the graph")
        if a == b:
            raise ValueError("A town cannot have a road to itself")
        if isinstance(km, bool) or not isinstance(km, (int, float)):
            raise ValueError("Distance must be a number")
        if not math.isfinite(km) or km < 0:
            raise ValueError("Distance must be a finite non-negative number")

        neighbors_a = self.graph.get(a)
        neighbors_b = self.graph.get(b)
        for neighbors, town in ((neighbors_a, b), (neighbors_b, a)):
            for index, (neighbor, _distance) in enumerate(neighbors):
                if neighbor == town:
                    neighbors[index] = (town, km)
                    break
            else:
                neighbors.append((town, km))

        self.graph.put(a, neighbors_a)
        self.graph.put(b, neighbors_b)
        self.clear_cache()

    def remove_road(self, a, b):
        if not self.graph.contains(a) or not self.graph.contains(b):
            raise ValueError("Both towns must exist in the graph")

        neighbors_a = self.graph.get(a)
        neighbors_b = self.graph.get(b)
        new_a = [(town, distance) for town, distance in neighbors_a if town != b]
        new_b = [(town, distance) for town, distance in neighbors_b if town != a]
        removed = len(new_a) < len(neighbors_a)
        if removed:
            self.graph.put(a, new_a)
            self.graph.put(b, new_b)
            self.clear_cache()
        return removed

    def neighbors(self, town):
        if not self.graph.contains(town):
            raise ValueError(f"Town not found: {town}")
        return list(self.graph.get(town))

    def clear(self):
        self.graph = HashTable()
        self.towns.clear()
        self.clear_cache()

    def clear_cache(self):
        self._shortest_paths.clear()

    def load(self, path):
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        replacement = Graph()
        for town in data["towns"]:
            replacement.add_town(town)
        for road in data["roads"]:
            replacement.add_road(road["from"], road["to"], road["km"])

        self.graph = replacement.graph
        self.towns[:] = replacement.towns
        self.clear_cache()
        return True

    def _dijkstra_data(self, source):
        if not self.graph.contains(source):
            raise ValueError(f"Town not found: {source}")
        cached = self._shortest_paths.get(source)
        if cached is not None:
            return cached

        distances = {town: float("inf") for town in self.towns}
        previous = {source: None}
        distances[source] = 0
        heap = create_heap()
        insert(heap, (0, source))

        while not is_empty(heap):
            current_distance, current_town = extract_min(heap)
            if current_distance != distances[current_town]:
                continue
            for neighbor, road_distance in self.neighbors(current_town):
                new_distance = current_distance + road_distance
                if new_distance < distances[neighbor]:
                    distances[neighbor] = new_distance
                    previous[neighbor] = current_town
                    insert(heap, (new_distance, neighbor))

        cached = (distances, previous)
        self._shortest_paths[source] = cached
        return cached

    def dijkstra(self, source):
        """Return shortest distances from ``source`` to every town."""
        distances, _previous = self._dijkstra_data(source)
        return distances.copy()

    def shortest_path(self, source, target):
        """Return shortest distance and route; unreachable targets have no route."""
        distances, previous = self._dijkstra_data(source)
        if target not in distances:
            raise ValueError(f"Town not found: {target}")
        distance = distances[target]
        if math.isinf(distance):
            return distance, []

        route = []
        current = target
        while current is not None:
            route.append(current)
            current = previous[current]
        route.reverse()
        return distance, route


default_graph = Graph()
towns = default_graph.towns


def add_town(town):
    return default_graph.add_town(town)


def add_road(a, b, km):
    return default_graph.add_road(a, b, km)


def remove_road(a, b):
    return default_graph.remove_road(a, b)


def neighbors(town):
    return default_graph.neighbors(town)


def clear():
    return default_graph.clear()


def clear_cache():
    return default_graph.clear_cache()


def load_graph(path):
    return default_graph.load(path)


def dijkstra(source):
    return default_graph.dijkstra(source)


def shortest_path(source, target):
    return default_graph.shortest_path(source, target)
