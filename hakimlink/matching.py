"""Doctor matching workflow integrated with HakimLink's shared structures."""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import inf
from typing import List, Optional

from hakimlink import data_loader
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph, min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie


@dataclass(frozen=True)
class MatchResult:
    """Outcome for a request. A suggested slot is not a confirmed booking."""

    request: Request
    doctor: Optional[Doctor] = None
    distance_km: Optional[float] = None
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
                 activity_log=None, name_trie=None) -> None:
        self.request_heap = request_heap
        self.specialty_trie = specialty_trie
        self.doctor_table = doctor_table
        self.activity_log = activity_log
        # Doctors' names, for prefix search ("Dr. Sel..."). The specialty trie
        # serves both prefix search and the exact lookup used by matching.
        self.name_trie = name_trie if name_trie is not None else Trie()
        # Insertion counter: the last tie-breaker in a heap entry, so two
        # requests with the same priority never compare the Request objects.
        self._sequence = 0
        self._latest_arrival = None

    @classmethod
    def from_files(cls, doctors_path, towns_path, requests_path=None,
                   activity_log=None) -> "MatchingEngine":
        """Build an engine from the JSON data files.

        The files are validated by ``data_loader`` first; the town graph is
        loaded into the shared ``graph`` module. Doctors become ``Doctor``
        objects in a fresh HashTable and specialty Trie, and every request in
        ``requests_path`` (if given) is queued.
        """
        data_loader.load_towns(towns_path)
        data_loader.load_doctors(doctors_path)          # validation only
        requests = data_loader.load_requests(requests_path) if requests_path else []

        engine = cls(min_heap.create_heap(), Trie(), HashTable(), activity_log)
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
        return True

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
        for field_name, value in changes.items():
            setattr(doctor, field_name, value)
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
        self.doctor_table.remove(license_number)
        self.specialty_trie.delete(doctor.specialty, license_number)
        for key in self._name_keys(doctor.name):
            self.name_trie.delete(key, license_number)
        if self.activity_log is not None:
            for start, end in bookings:
                self.activity_log.add_head({
                    "type": "cancellation",
                    "doctor": doctor,
                    "start": start,
                    "end": end,
                })
            self.activity_log.add_head({"type": "removal", "doctor": doctor})
        return doctor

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

    def next_arrival_time(self) -> float:
        """An arrival time later than every request submitted so far."""
        return 0 if self._latest_arrival is None else self._latest_arrival + 1

    def next_request_id(self) -> str:
        """An ID for the next submitted request, e.g. REQ-00051."""
        return f"REQ-{self._sequence + 1:05d}"

    def pending_requests(self) -> List[Request]:
        """Queued requests in the order they will be processed.

        Works on a copy of the heap, so the queue is unchanged: O(R log R).
        """
        heap_copy = list(self.request_heap)
        ordered = []
        while not min_heap.is_empty(heap_copy):
            ordered.append(min_heap.extract_min(heap_copy)[-1])
        return ordered

    def process_next_request(self) -> Optional[MatchResult]:
        """Process the highest-priority request, or return None for an empty heap."""
        try:
            request = min_heap.extract_min(self.request_heap)[-1]
        except IndexError:
            return None

        candidate_ids = self.specialty_trie.search_exact(request.specialty)
        if not candidate_ids:
            return MatchResult(
                request=request,
                reason="No doctor matches the requested specialty.",
            )

        try:
            distances = graph.dijkstra(request.town)
        except ValueError:
            return MatchResult(
                request=request,
                reason=f"Unknown request town {request.town!r}.",
            )
        candidates = []
        for license_number in candidate_ids:
            doctor = self.doctor_table.get(license_number)
            if doctor is None or not doctor.verified:
                continue
            distance = distances.get(doctor.town, inf)
            if distance == inf:
                continue
            candidates.append((
                distance,
                -doctor.rating,
                doctor.license_number,
                doctor,
            ))

        candidates.sort(key=lambda candidate: candidate[:3])
        if not candidates:
            return MatchResult(
                request=request,
                reason="No verified doctor is reachable from the request town.",
            )

        for distance, _negative_rating, _license, doctor in candidates:
            if doctor.schedule.overlaps(request.start, request.end):
                continue
            doctor.schedule.insert(request.start, request.end)
            result = MatchResult(
                request=request,
                doctor=doctor,
                distance_km=distance,
                start=request.start,
                end=request.end,
                fee_etb=doctor.rate * (request.end - request.start),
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

        nearest = candidates[0]
        duration = request.end - request.start
        alternative_slot = nearest[3].schedule.next_free_slot(
            request.start, duration
        )
        return MatchResult(
            request=request,
            distance_km=nearest[0],
            alternative_slot=alternative_slot,
            suggested_doctor=nearest[3],
            reason="All matching doctors are booked for the requested time.",
        )

    def cancel_booking(self, license_number: str, start: float, end: float) -> bool:
        """Remove a confirmed booking and log the cancellation.

        Returns False if the doctor has no booking for exactly [start, end).
        """
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        if not doctor.schedule.delete(start, end):
            return False
        if self.activity_log is not None:
            self.activity_log.add_head({
                "type": "cancellation",
                "doctor": doctor,
                "start": start,
                "end": end,
            })
        return True

    def rate_doctor(self, license_number: str, stars: int) -> float:
        """Record a 1–5 star rating and return the doctor's new average."""
        doctor = self.doctor_table.get(license_number)
        if doctor is None:
            raise KeyError(f"No doctor registered with license {license_number!r}")
        doctor.add_rating(stars)
        return doctor.rating
