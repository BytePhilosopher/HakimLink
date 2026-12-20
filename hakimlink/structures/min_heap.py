"""Min-Heap priority queue (array-based, plain functions).

Request triage by (urgency, arrival_time, request_id); reused by Dijkstra.

Owner: Natnael Endale
"""

EMERGENCY = 0
URGENT = 1
ROUTINE = 2


def create_heap():
    """Create and return a new empty heap list."""
    return []


def is_empty(heap):
    """Return True if the heap has no items."""
    return len(heap) == 0


def sift_up(heap, index):
    """Move the item at index up until the min-heap order is restored."""
    while index > 0:
        parent = (index - 1) // 2
        if heap[index] < heap[parent]:
            heap[index], heap[parent] = heap[parent], heap[index]
            index = parent
        else:
            break


def sift_down(heap, index):
    """Move the item at index down until the min-heap order is restored."""
    size = len(heap)
    while True:
        left = 2 * index + 1
        right = 2 * index + 2
        smallest = index

        if left < size and heap[left] < heap[smallest]:
            smallest = left
        if right < size and heap[right] < heap[smallest]:
            smallest = right

        if smallest == index:
            break

        heap[index], heap[smallest] = heap[smallest], heap[index]
        index = smallest


def insert(heap, item):
    """Add an item to the heap."""
    heap.append(item)
    sift_up(heap, len(heap) - 1)


def peek(heap):
    """Return the smallest item without removing it."""
    if is_empty(heap):
        raise IndexError("Heap is empty")
    return heap[0]


def extract_min(heap):
    """Remove and return the smallest item from the heap."""
    if is_empty(heap):
        raise IndexError("Heap is empty")
    if len(heap) == 1:
        return heap.pop()

    minimum = heap[0]
    heap[0] = heap.pop()
    sift_down(heap, 0)
    return minimum


def build_heap(items):
    """Return a new heap holding all items, built bottom-up in O(n).

    Faster than inserting the items one by one (O(n log n)): sift_down is
    called on every non-leaf node, from the last one back to the root.
    """
    heap = list(items)
    for index in range(len(heap) // 2 - 1, -1, -1):
        sift_down(heap, index)
    return heap


def request_priority(urgency, arrival_time, request_id):
    """Return a comparable priority tuple (urgency, arrival_time, request_id)."""
    if isinstance(urgency, bool) or urgency not in (EMERGENCY, URGENT, ROUTINE):
        raise ValueError(f"Urgency must be 0 (Emergency), 1 (Urgent), or 2 (Routine); got {urgency!r}")
    return (urgency, arrival_time, request_id)
