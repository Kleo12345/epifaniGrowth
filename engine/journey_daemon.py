#!/usr/bin/env python3
"""
Telegram-driven Founder's Journey daemon — fully automated against the Plan A+
content calendar (core/content_calendar.py, 44 days).

Every day at 08:50 Europe/Athens the daemon looks up today's calendar day
(core.script_generator.project_day), generates that day's video straight from
the calendar's topic/hook/family — no prompt, no waiting on a reply — and
sends it to Telegram with Approve/Regenerate buttons. If the PC was off or
asleep through that slot, it catches up and generates today's video as soon
as the daemon next starts, instead of silently waiting for tomorrow's slot.
Send any text before
tapping Regenerate and it's used as a rewrite note for the next take; tap
Regenerate with no text and it just takes another pass at the same topic.
Approve posts the video to every connected platform (core/social_publish.py:
Instagram, TikTok inbox draft, YouTube Shorts, X) and reports the links; any
platform that fails gets a "Retry failed platforms" button. Every night at
22:30 a growth report (core/daily_report.py — metrics + Claude's analysis) is
sent to the same chat. Once day 45 arrives (the calendar is
exhausted) it falls back to asking what you built, same as before.

Run with:
  conda activate epifani-growth
  python journey_daemon.py
Or install as a systemd --user unit — see epifani-journey.service.

Crash recovery: if generation dies (e.g. the PC woke with no network yet), the
day goes back to "idle" and a 15-minute retry job picks it up again — up to
MAX_CRASH_RETRIES times, then it parks in "error" with a Regenerate button so a
persistent fault can't burn ElevenLabs credits all day. A restart that finds a
stale "generating" state treats it the same way.
"""
import json
import os
import re
import sys
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import telegram_bot as tg
from core.daily_report import daily_report, retry_pending_analysis
from core.social_publish import _instagram_permalink, configured_platforms, publish
from core.content_calendar import calendar_entry
from core.prediction_fetcher import fetch_picks, fetch_performance, fetch_recent_winners
from core.script_generator import (
    CONTENT_FRAME_BY_FAM,
    ScriptQualityError,
    generate_journey_script,
    generate_track_record_script,
    hook_style_for_calendar,
    platform_captions,
    project_day,
)
from core import accounts, analytics, reels, series, slides, won_tickets
from core.reels import lang
from core.video_builder import build_journey_video, stop_mpt
from publishers.upload_post_publisher import (post_instagram_carousel, post_instagram_story,
                                              refresh_instagram_token)
from tools import comment_watch
from tools.push_social import push as push_social, snapshot as social_snapshot

TIMEZONE = "Europe/Athens"
PROMPT_HOUR, PROMPT_MINUTE = 8, 50
REPORT_HOUR, REPORT_MINUTE = 22, 30
# CONTENT_MODE=series: the daily video is an episode of the voting serial (core/series.py) instead
# of the calendar's founder video. SLIDES=on adds the 17:30 slideshow (core/slides.py).
SERIES_MODE = os.getenv("CONTENT_MODE", "journey").strip().lower() == "series"
# CONTENT_MODE=reels: the daily video is the next "Myth or Data" reel (core/reels), built from the
# match database with its own soundtrack; Approve posts it to every connected platform.
REELS_MODE = os.getenv("CONTENT_MODE", "journey").strip().lower() == "reels"
SLIDES_ON = os.getenv("SLIDES", "off").strip().lower() == "on"
SLIDES_HOUR, SLIDES_MINUTE = 17, 30   # the day's slideshow, sent for approval (video goes out in the morning)
TICKETS_HOUR, TICKETS_MINUTE = 8, 0  # after the epifani server grades last night's matches (~07:15 Athens)

STATE_PATH = Path(__file__).resolve().parent / "assets" / "output" / "journey_state.json"
OFFSET_PATH = Path(__file__).resolve().parent / "assets" / "output" / "telegram_offset.txt"
# tickets_state.json: {day, paths, posted, disclaimer_month} — see job_won_tickets
TICKETS_STATE_PATH = Path(__file__).resolve().parent / "assets" / "output" / "tickets_state.json"
# slides_state.json: {date, status, topic, title, paths, caption, url, next_topic} — see job_slides
# status: awaiting_approval | posting | posted | error; next_topic indexes slides.TOPICS
SLIDES_STATE_PATH = Path(__file__).resolve().parent / "assets" / "output" / "slides_state.json"


