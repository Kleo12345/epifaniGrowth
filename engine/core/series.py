"""
"The Wrong Signing": a daily cartoon story where the comments decide what happens next.

Each episode is a short vertical video: the hook, yesterday's vote, what the winning
choice led to, a twist, a new two-way choice, and "comment A or B". The hero is the
Epifani avatar, a developer signed by a football club by mistake, with the model he
built talking in his earpiece.

One episode = ILLUSTRATED drawn panels (the image model, avatar as reference; see
core/slides.py) plus a vote card and a call-to-vote card drawn here. The narration is
one voiceover; each panel is held for as long as its own lines take to say.

The story is fiction. The vote is not: the result shown is the real comment count on
yesterday's Instagram post plus any counts typed into Telegram for other platforms,
and when nobody voted the episode says so and the model makes the call.

series_state.json: {episode, story: [one line per episode], hud: {minute, score, suspicion},
                    choice: {a: {key, pitch}, b: {key, pitch}}, extra_votes: [a, b],
                    draft: the episode awaiting approval}
"""
import json
import os
import random
import re
import shutil
import tempfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageEnhance

from core import analytics, slides
from core.image_builder import BG, CYAN, OUTPUT_DIR, WHITE, _tlen
from core.script_generator import _BANNED, _get_client, _strip_emoji, call_gemini_with_retry
from core.slides import _centered, _cover_fit, _font, _wrap

STATE_PATH = OUTPUT_DIR / "series_state.json"
VIDEO_DIR = OUTPUT_DIR / "videos"
W, H = 1080, 1920
TITLE = "THE WRONG SIGNING"
ILLUSTRATED = 10                     # drawn panels per episode (each one is a paid picture)
ALERT = (255, 45, 110, 255)          # the suspicion meter and the losing-side accents
HASHTAGS = "#football #soccer #footballstory #footballfans"
SITE = "epifanii.com"

BIBLE = """THE WRONG SIGNING, a daily cartoon serial told in the second person ("you").
- You: a developer who has never played a professional minute. A paperwork mix-up signed you to
  Northbridge FC, a struggling top-flight club. If anyone finds out, you are out of football for good.
- The model: the football prediction AI you built. It talks to you through a small earpiece and
  gives you its read on every decision. It is dry, calm and usually right, but not always.
- The gaffer: Northbridge's manager, a huge bald man with a grey moustache and a long black coat.
  He thinks you are his secret weapon.
- Dana Marsh: the club's sharp-eyed press officer in a red blazer. She suspects something is off.
- Suspicion: a meter from 0 to 100. Risky moves that go wrong push it up, good ones pull it down.
  At 100 you are found out.
Everything is invented. Never use a real club, player, manager, league or competition name."""

_WRITER = """{bible}

STORY SO FAR:
{story}

{last}

Write episode {n} as JSON. It becomes a 45-second vertical video of drawn panels with a narrator.

"beats": exactly {beats} beats, in this order:
{plan}
Each beat is {{"say": "...", "scene": "...", "chip": "..."}}:
- "say": the narrator's lines for this panel, 6 to 12 words, one sentence, present tense, second person. Tell
  it like a mate telling a story in the pub: concrete things that happen, one after another.
  Every beat moves the story forward; never repeat a fact an earlier beat already gave. No
  slogans, no "your dream became a nightmare".
- "scene": what the panel shows, one sentence. "The founder" is you. Name what he is doing and
  his exaggerated expression; mention the gaffer or Dana by name when they are in it.
- "chip": a tiny on-screen label like "THE PLAN: PANIC" or "THE GAFFER: FURIOUS" (LABEL: VALUE,
  at most 5 words), or "" when the panel needs none.

"choice": the new decision, {{"a": {{"key": "", "pitch": ""}}, "b": {{"key": "", "pitch": ""}}}}:
- "key": ONE everyday word in capitals that viewers will type as a comment (SHOOT, PASS, LIE).
  The two keys must be different words and neither may be part of the other.
- "pitch": at most 6 words saying what that option is.
Both options must be tempting and both must carry a clear risk, as set up in the last two beats.

"hud": the match status after this episode's events: "minute" is the match minute with an
apostrophe, "score" is Northbridge's goals first, "suspicion" is a whole number from 0 to 100.
Example: {{"minute": "63'", "score": "0-1", "suspicion": 35}}
"summary": one sentence recording what happened in this episode, for the story so far.
"hook_caption": one line of at most 12 words for the post caption that makes a stranger curious.

Rules:
- Never use these words: bet, betting, odds, stake, tip, tipster, bookmaker, wager, lock, banker,
  guaranteed. The model gives "its read", never a number or a percentage.
- No real names of any kind. No emojis, no hashtags, no asterisks or other markup.
- The last two beats must make both options sound tempting and dangerous, and beat 10 must not
  end on a question (the narrator asks for the vote right after it).
{note}
Return only the JSON object."""

