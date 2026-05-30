"""
Adaptive Study Scheduler — REST API
Run: uvicorn api.main:app --reload
"""
from datetime import date, timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core import (
    Topic, Schedule, JsonConfidenceTracker,
    save_topics, load_topics,
)

app = FastAPI(title="Adaptive Study Scheduler", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class TopicIn(BaseModel):
    name: str
    module: str
    confidence: float = Field(ge=0.0, le=1.0)
    deadline_days: int = Field(ge=1)
    prerequisites: list[str] = []


class SessionCompleteIn(BaseModel):
    topic_id: str
    new_confidence: float = Field(ge=0.0, le=1.0)


class PlanRequest(BaseModel):
    daily_minutes: int = 120
    session_length: int = 30
    days_ahead: int = 7


def _make_schedule(daily_minutes=120, session_length=30, days_ahead=7) -> Schedule:
    topics = load_topics()
    return Schedule(topics, daily_minutes=daily_minutes, session_length=session_length, days_ahead=days_ahead)


@app.get("/")
def root():
    return {"message": "Adaptive Study Scheduler API", "docs": "/docs"}


@app.get("/topics")
def list_topics():
    topics = load_topics()
    return [t.to_dict() for t in topics]


@app.post("/topics", status_code=201)
def create_topic(body: TopicIn):
    topics = load_topics()
    if any(t.name.lower() == body.name.lower() for t in topics):
        raise HTTPException(400, detail=f"Topic '{body.name}' already exists")
    topic = Topic(
        name=body.name,
        module=body.module,
        confidence=body.confidence,
        deadline=date.today() + timedelta(days=body.deadline_days),
        prerequisites=body.prerequisites,
    )
    topics.append(topic)
    save_topics(topics)
    return topic.to_dict()


@app.delete("/topics/{topic_id}")
def delete_topic(topic_id: str):
    topics = load_topics()
    remaining = [t for t in topics if t.id != topic_id]
    if len(remaining) == len(topics):
        raise HTTPException(404, detail="Topic not found")
    save_topics(remaining)
    return {"deleted": topic_id}


@app.post("/plan")
def generate_plan(body: PlanRequest = PlanRequest()):
    sched = _make_schedule(body.daily_minutes, body.session_length, body.days_ahead)
    plans = sched.generate_plan()
    return [p.to_dict() for p in plans]


@app.get("/stats")
def get_stats():
    topics = load_topics()
    if not topics:
        return []
    sched = Schedule(topics)
    return sched.topic_stats()


@app.get("/order")
def get_order():
    topics = load_topics()
    if not topics:
        return []
    sched = Schedule(topics)
    return sched.get_topic_order()


@app.post("/sessions/complete")
def complete_session(body: SessionCompleteIn):
    topics = load_topics()
    sched = Schedule(topics)
    tracker = JsonConfidenceTracker()
    try:
        updated = sched.mark_session_complete(body.topic_id, body.new_confidence, tracker)
    except KeyError:
        raise HTTPException(404, detail="Topic not found")
    save_topics(list(sched.topics.values()))
    return updated.to_dict()


@app.get("/sessions/{topic_id}")
def get_sessions(topic_id: str):
    tracker = JsonConfidenceTracker()
    sessions = tracker.get_sessions(topic_id)
    return [s.to_dict() for s in sessions]
