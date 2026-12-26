# Phase 4: Final Presentation and Project Defense — Team Tasks

**What we submit**

1. Final source code repository (`main` branch, tests green, no leftover TODOs or lint warnings).
2. Final project report: `doc/final_report.md` (it replaces `phase3_report.md`, which stays as history).
3. Brief user instructions (`doc/user_guide.md`) and technical documentation (`doc/technical.md`).
4. A 12–15 minute presentation **including questions**, with a live demo.

**How we are graded:** correctness, application of course concepts, quality of analysis, clarity of presentation, and **individual understanding**. Every one of us must answer at least one technical question. The instructor may ask any of us to explain a function, trace an algorithm, analyze an operation's complexity, or **make a small modification to the code live**. Learning line numbers won't help. Understanding the code will.

---

## 1. What Phase 3 left unfinished (checked against the repo on 2026-12-26)

These are real gaps an examiner can find in five minutes. Fix them before anything new.

| # | Problem | Evidence | Owner |
|---|---|---|---|
| G1 | **The report's numbers don't match the results table.** The benchmarks were re-run after the report was written, and the text was never updated | Report §4.1 says "656× slower, slope 0.18"; `results.md` A1 says 1132× and −0.04. Others: Dijkstra 88 ms vs 61 ms, ratio 0.43–0.59 vs 0.31–0.40; triage 155× vs 118×; interval tree 973× vs 545×; matching 4.1 ms vs 2.4 ms. §4.9 describes outliers (A4 at n = 5,000 = 6.2 ms) that are no longer in the table | Yostina, plus every owner for their own section |
| G2 | **A "done" task isn't done.** Phase 3 ticked off removing the TODO from `graph.py`, but it's still there | `hakimlink/structures/graph.py:13` has `# TODO: implement` | Lawgaw |
| G3 | **The graph is still global module state**, a limitation we named ourselves in Phase 3 and never fixed | `graph.py` keeps `graph`/`towns` at module level and uses `global`. Tests and engines share one network | Lawgaw (Solomon updates the engine calls) |
| G4 | **Test counts disagree everywhere** | `test_results.txt` and the report say 203; README says 343; `pytest` now gives **362**. The report's per-component table leaves out `test_auth`, `test_validation`, `test_registration` and `test_web` | Yostina |
| G5 | **Coverage was never measured**, the only open Phase 3 item | No `pytest-cov`; report §5 "Not covered" | Natnael |
| G6 | **The report contradicts the code.** It lists "no saving: bookings are lost on exit" as a limitation, but `storage.py` now saves everything to `data/state.json`. The web app, accounts, doctor sign-up and notifications are not in the report at all | Report §6 last row; `storage.py`, `web/`, `auth.py`, `registration.py`, `notifications.py` | Yostina (web/auth/storage sections), Zufan (CLI) |
| G7 | **None of the six improvements in report §6 were implemented.** We described each bottleneck but measured no fix | Dijkstra still runs on every request; matching still sorts all c candidates; the trie still copies a set at every node; no `__slots__`; `next_free_slot` still O(n log n) | See section 2: one fix per owner, with before/after numbers |
| G8 | **Dijkstra returns distances only, never the route.** The demo says "144 km through Addis Ababa", but the program can't show "through Addis Ababa" | `dijkstra()` returns `distances` only; it keeps no `previous` map | Lawgaw |
| G9 | **Lint warnings** | `pyflakes`: unused `global towns` (`graph.py:34`), unused `import math` (`benchmarks/bench_graph.py:3`) | Lawgaw |
| G10 | **The git history doesn't show who wrote the Hash Table, the Trie and the Interval Tree**: their commits are by "Your Name" | `c2fd6af`, `f214182`, `903e520`, `2b5ceb5` | Kedist, Semira, Simretemedhn: fix your `git config user.name`; Yostina adds a contributions table to the report |
| G11 | **The README still says "Project status (Phase 3)"**, and it mixes user instructions with technical details in one long page | `README.md` | Zufan (user guide), Yostina (technical doc) |
| G12 | **The Phase 3 presentation had no reflection part**, and each of us only prepared our own structure. Phase 4 needs a reflection section, and anyone can be asked about any part | Phase 3 plan §7 | Everyone (section 3) |

---

## 2. Tasks by member

Each owner does three things:
- **Code:** close your gaps from the table above, plus one improvement measured before and after.
- **Report:** your own section, updated so it matches the latest `results.md`.
- **Defense:** a one-page defense sheet (section 3).

### Solomon Tsega: matching engine
**Code**
- [ ] Update every `graph.*` call in `matching.py` (and in `storage.py` if it has any) to the new `Graph` class once Lawgaw's PR is merged (G3).
- [ ] **Improvement (G7):** stop early in `_match`. Visit candidates in distance order and book the first free one, instead of sorting all c of them. Optionally group doctors by (specialty, town) in a Hash Table. Re-run B7, show the sort/lookup columns before and after, and update the cost formula.
- [ ] Show the route from Lawgaw's `shortest_path` in the booking result (CLI line and API field).

