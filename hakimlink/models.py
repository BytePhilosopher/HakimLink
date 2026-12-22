"""Shared Doctor and Request records used by the matching engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from hakimlink.structures.interval_tree import IntervalTree


@dataclass
class Doctor:
    """Verified marketplace profile with a per-doctor interval schedule."""

    license_number: str
    name: str
    specialty: str
    town: str
    rate: float
    languages: List[str] = field(default_factory=list)
    verified: bool = False
    schedule: IntervalTree = field(default_factory=IntervalTree)
    rating: float = 0.0
    rating_count: int = 0
    ratings: List[int] = field(default_factory=list)

    @property
    def license(self) -> str:
        """The JSON loader's public key is named ``license``."""
        return self.license_number

    @classmethod
    def from_record(cls, record: dict) -> "Doctor":
        """Build a Doctor from a doctors.json record (as validated by data_loader)."""
        return cls(
            license_number=record["license"],
            name=record["name"],
            specialty=record["specialty"],
            town=record["town"],
            rate=record["rate"],
            languages=list(record.get("languages") or []),
            verified=bool(record.get("verified", False)),
            rating=record.get("rating") or 0.0,
        )

    def add_rating(self, stars: int) -> float:
        """Add an integer 1–5 rating and update the running average."""
        if isinstance(stars, bool) or not isinstance(stars, int) or not 1 <= stars <= 5:
            raise ValueError("stars must be an integer from 1 to 5")

        previous_count = self.rating_count
        if previous_count == 0 and self.rating > 0:
            # A profile loaded with an average but no individual history has
            # at least that one existing rating represented by its average.
            previous_count = 1
        self.rating = ((self.rating * previous_count) + stars) / (previous_count + 1)
        self.rating_count = previous_count + 1
        self.ratings.append(stars)
        return self.rating


@dataclass
class Request:
    """A service request; start/end and arrival_time are numeric hours."""

    request_id: str
    requester: str
    town: str
    specialty: str
    urgency: int
    start: float
    end: float
    arrival_time: float = 0
    owner: Optional[str] = None      # username of the account that submitted it

    def __post_init__(self) -> None:
        if isinstance(self.urgency, bool) or self.urgency not in (0, 1, 2):
            raise ValueError("urgency must be 0 (Emergency), 1 (Urgent), or 2 (Routine)")
        for name in ("start", "end", "arrival_time"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a number of hours")
        if self.start < 0 or self.end <= self.start:
            raise ValueError("require 0 <= start < end")
        if self.arrival_time < 0:
            raise ValueError("arrival_time must be non-negative")

    @classmethod
    def from_record(cls, record: dict) -> "Request":
        """Build a Request from a requests.json record (as validated by data_loader)."""
        arrival_time = record.get("arrival_time")
        return cls(
            request_id=record["request_id"],
            requester=record.get("requester", "Patient"),
            town=record["town"],
            specialty=record["specialty"],
            urgency=record["urgency"],
            start=record["start"],
            end=record["end"],
            arrival_time=0 if arrival_time is None else arrival_time,
        )
