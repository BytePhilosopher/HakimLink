"""Bounded Doubly Linked List.

Recent activity log; add at head O(1), drop tail when full (e.g., 100 events).

Owner: Zufan Fekadie
"""


class _Node:
    """Single node in a doubly linked list."""

    __slots__ = ("event", "prev", "next")

    def __init__(self, event):
        self.event = event
        self.prev = None
        self.next = None


class DoublyLinkedList:
    """Bounded doubly linked list that keeps the most recent events at the head."""

    def __init__(self, capacity=100):
        if not isinstance(capacity, int) or capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        self.capacity = capacity
        self.head = None
        self.tail = None
        self._size = 0

    def add_head(self, event):
        """Insert an event at the head in O(1); evict tail if over capacity."""
        node = _Node(event)
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            node.next = self.head
            self.head.prev = node
            self.head = node
        self._size += 1

        if self._size > self.capacity:
            self.remove_tail()

    def remove_tail(self):
        """Remove and return the oldest event at the tail in O(1), or None if empty."""
        if self.tail is None:
            return None

        removed = self.tail.event
        if self.head is self.tail:
            self.head = None
            self.tail = None
        else:
            self.tail = self.tail.prev
            self.tail.next = None
        self._size -= 1
        return removed

    def __iter__(self):
        """Iterate from newest (head) to oldest (tail)."""
        curr = self.head
        while curr is not None:
            yield curr.event
            curr = curr.next

    def __len__(self):
        return self._size