_PLAN_FIRST = """1. The hook: who you are and the mess you are in, in one breath.
2. The stakes: what happens if you are found out.
3-4. How the mix-up happened and your first minutes at the club.
5-6. The model in your earpiece makes its first read; the gaffer decides you are his secret weapon.
7-8. Match day: you are sent on, and the first real moment arrives.
9. The first option, with its reward and its risk.
10. The second option, with its reward and its risk."""

_PLAN_NEXT = """1. The hook: where you stand right now and what is at stake, in one breath. A stranger who has
   never seen an episode must understand it.
2-5. What happens when you do "{won}": play it out moment by moment, with one surprise. It may go
   well or badly, whichever makes the better story.
6-7. "Meanwhile": a twist somewhere else that raises the danger of being found out.
8. Back to you: a new situation arrives.
9. The first option, with its reward and its risk.
10. The second option, with its reward and its risk."""

_PANEL_BRIEF = ("Draw one vertical comic panel. Its hero is the character in the attached image: keep him "
                "exactly (same face, black quiff, grey cardigan, black t-shirt with the glowing teal E "
                "logo) in the same bold-outline cartoon style. Cast, when the scene names them: the "
                "gaffer is a huge bald man with a grey moustache and a long black coat; Dana is a "
                "sharp-eyed woman in a red blazer. Scene: {scene} Big readable expressions, one clear "
                "action, dramatic stadium lighting. Keep the top quarter of the panel free of faces. No "
                "text, no letters, no numbers, no speech bubbles, no club badges, no real people.")


class EpisodeQualityError(RuntimeError):
    pass


# ── State ──────────────────────────────────────────────────────────

def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"episode": 0, "story": [], "hud": {}, "choice": None, "extra_votes": [0, 0]}


def save_state(st: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(st, indent=2))


# ── The vote ───────────────────────────────────────────────────────

def _instagram_comments(media_id: str) -> list[str]:
    from publishers.upload_post_publisher import IG_GRAPH
    texts, url = [], f"{IG_GRAPH}/{media_id}/comments"
    params = {"fields": "text", "limit": 100, "access_token": os.environ["INSTAGRAM_ACCESS_TOKEN"]}
    for _ in range(20):
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        texts += [c.get("text", "") for c in data.get("data", [])]
        url, params = (data.get("paging") or {}).get("next"), None
        if not url:
            break
    return texts


def _episode_instagram_id(episode: int) -> str | None:
    with analytics._conn() as conn:
        row = conn.execute("SELECT post_id FROM social_posts WHERE kind = 'series' AND day = ? AND "
                           "platform = 'instagram' AND post_id IS NOT NULL ORDER BY id DESC",
                           (episode,)).fetchone()
    return row["post_id"] if row else None


def tally(texts: list[str], key_a: str, key_b: str) -> tuple[int, int]:
    """Comments naming exactly one of the two keys; one naming both, or neither, is no vote."""
    a = b = 0
    for t in texts:
        has_a, has_b = (re.search(rf"\b{re.escape(k)}\b", t, re.I) for k in (key_a, key_b))
        if has_a and not has_b:
            a += 1
        elif has_b and not has_a:
            b += 1
    return a, b


def count_votes(st: dict) -> dict:
    """{"a", "b", "winner": "a"|"b", "voted": bool} for the open choice of the last episode."""
    keys = st["choice"]["a"]["key"], st["choice"]["b"]["key"]
    a, b = st.get("extra_votes") or [0, 0]
    try:
        media_id = _episode_instagram_id(st["episode"])
        if media_id:
            ia, ib = tally(_instagram_comments(media_id), *keys)
            a, b = a + ia, b + ib
    except Exception as e:
        print(f"  ⚠ could not read Instagram comments for the vote: {str(e)[:160]}")
    if a == b:  # nobody voted, or a dead heat: the model in his ear makes the call
        return {"a": a, "b": b, "voted": False, "winner": random.Random(st["episode"]).choice("ab")}
    return {"a": a, "b": b, "voted": True, "winner": "a" if a > b else "b"}