# ── State ──────────────────────────────────────────────────────────
# journey_state.json: {date, status, milestone, feedback, video_path,
#                       video_message_id, attempts, calendar_day, fam, hook, kind,
#                       script: {day, milestone, voiceover, caption, hashtags},
#                       posted: {platform: url|None}}
# status: idle | awaiting_milestone | generating | awaiting_approval | error | approved
# kind: "journey" (calendar topic / freeform milestone) | "record" (weekly track-record
#       check-in, built from real performance data instead of a topic)

def _load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {}


def _save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2))


def _fresh_state_for_today() -> dict:
    return {
        "date": date.today().isoformat(),
        "status": "idle",
        "milestone": None,
        "feedback": None,
        "video_path": None,
        "video_message_id": None,
        "attempts": 0,
        "calendar_day": None,
        "fam": None,
        "hook": None,
        "kind": None,
    }


def _today_state() -> dict:
    state = _load_state()
    if state.get("date") != date.today().isoformat():
        state = _fresh_state_for_today()
        _save_state(state)
    return state


def _own_chat_id() -> str:
    return tg.own_chat_id()


# ── Pipeline ───────────────────────────────────────────────────────


def _report_quality_failure(state: dict, e: ScriptQualityError) -> None:
    state["status"] = "error"
    state["attempts"] += 1
    _save_state(state)
    tg.send_message(
        f"✗ Script never cleared the quality gate in {MAX_GATE_ATTEMPTS} fresh takes "
        f"(last avg {e.scores['avg']}). Tap Regenerate to try again, or send a note first.",
        reply_markup=tg.RETRY_KEYBOARD,
    )


MAX_GATE_ATTEMPTS = 6


def _until_gate_clears(generate):
    """Fresh takes until one clears the critic gate, so a near-miss (e.g. the
    condense pass knocking a floor axis) doesn't need a manual Regenerate.
    ponytail: capped at MAX_GATE_ATTEMPTS to bound Gemini spend on a topic that
    can never pass; only then is the founder asked."""
    for attempt in range(1, MAX_GATE_ATTEMPTS + 1):
        try:
            return generate()
        except ScriptQualityError as e:
            print(f"  ↻ Gate miss {attempt}/{MAX_GATE_ATTEMPTS} (avg {e.scores['avg']}) — fresh take")
            if attempt == MAX_GATE_ATTEMPTS:
                raise


MAX_CRASH_RETRIES = 3


def _recover_from_crash(state: dict, err: object) -> None:
    """Generation died mid-way: back to idle so the 15-min retry job tries again,
    or park in error after MAX_CRASH_RETRIES so a persistent fault stops retrying."""
    state["crashes"] = state.get("crashes", 0) + 1
    gave_up = state["crashes"] >= MAX_CRASH_RETRIES
    state["status"] = "error" if gave_up else "idle"
    _save_state(state)
    print(f"  ⚠ generation crashed ({err}) — "
          + ("giving up, waiting for Regenerate" if gave_up else "will retry in ≤15 min"))
    if gave_up:
        try:
            tg.send_message(f"✗ Today's video failed {state['crashes']} times ({err}). "
                            "Tap Regenerate to try again.", reply_markup=tg.RETRY_KEYBOARD)
        except Exception:
            pass  # still offline — the state is saved, Regenerate works once it's back


def _generate_and_send(state: dict) -> None:
    try:
        _build_and_send(state)
    except Exception as e:
        _recover_from_crash(state, e)


def _build_series_episode(state: dict) -> None:
    """Series mode: write the next episode (yesterday's vote decides it), build it, send for approval."""
    tg.send_message("⚙️ Writing today's episode, hang tight...")
    try:
        ep = series.write_episode(state.get("feedback") or "")
    except series.EpisodeQualityError as e:
        state["status"] = "error"
        state["attempts"] += 1
        _save_state(state)
        tg.send_message(f"✗ {e}", reply_markup=tg.RETRY_KEYBOARD)
        return
    video = series.build_video(ep)
    caps = series.captions(ep)
    first = next(iter(caps.values()))
    state.update(video_path=str(video), captions=caps, feedback=None, status="awaiting_approval",
                 attempts=state["attempts"] + 1,
                 script={"day": ep["episode"], "milestone": state["milestone"],
                         "voiceover": " ".join(series.narration(ep)),
                         "caption": first["caption"], "hashtags": first["hashtags"]})
    _save_state(state)
    votes = ep["votes"]
    vote = "" if not votes else (
        f"\nYesterday's vote: {ep['prev_choice']['a']['key']} {votes['a']} - {votes['b']} {ep['prev_choice']['b']['key']}"
        + ("" if votes["voted"] else " (no winner: the model chose)"))
    tg.send_message(_caption_preview(caps))
    msg = tg.send_video(str(video), reply_markup=tg.APPROVE_KEYBOARD,
                        caption=f"{series.TITLE} day {ep['episode']} - attempt {state['attempts']}{vote}\n"
                                f"Today's choice: {ep['choice']['a']['key']} or {ep['choice']['b']['key']}")
    state["video_message_id"] = msg["message_id"]
    _save_state(state)


