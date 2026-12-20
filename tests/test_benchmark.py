"""Smoke test: the benchmark runner works end to end on tiny inputs.

Owner: Yostina Abera
"""

from benchmarks.benchmark import main
from benchmarks.common import allocated_bytes, loglog_slope
from hakimlink.structures import graph


def test_benchmark_runs_and_writes_markdown_and_charts(tmp_path, capsys):
    out = tmp_path / "results.md"
    plots = tmp_path / "plots"
    main(["--quick", "--sizes", "10", "20", "--repeats", "1",
          "--markdown", str(out), "--plots", str(plots)])
    report = out.read_text(encoding="utf-8")
    for heading in ["License lookup", "Prefix search", "Request triage", "Booking conflict",
                    "Dijkstra", "Hash Table", "Min-Heap", "Trie", "Interval Tree",
                    "Activity log", "Matching engine", "Memory"]:
        assert heading in report, heading
    assert "| 20 |" in report
    charts = sorted(p.name for p in plots.iterdir())
    assert "dijkstra.svg" in charts and "matching_steps.svg" in charts
    assert all((plots / c).read_text().startswith("<svg") for c in charts)
    # The runner must leave the real 15-town network loaded.
    assert len(graph.towns) == 15


def test_loglog_slope_recognises_linear_and_quadratic():
    xs = [10, 100, 1000]
    assert abs(loglog_slope(xs, [x * 3 for x in xs]) - 1) < 1e-9
    assert abs(loglog_slope(xs, [x * x for x in xs]) - 2) < 1e-9
    assert loglog_slope(xs, [None, None, 5]) is None


def test_allocated_bytes_counts_what_was_built():
    assert allocated_bytes(lambda: [(i, i) for i in range(1000)]) > 1000 * 40
