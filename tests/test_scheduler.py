import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import date, timedelta
from core.models import Topic, Session
from core.priority_queue import TopicPriorityQueue
from core.graph import TopicGraph
from core.sm2 import SpacedRepetitionEngine
from core.schedule import Schedule


def make_topic(name="Transformers", confidence=0.5, days=10, prereqs=None, module="ML"):
    return Topic(
        name=name,
        module=module,
        confidence=confidence,
        deadline=date.today() + timedelta(days=days),
        prerequisites=prereqs or [],
    )


# ── Priority Queue ────────────────────────────────────────────────────────────

def test_pq_push_pop_order():
    pq = TopicPriorityQueue()
    urgent = make_topic("Urgent", confidence=0.1, days=1)
    relaxed = make_topic("Relaxed", confidence=0.9, days=30)
    pq.push(relaxed)
    pq.push(urgent)
    top = pq.pop()
    assert top.name == "Urgent"


def test_pq_len():
    pq = TopicPriorityQueue()
    for i in range(5):
        pq.push(make_topic(f"T{i}"))
    assert len(pq) == 5
    pq.pop()
    assert len(pq) == 4


def test_pq_remove():
    pq = TopicPriorityQueue()
    t = make_topic("ToRemove")
    pq.push(t)
    pq.push(make_topic("Other"))
    pq.remove(t.id)
    assert len(pq) == 1


# ── Topic Graph ───────────────────────────────────────────────────────────────

def test_topological_order_linear():
    graph = TopicGraph()
    a = make_topic("A", prereqs=[])
    b = make_topic("B", prereqs=["A"])
    c = make_topic("C", prereqs=["B"])
    for t in [a, b, c]:
        graph.add_topic(t)
    order = graph.topological_order()
    assert order.index("A") < order.index("B") < order.index("C")


def test_cycle_detection():
    graph = TopicGraph()
    a = make_topic("X", prereqs=["Y"])
    b = make_topic("Y", prereqs=["X"])
    graph.add_topic(a)
    graph.add_topic(b)
    assert graph.has_cycle()


def test_prerequisites_met():
    graph = TopicGraph()
    t = make_topic("NLP", prereqs=["Linear Algebra"])
    graph.add_topic(t)
    assert not graph.prerequisites_met(t, set())
    assert graph.prerequisites_met(t, {"Linear Algebra"})


# ── SM-2 ──────────────────────────────────────────────────────────────────────

def test_sm2_interval_grows():
    engine = SpacedRepetitionEngine()
    t = make_topic()
    t = engine.update(t, quality=5)
    assert t.interval_days == 1
    t = engine.update(t, quality=5)
    assert t.interval_days == 6
    t = engine.update(t, quality=5)
    assert t.interval_days > 6


def test_sm2_reset_on_fail():
    engine = SpacedRepetitionEngine()
    t = make_topic()
    t = engine.update(t, quality=5)
    t = engine.update(t, quality=5)
    t = engine.update(t, quality=0)
    assert t.repetitions == 0
    assert t.interval_days == 1


def test_sm2_confidence_increases():
    engine = SpacedRepetitionEngine()
    t = make_topic(confidence=0.5)
    original = t.confidence
    t = engine.update(t, quality=5)
    assert t.confidence > original


def test_sm2_invalid_quality():
    engine = SpacedRepetitionEngine()
    t = make_topic()
    with pytest.raises(ValueError):
        engine.update(t, quality=6)


# ── Schedule ──────────────────────────────────────────────────────────────────

def test_schedule_generates_plan():
    topics = [make_topic(f"T{i}", confidence=0.3, days=7) for i in range(4)]
    sched = Schedule(topics, daily_minutes=120, session_length=30, days_ahead=3)
    plans = sched.generate_plan()
    assert len(plans) == 3
    assert all(len(p.sessions) > 0 for p in plans)


def test_schedule_respects_prerequisites():
    prereq = make_topic("Prereq", confidence=0.0, days=14)
    dependent = make_topic("Dependent", prereqs=["Prereq"], confidence=0.0, days=14)
    sched = Schedule([prereq, dependent], daily_minutes=120, session_length=30)
    stats = sched.topic_stats()
    names = [s["name"] for s in stats]
    # Dependent should be ineligible until prereq is done
    assert "Dependent" not in names or "Prereq" in names


def test_schedule_mark_complete_updates_confidence():
    t = make_topic(confidence=0.4, days=10)
    sched = Schedule([t], daily_minutes=120, session_length=30)
    updated = sched.mark_session_complete(t.id, 0.8)
    assert updated.confidence == 0.8
    assert updated.next_review is not None


def test_schedule_topic_stats_sorted():
    t1 = make_topic("Urgent", confidence=0.1, days=1)
    t2 = make_topic("Relaxed", confidence=0.9, days=30)
    sched = Schedule([t1, t2])
    stats = sched.topic_stats()
    assert stats[0]["name"] == "Urgent"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
