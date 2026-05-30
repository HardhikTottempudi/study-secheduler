# Adaptive Study Scheduler

A CLI + REST API tool that builds and continuously rebalances a study plan using a **min-heap priority queue**, **SM-2 spaced repetition**, and a **prerequisite DAG** with topological sort.

## Architecture

```
core/
  models.py          — Topic, Session, DayPlan dataclasses
  priority_queue.py  — Min-heap priority queue (heapq)
  graph.py           — DAG + topological sort (Kahn's algorithm)
  sm2.py             — SM-2 spaced repetition engine
  schedule.py        — Schedule orchestrator (OOP, ConfidenceTracker protocol)
  persistence.py     — JSON persistence + JsonConfidenceTracker
cli.py               — Terminal interface
api/main.py          — FastAPI REST API
tests/               — pytest suite (14 tests)
```

## Data structures used

| Structure | Where | Why |
|---|---|---|
| Min-heap (heapq) | `TopicPriorityQueue` | O(log n) insert/pop; always serves the highest-priority topic |
| DAG | `TopicGraph` | Enforces prerequisites; topological sort gives a safe study order |
| Hash map | `Schedule.topics` | O(1) topic lookup by id |

## Install

```bash
pip install -r requirements.txt
```

## CLI Usage

```bash
# Add topics
python cli.py add

# View 7-day plan
python cli.py plan

# Priority board
python cli.py stats

# Mark a session done and update confidence
python cli.py done

# Show prerequisite-safe study order
python cli.py order
```

## API Usage

```bash
uvicorn api.main:app --reload
# Docs at http://localhost:8000/docs
```

### Endpoints

| Method | Path | Description |
|---|---|---|
| GET | /topics | List all topics |
| POST | /topics | Add a topic |
| DELETE | /topics/{id} | Remove a topic |
| POST | /plan | Generate daily plan |
| GET | /stats | Priority board |
| GET | /order | Prerequisite-safe order |
| POST | /sessions/complete | Mark session done, update SM-2 |
| GET | /sessions/{topic_id} | Session history |

## Priority scoring

Each topic gets a score:

```
priority = urgency × difficulty × overdue_bonus

urgency        = 1 / (days_until_deadline + 1)
difficulty     = 1 - confidence
overdue_bonus  = 1.5 if next_review ≤ today else 1.0
```

## SM-2 algorithm

Quality ratings 0–5 after each session drive:
- **Interval growth** — successful recalls space out exponentially
- **Ease factor** — hard topics review more frequently
- **Confidence update** — confidence adjusts ±15% per session

## Running tests

```bash
python -m pytest tests/ -v
```
