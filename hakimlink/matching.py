"""Doctor matching workflow for HakimLink.

This module coordinates the team's data structures; it deliberately does not
implement their internals.  Dependencies are passed in so each structure can
be developed and demonstrated independently.
"""

from __future__ import annotations # for Python 3.7-3.9 compatibility with PEP 563 postponed evaluation of annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Optional


@dataclass(frozen=True)
class MatchResult:
    """Outcome of processing one request.

    ``doctor`` and ``distance_km`` are populated for a confirmed booking.
    When no doctor can be booked, ``alternative_slot`` may contain the next
    free slot suggested by the nearest otherwise-eligible doctor's schedule.
    """

    request: Any
    doctor: Any = None
    distance_km: Optional[float] = None
    start: Any = None
    end: Any = None
    fee_etb: Optional[float] = None
    alternative_slot: Any = None
    suggested_doctor: Any = None
    reason: Optional[str] = None

    @property
    def matched(self) -> bool:
        return self.doctor is not None


class MatchingEngine:
    """Match queued requests to the nearest verified, available doctor.

    Expected structure operations follow the proposal: ``extract_min`` on
    the request heap; ``search_exact`` on the specialty trie; ``get`` on the
    doctor table; shortest-path distances on the graph; interval overlap and
    insert on each doctor's schedule; and ``add_head`` on the activity log.
    """

    def __init__(self, request_heap: Any, specialty_trie: Any,
                 doctor_table: Any, town_graph: Any,
                 activity_log: Any = None) -> None:
        self.request_heap = request_heap
        self.specialty_trie = specialty_trie
        self.doctor_table = doctor_table
        self.town_graph = town_graph
        self.activity_log = activity_log

    def process_next_request(self) -> Optional[MatchResult]:
        """Process the most urgent queued request, or return ``None`` if empty."""
        request = self._extract_request()
        if request is None:
            return None

        specialty = self._value(request, "specialty")
        origin = self._value(request, "town", "request_town", "requester_town")
        start = self._value(request, "start", "start_time")
        end = self._value(request, "end", "end_time")
        if specialty is None or origin is None or start is None or end is None:
            return MatchResult(request, reason="Request is missing specialty, town, or time slot.")

        candidate_ids = self._specialty_candidates(specialty)
        distances = self._distances(origin)
        candidates = []
        for license_number in candidate_ids:
            doctor = self.doctor_table.get(license_number)
            if doctor is None or not self._value(doctor, "verified", default=False):
                continue
            doctor_town = self._value(doctor, "town")
            distance = self._distance(distances, doctor_town)
            if distance is None:
                continue
            schedule = self._value(doctor, "schedule")
            if schedule is None:
                continue
            candidates.append((distance, -self._rating(doctor), str(license_number), doctor, schedule))

        candidates.sort(key=lambda item: item[:3])
        if not candidates:
            return MatchResult(request, reason="No verified, reachable doctor matches this specialty.")

        for distance, _negative_rating, _license, doctor, schedule in candidates:
            if self._overlaps(schedule, start, end):
                continue
            self._insert_booking(schedule, start, end)
            result = MatchResult(
                request=request,
                doctor=doctor,
                distance_km=distance,
                start=start,
                end=end,
                fee_etb=self._fee(doctor, start, end),
            )
            self._record_booking(result)
            return result

        # All reachable candidates conflict. Follow the proposal and ask the
        # nearest candidate's interval tree for its next available window.
        nearest_schedule = candidates[0][4]
        suggestion = self._next_free_slot(nearest_schedule, start, end)
        return MatchResult(
            request=request,
            distance_km=candidates[0][0],
            start=start,
            end=end,
            alternative_slot=suggestion,
            suggested_doctor=candidates[0][3],
            reason="All matching doctors are booked for the requested time.",
        )

    def _extract_request(self) -> Any:
        method = getattr(self.request_heap, "extract_min", None)
        if method is None:
            method = getattr(self.request_heap, "pop", None)
        if method is None:
            raise TypeError("request heap must provide extract_min()")
        return method()

    def _specialty_candidates(self, specialty: str) -> Iterable[Any]:
        method = getattr(self.specialty_trie, "search_exact", None)
        if method is None:
            method = getattr(self.specialty_trie, "search", None)
        if method is None:
            raise TypeError("specialty trie must provide search_exact()")
        found = method(specialty)
        return () if found is None else found

    def _distances(self, origin: Any) -> Any:
        method = getattr(self.town_graph, "dijkstra", None)
        if method is not None:
            return method(origin)
        method = getattr(self.town_graph, "shortest_paths", None)
        if method is not None:
            return method(origin)
        raise TypeError("town graph must provide dijkstra(origin)")

    @staticmethod
    def _distance(distances: Any, town: Any) -> Optional[float]:
        if town is None:
            return None
        try:
            value = distances.get(town)
        except AttributeError:
            try:
                value = distances[town]
            except (KeyError, TypeError, IndexError):
                return None
        if value is None:
            return None
        try:
            value = float(value)
        except (TypeError, ValueError):
            return None
        # Dijkstra implementations commonly use infinity for unreachable nodes.
        return value if value >= 0 and value != float("inf") else None

    @staticmethod
    def _value(record: Any, *names: str, default: Any = None) -> Any:
        for name in names:
            if isinstance(record, dict) and name in record:
                return record[name]
            if hasattr(record, name):
                return getattr(record, name)
        return default

    @classmethod
    def _rating(cls, doctor: Any) -> float:
        value = cls._value(doctor, "rating", "average_rating", default=0)
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _overlaps(schedule: Any, start: Any, end: Any) -> bool:
        method = getattr(schedule, "overlaps", None)
        if method is None:
            method = getattr(schedule, "has_overlap", None)
        if method is None:
            raise TypeError("doctor schedule must provide overlaps(start, end)")
        return bool(method(start, end))

    @staticmethod
    def _insert_booking(schedule: Any, start: Any, end: Any) -> None:
        method = getattr(schedule, "insert", None)
        if method is None:
            raise TypeError("doctor schedule must provide insert(start, end)")
        method(start, end)

    @staticmethod
    def _next_free_slot(schedule: Any, start: Any, end: Any) -> Any:
        method = getattr(schedule, "next_free_slot", None)
        if method is None:
            return None
        try:
            return method(start, end)
        except TypeError:
            # Some implementations accept only the desired start and keep a
            # configured appointment duration internally.
            return method(start)

    @staticmethod
    def _fee(doctor: Any, start: Any, end: Any) -> Optional[float]:
        rate = MatchingEngine._value(doctor, "rate", "hourly_rate", "rate_etb")
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            return None
        if isinstance(start, datetime) and isinstance(end, datetime):
            hours = (end - start).total_seconds() / 3600
            return rate * hours if hours >= 0 else None
        # For non-datetime time keys, duration is not defined by this module.
        return rate

    def _record_booking(self, result: MatchResult) -> None:
        if self.activity_log is None:
            return
        method = getattr(self.activity_log, "add_head", None)
        if method is not None:
            method({"type": "booking", "request": result.request,
                    "doctor": result.doctor, "start": result.start,
                    "end": result.end, "distance_km": result.distance_km})


def process_next_request(request_heap: Any, specialty_trie: Any,
                         doctor_table: Any, town_graph: Any,
                         activity_log: Any = None) -> Optional[MatchResult]:
    """Convenience wrapper for callers that do not retain an engine instance."""
    return MatchingEngine(request_heap, specialty_trie, doctor_table,
                          town_graph, activity_log).process_next_request()