def _build_reel(state: dict) -> None:
    """Reels mode: build the day's data reel (same reel on Regenerate) and send it for approval."""
    mod = reels.next_reel(state.get("reel"))
    if mod is None:
        state["status"] = "error"
        _save_state(state)
        tg.send_message("✗ No reel left to build: add a new one to core/reels/QUEUE.")
        return
    tg.send_message(f"⚙️ Building today's reel: {mod.TITLE}")
    res = mod.build()
    state.update(reel=res["name"], video_path=res["video_path"], captions=res["captions"], feedback=None,
                 status="awaiting_approval", attempts=state["attempts"] + 1,
                 script={"day": 0, "milestone": res["title"], "voiceover": "",
                         "caption": res["captions"]["instagram"]["caption"],
                         "hashtags": res["captions"]["instagram"]["hashtags"]})
    _save_state(state)
    tg.send_message(_caption_preview(res["captions"]))
    _build_reel_es(state)   # before the Approve video, so one tap posts both
    msg = tg.send_video(res["video_path"], reply_markup=tg.APPROVE_KEYBOARD,
                        caption=f"Reel: {res['title']} ({reels.left() - 1} more in the queue after this)")
    state["video_message_id"] = msg["message_id"]
    _save_state(state)


def _es_platforms() -> list[str]:
    with accounts.use("es"):
        return configured_platforms()


def _build_reel_es(state: dict) -> None:
    """Spain mirror: build the next Spanish reel (own queue, see core/reels) when a Spanish
    account is connected. Approve on the English video posts this one too. Never raises:
    a Spanish failure must not cost the English post."""
    state.update(reel_es=None, video_path_es=None, captions_es=None, posted_es={})
    if not _es_platforms():
        return
    try:
        mod = reels.next_reel(es=True)
        if mod is None:
            tg.send_message("🇪🇸 No Spanish reel left in the queue.")
            return
        with lang.use("es"):
            res = mod.build()
        state.update(reel_es=res["name"], video_path_es=res["video_path"], captions_es=res["captions"])
        _save_state(state)
        tg.send_video(res["video_path"], caption=f"🇪🇸 Spanish: {res['title']} — Approve below posts it "
                                                 f"to {', '.join(_es_platforms())} as well")
    except Exception as e:
        print(f"  ⚠ Spanish reel failed: {e}")
        state.update(reel_es=None, video_path_es=None, captions_es=None)
        tg.send_message(f"🇪🇸 Spanish reel failed, English is unaffected: {str(e)[:200]}")


