"""Interval Tree (AVL-balanced, half-open [start, end) intervals).

Doctor schedules: insert, delete, overlap detection, next free slot.

Owner: Simretemedhn Sisay

Idea:
  - A normal AVL tree, ordered by (start, end).
  - Each node also stores max_end = the biggest end in its subtree.
    This lets us skip whole subtrees when looking for overlaps.
  - Half-open: [14, 15) and [15, 16) do NOT overlap.
    Two intervals [a, b) and [c, d) overlap only if a < d and c < b.
"""


class Node:
    __slots__ = ("start", "end", "max_end", "height", "left", "right")

    def __init__(self, start, end):
        self.start = start
        self.end = end
        self.max_end = end   # biggest end in this subtree
        self.height = 1
        self.left = None
        self.right = None


# ---------------------- small helper functions ----------------------

def get_height(node):
    if node is None:
        return 0
    return node.height


def update(node):
    """Recalculate height and max_end of a node from its children."""
    node.height = 1 + max(get_height(node.left), get_height(node.right))
    node.max_end = node.end
    if node.left is not None and node.left.max_end > node.max_end:
        node.max_end = node.left.max_end
    if node.right is not None and node.right.max_end > node.max_end:
        node.max_end = node.right.max_end


def balance_factor(node):
    """Positive = left side is taller, negative = right side is taller."""
    return get_height(node.left) - get_height(node.right)


def rotate_right(y):
    """Used for the left-left case."""
    x = y.left
    y.left = x.right
    x.right = y
    update(y)   # y moved down, so update it first
    update(x)
    return x


def rotate_left(x):
    """Used for the right-right case."""
    y = x.right
    x.right = y.left
    y.left = x
    update(x)   # x moved down, so update it first
    update(y)
    return y


def rebalance(node):
    """Update the node, then rotate if the AVL rule is broken.
    Returns the new top node of this subtree."""
    update(node)
    balance = balance_factor(node)

    if balance > 1:                              # too tall on the left
        if balance_factor(node.left) < 0:        # LR case: fix the left child first
            node.left = rotate_left(node.left)
        return rotate_right(node)                # LL case

    if balance < -1:                             # too tall on the right
        if balance_factor(node.right) > 0:       # RL case: fix the right child first
            node.right = rotate_right(node.right)
        return rotate_left(node)                 # RR case

    return node


# ---------------------------- the tree ------------------------------

class IntervalTree:
    def __init__(self):
        self.root = None
        self.size = 0

    def __len__(self):
        return self.size

    # ---------- contains (exact match) ----------
    def contains(self, start, end):
        """True if exactly this interval is stored. O(log n)."""
        node = self.root
        while node is not None:
            if (start, end) == (node.start, node.end):
                return True
            if (start, end) < (node.start, node.end):
                node = node.left
            else:
                node = node.right
        return False

    # ---------- insert ----------
    def insert(self, start, end):
        """Add [start, end). Returns False if it is already stored."""
        if start >= end:
            raise ValueError("start must be less than end")
        if self.contains(start, end):
            return False
        self.root = self._insert(self.root, start, end)
        self.size += 1
        return True

    def _insert(self, node, start, end):
        if node is None:
            return Node(start, end)
        if (start, end) < (node.start, node.end):
            node.left = self._insert(node.left, start, end)
        else:
            node.right = self._insert(node.right, start, end)
        return rebalance(node)

    # ---------- delete ----------
    def delete(self, start, end):
        """Remove [start, end). Returns False if it was not there."""
        if not self.contains(start, end):
            return False
        self.root = self._delete(self.root, start, end)
        self.size -= 1
        return True

    def _delete(self, node, start, end):
        if (start, end) < (node.start, node.end):
            node.left = self._delete(node.left, start, end)
        elif (start, end) > (node.start, node.end):
            node.right = self._delete(node.right, start, end)
        else:
            # Found the node to remove.
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            # Two children: copy the smallest node of the right side
            # (the in-order successor) here, then delete that one.
            successor = node.right
            while successor.left is not None:
                successor = successor.left
            node.start = successor.start
            node.end = successor.end
            node.right = self._delete(node.right, successor.start, successor.end)
        return rebalance(node)

    # ---------- overlap checks ----------
    def overlaps(self, start, end):
        """True if [start, end) overlaps any stored interval."""
        if start >= end:
            raise ValueError("start must be less than end")
        node = self.root
        while node is not None:
            if node.start < end and start < node.end:
                return True
            # Go left only if something on the left ends after `start`.
            if node.left is not None and node.left.max_end > start:
                node = node.left
            else:
                node = node.right
        return False

    def all_overlaps(self, start, end):
        """List of all stored (start, end) that overlap [start, end)."""
        if start >= end:
            raise ValueError("start must be less than end")
        found = []
        self._collect(self.root, start, end, found)
        return found

    def _collect(self, node, start, end, found):
        if node is None:
            return
        # Left side can only overlap if its max_end is after `start`.
        if node.left is not None and node.left.max_end > start:
            self._collect(node.left, start, end, found)
        if node.start < end and start < node.end:
            found.append((node.start, node.end))
        # Right side starts at or after node.start, so it can only overlap
        # if node.start is before `end`.
        if node.start < end:
            self._collect(node.right, start, end, found)

    # ---------- next free slot ----------
    def _latest_overlapping_end(self, start, end):
        """Return the latest end among intervals overlapping [start, end)."""
        latest = start
        stack = [self.root] if self.root is not None else []

        while stack:
            node = stack.pop()
            if node.start >= end:
                if node.left is not None:
                    stack.append(node.left)
                continue

            if node.end > start and node.start < end:
                if node.end > latest:
                    latest = node.end

            if node.left is not None and node.left.max_end > start:
                stack.append(node.left)
            if node.start < end and node.right is not None:
                stack.append(node.right)

        return latest

    def next_free_slot(self, after, duration):
        """Earliest time t >= after where [t, t + duration) is free.

        Find the latest initial conflict, then walk successors in start-time
        order once. Move t forward over each conflict, or return immediately
        when the current interval starts far enough away to leave a complete gap.
        """
        if duration <= 0:
            raise ValueError("duration must be positive")

        t = self._latest_overlapping_end(after, after + duration)
        # A BST lower-bound search avoids walking intervals entirely before after.
        node = self.root
        stack = []
        while node is not None:
            if node.start >= after:
                stack.append(node)
                node = node.left
            else:
                node = node.right

        while stack:
            node = stack.pop()

            if node.end <= t:
                node = node.right
            elif node.start >= t + duration:
                return t
            else:
                t = max(t, node.end)
                node = node.right

            while node is not None:
                stack.append(node)
                node = node.left

        return t

    # ---------- list everything (sorted) ----------
    def in_order(self):
        result = []
        self._in_order(self.root, result)
        return result

    def _in_order(self, node, result):
        if node is None:
            return
        self._in_order(node.left, result)
        result.append((node.start, node.end))
        self._in_order(node.right, result)