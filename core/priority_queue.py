import heapq
from dataclasses import dataclass
from typing import Iterator
from .models import Topic


@dataclass
class _Entry:
    priority: float
    topic: Topic

    def __lt__(self, other: "_Entry") -> bool:
        return self.priority < other.priority

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _Entry):
            return False
        return self.priority == other.priority


class TopicPriorityQueue:
    """Min-heap priority queue for topics. Lower score = higher priority (most urgent)."""

    def __init__(self):
        self._heap: list[_Entry] = []
        self._topic_ids: set[str] = set()

    def push(self, topic: Topic) -> None:
        score = -topic.priority_score()  # negate: heapq is min-heap, we want max priority first
        entry = _Entry(priority=score, topic=topic)
        heapq.heappush(self._heap, entry)
        self._topic_ids.add(topic.id)

    def pop(self) -> Topic:
        while self._heap:
            entry = heapq.heappop(self._heap)
            if entry.topic.id in self._topic_ids:
                self._topic_ids.discard(entry.topic.id)
                return entry.topic
        raise IndexError("Priority queue is empty")

    def peek(self) -> Topic:
        if not self._heap:
            raise IndexError("Priority queue is empty")
        return self._heap[0].topic

    def remove(self, topic_id: str) -> None:
        self._topic_ids.discard(topic_id)

    def rebuild(self, topics: list[Topic]) -> None:
        self._heap = []
        self._topic_ids = set()
        for t in topics:
            self.push(t)

    def __len__(self) -> int:
        return len(self._topic_ids)

    def __bool__(self) -> bool:
        return bool(self._topic_ids)

    def iter_sorted(self) -> Iterator[Topic]:
        """Return all topics in priority order without destructing the heap."""
        temp = [e for e in self._heap if e.topic.id in self._topic_ids]
        heapq.heapify(temp)
        seen = set()
        while temp:
            entry = heapq.heappop(temp)
            if entry.topic.id in self._topic_ids and entry.topic.id not in seen:
                seen.add(entry.topic.id)
                yield entry.topic
