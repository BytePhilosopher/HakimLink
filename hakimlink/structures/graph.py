
"""
Weighted undirected graph using an adjacency list
and Dijkstra's shortest path algorithm.

Ethiopian town network; road distances in km.

Owner: Lawgaw Sefineh
Status: Implemented.
"""


# TODO: implement

import json
import math
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.min_heap import (
    create_heap,
    insert,
    extract_min,
    is_empty
)

# Store the graph using our Custom HashTable
graph = HashTable()

# Keep a list of town names for Dijkstra
towns = []


# 1. Add a town
def add_town(town):
    global towns

    if not isinstance(town, str) or not town.strip():
        raise ValueError("Town name must be a non-empty string")

    added = graph.register(town, [])

    if added:
        towns.append(town)

    return added


# 2. Add a road between two towns
def add_road(a, b, km):

    if not graph.contains(a) or not graph.contains(b):
        raise ValueError("Both towns must exist in the graph")

    if a == b:
        raise ValueError("A town cannot have a road to itself")

    if isinstance(km, bool) or not isinstance(km, (int, float)):
        raise ValueError("Distance must be a number")

    if not math.isfinite(km) or km < 0:
        raise ValueError("Distance must be a finite non-negative number")

    # Get the current neighbors
    neighbors_a = graph.get(a)
    neighbors_b = graph.get(b)

    # Add or update the road in both directions
    updated_a = False

    for i, (neighbor, distance) in enumerate(neighbors_a):
        if neighbor == b:
            neighbors_a[i] = (b, km)
            updated_a = True
            break

    if not updated_a:
        neighbors_a.append((b, km))

    updated_b = False

    for i, (neighbor, distance) in enumerate(neighbors_b):
        if neighbor == a:
            neighbors_b[i] = (a, km)
            updated_b = True
            break

    if not updated_b:
        neighbors_b.append((a, km))

    # Save updated adjacency lists
    graph.put(a, neighbors_a)
    graph.put(b, neighbors_b)


# 3. Remove a road
def remove_road(a, b):

    if not graph.contains(a) or not graph.contains(b):
        raise ValueError("Both towns must exist in the graph")

    neighbors_a = graph.get(a)
    neighbors_b = graph.get(b)

    # Remove b from a's neighbors
    new_a = [
        (neighbor, distance)
        for neighbor, distance in neighbors_a
        if neighbor != b
    ]

    # Remove a from b's neighbors
    new_b = [
        (neighbor, distance)
        for neighbor, distance in neighbors_b
        if neighbor != a
    ]

    removed = len(new_a) < len(neighbors_a)

    graph.put(a, new_a)
    graph.put(b, new_b)

    return removed


# 4. Get neighboring towns
def neighbors(town):

    if not graph.contains(town):
        raise ValueError(f"Town not found: {town}")

    return list(graph.get(town))


# 5. Remove every town and road
def clear():

    global graph, towns

    graph = HashTable()
    towns = []


# 6. Load towns and roads from JSON
def load_graph(path):

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Start with an empty graph
    clear()

    # Add all towns first
    for town in data["towns"]:
        add_town(town)

    # Add the roads
    for road in data["roads"]:
        add_road(
            road["from"],
            road["to"],
            road["km"]
        )

    return True


# 7. Dijkstra's shortest path algorithm
def dijkstra(source):

    if not graph.contains(source):
        raise ValueError(f"Town not found: {source}")

    # Initially, all distances are infinity
    distances = {}

    for town in towns:
        distances[town] = float("inf")

    # Distance from source to itself is zero
    distances[source] = 0

    # Create our teammate's Custom MinHeap
    heap = create_heap()

    # Insert (distance, town) into the heap
    insert(heap, (0, source))

    while not is_empty(heap):

        # Get the town with the smallest distance
        current_distance, current_town = extract_min(heap)

        # Skip outdated heap entries
        if current_distance != distances[current_town]:
            continue

        # Visit the current town's neighbors
        for neighbor, road_distance in neighbors(current_town):

            # Calculate the new possible distance
            new_distance = current_distance + road_distance

            # Update if we found a shorter route
            if new_distance < distances[neighbor]:

                distances[neighbor] = new_distance

                # Insert the updated distance into the heap
                insert(heap, (new_distance, neighbor))

    return distances