def _build_and_send(state: dict) -> None:
    state["status"] = "generating"
    _save_state(state)
    if state.get("kind") == "series":
        _build_series_episode(state)
        return
    if state.get("kind") == "reel":
        _build_reel(state)
        return

    feedback = state.get("feedback")
    hook_style = hook_style_for_calendar(state.get("hook"))
    tg.send_message("⚙️ Generating today's video, hang tight...")

    if state.get("kind") == "record":
        try:
            perf = fetch_performance()
            winners = fetch_recent_winners()
        except Exception as e:
            perf, winners = None, []
            print(f"  ⚠ fetch_performance/fetch_recent_winners failed: {e}")
        try:
            # Record days speak their calendar note too (the follow reason). The note is read
            # from the calendar by day, so a Regenerate on a later boot still finds it. Record
            # numbers still come only from the live stats inside generate_track_record_script.
            record_note = (calendar_entry(state.get("calendar_day") or 0) or {}).get("note")
            script = _until_gate_clears(lambda: generate_track_record_script(
                perf, winners, hook_style=hook_style, revision_note=feedback or "",
                calendar_note=record_note,
            ))
        except ValueError as e:
            state["status"] = "error"
            state["attempts"] += 1
            _save_state(state)
            tg.send_message(f"✗ No performance data available for today's record check-in: {e}",
                             reply_markup=tg.RETRY_KEYBOARD)
            return
        except ScriptQualityError as e:
            _report_quality_failure(state, e)
            return
        picks = []
    else:
        milestone = state["milestone"]
        # Normal journey days speak the viewer question of their calendar note too.
        journey_note = (calendar_entry(state.get("calendar_day") or 0) or {}).get("note")
        if feedback:
            milestone = f"{milestone}\n\n(Revision note for this take: {feedback})"
        try:
            picks = fetch_picks(exclude_corners=True, top=3)
        except Exception as e:
            picks = []
            print(f"  ⚠ fetch_picks failed: {e}")
        try:
            script = _until_gate_clears(lambda: generate_journey_script(
                picks, milestone=milestone, hook_style=hook_style,
                content_frame=CONTENT_FRAME_BY_FAM.get(state.get("fam")),
                target_secs=state.get("secs") or 35,
                calendar_note=journey_note,
            ))
        except ScriptQualityError as e:
            _report_quality_failure(state, e)
            return

    result = build_journey_video(picks, script=script, fam=state.get("fam"))
    if not result.get("video_path"):
        state["status"] = "error"
        state["attempts"] += 1
        _save_state(state)
        tg.send_message(f"✗ Video build failed: {result.get('error')}", reply_markup=tg.RETRY_KEYBOARD)
        return

    state["video_path"] = str(result["video_path"])
    state["script"] = {k: getattr(script, k, "") for k in
                       ("day", "milestone", "voiceover", "caption", "hashtags")}
    state["captions"] = platform_captions(script)
    state["feedback"] = None
    state["attempts"] += 1
    state["status"] = "awaiting_approval"
    _save_state(state)

    caption = f"Day {script.day} — attempt {state['attempts']}\n\n{script.caption}"
    tg.send_message(_caption_preview(state["captions"]))
    msg = tg.send_video(result["video_path"], caption=caption, reply_markup=tg.APPROVE_KEYBOARD)
    state["video_message_id"] = msg["message_id"]
    _save_state(state)


def _caption_preview(captions: dict) -> str:
    """What Approve will post, per connected platform — reviewed before it goes live."""
    lines = ["📝 Captions that will be posted on Approve:"]
    for p in configured_platforms():
        c = captions.get(p) or {}
        lines.append(f"\n— {p.upper()} —\n{c.get('caption', '')}\n{c.get('hashtags', '')}")
    return "\n".join(lines)


def job_generate_daily() -> None:
    """08:50 Athens — auto-generate today's calendar-day video, no prompt needed.

    Falls back to asking for a freeform milestone once Plan A+ (44 days) runs out.
    """
    state = _today_state()
    if state["status"] != "idle":
        return
    if SERIES_MODE:
        state.update(kind="series", fam=None, hook=None,
                     milestone=f"{series.TITLE} day {series.load_state()['episode'] + 1}")
        _save_state(state)
        _generate_and_send(state)
        return
    if REELS_MODE:
        mod = reels.next_reel()
        if mod is None:
            state["status"] = "error"
            _save_state(state)
            tg.send_message("📭 No new reel in the queue today: add one to core/reels/QUEUE.")
            return
        state.update(kind="reel", reel=mod.NAME, fam=None, hook=None, milestone=mod.TITLE)
        _save_state(state)
        _generate_and_send(state)
        return
    day = project_day()
    entry = calendar_entry(day)
    if entry is None:
        state["status"] = "awaiting_milestone"
        _save_state(state)
        tg.send_message(
            f"☀️ Day {day} — Plan A+ calendar (44 days) is done. What did you build/work "
            f"on today? Reply here to generate the video, freeform."
        )
        return

    milestone = entry["topic"]
    if entry.get("note"):
        milestone = f"{milestone} ({entry['note']})"

    state["calendar_day"] = day
    state["fam"] = entry["fam"]
    state["hook"] = entry["hook"]
    state["kind"] = entry["kind"]
    state["secs"] = entry.get("secs")
    state["milestone"] = milestone
    _save_state(state)
    _generate_and_send(state)


def _catch_up_if_missed() -> None:
    """Run on every startup: a cron trigger only fires while the process is
    alive, so if the PC was off/asleep through today's 08:50 slot, the
    schedule doesn't catch up on its own — it just waits for tomorrow. This
    generates today's video immediately instead, the same job the cron would
    have run, if that slot has already passed and nothing's been generated yet."""
    now = datetime.now(ZoneInfo(TIMEZONE))
    scheduled = now.replace(hour=PROMPT_HOUR, minute=PROMPT_MINUTE, second=0, microsecond=0)
    if now < scheduled:
        return  # today's slot hasn't arrived yet — the normal cron will fire it
    state = _today_state()
    if state["status"] != "idle":
        return  # already generated (or in progress/awaiting input) today
    print(f"  ⏰ Today's {PROMPT_HOUR:02d}:{PROMPT_MINUTE:02d} {TIMEZONE} video isn't made yet "
          f"(missed slot or earlier crash) — catching up now.")
    job_generate_daily()