def add_votes(a: int, b: int) -> dict:
    """Counts from platforms the engine can't read (TikTok, YouTube), typed into Telegram."""
    st = load_state()
    st["extra_votes"] = [a, b]
    save_state(st)
    return st


# ── Writing ────────────────────────────────────────────────────────

def _problems(ep: dict) -> str:
    out = []
    beats = ep.get("beats") or []
    if len(beats) != ILLUSTRATED:
        return f"write exactly {ILLUSTRATED} beats, not {len(beats)}"
    for i, b in enumerate(beats, 1):
        if not (b.get("say") and b.get("scene")):
            out.append(f"beat {i} needs both say and scene")
        elif len(b["say"].split()) > 14:
            out.append(f"beat {i}'s say is {len(b['say'].split())} words; the limit is 12")
    ch = ep.get("choice") or {}
    keys = [str((ch.get(k) or {}).get("key", "")).strip().upper() for k in "ab"]
    if not all(re.fullmatch(r"[A-Z]{2,9}", k) for k in keys):
        out.append("each choice key must be one word of 2-9 letters")
    elif keys[0] in keys[1] or keys[1] in keys[0]:
        out.append("the two choice keys must be different words, neither inside the other")
    if not all((ch.get(k) or {}).get("pitch") for k in "ab"):
        out.append("each choice needs a pitch")
    hud = ep.get("hud") or {}
    if not (re.fullmatch(r"\d{1,3}(\+\d)?'", str(hud.get("minute", ""))) and
            re.fullmatch(r"\d+-\d+", str(hud.get("score", ""))) and str(hud.get("suspicion", "")).isdigit()):
        out.append("hud must look like {\"minute\": \"63'\", \"score\": \"0-1\", \"suspicion\": 35}")
    if not (ep.get("summary") and ep.get("hook_caption")):
        out.append("summary and hook_caption are required")
    said = " ".join(b.get("say", "") for b in beats) + " " + ep.get("hook_caption", "")
    banned = sorted({m.lower() for m in _BANNED.findall(said)})
    if banned:
        out.append(f"remove the betting words {banned}")
    if re.search(r"\d\s*(%|percent)|\d\.\d|probabilit", said, re.I):
        out.append("the model gives its read in words: no percentages, decimals or probabilities")
    return "; ".join(out)


def _vote_line(st: dict, votes: dict) -> str:
    won = st["choice"][votes["winner"]]["key"]
    if not votes["voted"]:
        why = "The vote was a dead heat" if votes["a"] else "Nobody voted"
        return f"Last episode we asked you: {_ask(st['choice'])}. {why}, so the model made the call. {won.title()}."
    n = votes[votes["winner"]]
    return (f"Last episode we asked you: {_ask(st['choice'])}. {won.title()} won with {n} "
            f"of {votes['a'] + votes['b']} comments.")


def _ask(choice: dict) -> str:
    return f"{choice['a']['key'].lower()} or {choice['b']['key'].lower()}"


def write_episode(feedback: str = "", attempts: int = 3) -> dict:
    """The next episode, gated, saved as the draft. Counts yesterday's vote first."""
    st = load_state()
    n = st["episode"] + 1
    votes = count_votes(st) if st.get("choice") else None
    if votes:
        won = st["choice"][votes["winner"]]
        lost = st["choice"]["b" if votes["winner"] == "a" else "a"]
        last = (f'LAST EPISODE ended on a choice. The audience chose "{won["key"]}" ({won["pitch"]}) over '
                f'"{lost["key"]}" ({lost["pitch"]}). The status then was {json.dumps(st.get("hud", {}))}.')
        plan = _PLAN_NEXT.format(won=won["key"])
    else:
        last, plan = "This is the first episode.", _PLAN_FIRST
    story = "\n".join(f"{i}. {line}" for i, line in enumerate(st["story"], 1)) or "(nothing yet)"
    note = f"- The founder's note for this take: {feedback}\n" if feedback else ""
    client, model = _get_client(), os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    problems = ""
    for _ in range(attempts):
        prompt = _WRITER.format(bible=BIBLE, story=story, last=last, n=n, beats=ILLUSTRATED, plan=plan, note=note)
        if problems:
            prompt += f"\n\nYour last draft was rejected: {problems}. Fix that."
        raw = getattr(call_gemini_with_retry(client, model, prompt), "text", None) or ""
        try:
            ep = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        except ValueError:
            problems = "the reply was not valid JSON"
            continue
        problems = _problems(ep)
        if problems:
            continue
        for k in "ab":
            ep["choice"][k]["key"] = ep["choice"][k]["key"].strip().upper()
        for b in ep["beats"]:
            b["say"] = _strip_emoji(b["say"]).replace("*", "").replace("_", "").strip()
            b["chip"] = (b.get("chip") or "").strip()
        ep.update(episode=n, votes=votes, vote_line=_vote_line(st, votes) if votes else "",
                  prev_choice=st.get("choice"), prev_hud=st.get("hud") or None,
                  cta_line=(f"Comment {_ask(ep['choice'])}. Whichever gets the most comments is what "
                            "you do. Follow so you don't miss tomorrow."))
        st["draft"] = ep
        save_state(st)
        return ep
    raise EpisodeQualityError(f"Episode {n} kept failing the gates: {problems}")


