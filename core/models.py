from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
import uuid


@dataclass
class Topic:
    name: str
    module: str
    confidence: float  # 0.0 to 1.0
    deadline: date
    prerequisites: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    ease_factor: float = 2.5      # SM-2 ease factor
    interval_days: int = 1        # days until next review
    repetitions: int = 0          # number of successful reviews
    last_reviewed: Optional[date] = None
    next_review: Optional[date] = None

    def days_until_deadline(self) -> int:
        return (self.deadline - date.today()).days

    def priority_score(self) -> float:
        urgency = max(0.01, 1 / (self.days_until_deadline() + 1))
        difficulty = 1 - self.confidence
        overdue_bonus = 1.5 if self.next_review and self.next_review <= date.today() else 1.0
        return urgency * difficulty * overdue_bonus

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "module": self.module,
            "confidence": self.confidence,
            "deadline": self.deadline.isoformat(),
            "prerequisites": self.prerequisites,
            "ease_factor": self.ease_factor,
            "interval_days": self.interval_days,
            "repetitions": self.repetitions,
            "last_reviewed": self.last_reviewed.isoformat() if self.last_reviewed else None,
            "next_review": self.next_review.isoformat() if self.next_review else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Topic":
        t = cls(
            name=d["name"],
            module=d["module"],
            confidence=d["confidence"],
            deadline=date.fromisoformat(d["deadline"]),
            prerequisites=d.get("prerequisites", []),
            id=d.get("id", str(uuid.uuid4())[:8]),
        )
        t.ease_factor = d.get("ease_factor", 2.5)
        t.interval_days = d.get("interval_days", 1)
        t.repetitions = d.get("repetitions", 0)
        t.last_reviewed = date.fromisoformat(d["last_reviewed"]) if d.get("last_reviewed") else None
        t.next_review = date.fromisoformat(d["next_review"]) if d.get("next_review") else None
        return t


@dataclass
class Session:
    topic_id: str
    topic_name: str
    module: str
    date: date
    duration_minutes: int
    confidence_before: float
    confidence_after: Optional[float] = None
    completed: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "topic_id": self.topic_id,
            "topic_name": self.topic_name,
            "module": self.module,
            "date": self.date.isoformat(),
            "duration_minutes": self.duration_minutes,
            "confidence_before": self.confidence_before,
            "confidence_after": self.confidence_after,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Session":
        return cls(
            topic_id=d["topic_id"],
            topic_name=d["topic_name"],
            module=d["module"],
            date=date.fromisoformat(d["date"]),
            duration_minutes=d["duration_minutes"],
            confidence_before=d["confidence_before"],
            confidence_after=d.get("confidence_after"),
            completed=d.get("completed", False),
            id=d.get("id", str(uuid.uuid4())[:8]),
        )


@dataclass
class DayPlan:
    date: date
    sessions: list[Session] = field(default_factory=list)

    @property
    def total_minutes(self) -> int:
        return sum(s.duration_minutes for s in self.sessions)

    def to_dict(self) -> dict:
        return {
            "date": self.date.isoformat(),
            "sessions": [s.to_dict() for s in self.sessions],
            "total_minutes": self.total_minutes,
        }