# ── Posting + nightly report ───────────────────────────────────────

def _publish(state: dict) -> None:
    """Post the approved video to every connected platform not already posted to, then the
    Spanish version to the Spanish accounts."""
    failed = _publish_en(state)
    failed += _publish_es(state)
    if failed:
        tg.send_message("Some platforms failed: " + ", ".join(failed), reply_markup=tg.RETRY_POST_KEYBOARD)


def _publish_es(state: dict) -> list[str]:
    if not state.get("video_path_es"):
        return []
    posted = state.setdefault("posted_es", {})
    try:
        with accounts.use("es"):
            todo = [p for p in configured_platforms() if p not in posted]
            if not todo:
                return []
            tg.send_message(f"🇪🇸 Posting the Spanish reel to {', '.join(todo)}...")
            results = publish(state["video_path_es"], {"milestone": state["reel_es"]},
                              {"kind": "reel"}, todo, captions=state["captions_es"], log_as="{p}_es")
    except Exception as e:
        tg.send_message(f"🇪🇸 ✗ Spanish posting failed: {str(e)[:200]}")
        return ["spanish"]
    lines, failed = [], []
    for p, r in results.items():
        if r["ok"]:
            posted[p] = r["url"]
            lines.append(f"🇪🇸 ✅ {p}: " + ("draft is in the Epifani_ESP TikTok inbox — switch to that account, "
                                           f"paste this caption, tap Post.\n{r['caption']}" if p == "tiktok"
                                           else r["url"] or "posted"))
        else:
            failed.append(f"{p} (ES)")
            lines.append(f"🇪🇸 ✗ {p}: {r['error']}")
    if posted:
        reels.mark_posted(state["reel_es"], es=True)
    _save_state(state)
    tg.send_message("\n\n".join(lines))
    return failed


def _publish_en(state: dict) -> list[str]:
    posted = state.setdefault("posted", {})
    todo = [p for p in configured_platforms() if p not in posted]
    if not todo:
        if not state.get("video_path_es"):
            tg.send_message(f"✅ Approved — {state['video_path']}\n"
                            + ("Already posted everywhere." if posted else
                               "No social accounts connected yet — post it yourself."))
        return []
    tg.send_message(f"📤 Posting to {', '.join(todo)}...")
    meta = {k: state.get(k) for k in ("kind", "fam", "hook")}
    results = publish(state["video_path"], state.get("script") or {}, meta, todo,
                      captions=state.get("captions"))

    lines, failed = [], []
    for p, r in results.items():
        if r["ok"]:
            posted[p] = r["url"]
            if p == "tiktok":
                lines.append(f"✅ tiktok: draft is in your TikTok inbox — open the app NOW, "
                             f"paste this caption, tap Post. Never post two days' drafts "
                             f"back to back: TikTok throttles reach on batched posts.\n{r['caption']}")
            else:
                lines.append(f"✅ {p}: {r['url'] or 'posted'}")
        else:
            failed.append(p)
            lines.append(f"✗ {p}: {r['error']}")
    if state.get("kind") == "reel" and state.get("reel") and posted:
        reels.mark_posted(state["reel"])   # out on at least one platform: tomorrow builds the next reel
    _save_state(state)
    tg.send_message("\n\n".join(lines))
    return failed


def job_nightly_report() -> None:
    """22:30 Athens — keep the Instagram token alive, then send the growth report."""
    if os.getenv("INSTAGRAM_ACCESS_TOKEN"):
        try:
            refresh_instagram_token()
        except Exception as e:
            tg.send_message(f"⚠️ Instagram token refresh failed ({e}). If it has expired, "
                            "generate a new one in the Meta developer dashboard and put it in "
                            "INSTAGRAM_ACCESS_TOKEN in engine/.env.")
    if os.getenv("INSTAGRAM_ACCESS_TOKEN_ES"):
        try:
            with accounts.use("es"):
                refresh_instagram_token()
        except Exception as e:
            tg.send_message(f"⚠️ Spanish Instagram token refresh failed ({e}).")
    try:
        tg.send_message(daily_report())
    except Exception as e:
        print(f"  ⚠ nightly report failed: {e}")
        tg.send_message(f"⚠️ Tonight's growth report failed: {e}")


