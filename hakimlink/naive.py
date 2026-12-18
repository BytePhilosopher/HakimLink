"""Naive baselines used to measure our data structures against.

Each class does the same job as one of our structures, using a plain
Python list and a linear scan. The method names and return values match
the real structures, so tests and benchmarks can swap one for the other.

| Naive version         | Real structure  | Naive cost           | Real cost        |
|-----------------------|-----------------|----------------------|------------------|
| NaiveRegistry         | HashTable       | O(n) lookup          | O(1) average     |
| NaivePrefixSearch     | Trie            | O(n * m) prefix scan | O(m + k)         |
| NaiveQueue            | min_heap        | O(n) extract_min     | O(log n)         |
| NaiveSchedule         | IntervalTree    | O(n) overlap check   | O(log n + k)     |

These are intentionally slow. They exist only for comparison and
correctness cross-checks; the application must use the real structures.

Owner: Yostina Abera
"""


class NaiveRegistry:
    """Doctor registry as an unsorted list of (key, value) pairs."""

    def __init__(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def _index(self, key):
        for i, (k, _) in enumerate(self._items):
            if k == key:
                return i
        return -1

    def put(self, key, value):
        """Insert, or overwrite the value if the key exists."""
        i = self._index(key)
        if i == -1:
            self._items.append((key, value))
        else:
            self._items[i] = (key, value)

    def register(self, key, value):
        """Insert only if the key is new. Return False for a duplicate."""
        if self._index(key) != -1:
            return False
        self._items.append((key, value))
        return True

    def get(self, key):
        """Return the value, or None if the key is missing."""
        i = self._index(key)
        return None if i == -1 else self._items[i][1]

    def contains(self, key):
        return self._index(key) != -1

    def remove(self, key):
        """Delete the key. Return True if removed, False if missing."""
        i = self._index(key)
        if i == -1:
            return False
        self._items.pop(i)
        return True


class NaivePrefixSearch:
    """Name/specialty search as a list of (word, license) pairs.

    Case-insensitive, like our Trie.
    """

    def __init__(self):
        self._entries = []

    def insert(self, word, license):
        word = word.lower()
        for w, lic in self._entries:
            if w == word and lic == license:
                return
        self._entries.append((word, license))

    def search_exact(self, word):
        """Set of licenses stored under exactly this word (empty set if none)."""
        word = word.lower()
        return {lic for w, lic in self._entries if w == word}

    def search_prefix(self, prefix):
        """{word: set_of_licenses} for every stored word starting with prefix."""
        prefix = prefix.lower()
        results = {}
        for w, lic in self._entries:
            if w.startswith(prefix):
                if w not in results:
                    results[w] = set()
                results[w].add(lic)
        return results

    def delete(self, word, license):
        """Remove one (word, license) pair. Return True if it existed."""
        word = word.lower()
        for i, (w, lic) in enumerate(self._entries):
            if w == word and lic == license:
                self._entries.pop(i)
                return True
        return False


class NaiveQueue:
    """Priority queue as an unsorted list: O(1) insert, O(n) extract_min.

    Items are compared the same way as in min_heap, so request tuples
    (urgency, arrival_time, request_id, ...) work unchanged.
    """

    def __init__(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def is_empty(self):
        return len(self._items) == 0

    def insert(self, item):
        self._items.append(item)

    def _min_index(self):
        if not self._items:
            raise IndexError("Queue is empty")
        best = 0
        for i in range(1, len(self._items)):
            if self._items[i] < self._items[best]:
                best = i
        return best

    def peek(self):
        return self._items[self._min_index()]

    def extract_min(self):
        return self._items.pop(self._min_index())


class NaiveSchedule:
    """One doctor's bookings as an unsorted list of half-open [start, end)."""

    def __init__(self):
        self._bookings = []

    def __len__(self):
        return len(self._bookings)

    @staticmethod
    def _check(start, end):
        if start >= end:
            raise ValueError("start must be less than end")

    def insert(self, start, end):
        """Add [start, end). Return False if it is already stored."""
        self._check(start, end)
        if (start, end) in self._bookings:
            return False
        self._bookings.append((start, end))
        return True

    def delete(self, start, end):
        """Remove one booking. Return True if it existed."""
        for i, booking in enumerate(self._bookings):
            if booking == (start, end):
                self._bookings.pop(i)
                return True
        return False

    def overlaps(self, start, end):
        self._check(start, end)
        for s, e in self._bookings:
            if s < end and start < e:
                return True
        return False

    def all_overlaps(self, start, end):
        self._check(start, end)
        return sorted((s, e) for s, e in self._bookings if s < end and start < e)

    def next_free_slot(self, after, duration):
        """Earliest t >= after with [t, t + duration) free."""
        if duration <= 0:
            raise ValueError("duration must be positive")
        t = after
        while True:
            conflicts = self.all_overlaps(t, t + duration)
            if not conflicts:
                return t
            t = max(e for _, e in conflicts)

    def in_order(self):
        return sorted(self._bookings)