**Report:** §1 overview and §4.7 matching, re-synced (G1).
**Presentation:** problem and solution overview; explain the matching flow during the demo.

### Zufan Fekadie: CLI, activity log, user guide
**Code**
- [ ] `__slots__` on the linked-list node (G7). Re-run the B6 memory numbers.
- [ ] Make sure the CLI demo script below runs from a fresh `python main.py --reset` with no surprises. Write it down as `doc/demo_script.md`, with the exact keystrokes.

**Docs (G11)**
- [ ] `doc/user_guide.md`, about 2 pages: install, start the CLI and the web app, log in as admin, request a doctor, process the queue, cancel, rate, reset demo data. Take this content out of the README.

**Report:** §4.6 linked list, re-synced; CLI section (G6).
**Presentation:** run the CLI demo.

### Kedist Eyasu: Hash Table
**Code**
- [ ] `__slots__` on the hash table's chain node (G7). Re-measure bytes per item (table C).
- [ ] Add a test that **shows the O(n) worst case**: give every key the same hash and show that `get` walks the whole chain. That gives you a concrete answer to "when is a hash table not O(1)?".
- [ ] Fix your git author name (G10).

**Report:** §4.1, re-synced (rehash spikes and chain lengths from the latest B1).
**Presentation:** O(1) average vs O(n) worst case; rehashing and amortized cost.

### Lawgaw Sefineh: Graph and Dijkstra
**Code**
- [ ] Delete the `# TODO: implement` line (G2) and fix the two pyflakes warnings (G9).
- [ ] **Turn `graph.py` into a `Graph` class** (G3): `add_town`, `add_road`, `remove_road`, `neighbors`, `dijkstra`, `load(path)`. Do this first: Solomon and the tests depend on it. Keep the tests green.
- [ ] Add **path reconstruction** (G8): keep a `previous` map in Dijkstra and add `shortest_path(source, target) -> (km, [towns])`. Test it against the known route Bishoftu → Addis Ababa → Adama.
- [ ] **Improvement (G7):** cache the Dijkstra result per source town, and clear the cache in `add_road`/`remove_road`. Measure request time with and without the cache.

**Report:** §4.2, re-synced; cache trade-off (memory O(V²) vs repeated work).
**Presentation:** adjacency list vs matrix, how Dijkstra works, and why a cache is valid here.

### Natnael Endale: Min-Heap, coverage
**Code**
- [ ] **Coverage (G5):** add `pytest-cov` to `requirements.txt`, run `pytest --cov=hakimlink --cov-report=term-missing`, and save the output as `doc/coverage.txt`. Write tests for any core module below 85% (structures, matching, data_loader).
- [ ] Add `remove(request_id)` or an equivalent "withdraw from the queue" operation to the heap, and explain its cost (O(n) to find, O(log n) to fix). The engine withdraws requests today, so you need to be able to explain how it does that.

**Report:** §4.3, re-synced; coverage numbers in §5.
**Presentation:** heap order, sift up/down, why `build_heap` is O(n).

### Semira Bereka: Trie
**Code**
- [ ] **Improvement (G7):** make `search_prefix` iterative (an explicit stack instead of recursion), stop copying a set at every node, and add an optional `limit`. Re-run B4 (the k experiment) before and after. The goal is to close the gap where the trie is 2–3× slower than the list scan at k ≥ 1,000.
- [ ] Make the miss case consistent: `search_prefix` returns `{}` and `search_exact` returns `set()`. Document what each returns.
- [ ] Fix your git author name (G10).

**Report:** §4.4, re-synced, with the before/after numbers.
**Presentation:** O(m + k), why a hash table can't do prefix search, and why k dominates.

### Simretemedhn Sisay: Interval Tree
**Code**
- [ ] **Improvement (G7):** rewrite `next_free_slot` as one in-order walk that finds the first gap ≥ duration at or after `after`. That makes it O(n) worst case, down from O(n log n), and O(log n + j) in practice. Re-run B5 before and after. The existing tests must still pass.
- [ ] `__slots__` on the interval tree node (the report already says −22%; this time measure it and commit it).
- [ ] Fix your git author name (G10).

**Report:** §4.5, re-synced; worst case before and after.
**Presentation:** `max_end` pruning, AVL rotations, half-open intervals.

### Yostina Abera: final report, technical doc, web demo
**Code**
- [ ] After every improvement PR is merged, re-run the full benchmark on **the laptop used for the demo**: `python -m benchmarks.benchmark --markdown benchmarks/results.md --plots benchmarks/plots`. Then regenerate `doc/test_results.txt` (G4).
- [ ] Add a "before vs after" table for the improvements in G7 (one row per owner).

**Docs**
- [ ] `doc/final_report.md`: start from `phase3_report.md`, and:
  - every number taken from the new `results.md` (G1)
  - test counts and the per-component table updated to 362+ tests, including auth, validation, registration and web (G4)
  - new sections on the web app, accounts, doctor sign-up and saving to disk (G6)
  - a contributions table (G10)
  - a **reflection** chapter: limitations, design trade-offs, lessons learned, future work (G12)