def _tickets_state() -> dict:
    return json.loads(TICKETS_STATE_PATH.read_text()) if TICKETS_STATE_PATH.exists() else {}


def job_won_tickets() -> None:
    """08:00 Athens — yesterday's top-5 winning public picks as Story tickets, posted straight away.
    The first batch of each month opens with the highlight's disclaimer story."""
    day = (date.today() - timedelta(days=1)).isoformat()
    st = _tickets_state()
    if st.get("day") == day or st.get("recap_month") == day[:7]:
        return  # done, or that month's recap already covers it

    try:
        paths, n_picks, n_won = won_tickets.build_day(day)
    except Exception as e:
        tg.send_message(f"⚠️ Won tickets for {day} failed: {e}")
        return
    new_month = bool(paths) and st.get("disclaimer_month") != day[:7]
    if new_month:
        paths.insert(0, won_tickets.build_disclaimer(date.fromisoformat(day)))
    st.update(day=day, paths=[str(p) for p in paths], posted=[])
    TICKETS_STATE_PATH.write_text(json.dumps(st, indent=2))
    if not paths:
        tg.send_message(f"🎟 No winning public picks on {day} ({n_picks} settled) — no tickets today.")
        return
    tg.send_photos(paths, caption=f"🎟 Won tickets {day}: top {len(paths) - new_month} of {n_won}/{n_picks} calls")
    if new_month:
        tg.send_message(f"New month: start a highlight 'Won tickets · {date.fromisoformat(day):%b %Y}' "
                        "with the disclaimer first.")
    _post_tickets()  # auto-post; a failure leaves a Retry button


def send_month_recap(month: str) -> None:
    """One-off, e.g. send_month_recap("2026-10"): the month's best singles and doubles for its
    highlight, behind the same Post button. Days of that month get no daily batch afterwards."""
    paths = won_tickets.build_recap(month)
    if not paths:
        tg.send_message(f"🎟 No winning public picks in {month}.")
        return
    first = date.fromisoformat(f"{month}-01")
    st = _tickets_state()
    if st.get("disclaimer_month") != month:
        paths.insert(0, won_tickets.build_disclaimer(first))
    st.update(day=f"{month}-recap", paths=[str(p) for p in paths], posted=[], recap_month=month)
    TICKETS_STATE_PATH.write_text(json.dumps(st, indent=2))
    tg.send_photos(paths, caption=f"🎟 {first:%B} recap: {len(paths)} stories")
    tg.send_message(f"Post these {len(paths)} as Instagram Stories? Then add them to the highlight "
                    f"'Won tickets · {first:%b %Y}', disclaimer first.", reply_markup=tg.POST_TICKETS_KEYBOARD)


def _post_tickets() -> None:
    """Post today's tickets that aren't up yet, in order; failures keep a retry button."""
    st = _tickets_state()
    if not st.get("paths"):
        return
    errors = []
    for p in st.get("paths", []):
        if p in st["posted"]:
            continue
        try:
            post_instagram_story(Path(p))
            st["posted"].append(p)
        except Exception as e:
            errors.append(f"{Path(p).name}: {e}")
            print(f"  ⚠ story post failed: {Path(p).name}: {e}")
            break  # keep the order: stop at the first failure, retry resumes here
    if any("disclaimer_" in p for p in st["posted"]):
        st["disclaimer_month"] = st["day"][:7]
    TICKETS_STATE_PATH.write_text(json.dumps(st, indent=2))
    msg = f"📤 {len(st['posted'])}/{len(st['paths'])} stories posted."
    if errors:
        tg.send_message(f"{msg}\n✗ {errors[0]}", reply_markup=tg.POST_TICKETS_KEYBOARD)
    else:
        tg.send_message(f"{msg} Add them to this month's highlight in the app.")


# ── Slideshows ─────────────────────────────────────────────────────

def _slides_state() -> dict:
    return json.loads(SLIDES_STATE_PATH.read_text()) if SLIDES_STATE_PATH.exists() else {}


def _save_slides_state(st: dict) -> None:
    SLIDES_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SLIDES_STATE_PATH.write_text(json.dumps(st, indent=2))


