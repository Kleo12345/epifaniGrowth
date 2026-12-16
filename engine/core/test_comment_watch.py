"""Checks for tools/comment_watch.py: silent first run, one alert per new comment, text for Instagram,
and an alert that failed to send comes again next time."""
from tools import comment_watch as cw


def _snap(tt=0, ig=0, yt=0):
    return {"posts": [
        {"platform": "tiktok", "id": "t1", "title": "Most common score?", "url": "https://tiktok/t1", "comments": tt},
        {"platform": "instagram", "id": "i1", "title": "Sure thing?", "url": "https://ig/i1", "comments": ig},
        {"platform": "youtube", "id": "y1", "title": "What wins NBA games?", "url": "https://yt/y1", "comments": yt},
    ]}


def test_comment_alerts(tmp_path, monkeypatch):
    monkeypatch.setattr(cw, "STATE", tmp_path / "state.json")
    ig = [{"id": "c1", "username": "old_fan", "text": "first!", "timestamp": "2026-12-14T10:00:00+0000"}]
    monkeypatch.setattr(cw, "_ig_comments", lambda mid: list(ig))
    monkeypatch.setattr(cw, "_yt_comments", lambda vid: (_ for _ in ()).throw(RuntimeError("403 insufficient scopes")))
    out = []

    # first run: only records what's there
    assert cw.check(_snap(tt=2, ig=1), send=out.append) == [] and out == []

    # nothing new: nothing sent
    assert cw.check(_snap(tt=2, ig=1), send=out.append) == []

    # a TikTok comment and an Instagram comment arrive
    ig.append({"id": "c2", "username": "luca", "text": "1-1 always", "timestamp": "2026-12-15T10:00:00+0000"})
    sent = cw.check(_snap(tt=3, ig=2), send=out.append)
    assert len(sent) == 2
    tik = next(m for m in sent if "TikTok" in m)
    assert "1 new (3 in all)" in tik and "https://tiktok/t1" in tik
    ins = next(m for m in sent if "Instagram" in m)
    assert "@luca: 1-1 always" in ins and "old_fan" not in ins

    # sending fails: the alert is kept for the next check
    def boom(msg):
        raise RuntimeError("telegram down")
    assert cw.check(_snap(tt=3, ig=2, yt=1), send=boom) == []
    again = cw.check(_snap(tt=3, ig=2, yt=1), send=out.append)
    assert len(again) == 1 and "YouTube" in again[0] and "1 new (1 in all)" in again[0]

    # a deleted comment then a new one: alert again
    cw.check(_snap(tt=2, ig=2, yt=1), send=out.append)
    assert len(cw.check(_snap(tt=3, ig=2, yt=1), send=out.append)) == 1


def test_youtube_text_after_new_login(tmp_path, monkeypatch):
    """Before the read permission: count only. After it: the text, but never the old comments we missed."""
    monkeypatch.setattr(cw, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(cw, "_ig_comments", lambda mid: [])
    monkeypatch.setattr(cw, "_yt_comments", lambda vid: (_ for _ in ()).throw(RuntimeError("403")))
    out = []
    cw.check(_snap(yt=2), send=out.append)                       # first run, no permission yet
    yt = [{"id": "a", "username": "old1", "text": "old", "timestamp": "2026-12-01"},
          {"id": "b", "username": "old2", "text": "older", "timestamp": "2026-12-02"},
          {"id": "c", "username": "marco", "text": "nba next?", "timestamp": "2026-12-16"}]
    monkeypatch.setattr(cw, "_yt_comments", lambda vid: list(yt))   # new login done
    sent = cw.check(_snap(yt=3), send=out.append)
    assert len(sent) == 1 and "@marco: nba next?" in sent[0] and "old1" not in sent[0]
