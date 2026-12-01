"""Core records shared by the matching workflow and application layers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Doctor:
    """A doctor profile stored in the hash table."""

    license_number: str
    name: str
    specialty: str
    town: str
    rate: float
    verified: bool = False
    schedule: Any = None
    ratings: List[int] = field(default_factory=list)

    @property
    def rating(self) -> float:
        """Average star rating, or zero before the first rating."""
        if not self.ratings:
            return 0.0
        return sum(self.ratings) / len(self.ratings)

    def add_rating(self, rating: int) -> float:
        """Record one 1–5 star rating and return the new average."""
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ValueError("rating must be an integer from 1 to 5")
        self.ratings.append(rating)
        return self.rating


@dataclass
class Request:
    """A patient or clinic request waiting in the priority heap.

    Time values are numeric hours, such as 14.0 through 15.0. Urgency values
    follow the proposal: 0 Emergency, 1 Urgent, 2 Routine.
    """

    request_id: str
    requester: str
    town: str
    specialty: str
    urgency: int
    arrival_time: int
    start: float
    end: float

    def __post_init__(self) -> None:
        if self.urgency not in (0, 1, 2):
            raise ValueError("urgency must be 0 (Emergency), 1 (Urgent), or 2 (Routine)")
        if self.end <= self.start:
            raise ValueError("request end must be later than request start")