def job_slides(force: bool = False) -> None:
    """17:30 Athens — today's slideshow to Telegram with Post / New take buttons.
    force=True rebuilds the same topic (the New take button)."""
    today = date.today().isoformat()
    st = _slides_state()
    if st.get("date") == today and not force:
        return
    topic = slides.TOPICS[st.get("next_topic", 0) % len(slides.TOPICS)]
    st.update(date=today, status="error", topic=topic)
    _save_slides_state(st)
    try:
        show = slides.build_slideshow(topic)
    except Exception as e:
        print(f"  ⚠ slides failed: {e}")
        tg.send_message(f"⚠️ Today's slides failed: {e}", reply_markup=tg.SLIDES_RETRY_KEYBOARD)
        return
    st.update(status="awaiting_approval", title=show["title"], paths=show["paths"], caption=show["caption"])
    _save_slides_state(st)
    tg.send_photos(show["paths"], caption=f"🖼 Slides: {show['title']}")
    tg.send_message(f"Caption:\n{show['caption']}\n\nPost these as an Instagram carousel?",
                    reply_markup=tg.SLIDES_KEYBOARD)


def _post_slides() -> None:
    """Publish the approved slideshow as an Instagram carousel and log it for the nightly report."""
    st = _slides_state()
    if st.get("status") != "awaiting_approval":
        return  # already posted, mid-post (double tap), or nothing built
    st["status"] = "posting"
    _save_slides_state(st)
    try:
        media_id = post_instagram_carousel([Path(p) for p in st["paths"]], st["caption"])
    except Exception as e:
        print(f"  ⚠ slides post failed: {e}")
        st["status"] = "awaiting_approval"
        _save_slides_state(st)
        tg.send_message(f"✗ Instagram carousel failed: {str(e)[:300]}", reply_markup=tg.SLIDES_KEYBOARD)
        return
    url = _instagram_permalink(media_id)
    analytics.log_social_post("instagram", media_id, url, {
        "day": project_day(), "kind": "slides", "caption": st["caption"], "voiceover": st["title"]})
    st.update(status="posted", url=url, next_topic=st.get("next_topic", 0) + 1)
    _save_slides_state(st)
    tg.send_message(f"✅ instagram: {url or 'posted'}\n\nTikTok takes photo posts only from the app: "
                    "save the album above, post it as photos and paste the caption.")


def job_push_social() -> None:
    """Every 30 min: collect the channels' stats once, send them to the Bot Dashboard's Social tab,
    and alert on Telegram about new comments (tools/comment_watch.py)."""
    try:
        snap = social_snapshot()
    except Exception as e:
        print(f"  ⚠ social stats collection failed: {e}")
        return
    try:
        push_social(snap=snap)
    except Exception as e:
        print(f"  ⚠ social dashboard push failed: {e}")
    try:
        comment_watch.check(snap)
    except Exception as e:
        print(f"  ⚠ comment check failed: {e}")


def job_retry_analysis() -> None:
    """Hourly: if last night's report went out without Claude's analysis, try again."""
    try:
        msg = retry_pending_analysis()
        if msg:
            tg.send_message(msg)
    except Exception as e:
        print(f"  ⚠ analysis retry failed: {e}")


# ── Telegram event handling ────────────────────────────────────────

def handle_update(update: dict) -> None:
    if "callback_query" in update:
        cq = update["callback_query"]
        if str(cq["message"]["chat"]["id"]) != _own_chat_id():
            return
        tg.answer_callback(cq["id"])

        data = cq.get("data")
        if data in ("post_slides", "regen_slides"):  # independent of the video's daily state
            tg.edit_reply_markup(cq["message"]["message_id"])
            if data == "post_slides":
                _post_slides()
            elif _slides_state().get("status") in ("awaiting_approval", "error"):
                job_slides(force=True)
            return
        if data == "post_tickets":  # independent of the video's daily state
            tg.edit_reply_markup(cq["message"]["message_id"])
            _post_tickets()
            return
        state = _today_state()
        if data == "retry_post" and state["status"] == "approved":
            tg.edit_reply_markup(cq["message"]["message_id"])
            _publish(state)
            return
        if state["status"] not in ("awaiting_approval", "error"):
            return

        if data == "approve":
            state["status"] = "approved"
            _save_state(state)
            draft = series.load_state().get("draft") if state.get("kind") == "series" else None
            if draft:  # the episode is canon from here; its choice is open for votes
                series.commit(draft)
            tg.edit_reply_markup(cq["message"]["message_id"])
            _publish(state)
        elif data == "regenerate":
            tg.edit_reply_markup(cq["message"]["message_id"])
            _generate_and_send(state)
        return

    message = update.get("message") or {}
    if "text" not in message:
        return
    if str(message.get("chat", {}).get("id")) != _own_chat_id():
        return

    text = message["text"].strip()
    m = re.fullmatch(r"votes?\s+(\d+)\s+(\d+)", text, re.I)
    if m:  # comment counts from platforms the engine can't read, for the open choice
        st = series.add_votes(int(m.group(1)), int(m.group(2)))
        if st.get("choice"):
            tg.send_message(f"🗳 Added to tomorrow's count: {st['choice']['a']['key']} {m.group(1)}, "
                            f"{st['choice']['b']['key']} {m.group(2)} (on top of Instagram's comments).")
        else:
            tg.send_message("No choice is open for votes yet.")
        return
    state = _today_state()

    if state["status"] == "awaiting_milestone":
        state["milestone"] = text
        _save_state(state)
        _generate_and_send(state)
    elif state["status"] in ("awaiting_approval", "error"):
        state["feedback"] = text
        _save_state(state)
        tg.send_message("📝 Got it — tap Regenerate to use this note.")
    # idle / generating / approved: stray message, ignore


