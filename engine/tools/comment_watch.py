#!/usr/bin/env python3
"""
Telegram alert when someone comments on one of our posts.

Runs in the journey daemon's 30-minute social job, on the snapshot that job already collects
(tools/push_social.snapshot), so it costs no extra calls except fetching the new comments themselves.

  Instagram  the comment itself: who wrote it and what (Graph API /{media}/comments, replies included)
  YouTube    the count only: our login may upload but not read comments, so the alert links the video
  TikTok     the count only: TikTok's API gives no comment text to apps like ours

The first run only records what is already there, so old comments don't arrive as a flood.
State: assets/output/comment_watch.json  {"counts": {"platform:post_id": n}, "ig_seen": [comment ids]}

Run by hand (from engine/):  python -m tools.comment_watch     # check now and alert
"""
import json
import os
import sys
from pathlib import Path

import requests

ENG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENG))

from core import telegram_bot as tg
from publishers import upload_post_publisher as ig_tiktok

STATE = ENG / "assets" / "output" / "comment_watch.json"
NAMES = {"instagram": "Instagram", "youtube": "YouTube", "tiktok": "TikTok"}
WHY_NO_TEXT = {"youtube": "Open it to read and reply:",
               "tiktok": "TikTok doesn't share the text. Open it to read and reply:"}


def _load() -> dict | None:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return None


def _save(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    tmp.replace(STATE)


def _ig_comments(media_id: str) -> list[dict]:
    """Every comment and reply on one Instagram post: [{id, username, text, timestamp}] oldest first."""
    tok = os.environ["INSTAGRAM_ACCESS_TOKEN"]
    out, url = [], f"{ig_tiktok.IG_GRAPH}/{media_id}/comments"
    params = {"fields": "id,text,username,timestamp,replies{id,text,username,timestamp}", "limit": 50,
              "access_token": tok}
    while url:
        d = requests.get(url, params=params, timeout=20).json()
        if "error" in d:
            raise RuntimeError(d["error"].get("message", d["error"]))
        for c in d.get("data", []):
            out.append(c)
            out += c.get("replies", {}).get("data", [])
        url, params = d.get("paging", {}).get("next"), None   # `next` already carries the params
    return sorted(out, key=lambda c: c.get("timestamp", ""))


def _message(post: dict, new: int, comments: list[dict]) -> str:
    p = post["platform"]
    head = f"💬 New comment{'s' if new > 1 else ''} on {NAMES.get(p, p)}"
    title = f"“{post['title']}”" if post.get("title") else ""
    if comments:
        body = "\n".join(f"@{c.get('username', '?')}: {c.get('text', '')}" for c in comments[-10:])
        return f"{head}\n{title}\n\n{body}\n\n{post.get('url') or ''}".strip()
    total = post.get("comments") or 0
    return (f"{head}\n{title}\n\n{new} new ({total} in all). {WHY_NO_TEXT.get(p, 'Open it:')}\n"
            f"{post.get('url') or ''}").strip()


def check(snap: dict, send=tg.send_message) -> list[str]:
    """Alert on comments that arrived since the last check. Returns the messages sent."""
    state = _load()
    first = state is None
    state = state or {"counts": {}, "ig_seen": []}
    counts, seen = state["counts"], set(state["ig_seen"])
    sent = []
    for post in snap.get("posts", []):
        p, key = post["platform"], f"{post['platform']}:{post['id']}"
        n = post.get("comments") or 0
        old = counts.get(key, n if first else 0)
        if first:
            counts[key] = n
            if p == "instagram" and n:     # remember what's there, say nothing
                try:
                    seen.update(c["id"] for c in _ig_comments(post["id"]))
                except Exception as e:
                    print(f"  ⚠ instagram comments for {post['id']}: {e}")
            continue
        if n <= old:
            counts[key] = n if n < old else old    # deleted comments lower the bar again
            continue
        fresh = []
        if p == "instagram":
            try:
                fresh = [c for c in _ig_comments(post["id"]) if c["id"] not in seen]
            except Exception as e:
                print(f"  ⚠ instagram comments for {post['id']}: {e}")
        msg = _message(post, n - old, fresh)
        try:
            send(msg)
        except Exception as e:      # keep the old count, so the alert comes again next time
            print(f"  ⚠ comment alert not sent: {e}")
            continue
        sent.append(msg)
        seen.update(c["id"] for c in fresh)
        counts[key] = n
    state["ig_seen"] = sorted(seen)
    _save(state)
    return sent


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ENG / ".env")
    from tools.push_social import snapshot
    out = check(snapshot())
    print(f"{len(out)} alert(s) sent" if out else "no new comments (or first run: counts recorded)")
