"""Smoke test: the benchmark script runs end to end on tiny inputs.

Owner: Yostina Abera
"""

from benchmarks.benchmark import main


def test_benchmark_runs_and_writes_markdown(tmp_path, capsys):
    out = tmp_path / "results.md"
    main(["--sizes", "10", "20", "--repeats", "1", "--markdown", str(out)])
    report = out.read_text(encoding="utf-8")
    for heading in ["License lookup", "Prefix search", "Request triage", "Booking conflict", "Dijkstra"]:
        assert heading in report
    assert "| 20 |" in report