# ── Main loop ──────────────────────────────────────────────────────

def _load_offset() -> int | None:
    try:
        return int(OFFSET_PATH.read_text().strip())
    except Exception:
        return None


def _save_offset(offset: int) -> None:
    OFFSET_PATH.parent.mkdir(parents=True, exist_ok=True)
    OFFSET_PATH.write_text(str(offset))


def run() -> None:
    if not tg.is_configured():
        print("✗ TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set in engine/.env — aborting.")
        return

    scheduler = BackgroundScheduler(timezone=TIMEZONE)
    scheduler.add_job(
        job_generate_daily,
        CronTrigger(hour=PROMPT_HOUR, minute=PROMPT_MINUTE, timezone=TIMEZONE),
        id="generate_daily",
        # Default grace is 1s, so a PC asleep at 08:50 silently skipped the day. None =
        # run it whenever the machine wakes (the job itself no-ops if today's already done).
        misfire_grace_time=None,
    )
    scheduler.add_job(
        job_nightly_report,
        CronTrigger(hour=REPORT_HOUR, minute=REPORT_MINUTE, timezone=TIMEZONE),
        id="nightly_report",
        misfire_grace_time=None,
    )
    # TICKETS=off stops the 08:00 won-ticket Stories ("winning picks" posts, held back until the
    # February verdict on the model).
    if os.getenv("TICKETS", "on").strip().lower() != "off":
        scheduler.add_job(
            job_won_tickets,
            CronTrigger(hour=TICKETS_HOUR, minute=TICKETS_MINUTE, timezone=TIMEZONE),
            id="won_tickets",
            misfire_grace_time=None,
        )
    if SLIDES_ON:
        scheduler.add_job(
            job_slides,
            CronTrigger(hour=SLIDES_HOUR, minute=SLIDES_MINUTE, timezone=TIMEZONE),
            id="slides",
            misfire_grace_time=None,
        )
    # Retry net: re-runs the (idempotent) catch-up so a day that crashed back to idle,
    # or a wake from sleep the cron missed, gets generated without a restart.
    scheduler.add_job(_catch_up_if_missed, "interval", minutes=15, id="retry_catch_up")
    scheduler.add_job(job_retry_analysis, "interval", hours=1, id="retry_analysis")
    scheduler.add_job(job_push_social, "interval", minutes=30, id="push_social",
                      next_run_time=datetime.now(ZoneInfo(TIMEZONE)))  # first push right away
    scheduler.start()
    print(f"Journey daemon started — generates daily at {PROMPT_HOUR:02d}:{PROMPT_MINUTE:02d} {TIMEZONE}")
    state = _load_state()
    if state.get("status") == "generating":  # died mid-build last run
        _recover_from_crash(state, "daemon restarted mid-generation")
    threading.Thread(target=_catch_up_if_missed, daemon=True).start()

    offset = _load_offset()
    try:
        while True:
            try:
                updates = tg.get_updates(offset=offset, timeout=30)
            except Exception as e:
                print(f"  ⚠ getUpdates failed: {e}")
                time.sleep(5)
                continue
            for u in updates:
                offset = u["update_id"] + 1
                _save_offset(offset)
                try:
                    handle_update(u)
                except Exception as e:
                    print(f"  ⚠ handle_update failed: {e}")
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        scheduler.shutdown(wait=False)
        stop_mpt()


if __name__ == "__main__":
    run()
