"""
"Myth or Data" reels: short animated videos that check a belief football fans hold against
Epifani's own match data. Used by journey_daemon.py when CONTENT_MODE=reels.

Each reel is a module with NAME, TITLE and build() -> {name, title, video_path, captions, facts}.
QUEUE is the posting order; reels_state.json remembers which ones have gone out.

reels_state.json: {"posted": {name: "YYYY-MM-DD"}}
"""
import json
from datetime import date
from pathlib import Path

from core.reels import xmas_leader

QUEUE = [xmas_leader]   # add new reel modules here, in the order they should be posted

STATE_PATH = Path(__file__).resolve().parents[2] / "assets" / "output" / "reels_state.json"


def _state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"posted": {}}


def next_reel(name: str | None = None):
    """The module to build: `name` if given (a Regenerate keeps the same reel), else the first
    reel in QUEUE not posted yet. None when the queue is used up."""
    if name:
        return next((m for m in QUEUE if m.NAME == name), None)
    posted = _state()["posted"]
    return next((m for m in QUEUE if m.NAME not in posted), None)


def mark_posted(name: str) -> None:
    s = _state()
    s["posted"][name] = date.today().isoformat()
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(s, indent=1))


def left() -> int:
    posted = _state()["posted"]
    return sum(1 for m in QUEUE if m.NAME not in posted)
