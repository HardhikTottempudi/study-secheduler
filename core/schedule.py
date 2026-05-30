from datetime import date, timedelta
from typing import Protocol
from .models import Topic, Session, DayPlan
from .priority_queue import TopicPriorityQueue
from .graph import TopicGraph
from .sm2 import SpacedRepetitionEngine


class ConfidenceTracker(Protocol):
    def record(self, session: Session, new_confidence: float) -> None: ...
    def get_sessions(self, topic_id: str) -> list[Session]: ...


class Schedule:
    def __init__(
        self,
        topics: list[Topic],
        daily_minutes: int = 120,
        session_length: int = 30,
        days_ahead: int = 7,
    ):
        self.topics: dict[str, Topic] = {t.id: t for t in topics}
        self.topic_by_name: dict[str, Topic] = {t.name: t for t in topics}
        self.daily_minutes = daily_minutes
        self.session_length = session_length
        self.days_ahead = days_ahead
        self.completed_topic_names: set[str] = set()
        self.sessions: dict[str, list[Session]] = {t.id: [] for t in topics}

        self._queue = TopicPriorityQueue()
        self._graph = TopicGraph()
        self._sm2 = SpacedRepetitionEngine()

        for t in topics:
            self._graph.add_topic(t)

        self._rebuild_queue()

    def _rebuild_queue(self) -> None:
        eligible = [
            t for t in self.topics.values()
            if self._graph.prerequisites_met(t, self.completed_topic_names)
        ]
        self._queue.rebuild(eligible)

    def generate_plan(self) -> list[DayPlan]:
        plans = []
        for day_offset in range(self.days_ahead):
            target_date = date.today() + timedelta(days=day_offset)
            plan = self._build_day(target_date)
            plans.append(plan)
        return plans

    def _build_day(self, target_date: date) -> DayPlan:
        plan = DayPlan(date=target_date)
        minutes_remaining = self.daily_minutes

        # Collect topics sorted by priority; filter to those due or urgent
        candidates = list(self._queue.iter_sorted())

        for topic in candidates:
            if minutes_remaining < self.session_length:
                break
            deadline_days = (topic.deadline - target_date).days
            if deadline_days < 0:
                continue
            if not self._sm2.is_due(topic) and deadline_days > 14:
                continue

            session = Session(
                topic_id=topic.id,
                topic_name=topic.name,
                module=topic.module,
                date=target_date,
                duration_minutes=self.session_length,
                confidence_before=topic.confidence,
            )
            plan.sessions.append(session)
            minutes_remaining -= self.session_length

        return plan

    def mark_session_complete(
        self,
        topic_id: str,
        new_confidence: float,
        tracker: ConfidenceTracker | None = None,
    ) -> Topic:
        topic = self.topics.get(topic_id)
        if topic is None:
            raise KeyError(f"Topic {topic_id} not found")

        quality = self._sm2.quality_from_confidence_delta(topic.confidence, new_confidence)
        topic = self._sm2.update(topic, quality)
        topic.confidence = new_confidence
        self.topics[topic_id] = topic
        self.topic_by_name[topic.name] = topic

        if new_confidence >= 0.85:
            self.completed_topic_names.add(topic.name)

        if tracker:
            session = Session(
                topic_id=topic_id,
                topic_name=topic.name,
                module=topic.module,
                date=date.today(),
                duration_minutes=self.session_length,
                confidence_before=topic.confidence,
                confidence_after=new_confidence,
                completed=True,
            )
            tracker.record(session, new_confidence)

        self._rebuild_queue()
        return topic

    def add_topic(self, topic: Topic) -> None:
        self.topics[topic.id] = topic
        self.topic_by_name[topic.name] = topic
        self.sessions[topic.id] = []
        self._graph.add_topic(topic)
        self._rebuild_queue()

    def get_topic_order(self) -> list[str]:
        return self._graph.topological_order()

    def topic_stats(self) -> list[dict]:
        stats = []
        for t in self.topics.values():
            stats.append({
                "id": t.id,
                "name": t.name,
                "module": t.module,
                "confidence": round(t.confidence, 2),
                "priority_score": round(t.priority_score(), 4),
                "days_until_deadline": t.days_until_deadline(),
                "next_review": t.next_review.isoformat() if t.next_review else "not yet reviewed",
                "interval_days": t.interval_days,
                "repetitions": t.repetitions,
            })
        return sorted(stats, key=lambda x: x["priority_score"], reverse=True)
