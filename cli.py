#!/usr/bin/env python3
"""
Adaptive Study Scheduler — CLI
Usage:
    python cli.py add         Add a topic
    python cli.py plan        Show upcoming study plan
    python cli.py stats       Show topic priorities and stats
    python cli.py done        Mark a session complete and update confidence
    python cli.py order       Show prerequisite-safe study order
    python cli.py reset       Clear all data
"""

import sys
import json
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core import (
    Topic, Schedule, JsonConfidenceTracker,
    save_topics, load_topics,
)

BAR = "─" * 56
GREEN  = "\033[32m"
YELLOW = "\033[33m"
CYAN   = "\033[36m"
BOLD   = "\033[1m"
RESET  = "\033[0m"
RED    = "\033[31m"


def color_confidence(c: float) -> str:
    bar_len = 20
    filled = round(c * bar_len)
    bar = "█" * filled + "░" * (bar_len - filled)
    col = GREEN if c >= 0.7 else YELLOW if c >= 0.4 else RED
    return f"{col}{bar}{RESET} {c:.0%}"


def ask(prompt: str, default: str = "") -> str:
    val = input(f"  {prompt}" + (f" [{default}]" if default else "") + ": ").strip()
    return val or default


def cmd_add():
    print(f"\n{BOLD}Add a new topic{RESET}")
    name = ask("Topic name")
    module = ask("Module / subject")
    conf_str = ask("Confidence 0–10", "5")
    confidence = max(0.0, min(1.0, float(conf_str) / 10))
    days_str = ask("Days until deadline", "14")
    deadline = date.today() + timedelta(days=int(days_str))
    prereqs_str = ask("Prerequisites (comma-separated, or blank)", "")
    prereqs = [p.strip() for p in prereqs_str.split(",") if p.strip()]

    topics = load_topics()
    topic = Topic(
        name=name,
        module=module,
        confidence=confidence,
        deadline=deadline,
        prerequisites=prereqs,
    )
    topics.append(topic)
    save_topics(topics)
    print(f"\n  {GREEN}✓{RESET} Added {BOLD}{name}{RESET} (id: {topic.id})")


def cmd_plan():
    topics = load_topics()
    if not topics:
        print("\n  No topics yet. Run: python cli.py add")
        return

    daily_str = ask("Daily study minutes", "120")
    session_str = ask("Session length minutes", "30")

    sched = Schedule(
        topics,
        daily_minutes=int(daily_str),
        session_length=int(session_str),
        days_ahead=7,
    )
    plans = sched.generate_plan()

    print(f"\n{BOLD}  7-Day Study Plan{RESET}\n  {BAR}")
    for day in plans:
        label = "Today" if day.date == date.today() else day.date.strftime("%A %d %b")
        print(f"\n  {CYAN}{BOLD}{label}{RESET}  ({day.total_minutes} min)")
        if not day.sessions:
            print(f"    {YELLOW}Rest day — no sessions scheduled{RESET}")
        for s in day.sessions:
            print(f"    • {s.topic_name}  [{s.module}]  {s.duration_minutes}min  conf: {s.confidence_before:.0%}")
    print(f"\n  {BAR}")


def cmd_stats():
    topics = load_topics()
    if not topics:
        print("\n  No topics yet.")
        return

    sched = Schedule(topics)
    stats = sched.topic_stats()

    print(f"\n{BOLD}  Topic Priority Board{RESET}\n  {BAR}")
    for s in stats:
        print(f"\n  {BOLD}{s['name']}{RESET}  [{s['module']}]  id:{s['id']}")
        print(f"    Confidence  : {color_confidence(s['confidence'])}")
        print(f"    Priority    : {s['priority_score']:.4f}")
        print(f"    Deadline in : {s['days_until_deadline']} days")
        print(f"    Next review : {s['next_review']}")
        print(f"    Repetitions : {s['repetitions']}")
    print(f"\n  {BAR}")


def cmd_done():
    topics = load_topics()
    if not topics:
        print("\n  No topics yet.")
        return

    print(f"\n{BOLD}  Mark session complete{RESET}")
    print("  Topics:")
    for t in topics:
        print(f"    {t.id}  {t.name}  [{t.module}]  conf: {t.confidence:.0%}")

    topic_id = ask("Topic id")
    new_conf_str = ask("New confidence 0–10")
    new_confidence = max(0.0, min(1.0, float(new_conf_str) / 10))

    tracker = JsonConfidenceTracker()
    sched = Schedule(topics)
    updated = sched.mark_session_complete(topic_id, new_confidence, tracker)
    save_topics(list(sched.topics.values()))

    print(f"\n  {GREEN}✓{RESET} Updated {BOLD}{updated.name}{RESET}")
    print(f"    Confidence  : {color_confidence(updated.confidence)}")
    print(f"    Next review : {updated.next_review}  (in {updated.interval_days} days)")


def cmd_order():
    topics = load_topics()
    if not topics:
        print("\n  No topics yet.")
        return
    sched = Schedule(topics)
    order = sched.get_topic_order()
    print(f"\n{BOLD}  Prerequisite-Safe Study Order{RESET}\n  {BAR}")
    for i, name in enumerate(order, 1):
        print(f"  {i:>2}. {name}")
    print()


def cmd_reset():
    confirm = ask("Type YES to delete all data")
    if confirm == "YES":
        from core.persistence import DATA_DIR
        import shutil
        shutil.rmtree(DATA_DIR, ignore_errors=True)
        print(f"\n  {GREEN}✓{RESET} Data cleared.")
    else:
        print("  Cancelled.")


COMMANDS = {
    "add": cmd_add,
    "plan": cmd_plan,
    "stats": cmd_stats,
    "done": cmd_done,
    "order": cmd_order,
    "reset": cmd_reset,
}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in COMMANDS:
        print(__doc__)
        sys.exit(0)
    COMMANDS[cmd]()
