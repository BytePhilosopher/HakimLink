# Defense Sheet — Bounded Doubly Linked List (`linked_list.py`)

**Owner:** Zufan Fekadie | **Buddy:** Natnael Endale

---

## 1. What It Stores & Why We Chose It
* **Stores:** The recent activity log of bookings and cancellations (newest at `head`, oldest at `tail`, bounded to `capacity`, e.g. `100`).
* **Why over a Python `list`:** `list.insert(0, x)` shifts every element (**O(n)**). A Doubly Linked List with `head`, `tail`, and `prev` pointers inserts at `head` and evicts at `tail` in **O(1)**.

---

## 2. Public Methods & Complexity

| Method | What It Does | Time | Space | Why |
|---|---|---:|---:|---|
| `__init__(capacity=100)` | Validates `capacity > 0`, sets `head = tail = None`, `_size = 0` | O(1) | O(1) | Allocates empty list |
| `add_head(event)` | Links new `_Node(event)` at `head`; if `_size > capacity`, calls `remove_tail()` | **O(1)** | O(1) per node | Direct `head` pointer update |
| `remove_tail()` | Unlinks `tail` using `tail.prev` (clears both `head` & `tail` if 1 node) | **O(1)** | O(1) | `prev` avoids walking from `head` |
| `__iter__()` | Yields `event` from `head` to `tail` (newest first) | O(L) | O(1) | Visits each stored node once |
| `__len__()` | Returns `_size` | O(1) | O(1) | Counter maintained on insert/remove |

*Total space:* **O(L)** where `L = capacity` (never grows unbounded). `_Node` uses `__slots__ = ("event", "prev", "next")`, cutting memory from **127.5 bytes/node** to **87.1 bytes/node** (−31.7%).

---

## 3. Hand Trace (`capacity = 3`)
1. Start: `head = None`, `tail = None`, `_size = 0`
2. `add_head("A")`: `head → A ← tail`, `_size = 1`
3. `add_head("B")`: `head → B ⇄ A ← tail`, `_size = 2`
4. `add_head("C")`: `head → C ⇄ B ⇄ A ← tail`, `_size = 3` (full)
5. `add_head("D")`: `D` added at `head` (`_size = 4 > 3`) → `remove_tail()` drops `A` → `head → D ⇄ C ⇄ B ← tail`, `_size = 3`

---

## 4. Worst Case in HakimLink
* `add_head` and `remove_tail` have **no slow worst case**—they are always **O(1)**.
* Iterating (`__iter__` when Admin views Reports) is **O(L)**, which is capped by `capacity` (100).

---

## 5. Three Live Modifications (< 5 min)

1. **Change capacity:**
   Pass `DoublyLinkedList(capacity=50)` (or change default `capacity=100` in `__init__`).
2. **Iterate oldest-first:**
   Start at `curr = self.tail` and follow `curr = curr.prev` instead of `head` → `next`.
3. **Add `remove_head()`:**
   Save `self.head.event`; if `head is tail`, set both to `None`; else `self.head = self.head.next; self.head.prev = None`; `_size -= 1`.
