
import json
import statistics
import tempfile
import time

from pathlib import Path

from hakimlink.structures import graph as graph_module
from tests.graph_generator import generate_graph


def naive_dijkstra(source):
    """Dijkstra using a linear scan instead of a Min-Heap."""

    distances = {
        town: float("inf")
        for town in graph_module.towns
    }
    distances[source] = 0

    unvisited = set(graph_module.towns)

    while unvisited:
        current = min(unvisited, key=lambda town: distances[town])

        if distances[current] == float("inf"):
            break

        unvisited.remove(current)

        for neighbor, road_distance in graph_module.neighbors(current):
            if neighbor in unvisited:
                new_distance = distances[current] + road_distance

                if new_distance < distances[neighbor]:
                    distances[neighbor] = new_distance

    return distances


def measure(function, repeats):
    """Return the median execution time in milliseconds."""

    times = []

    for _ in range(repeats):
        start = time.perf_counter()
        function()
        end = time.perf_counter()

        times.append((end - start) * 1000)

    return statistics.median(times)


def run(sizes, repeats):
    """
    Benchmark heap-based Dijkstra and naive Dijkstra.

    Returns:
        {vertex_count: (ours_ms, naive_ms)}
    """

    results = {}

    for vertex_count in sizes:

        # Generate a connected graph.
        generated = generate_graph(vertex_count)

        # Save generated graph temporarily as JSON.
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            encoding="utf-8",
            delete=False
        ) as file:
            json.dump(generated, file)
            graph_path = Path(file.name)

        try:
            # Load the graph into the real graph implementation.
            graph_module.load_graph(str(graph_path))

            source = graph_module.towns[0]

            def run_uncached():
                graph_module.default_graph.clear_cache()
                return graph_module.dijkstra(source)

            # Measure the real heap-based Dijkstra.
            ours_ms = measure(run_uncached, repeats)

            # Measure naive Dijkstra.
            naive_ms = measure(
                lambda: naive_dijkstra(source),
                repeats
            )

            results[vertex_count] = (ours_ms, naive_ms)

        finally:
            graph_path.unlink(missing_ok=True)

    return results
