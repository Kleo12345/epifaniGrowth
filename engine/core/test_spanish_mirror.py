"""The Spain mirror: own reel queue, own account keys, and a Spanish failure never blocks English."""
import json
import os

import journey_daemon as jd
from core import accounts, reels


def test_es_queue_is_separate_and_skips_christmas(tmp_path, monkeypatch):
    monkeypatch.setattr(reels, "STATE_PATH", tmp_path / "reels_state.json")
    for n in ("xmas_leader", "bottom_after_10", "manager_bounce"):
        reels.mark_posted(n)
    assert reels.next_reel().NAME == "promoted"
    assert reels.next_reel(es=True).NAME == "bottom_after_10"
    reels.mark_posted("bottom_after_10", es=True)
    assert reels.next_reel(es=True).NAME == "manager_bounce"
    assert reels.next_reel().NAME == "promoted"
    assert json.loads(reels.STATE_PATH.read_text())["posted_es"] == {"bottom_after_10": reels.date.today().isoformat()}


def test_keys_switch_per_account(monkeypatch):
    monkeypatch.setenv("TIKTOK_REFRESH_TOKEN", "en-token")
    monkeypatch.setenv("TIKTOK_REFRESH_TOKEN_ES", "es-token")
    assert accounts.env("TIKTOK_REFRESH_TOKEN") == "en-token"
    with accounts.use("es"):
        assert accounts.env("TIKTOK_REFRESH_TOKEN") == "es-token"
        assert accounts.key("TIKTOK_CLIENT_KEY") == "TIKTOK_CLIENT_KEY"   # app keys are shared
    assert accounts.env("TIKTOK_REFRESH_TOKEN") == "en-token"


def test_spanish_failure_keeps_english_post(tmp_path, monkeypatch):
    monkeypatch.setattr(jd, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(reels, "STATE_PATH", tmp_path / "reels_state.json")
    sent = []
    monkeypatch.setattr(jd.tg, "send_message", lambda t, **k: sent.append((t, k)))
    monkeypatch.setattr(jd, "configured_platforms", lambda: ["youtube"])
    calls = []

    def fake_publish(video, script, meta, todo, captions=None, log_as="{p}"):
        calls.append((accounts.current(), video, log_as))
        if accounts.current() == "es":
            return {p: {"ok": False, "url": None, "caption": "", "error": "boom"} for p in todo}
        return {p: {"ok": True, "url": "https://yt/en", "caption": "", "error": None} for p in todo}
    monkeypatch.setattr(jd, "publish", fake_publish)
    state = {"kind": "reel", "reel": "possession", "video_path": "en.mp4", "status": "approved",
             "reel_es": "bottom_after_10", "video_path_es": "es.mp4", "captions_es": {}}
    jd._publish(state)
    assert calls == [("en", "en.mp4", "{p}"), ("es", "es.mp4", "{p}_es")]
    assert state["posted"] == {"youtube": "https://yt/en"} and state["posted_es"] == {}
    assert reels.next_reel(es=True).NAME == "bottom_after_10"        # not marked: nothing went out
    assert "youtube (ES)" in sent[-1][0] and sent[-1][1].get("reply_markup")   # Retry offered
    # Retry posts only the Spanish one again
    calls.clear()
    jd._publish(state)
    assert calls == [("es", "es.mp4", "{p}_es")]


def test_no_spanish_build_without_spanish_accounts(monkeypatch):
    monkeypatch.setattr(jd, "configured_platforms", lambda: [])
    state = {}
    monkeypatch.setattr(jd, "_save_state", lambda s: None)
    jd._build_reel_es(state)
    assert state["video_path_es"] is None


def test_spanish_never_posts_to_english_x(monkeypatch):
    from core import social_publish as sp
    monkeypatch.setattr(sp.twitter_publisher, "is_configured", lambda: True)
    monkeypatch.delenv("SOCIAL_SKIP", raising=False)
    assert "x" in sp.configured_platforms()
    with accounts.use("es"):
        assert "x" not in sp.configured_platforms()


def test_report_keeps_spanish_apart(tmp_path, monkeypatch):
    from datetime import date, timedelta
    from core import analytics, daily_report as dr
    monkeypatch.setattr(analytics, "DB_PATH", tmp_path / "a.db")
    today = date.today().isoformat()
    yday = (date.today() - timedelta(days=1)).isoformat()
    analytics.log_social_post("youtube", "en1", "u", {"kind": "reel", "voiceover": "English one."})
    analytics.log_social_post("youtube_es", "es1", "u", {"kind": "reel", "voiceover": "Uno."})
    analytics.log_social_post("tiktok_es", None, None, {"kind": "reel"})
    analytics.save_post_metrics(yday, "youtube_es", "es1", {"views": 10})
    analytics.save_post_metrics(today, "youtube_es", "es1", {"views": 25})
    analytics.save_post_metrics(today, "youtube", "en1", {"views": 300})
    analytics.save_account_metrics(today, "youtube", 4)
    analytics.save_account_metrics(today, "youtube_es", 1)
    text = dr.digest(today)
    en, es = text.split("🇪🇸 SPANISH")
    assert "youtube: views 300" in en and "youtube_es" not in en and "- youtube: 4" in en
    assert "youtube_es: views 25 (+15)" in es and "- youtube_es: 1" in es
    assert "tiktok_es: draft not posted in the app yet" in es


def test_report_has_no_spanish_section_before_first_post(tmp_path, monkeypatch):
    from core import analytics, daily_report as dr
    monkeypatch.setattr(analytics, "DB_PATH", tmp_path / "a.db")
    analytics.log_social_post("youtube", "en1", "u", {"kind": "reel"})
    assert "SPANISH" not in dr.digest()
