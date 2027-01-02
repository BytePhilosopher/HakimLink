"""Doctor matching workflow integrated with HakimLink's shared structures."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from math import inf
from typing import List, Optional

from hakimlink import data_loader
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph, min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie

# Request statuses, as shown to the person who submitted the request.
WAITING = "waiting"            # in the queue, not processed yet
BOOKED = "booked"              # matched to a doctor
NOT_MATCHED = "not matched"    # processed, but no doctor was free or reachable
WITHDRAWN = "withdrawn"        # cancelled by its owner while still in the queue
CANCELLED = "cancelled"        # booked, then the booking was cancelled
VISITED = "visited"            # booked, and the doctor confirmed the visit took place

# Why a request was not matched (MatchResult.reason). Kept as constants so
# callers (e.g. the web app's notifications) can tell the cases apart.
NO_SPECIALTY = "No doctor matches the requested specialty."
UNREACHABLE = "No verified doctor is reachable from the request town."
ALL_BOOKED = "All matching doctors are booked for the requested time."
UNKNOWN_TOWN_PREFIX = "Unknown request town"


@dataclass(frozen=True)
class MatchResult:
    """Outcome for a request. A suggested slot is not a confirmed booking."""

    request: Request
    doctor: Optional[Doctor] = None
    distance_km: Optional[float] = None
    route: Optional[List[str]] = None
    start: Optional[float] = None
    end: Optional[float] = None
    fee_etb: Optional[float] = None
    alternative_slot: Optional[float] = None
    suggested_doctor: Optional[Doctor] = None
    reason: Optional[str] = None

    @property
    def matched(self) -> bool:
        return self.doctor is not None


class MatchingEngine:
    """Coordinate triage, specialty lookup, distance ranking, and booking."""

    UPDATABLE_FIELDS = ("name", "specialty", "town", "rate", "languages", "verified")

    def __init__(self, request_heap: list, specialty_trie, doctor_table,
                 activity_log=None, name_trie=None, road_graph=None) -> None:
        self.request_heap = request_heap
        self.specialty_trie = specialty_trie
        self.doctor_table = doctor_table
        self.activity_log = activity_log
        self.graph = road_graph if road_graph is not None else graph.Graph()
        # Doctors' names, for prefix search ("Dr. Sel..."). The specialty trie
        # serves both prefix search and the exact lookup used by matching.
        self.name_trie = name_trie if name_trie is not None else Trie()
        # Group profiles by the two fields used to find candidates. This lets
        # _match walk reachable towns by road distance instead of sorting all
        # matching doctors on every request.
        self._doctors_by_specialty_town = HashTable()
        for _, doctor in self.doctor_table.items():
            self._index_doctor(doctor)
        # Insertion counter: the last tie-breaker in a heap entry, so two
        # requests with the same priority never compare the Request objects.
        self._sequence = 0
        self._latest_arrival = None
        # Request tracking, all in the project's own Hash Table:
        self._requests = HashTable()   # request id -> Request
        self._status = HashTable()     # request id -> status (see constants above)
        self._outcomes = HashTable()   # request id -> MatchResult once processed
        self._by_owner = HashTable()   # username -> [request ids], oldest first
        self._booking_of = HashTable() # (license, start, end) -> request id
        self._rated = HashTable()      # request id -> stars given by its owner
        self._submitted = []           # request ids in submission order
        # When set, the whole state is saved to this JSON file after every
        # change (see hakimlink/storage.py).
        self.autosave_path = None

    @classmethod
    def from_files(cls, doctors_path, towns_path, requests_path=None,
                   activity_log=None) -> "MatchingEngine":
        """Build an engine from the JSON data files.

        The files are validated by ``data_loader`` first; the town graph is
        loaded into an engine-specific ``Graph`` instance. Doctors become ``Doctor``
        objects in a fresh HashTable and specialty Trie, and every request in
        ``requests_path`` (if given) is queued.
        """
        road_graph = graph.Graph()
        data_loader.load_towns(towns_path, graph_instance=road_graph)
        data_loader.load_doctors(doctors_path)          # validation only
        requests = data_loader.load_requests(requests_path) if requests_path else []

        engine = cls(
            min_heap.create_heap(), Trie(), HashTable(), activity_log,
            road_graph=road_graph,
        )
        with open(doctors_path, "r", encoding="utf-8") as f:
            for record in json.load(f):
                engine.register_doctor(Doctor.from_record(record))
        for record in requests:
            engine.submit_request(Request.from_record(record))
        return engine

    # ------------------------------------------------------------ doctors

    def register_doctor(self, doctor: Doctor) -> bool:
        """Add a doctor to the registry, the specialty trie and the name trie.

        Returns False (and changes nothing) if the license is already registered.
        """
        if not self.doctor_table.register(doctor.license_number, doctor):
            return False
        self.specialty_trie.insert(doctor.specialty, doctor.license_number)
        for key in self._name_keys(doctor.name):
            self.name_trie.insert(key, doctor.license_number)
        self._index_doctor(doctor)
        self._changed()
        return True

    @staticmethod
    def _specialty_town_key(specialty: str, town: str) -> tuple:
        return specialty.casefold(), town.casefold()

    def _index_doctor(self, doctor: Doctor) -> None:
        key = self._specialty_town_key(doctor.specialty, doctor.town)
        group = self._doctors_by_specialty_town.get(key)
        if group is None:
            group = []
            self._doctors_by_specialty_town.put(key, group)
        if any(item.license_number == doctor.license_number for item in group):
            return
        rank = (-doctor.rating, doctor.license_number)
        insert_at = 0
        while insert_at < len(group) and (
                -group[insert_at].rating, group[insert_at].license_number) < rank:
            insert_at += 1
        group.insert(insert_at, doctor)

    def _unindex_doctor(self, doctor: Doctor) -> None:
        key = self._specialty_town_key(doctor.specialty, doctor.town)
        group = self._doctors_by_specialty_town.get(key)
        if group is None:
            return
        group[:] = [item for item in group
                    if item.license_number != doctor.license_number]
        if not group:
            self._doctors_by_specialty_town.remove(key)

    @staticmethod
    def _name_keys(name: str) -> List[str]:
        """Words a name is indexed under: the full name plus each part of it.

        "Dr. Abebe Kebede" -> ["Dr. Abebe Kebede", "Abebe", "Kebede"], so a
        search finds a doctor by full name, first name or surname. The title
        "Dr." is not indexed on its own (every doctor would match "Dr").
        """
        keys = [name.strip()]
        for part in name.split():
            if part.lower().rstrip(".") != "dr" and part not in keys:
                keys.append(part)
        return keys

    def find_doctor(self, license_number: str) -> Optional[Doctor]:
        """Hash Table lookup by license number: O(1) average. None if absent."""
        return self.doctor_table.get(license_number)

    def search_doctors(self, prefix: str) -> List[Doctor]:
        """Doctors whose name or specialty starts with ``prefix`` (case-insensitive).

        Matches a full name, a first name or a surname ("Abe" finds
        "Dr. Abebe Kebede"). Both tries are searched in O(m + k); profiles
        come from the Hash Table.
        The result is sorted by name, then license. An empty prefix returns [].
        """
        prefix = (prefix or "").strip()
        if not prefix:
            return []
        licenses = set()
        for trie in (self.name_trie, self.specialty_trie):
            for matches in trie.search_prefix(prefix).values():
                licenses |= matches
        doctors = [self.doctor_table.get(license) for license in licenses]
        doctors = [doctor for doctor in doctors if doctor is not None]
        doctors.sort(key=lambda doctor: (doctor.name.lower(), doctor.license_number))
        return doctors

    def update_doctor(self, license_number: str, /, **changes) -> Doctor:
        """Change a doctor's profile and keep both tries consistent.

        Allowed fields: name, specialty, town, rate, languages, verified.
        A new name or specialty is re-indexed: the old word is deleted from
        its trie and the new one inserted, O(m) each. Raises KeyError for an
        unknown license and ValueError for an unknown field or bad value;
        on an error nothing is changed.
        """
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        for field_name, value in changes.items():
            if field_name not in self.UPDATABLE_FIELDS:
                raise ValueError(
                    f"Cannot update {field_name!r}; allowed: {', '.join(self.UPDATABLE_FIELDS)}"
                )
            if field_name in ("name", "specialty", "town"):
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field_name} must be a non-empty string")
            elif field_name == "rate":
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                    raise ValueError("rate must be a number greater than 0")
            elif field_name == "languages":
                if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                    raise ValueError("languages must be a list of strings")
            elif field_name == "verified" and not isinstance(value, bool):
                raise ValueError("verified must be True or False")

        if "name" in changes:
            new_name = changes["name"].strip()
            for key in self._name_keys(doctor.name):
                self.name_trie.delete(key, license_number)
            for key in self._name_keys(new_name):
                self.name_trie.insert(key, license_number)
            changes["name"] = new_name
        if "specialty" in changes:
            new_specialty = changes["specialty"].strip()
            self.specialty_trie.delete(doctor.specialty, license_number)
            self.specialty_trie.insert(new_specialty, license_number)
            changes["specialty"] = new_specialty
        if "specialty" in changes or "town" in changes:
            self._unindex_doctor(doctor)
        for field_name, value in changes.items():
            setattr(doctor, field_name, value)
        if "specialty" in changes or "town" in changes:
            self._index_doctor(doctor)
        self._changed()
        return doctor

    def remove_doctor(self, license_number: str) -> Doctor:
        """Delete a doctor from the registry and both tries; return the profile.

        The doctor's bookings go with them: each one is logged as a
        cancellation. Requests still in the queue are not tied to a doctor,
        so they stay queued and are matched to someone else.
        Cost: O(1) average for the Hash Table, O(m) per trie key, and O(B)
        to list the doctor's B bookings for the log. Raises KeyError for an
        unknown license.
        """
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        bookings = doctor.schedule.in_order()
        self._unindex_doctor(doctor)
        self.doctor_table.remove(license_number)
        self.specialty_trie.delete(doctor.specialty, license_number)
        for key in self._name_keys(doctor.name):
            self.name_trie.delete(key, license_number)
        for start, end in bookings:
            self._release_booking(license_number, start, end)
        if self.activity_log is not None:
            for start, end in bookings:
                self.activity_log.add_head({
                    "type": "cancellation",
                    "doctor": doctor,
                    "start": start,
                    "end": end,
                })
            self.activity_log.add_head({"type": "removal", "doctor": doctor})
        self._changed()
        return doctor

    def all_doctors(self) -> List[Doctor]:
        """Every registered doctor, sorted by name: O(n log n)."""
        doctors = [doctor for _, doctor in self.doctor_table.items()]
        doctors.sort(key=lambda doctor: (doctor.name.lower(), doctor.license_number))
        return doctors

    def specialties(self) -> dict:
        """Specialty name -> number of registered doctors offering it."""
        counts = {}
        for _, doctor in self.doctor_table.items():
            counts[doctor.specialty] = counts.get(doctor.specialty, 0) + 1
        return dict(sorted(counts.items()))

    def doctors_near(self, specialty: str, town: str) -> List[tuple]:
        """(road km, doctor) for one specialty, nearest first, then best rated.

        Uses the same Trie lookup and Dijkstra run as matching. Doctors that
        cannot be reached by road are left out. Raises ValueError for an
        unknown town.
        """
        distances = self.graph.dijkstra(town)
        found = []
        for license_number in self.specialty_trie.search_exact(specialty):
            doctor = self.doctor_table.get(license_number)
            if doctor is None:
                continue
            distance = distances.get(doctor.town, inf)
            if distance != inf:
                found.append((distance, doctor))
        found.sort(key=lambda item: (item[0], -item[1].rating, item[1].license_number))
        return found

    def doctor_schedule(self, license_number: str) -> list:
        """A doctor's bookings in time order, as (start, end) pairs."""
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        return doctor.schedule.in_order()

    def next_free_slot(self, license_number: str, after: float, duration: float) -> float:
        """Earliest start >= ``after`` at which the doctor is free for ``duration`` hours."""
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        return doctor.schedule.next_free_slot(after, duration)

    # ----------------------------------------------------------- requests

    def submit_request(self, request: Request) -> None:
        """Queue a request as (urgency, arrival, id, sequence, request).

        The id is stored as a string, so int and str ids can be mixed, and the
        insertion sequence makes every entry unique, so the heap never has to
        compare two Request objects.
        """
        urgency, arrival_time, request_id = min_heap.request_priority(
            request.urgency, request.arrival_time, request.request_id
        )
        self._sequence += 1
        min_heap.insert(
            self.request_heap,
            (urgency, arrival_time, str(request_id), self._sequence, request),
        )
        if self._latest_arrival is None or arrival_time > self._latest_arrival:
            self._latest_arrival = arrival_time
        key = str(request_id)
        self._requests.put(key, request)
        self._status.put(key, WAITING)
        if request.owner is not None:
            owned = self._by_owner.get(request.owner)
            if owned is None:
                owned = []
                self._by_owner.put(request.owner, owned)
            owned.append(key)
        self._submitted.append(key)
        self._changed()

    def next_arrival_time(self) -> float:
        """An arrival time later than every request submitted so far."""
        return 0 if self._latest_arrival is None else self._latest_arrival + 1

    def next_request_id(self) -> str:
        """An unused ID for the next submitted request, e.g. REQ-00051."""
        number = self._sequence + 1
        while self._requests.contains(f"REQ-{number:05d}"):
            number += 1
        return f"REQ-{number:05d}"

    def pending_requests(self) -> List[Request]:
        """Queued requests in the order they will be processed.

        Works on a copy of the heap, so the queue is unchanged: O(R log R).
        """
        heap_copy = list(self.request_heap)
        ordered = []
        while not min_heap.is_empty(heap_copy):
            request = min_heap.extract_min(heap_copy)[-1]
            if self._status.get(str(request.request_id)) != WITHDRAWN:
                ordered.append(request)
        return ordered

    def queue_position(self, request_id) -> Optional[int]:
        """1 if the request is processed next; None if it is not waiting."""
        if self._status.get(str(request_id)) != WAITING:
            return None
        for position, request in enumerate(self.pending_requests(), start=1):
            if str(request.request_id) == str(request_id):
                return position
        return None

    def request_info(self, request_id):
        """(request, status, MatchResult or None). KeyError for an unknown id."""
        key = str(request_id)
        request = self._requests.get(key)
        if request is None:
            raise KeyError(f"No request with id {request_id!r}")
        return request, self._status.get(key), self._outcomes.get(key)

    def requests_for(self, owner: str) -> list:
        """Every request an account submitted, oldest first, as request_info tuples."""
        return [self.request_info(key) for key in (self._by_owner.get(owner) or [])]

    def withdraw_request(self, request_id, owner: Optional[str] = None) -> str:
        """Cancel a waiting or booked request and return its new status.

        A waiting request is marked withdrawn and skipped when it reaches the
        top of the heap (lazy deletion: O(1) now instead of an O(R) search of
        the heap array). A booked request frees the doctor's time slot.
        With ``owner`` given, only that account's requests can be withdrawn.
        """
        request, status, outcome = self.request_info(request_id)
        if owner is not None and request.owner != owner:
            raise KeyError(f"No request with id {request_id!r}")
        key = str(request_id)
        if status == WAITING:
            self._status.put(key, WITHDRAWN)
            self._changed()
            return WITHDRAWN
        if status == BOOKED:
            self.cancel_booking(outcome.doctor.license_number, outcome.start, outcome.end)
            return CANCELLED
        raise ValueError(f"Request {key} is {status}; only waiting or booked requests can be cancelled.")

    def rating_for(self, request_id) -> Optional[int]:
        """Stars the owner gave for a booked request, or None."""
        return self._rated.get(str(request_id))

    def rate_request(self, request_id, stars: int, owner: Optional[str] = None) -> float:
        """Rate the doctor once the visit took place, once per request; returns the new average."""
        request, status, outcome = self.request_info(request_id)
        if owner is not None and request.owner != owner:
            raise KeyError(f"No request with id {request_id!r}")
        key = str(request_id)
        if status not in (BOOKED, VISITED):
            raise ValueError(f"Request {key} is {status}; only visited requests can be rated.")
        if status == BOOKED:
            raise ValueError(f"Request {key} is booked; you can rate the doctor after the visit.")
        if self._rated.contains(key):
            raise ValueError(f"You already rated the doctor for request {key}.")
        average = self.rate_doctor(outcome.doctor.license_number, stars)
        self._rated.put(key, stars)
        self._changed()
        return average

    def process_next_request(self, timings=None) -> Optional[MatchResult]:
        """Process the highest-priority request, or return None for an empty heap.

        Withdrawn requests are dropped as they reach the top of the heap.
        """
        while True:
            started = time.perf_counter() if timings is not None else None
            try:
                request = min_heap.extract_min(self.request_heap)[-1]
            except IndexError:
                return None
            if timings is not None:
                timings["heap"] = timings.get("heap", 0.0) + (
                    time.perf_counter() - started
                ) * 1000
            if self._status.get(str(request.request_id)) != WITHDRAWN:
                break

        result = self._match(request, timings)
        key = str(request.request_id)
        self._outcomes.put(key, result)
        if result.matched:
            self._status.put(key, BOOKED)
            self._booking_of.put((result.doctor.license_number, result.start, result.end), key)
        else:
            self._status.put(key, NOT_MATCHED)
        self._changed()
        return result

    def _match(self, request: Request, timings=None) -> MatchResult:
        """Find the nearest free doctor for one request and book them."""
        def measured(name, operation):
            if timings is None:
                return operation()
            started = time.perf_counter()
            result = operation()
            timings[name] = timings.get(name, 0.0) + (time.perf_counter() - started) * 1000
            return result

        candidate_ids = measured(
            "trie", lambda: self.specialty_trie.search_exact(request.specialty)
        )
        if not candidate_ids:
            return MatchResult(
                request=request,
                reason=NO_SPECIALTY,
            )

        try:
            distances = measured("dijkstra", lambda: self.graph.dijkstra(request.town))
        except ValueError:
            return MatchResult(
                request=request,
                reason=f"{UNKNOWN_TOWN_PREFIX} {request.town!r}.",
            )
        def distance_tiers():
            grouped = {}
            for town, distance in distances.items():
                if distance != inf:
                    grouped.setdefault(distance, []).append(town)
            return sorted(grouped.items())

        tiers = measured("sort", distance_tiers)

        duration = request.end - request.start

        def choose_doctor():
            nearest_candidate = None
            for distance, towns in tiers:
                town_groups = measured("hash lookups", lambda: [
                    (town, self._doctors_by_specialty_town.get(
                        self._specialty_town_key(request.specialty, town)
                    ) or [])
                    for town in towns
                ])

                def rank_doctors():
                    best_at_distance = None
                    best_free_at_distance = None
                    for _town, doctors in town_groups:
                        town_best = next(
                            (doctor for doctor in doctors if doctor.verified), None
                        )
                        if town_best is not None and (
                                best_at_distance is None
                                or (-town_best.rating, town_best.license_number)
                                < (-best_at_distance.rating, best_at_distance.license_number)):
                            best_at_distance = town_best
                        town_free = None
                        for doctor in doctors:
                            if (doctor.verified and not doctor.schedule.overlaps(
                                    request.start, request.end)):
                                town_free = doctor
                                break
                        if town_free is not None and (
                                best_free_at_distance is None
                                or (-town_free.rating, town_free.license_number)
                                < (-best_free_at_distance.rating,
                                   best_free_at_distance.license_number)):
                            best_free_at_distance = town_free
                    return best_at_distance, best_free_at_distance

                best_at_distance, best_free_at_distance = measured(
                    "interval checks", rank_doctors
                )
                if nearest_candidate is None and best_at_distance is not None:
                    nearest_candidate = (distance, best_at_distance)
                if best_free_at_distance is not None:
                    return nearest_candidate, (distance, best_free_at_distance)
            return nearest_candidate, None

        nearest, selected = choose_doctor()

        if nearest is None:
            return MatchResult(request=request, reason=UNREACHABLE)
        if selected is not None:
            distance, doctor = selected
            _route_distance, route = self.graph.shortest_path(request.town, doctor.town)
            doctor.schedule.insert(request.start, request.end)
            result = MatchResult(
                request=request,
                doctor=doctor,
                distance_km=distance,
                route=route,
                start=request.start,
                end=request.end,
                fee_etb=doctor.rate * duration,
            )
            if self.activity_log is not None:
                self.activity_log.add_head({
                    "type": "booking",
                    "request": request,
                    "doctor": doctor,
                    "start": request.start,
                    "end": request.end,
                    "distance_km": distance,
                })
            return result

        nearest_doctor_distance, nearest_doctor = nearest
        _route_distance, route = self.graph.shortest_path(
            request.town, nearest_doctor.town
        )
        alternative_slot = nearest_doctor.schedule.next_free_slot(
            request.start, duration
        )
        return MatchResult(
            request=request,
            distance_km=nearest_doctor_distance,
            route=route,
            alternative_slot=alternative_slot,
            suggested_doctor=nearest_doctor,
            reason=ALL_BOOKED,
        )

    def cancel_booking(self, license_number: str, start: float, end: float) -> bool:
        """Remove a confirmed booking and log the cancellation.

        Returns False if the doctor has no booking for exactly [start, end),
        and raises ValueError if that visit already took place.
        """
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        request_id = self._booking_of.get((license_number, start, end))
        if request_id is not None and self._status.get(request_id) == VISITED:
            raise ValueError("This visit already took place; it cannot be cancelled.")
        if not doctor.schedule.delete(start, end):
            return False
        self._release_booking(license_number, start, end)
        if self.activity_log is not None:
            self.activity_log.add_head({
                "type": "cancellation",
                "doctor": doctor,
                "start": start,
                "end": end,
            })
        self._changed()
        return True

    def mark_visited(self, request_id, license_number: Optional[str] = None) -> None:
        """Record that the doctor visited: BOOKED -> VISITED.

        With ``license_number`` given, only the booked doctor may confirm it.
        The time stays in the doctor's schedule, since they spent it on the visit.
        """
        request, status, outcome = self.request_info(request_id)
        key = str(request_id)
        if license_number is not None and (
                outcome is None or outcome.doctor is None
                or outcome.doctor.license_number != license_number):
            raise KeyError(f"No visit {key} for this doctor")
        if status == VISITED:
            raise ValueError(f"Visit {key} is already marked as done.")
        if status != BOOKED:
            raise ValueError(f"Request {key} is {status}; only booked visits can be marked as done.")
        self._status.put(key, VISITED)
        if self.activity_log is not None:
            self.activity_log.add_head({
                "type": "visit",
                "request": request,
                "doctor": outcome.doctor,
                "start": outcome.start,
                "end": outcome.end,
            })
        self._changed()

    def requests_for_doctor(self, license_number: str) -> list:
        """Booked, visited and cancelled requests matched to one doctor, oldest first: O(R)."""
        found = []
        for key in self._submitted:
            entry = self.request_info(key)
            outcome = entry[2]
            if (entry[1] in (BOOKED, VISITED, CANCELLED) and outcome is not None
                    and outcome.doctor is not None
                    and outcome.doctor.license_number == license_number):
                found.append(entry)
        return found

    def booked_request_id(self, license_number: str, start: float, end: float) -> Optional[str]:
        """Id of the request behind a doctor's booking [start, end), or None."""
        return self._booking_of.get((license_number, start, end))

    def _release_booking(self, license_number, start, end) -> None:
        """Mark the request behind a cancelled booking as cancelled."""
        key = (license_number, start, end)
        request_id = self._booking_of.get(key)
        if request_id is not None:
            self._booking_of.remove(key)
            if self._status.get(request_id) == BOOKED:   # a finished visit stays visited
                self._status.put(request_id, CANCELLED)

    def restore_request(self, request: Request, status: str,
                        outcome: Optional[MatchResult] = None,
                        rating: Optional[int] = None) -> None:
        """Re-create a processed or withdrawn request from saved state.

        Waiting requests are restored with submit_request instead, so they
        go back into the heap; this records the rest without queueing them.
        """
        key = str(request.request_id)
        self._requests.put(key, request)
        self._status.put(key, status)
        self._submitted.append(key)
        if request.owner is not None:
            owned = self._by_owner.get(request.owner)
            if owned is None:
                owned = []
                self._by_owner.put(request.owner, owned)
            owned.append(key)
        if outcome is not None:
            self._outcomes.put(key, outcome)
            if status in (BOOKED, VISITED):
                self._booking_of.put(
                    (outcome.doctor.license_number, outcome.start, outcome.end), key)
        if rating is not None:
            self._rated.put(key, rating)

    def submitted_requests(self) -> list:
        """Every request ever submitted, oldest first, as request_info tuples."""
        return [self.request_info(key) for key in self._submitted]

    def _changed(self) -> None:
        if self.autosave_path is not None:
            from hakimlink import storage   # imported here: storage imports this module
            storage.save_engine(self, self.autosave_path)

    def rate_doctor(self, license_number: str, stars: int) -> float:
        """Record a 1–5 star rating and return the doctor's new average."""
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        doctor.add_rating(stars)
        self._unindex_doctor(doctor)
        self._index_doctor(doctor)
        self._changed()
        return doctor.rating
