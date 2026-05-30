import json
from pathlib import Path
from datetime import date
from .models import Topic, Session


DATA_DIR = Path.home() / ".study_scheduler"


def _ensure_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def save_topics(topics: list[Topic], path: Path | None = None) -> None:
    p = path or _ensure_dir() / "topics.json"
    p.write_text(json.dumps([t.to_dict() for t in topics], indent=2))


def load_topics(path: Path | None = None) -> list[Topic]:
    p = path or _ensure_dir() / "topics.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    return [Topic.from_dict(d) for d in data]


def save_sessions(sessions: list[Session], path: Path | None = None) -> None:
    p = path or _ensure_dir() / "sessions.json"
    p.write_text(json.dumps([s.to_dict() for s in sessions], indent=2))


def load_sessions(path: Path | None = None) -> list[Session]:
    p = path or _ensure_dir() / "sessions.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    return [Session.from_dict(d) for d in data]


class JsonConfidenceTracker:
    def __init__(self, path: Path | None = None):
        self._path = path or _ensure_dir() / "sessions.json"
        self._sessions = load_sessions(self._path)

    def record(self, session: Session, new_confidence: float) -> None:
        session.confidence_after = new_confidence
        session.completed = True
        self._sessions.append(session)
        save_sessions(self._sessions, self._path)

    def get_sessions(self, topic_id: str) -> list[Session]:
        return [s for s in self._sessions if s.topic_id == topic_id]
