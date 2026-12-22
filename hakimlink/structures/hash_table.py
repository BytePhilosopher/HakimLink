"""Hash Table (separate chaining, rehash at load factor > 0.75).

Doctor registry keyed by license number; register/update, lookup, delete, ratings.

Owner: Kedist Eyasu
"""


class _Node:
    """One entry in a bucket's chain."""

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None


class HashTable:
    def __init__(self, capacity=8):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._buckets = [None] * capacity
        self._size = 0
    
    def _hash(self, key):
        """Our own string hash: polynomial hash, then fit to table size."""
        h = 0
        for ch in str(key):
            h = h * 31 + ord(ch)
        return h % self._capacity

    def __len__(self):
        return self._size

    def put(self, key, value):
        """Add a new key, or update the value if the key already exists."""
        index = self._hash(key)
        node = self._buckets[index]

        
        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        
        new_node = _Node(key, value)
        new_node.next = self._buckets[index]
        self._buckets[index] = new_node
        self._size += 1
        if self._size / self._capacity > 0.75:
            self._rehash()

    def get(self, key):
        """Return the value for key, or None if it is missing."""
        node = self._buckets[self._hash(key)]
        while node is not None:
            if node.key == key:
                return node.value
            node = node.next
        return None

    def remove(self, key):
        """Delete the key. Return True if it was removed, False if missing."""
        index = self._hash(key)
        node = self._buckets[index]
        prev = None

        while node is not None:
            if node.key == key:
                if prev is None:
                    self._buckets[index] = node.next   
                else:
                    prev.next = node.next              
                self._size -= 1
                return True
            prev = node
            node = node.next
        return False

    def contains(self, key):
        """Return True if the key exists."""
        node = self._buckets[self._hash(key)]
        while node is not None:
            if node.key == key:
                return True
            node = node.next
        return False

    def items(self):
        """Yield every (key, value) pair, in bucket order: O(capacity + n)."""
        for head in self._buckets:
            node = head
            while node is not None:
                yield node.key, node.value
                node = node.next

    def _rehash(self):
        """Double the capacity and re-insert every entry."""
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [None] * self._capacity

        for head in old_buckets:
            node = head
            while node is not None:
                next_node = node.next          
                index = self._hash(node.key)   
                node.next = self._buckets[index]
                self._buckets[index] = node
                node = next_node


    def stats(self):
        """Return capacity, load factor, longest chain and average chain length."""
        longest = 0
        used_buckets = 0
        for head in self._buckets:
            length = 0
            node = head
            while node is not None:
                length += 1
                node = node.next
            if length > 0:
                used_buckets += 1
            if length > longest:
                longest = length

        return {
            "capacity": self._capacity,
            "size": self._size,
            "load_factor": self._size / self._capacity,
            "longest_chain": longest,
            "avg_chain_length": self._size / used_buckets if used_buckets else 0,
        }
    
    def register(self, key, value):
        """Add a new entry only if the key is new. Return False if it already exists."""
        if self.contains(key):
            return False
        self.put(key, value)
        return True