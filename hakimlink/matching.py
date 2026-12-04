"""Matching workflow that coordinates HakimLink's data structures."""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from typing import Optional

from hakimlink.models import Doctor, Request
from hakimlink.structures import min_heap


@dataclass(frozen=True)
class MatchResult:
    """Outcome of processing a request; a suggestion is not a booking."""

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
    """Choose and book the best available doctor for the next queued request.

    Heap items use ``(urgency, arrival_time, request_id, request)``. Urgency
    follows the proposal: 0 is Emergency, 1 Urgent, and 2 Routine.
    """

    def __init__(self, request_heap: list, specialty_trie, doctor_table,
                 town_graph, activity_log=None) -> None:
        self.request_heap = request_heap
        self.specialty_trie = specialty_trie
        self.doctor_table = doctor_table
        self.town_graph = town_graph
        self.activity_log = activity_log

    def process_next_request(self) -> Optional[MatchResult]:
        """Process one request; return ``None`` when the heap is empty."""
        try:
            _urgency, _arrival_time, _request_id, request = min_heap.extract_min(
                self.request_heap
            )
        except IndexError:
            return None

        candidate_ids = self.specialty_trie.search_exact(request.specialty)
        if not candidate_ids:
            return MatchResult(
                request=request,
                reason="No doctor matches the requested specialty.",
            )

        distances = self.town_graph.dijkstra(request.town)
        candidates = []
        for license_number in candidate_ids:
            doctor = self.doctor_table.get(license_number)
            if doctor is None or not doctor.verified:
                continue
            distance = distances.get(doctor.town, inf)
            if distance == inf or doctor.schedule is None:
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


def submit_request(request_heap: list, request: Request) -> None:
    """Add a request using the shared heap's urgency/arrival/request ordering."""
    priority = min_heap.request_priority(
        request.urgency, request.arrival_time, request.request_id
    )
    min_heap.insert(request_heap, (*priority, request))


def rate_doctor(doctor_table, license_number: str, rating: int) -> float:
    """Add a validated 1–5 star rating and return the updated average."""
    doctor = doctor_table.get(license_number)
    if doctor is None:
        raise KeyError(f"No doctor registered with license {license_number!r}")
    doctor.add_rating(rating)
    return doctor.rating