def narration(ep: dict) -> list[str]:
    """One entry per panel, in panel order."""
    says = [b["say"] for b in ep["beats"]]
    return says[:1] + ([ep["vote_line"]] if ep["votes"] else []) + says[1:] + [ep["cta_line"]]


def captions(ep: dict) -> dict:
    cap = (f"Day {ep['episode']} of {TITLE.title()}: {ep['hook_caption']}\n\n"
           f"Comment {ep['choice']['a']['key']} or {ep['choice']['b']['key']} and follow for tomorrow.\n\n"
           f"The real model is free at {SITE}")
    from core.social_publish import PLATFORMS
    return {p: {"caption": cap, "hashtags": HASHTAGS} for p in PLATFORMS}


def commit(ep: dict) -> None:
    """The episode was approved: it becomes canon and its choice opens for votes."""
    st = load_state()
    st.update(episode=ep["episode"], hud=ep["hud"], choice=ep["choice"], extra_votes=[0, 0], draft=None)
    st["story"] = (st.get("story") or []) + [ep["summary"]]
    save_state(st)


# ── Panels ─────────────────────────────────────────────────────────

def _box(img: Image.Image, xy: tuple, fill: tuple, radius: int = 18) -> None:
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(xy, radius=radius, fill=fill)
    img.alpha_composite(layer)


def _hud(img: Image.Image, hud: dict) -> None:
    """MINUTE / SCORE / SUSPICION across the top."""
    cells = (("MINUTE", str(hud["minute"]), WHITE), ("SCORE", str(hud["score"]), WHITE),
             ("SUSPICION", f"{hud['suspicion']}%", ALERT))
    cw, x = 300, 60
    for label, value, colour in cells:
        _box(img, (x, 150, x + cw, 260), (10, 10, 12, 215))
        d = ImageDraw.Draw(img)
        d.text((x + 22, 162), label, font=_font(24, bold=True), fill=(255, 255, 255, 150))
        d.text((x + 22, 192), value, font=_font(54, bold=True), fill=colour)
        x += cw + 30


def _chip(img: Image.Image, chip: str, y: int = 290) -> None:
    label, _, value = chip.partition(":")
    f = _font(36, bold=True)
    d = ImageDraw.Draw(img)
    lw = _tlen(d, label.strip().upper() + ": ", f)
    vw = _tlen(d, value.strip().upper(), f)
    _box(img, (60, y, 60 + lw + vw + 44, y + 66), (10, 10, 12, 225), radius=10)
    d = ImageDraw.Draw(img)
    d.text((82, y + 10), label.strip().upper() + ": ", font=f, fill=WHITE)
    d.text((82 + lw, y + 10), value.strip().upper(), font=f, fill=CYAN)


