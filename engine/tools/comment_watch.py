#!/usr/bin/env python3
"""
Telegram alert when someone comments on one of our posts.

Runs in the journey daemon's 30-minute social job, on the snapshot that job already collects
(tools/push_social.snapshot), so it costs no extra calls except fetching the new comments themselves.

  Instagram  the comment itself: who wrote it and what (Graph API /{media}/comments, replies included)
  YouTube    the comment itself (commentThreads, replies included) once the login has the youtube.force-ssl
             permission (get_youtube_tokens.py asks for it); before that, the count and a link
  TikTok     the count only: TikTok's API gives no comment text to apps like ours

The first run only records what is already there, so old comments don't arrive as a flood.
State: assets/output/comment_watch.json  {"counts": {"platform:post_id": n}, "seen": [comment ids]}
(older files call the list "ig_seen"; it is read and rewritten as "seen")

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
from publishers import youtube_publisher

STATE = ENG / "assets" / "output" / "comment_watch.json"
NAMES = {"instagram": "Instagram", "youtube": "YouTube", "tiktok": "TikTok"}
WHY_NO_TEXT = {"youtube": "Open it to read and reply:",     # used only if reading YouTube comments fails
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


def _yt_comments(video_id: str) -> list[dict]:
    """Every comment and reply on one YouTube video, in the Instagram shape, oldest first.
    Needs the youtube.force-ssl permission; without it YouTube answers 403 and this raises."""
    h = {"Authorization": f"Bearer {youtube_publisher._get_access_token()}"}
    out, token = [], None

    def row(c):
        sn = c["snippet"]
        return {"id": c["id"], "username": sn.get("authorDisplayName", "?").lstrip("@"),
                "text": sn.get("textDisplay", ""), "timestamp": sn.get("publishedAt", "")}
    while True:
        d = requests.get("https://www.googleapis.com/youtube/v3/commentThreads", headers=h, timeout=20,
                         params={"part": "snippet,replies", "videoId": video_id, "maxResults": 100,
                                 "textFormat": "plainText", **({"pageToken": token} if token else {})}).json()
        if "error" in d:
            raise RuntimeError(d["error"].get("message", d["error"]))
        for t in d.get("items", []):
            out.append(row(t["snippet"]["topLevelComment"]))
            out += [row(r) for r in t.get("replies", {}).get("comments", [])]
        token = d.get("nextPageToken")
        if not token:
            break
    return sorted(out, key=lambda c: c.get("timestamp", ""))


def _fetch(platform: str, post_id: str) -> list[dict] | None:
    """The post's comments, or None when the platform gives no text (TikTok) or the call failed."""
    f = {"instagram": _ig_comments, "youtube": _yt_comments}.get(platform)   # looked up now, so tests can swap them
    if f is None:
        return None
    try:
        return f(post_id)
    except Exception as e:
        print(f"  ⚠ {platform} comments for {post_id}: {e}")
        return None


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
    state = state or {"counts": {}, "seen": []}
    counts = state["counts"]
    seen = set(state.pop("ig_seen", [])) | set(state.get("seen", []))
    sent = []
    for post in snap.get("posts", []):
        p, key = post["platform"], f"{post['platform']}:{post['id']}"
        n = post.get("comments") or 0
        old = counts.get(key, n if first else 0)
        if first:
            counts[key] = n
            if n:                          # remember what's there, say nothing
                seen.update(c["id"] for c in _fetch(p, post["id"]) or [])
            continue
        if n <= old:
            counts[key] = n if n < old else old    # deleted comments lower the bar again
            continue
        # newest unseen ones, at most as many as the count rose (older comments we never recorded,
        # e.g. YouTube ones from before the read permission, are not news)
        fresh = [c for c in _fetch(p, post["id"]) or [] if c["id"] not in seen][-(n - old):]
        msg = _message(post, n - old, fresh)
        try:
            send(msg)
        except Exception as e:      # keep the old count, so the alert comes again next time
            print(f"  ⚠ comment alert not sent: {e}")
            continue
        sent.append(msg)
        seen.update(c["id"] for c in fresh)
        counts[key] = n
    state["seen"] = sorted(seen)
    _save(state)
    return sent


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ENG / ".env")
    from tools.push_social import snapshot
    out = check(snapshot())
    print(f"{len(out)} alert(s) sent" if out else "no new comments (or first run: counts recorded)")
