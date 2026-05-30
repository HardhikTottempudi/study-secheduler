from datetime import date, timedelta
from .models import Topic


class SpacedRepetitionEngine:
    """
    Implementation of the SM-2 algorithm.
    quality: 0-5 rating of recall quality
        5 = perfect response
        4 = correct with slight hesitation
        3 = correct with difficulty
        2 = incorrect but remembered on seeing answer
        1 = incorrect, easy answer
        0 = complete blackout
    """

    MIN_EASE = 1.3

    def update(self, topic: Topic, quality: int) -> Topic:
        if not 0 <= quality <= 5:
            raise ValueError("Quality must be 0–5")

        if quality >= 3:
            if topic.repetitions == 0:
                topic.interval_days = 1
            elif topic.repetitions == 1:
                topic.interval_days = 6
            else:
                topic.interval_days = round(topic.interval_days * topic.ease_factor)
            topic.repetitions += 1
        else:
            topic.repetitions = 0
            topic.interval_days = 1

        topic.ease_factor = max(
            self.MIN_EASE,
            topic.ease_factor + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02),
        )

        topic.last_reviewed = date.today()
        topic.next_review = date.today() + timedelta(days=topic.interval_days)

        topic.confidence = min(1.0, topic.confidence + (quality / 5) * 0.15)
        if quality < 3:
            topic.confidence = max(0.0, topic.confidence - 0.1)

        return topic

    def quality_from_confidence_delta(self, before: float, after: float) -> int:
        delta = after - before
        if delta >= 0.3:
            return 5
        elif delta >= 0.2:
            return 4
        elif delta >= 0.1:
            return 3
        elif delta >= 0.0:
            return 2
        elif delta >= -0.1:
            return 1
        return 0

    def is_due(self, topic: Topic) -> bool:
        if topic.next_review is None:
            return True
        return topic.next_review <= date.today()
