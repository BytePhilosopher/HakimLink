
import random


def generate_graph(vertex_count, seed=42):
    """
    Generate a random connected, undirected, weighted sparse graph.

    Each vertex represents a town.
    Each edge represents a road.
    Each edge has a positive distance in kilometers.
    """

    if vertex_count < 2:
        raise ValueError("A graph must contain at least 2 vertices.")

    rng = random.Random(seed)

    towns = [f"Town_{i}" for i in range(vertex_count)]
    roads = []
    existing_edges = set()

    # Step 1: Create a random spanning tree.
    # This guarantees that every town is connected.
    for i in range(1, vertex_count):
        parent = rng.randrange(i)

        a = towns[i]
        b = towns[parent]

        roads.append({
            "from": a,
            "to": b,
            "km": rng.randint(1, 100)
        })

        existing_edges.add((min(i, parent), max(i, parent)))

    # Step 2: Add extra roads until E is approximately 2V.
    target_edges = min(
        2 * vertex_count,
        vertex_count * (vertex_count - 1) // 2
    )

    while len(roads) < target_edges:
        a_index, b_index = rng.sample(range(vertex_count), 2)
        edge = (min(a_index, b_index), max(a_index, b_index))

        if edge not in existing_edges:
            existing_edges.add(edge)

            roads.append({
                "from": towns[a_index],
                "to": towns[b_index],
                "km": rng.randint(1, 100)
            })

    return {
        "towns": towns,
        "roads": roads
    }