- [ ] `doc/technical.md`: architecture diagram, module map, the six structures with their operations and Big-O, the data files and `state.json` format, the API endpoints, how to run tests and benchmarks. Take this content out of the README, and point the README to both docs (G11).

**Presentation:** complexity results (theory vs measured, before/after table); the web app part of the demo.

---

## 3. Defense preparation (everyone)

Phase 3 trained each of us on one structure. Phase 4 can ask anyone about any part. Each owner writes a **one-page defense sheet** in `doc/defense/<component>.md` and **teaches it to a buddy**. The buddy must be able to answer basic questions about it too.

**Each defense sheet contains:**
1. What the structure stores in HakimLink, and why we chose it over the naive alternative.
2. Each public function: what it does, and its time and space cost, with a one-line reason.
3. **A hand trace on small data**, e.g. insert 5 requests into the heap and draw the array after each step, or run Dijkstra from Bishoftu on the real map and show the distance table after each extraction.
4. The worst case and when it happens in our app.
5. **Three small modifications you can make live in under 5 minutes** (list below), already practised once.

**Buddy pairs:** Kedist ↔ Semira (hash table / trie), Lawgaw ↔ Solomon (graph / matching), Natnael ↔ Zufan (heap / CLI + linked list), Simretemedhn ↔ Yostina (interval tree / benchmarks + web).

**Likely "make a small modification" questions to practise**

| Component | Modifications |
|---|---|
| Hash Table | Change the load-factor threshold to 0.5; make rehash triple instead of double; count collisions; explain what happens if `_hash` returns a constant |
| Graph / Dijkstra | Return the route as well as the distance; make roads one-way; ignore doctors farther than X km |
| Min-Heap | Turn it into a max-heap; order by arrival only (FIFO); remove a request by id |
| Trie | Count the words that start with a prefix; return at most k results; list the results in alphabetical order |
| Interval Tree | Treat intervals as closed `[s, e]` instead of half-open; list every booking that overlaps a range; explain which rotation a given insert triggers |
| Linked List | Change the capacity; iterate oldest-first; add `remove_head` |
| Matching | Rank by rating before distance; book the cheapest doctor instead of the nearest; reject requests outside working hours |

**Mock defense:** one session before the presentation. Each person gets two random questions from another member's sheet, and one live modification on their own component, timed at 5 minutes.

---

## 4. Presentation plan (12–15 min including questions)

| Time | Content (Phase 4 brief) | Who |
|---|---|---|
| 0:00–1:00 | 1. Problem and solution overview | Solomon |
| 1:00–4:00 | 2. Demo on the sample data: CLI (register, search, submit Emergency, process, route shown, cancel, reports), then the web app (patient request → admin matches → doctor sees the visit) | Zufan (CLI), Yostina (web); Solomon explains the matching |
| 4:00–7:00 | 3. Technical explanation: each structure, its role in matching and one key design decision, ~25 s each | Kedist, Lawgaw, Natnael, Semira, Simretemedhn, Zufan |
| 7:00–8:30 | 4. Complexity: theory table, log–log slopes, before/after improvements | Yostina |
| 8:30–9:30 | 6. Reflection: limitations, trade-offs (memory vs speed, Python constant factors), lessons, future work | Semira, Kedist |
| 9:30–15:00 | 5. Individual defense: questions, at least one per person | Everyone |

- **Backup:** record the demo as a screen video in case the live demo fails. Bring the laptop with `state.json` already reset.
- **Slides:** one slide per section; the benchmark charts come straight from `benchmarks/plots/`. Owner: Yostina, with each presenter sending their slide.
- **Rehearse twice** with a timer. The talk must end by 9:30 so there's time for everyone's question.

---

## 5. Order and dependencies

1. **First:** Lawgaw's `Graph` class (G2, G3, G9). It touches the engine, storage and tests, so merge it before the other code PRs.
2. **In parallel:** Natnael's coverage run; Kedist's, Semira's, Simretemedhn's and Zufan's improvements (each touches only their own file).
3. **Then:** Solomon's early-stop and route display (needs step 1); Lawgaw's path and cache.
4. **After all code is merged:** Yostina re-runs the benchmarks and tests on the demo laptop. Every owner updates their report section from the new numbers.
5. **Last:** final report, user guide, technical doc, slides, defense sheets, mock defense, two timed rehearsals.

**Rules:** branch `feature/phase4-<your-name>`, a PR into `main` reviewed by your buddy, and `pytest` green before you push. Don't edit `benchmarks/benchmark.py` or the final report directly: send your section to Yostina.

**Definition of done for the repo:** `pytest` passes; `pyflakes hakimlink tests benchmarks` is clean; there are no `TODO`s; every number in the final report matches `benchmarks/results.md`; README, user guide, technical doc and report all show the same test count.
