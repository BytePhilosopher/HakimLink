"""Shared helpers for the benchmark scripts: timing, memory and log-log slope.

Owner: Yostina Abera
"""

import math
import statistics
import time
import tracemalloc


def median_ms(fn, repeats):
    """Median wall time of `repeats` calls of fn(), in milliseconds.

    The median is less sensitive than the mean to a run that was slowed
    down by another program.
    """
    times = []
    for _ in range(max(1, repeats)):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times) * 1000


def allocated_bytes(build):
    """Bytes still allocated after build() runs (the size of what it built).

    Uses tracemalloc. Objects created before the call (e.g. input records)
    are not counted. The built object is returned too, so it stays alive
    until the measurement is taken.
    """
    # CPython keeps freed small tuples on free lists and reuses them without a
    # new allocation, which tracemalloc would not see. Taking them all first
    # makes every tuple the build creates a fresh, traced allocation.
    drain = [(i,) for i in range(5000)] + [(i, i) for i in range(5000)] + \
            [(i, i, i) for i in range(5000)] + [(i, i, i, i) for i in range(5000)]
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    built = build()
    after = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    del built, drain
    return after - before


def loglog_slope(xs, ys):
    """Least-squares slope of log(y) against log(x).

    About 0 means constant, 1 linear, 2 quadratic; n log n shows as a
    little above 1. Points with a missing or non-positive y are skipped.
    """
    points = [(math.log(x), math.log(y)) for x, y in zip(xs, ys)
              if y is not None and y > 0 and x > 0]
    if len(points) < 2:
        return None
    mean_x = sum(p[0] for p in points) / len(points)
    mean_y = sum(p[1] for p in points) / len(points)
    sxx = sum((p[0] - mean_x) ** 2 for p in points)
    if sxx == 0:
        return None
    sxy = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points)
    return sxy / sxx