def _title(img: Image.Image, episode: int) -> None:
    d = ImageDraw.Draw(img)
    fb, ft = _font(44, bold=True), _font(104, bold=True)
    badge = f"DAY {episode}"
    bw = _tlen(d, badge, fb) + 48
    _box(img, ((W - bw) // 2, 290, (W + bw) // 2, 360), CYAN, radius=12)
    d = ImageDraw.Draw(img)
    d.text(((W - bw) // 2 + 24, 298), badge, font=fb, fill=(10, 10, 12, 255))
    y = 380
    for line in _wrap(d, TITLE, ft, W - 120):
        x = (W - _tlen(d, line, ft)) // 2
        d.text((x + 5, y + 5), line, font=ft, fill=(0, 0, 0, 230))
        d.text((x, y), line, font=ft, fill=WHITE)
        y += ft.size + 6


def _canvas(picture: Image.Image | None, i: int, dim: float = 1.0) -> Image.Image:
    pic = picture or slides._avatar_card(W, H, i) or Image.new("RGB", (W, H), BG[:3])
    pic = _cover_fit(pic, W, H)
    if dim != 1.0:
        pic = ImageEnhance.Brightness(pic).enhance(dim)
    return pic.convert("RGBA")


def vote_card(ep: dict) -> Image.Image:
    """Yesterday's result, with the real counts."""
    img = Image.alpha_composite(Image.new("RGBA", (W, H), BG), slides._glow_layer(W, H, CYAN[:3], 0.08))
    d = ImageDraw.Draw(img)
    _centered(d, 380, [f"DAY {ep['episode'] - 1}: THE VOTE"], _font(48, bold=True), (255, 255, 255, 160), 0)
    votes, choice = ep["votes"], ep["prev_choice"]
    total = votes["a"] + votes["b"]
    y = 540
    for k in "ab":
        won = k == votes["winner"]
        colour = CYAN if won else (255, 255, 255, 110)
        f = _font(96, bold=True)
        d.text((110, y), choice[k]["key"], font=f, fill=WHITE if won else (255, 255, 255, 130))
        count = str(votes[k])
        d.text((W - 110 - _tlen(d, count, f), y), count, font=f, fill=colour)
        _box(img, (110, y + 130, W - 110, y + 154), (255, 255, 255, 30), radius=12)
        if total:
            _box(img, (110, y + 130, 110 + max(24, round((W - 220) * votes[k] / total)), y + 154), colour, radius=12)
        d = ImageDraw.Draw(img)
        y += 260
    line = ("COMMENTS COUNTED" if votes["voted"] else
            f"{'A DEAD HEAT' if total else 'NOBODY VOTED'}: THE MODEL CHOSE {choice[votes['winner']]['key']}")
    _centered(d, y + 40, _wrap(d, line, _font(44, bold=True), W - 200), _font(44, bold=True),
              CYAN if votes["voted"] else ALERT, 10)
    return img


def cta_card(ep: dict, picture: Image.Image | None) -> Image.Image:
    img = _canvas(picture, 0, dim=0.3)
    d = ImageDraw.Draw(img)
    _centered(d, 330, ["YOUR CALL"], _font(60, bold=True), (255, 255, 255, 170), 0)
    y = 450
    for k, colour in (("a", CYAN), ("b", WHITE)):
        _box(img, (140, y, W - 140, y + 190), colour, radius=28)
        d = ImageDraw.Draw(img)
        f = _font(120, bold=True)
        key = ep["choice"][k]["key"]
        d.text(((W - _tlen(d, key, f)) // 2, y + 24), key, font=f, fill=(10, 10, 12, 255))
        _centered(d, y + 206, [ep["choice"][k]["pitch"]], _font(40), (255, 255, 255, 220), 0)
        if k == "a":
            _centered(d, y + 290, ["OR"], _font(48, bold=True), (255, 255, 255, 150), 0)
        y += 380
    _centered(d, y + 20, ["COMMENT IT. MOST COMMENTS WINS."], _font(46, bold=True), WHITE, 0)
    _centered(d, y + 90, [f"FOLLOW FOR DAY {ep['episode'] + 1}"], _font(46, bold=True), CYAN, 0)
    return img


def build_panels(ep: dict, out_dir: Path) -> list[Path]:
    """Every panel of the episode as a 1080x1920 JPEG, in narration order."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames, last_pic = [], None
    for i, beat in enumerate(ep["beats"]):
        last_pic = slides._picture(beat["scene"], brief=_PANEL_BRIEF, aspect="9:16")
        img = _canvas(last_pic, i)
        # the status bar carries yesterday's numbers until the episode's events have played out
        _hud(img, ep["hud"] if i >= 5 or not ep.get("prev_hud") else ep["prev_hud"])
        if i == 0:
            _title(img, ep["episode"])
        elif beat.get("chip"):
            _chip(img, beat["chip"])
        frames.append(img)
        if i == 0 and ep["votes"]:
            frames.append(vote_card(ep))
    frames.append(cta_card(ep, last_pic))
    paths = []
    for i, img in enumerate(frames):
        paths.append(out_dir / f"panel_{i:02d}.jpg")
        img.convert("RGB").save(paths[-1], "JPEG", quality=92)
    return paths


# ── Video ──────────────────────────────────────────────────────────

# libass sizes are on a 288-line frame: Fontsize 11 is ~73px, MarginV 45 sits ~300px off the bottom
_SUB_STYLE = ("FontName=DejaVu Sans,Fontsize=11,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
              "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=45")
SUB_WORDS = 3   # words on screen at once; a sentence-long caption would cover the panel


def _cues(srt: Path) -> list[tuple[float, float, str]]:
    def secs(t: str) -> float:
        h, m, s = t.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    out = []
    for block in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8").strip()):
        lines = block.splitlines()
        m = re.match(r"(\S+) --> (\S+)", lines[1]) if len(lines) >= 3 else None
        if m:
            out.append((secs(m.group(1)), secs(m.group(2)), " ".join(lines[2:])))
    return out


def short_cues(cues: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Split each caption into SUB_WORDS-word pieces, timed by their share of its letters."""
    out = []
    for s, e, txt in cues:
        words = txt.split()
        groups = [" ".join(words[i:i + SUB_WORDS]) for i in range(0, len(words), SUB_WORDS)]
        total = sum(len(g) for g in groups) or 1
        t = s
        for g in groups:
            nxt = t + (e - s) * len(g) / total
            out.append((t, nxt, g))
            t = nxt
    return out


def panel_starts(texts: list[str], cues: list[tuple[float, float, str]], duration: float) -> list[float]:
    """When each panel's lines begin in the voiceover. Counted in letters, which survive however
    the voice engine splits or re-punctuates its captions."""
    letters = lambda s: len(re.sub(r"[^A-Za-z0-9]", "", s))
    total = sum(letters(t) for t in texts) or 1
    spoken = sum(letters(c[2]) for c in cues)
    starts, at = [], 0
    for t in texts:
        target = at / total * spoken if cues else 0
        when, seen = at / total * duration, 0
        for s, e, txt in cues:
            n = letters(txt)
            if seen + n > target:
                when = s + (e - s) * (target - seen) / max(n, 1)
                break
            seen += n
        starts.append(round(when, 2))
        at += letters(t)
    starts[0] = 0.0
    return starts


def build_video(ep: dict, out_path: Path | None = None) -> Path:
    from core.asset_loop import _run, synthesize_voiceover
    out_path = out_path or VIDEO_DIR / f"series_day{ep['episode']}.mp4"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="epifani_series_"))
    try:
        texts = narration(ep)
        audio, srt = work / "voice.mp3", work / "captions.srt"
        duration = synthesize_voiceover(" ".join(texts), audio, srt)
        if duration <= 0:
            raise RuntimeError("Voiceover synthesis produced no audio.")
        panels = build_panels(ep, work / "panels")
        if len(panels) != len(texts):
            raise RuntimeError(f"{len(panels)} panels for {len(texts)} narration parts.")
        cues = _cues(srt) if srt.exists() else []
        starts = panel_starts(texts, cues, duration) + [duration]
        from core.asset_loop import _fmt_ts
        srt.write_text("\n".join(f"{i}\n{_fmt_ts(a)} --> {_fmt_ts(b)}\n{t}\n"
                                 for i, (a, b, t) in enumerate(short_cues(cues), 1)), encoding="utf-8")
        lines = []
        for p, s, e in zip(panels, starts, starts[1:]):
            lines += [f"file '{p.resolve()}'", f"duration {max(e - s, 0.3):.2f}"]
        lines.append(f"file '{panels[-1].resolve()}'")  # the concat demuxer needs the last file twice
        (work / "panels.txt").write_text("\n".join(lines))
        vf = "fps=30,format=yuv420p"
        if srt.exists() and srt.stat().st_size:
            vf += f",subtitles={srt.name}:force_style='{_SUB_STYLE}'"
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "panels.txt", "-i", audio.name,
              "-vf", vf, "-t", f"{duration:.2f}", "-c:v", "libx264", "-preset", "veryfast",
              "-c:a", "aac", "-b:a", "128k", str(out_path.resolve())], cwd=str(work))
        cover = out_path.with_suffix(".jpg")
        shutil.copy(panels[0], cover)
        return out_path
    finally:
        shutil.rmtree(work, ignore_errors=True)
