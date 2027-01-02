# HakimLink CLI Demo Script (Phase 4)

Run this from a clean state before the presentation:

```powershell
python main.py --reset
python main.py
```

## Exact Keystrokes

1. **Log in as Admin**
   - `1` (Log in)
   - Username: `admin`
   - Password: `hakimlink2026`

2. **Search Doctors by Specialty Prefix (`Trie` + `HashTable`)**
   - `2` (Find a doctor)
   - Search query: `pedi`

3. **Register a New Doctor (`HashTable` + `Trie`)**
   - `3` (Register a doctor)
   - Follow prompts (e.g., `MOH-2026-00101`, `Dr. Abebe Kebede`, `Pediatrics`, `Bishoftu`, `700`, `y`)

4. **Process Next Request (`MinHeap` → `Trie` → `Graph/Dijkstra` → `HashTable` → `IntervalTree` → `DoublyLinkedList`)**
   - `5` (Match next waiting request)
   - Show the matched doctor, town, distance in km, time slot, and fee in ETB.

5. **View Schedule & Cancel a Booking (`IntervalTree` + `DoublyLinkedList`)**
   - Check the booked doctor's schedule, then cancel that booking to show the slot is freed and the cancellation is logged.

6. **Reports (`MinHeap` copy + `DoublyLinkedList` newest-first)**
   - Open Reports / Activity Log to show the `CANCELLED` and `BOOKED` events newest first.

7. **Exit**
   - `0` (Log out) → `0` (Exit)
