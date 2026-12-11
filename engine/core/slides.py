"""
Slideshow posts (Instagram carousel / TikTok photo mode): a listicle for football fans.

Layout follows the carousels that work for small app accounts: a full-bleed cover
with the title, one numbered point per slide (headline, a few short lines, a
takeaway, picture underneath), and the site as the last numbered point.

Text is written by Gemini and held to the same wording gates as the videos
(no betting words) plus one of its own: no digits, so a slide can't carry an
invented statistic. Every slide carries the Epifani avatar: the image model
(SLIDE_IMAGE_MODEL) is given the avatar and draws him into the slide's scene; when
that is off or fails, the avatar cutout itself goes on the slide instead.

Image models have no free tier. SLIDE_GEMINI_API_KEY, when set, is a billed key used
only for pictures, so the writing stays on the free GEMINI_API_KEY.
"""
import io
import json
import os
import re
from datetime import date
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont

from core.image_builder import BG, CYAN, OUTPUT_DIR, WHITE, _FONT_PATH, _glow_layer, _tlen
from core.script_generator import _BANNED, _BANNED_TAG, _get_client, _strip_emoji, call_gemini_with_retry

SLIDES_DIR = OUTPUT_DIR / "slides"
W, H, PAD = 1080, 1350, 84          # 4:5, the tallest ratio an Instagram carousel keeps
N_POINTS = 6                         # body slides; the site is point N_POINTS + 1
IMAGE_MODEL = os.getenv("SLIDE_IMAGE_MODEL", "gemini-3.1-flash-lite-image")  # "off" = no pictures
SITE = "epifanii.com"
CTA_PICTURE = SLIDES_DIR / "cta_picture.jpg"   # the last slide's picture is made once and reused
AVATAR_DIR = OUTPUT_DIR.parent / "character"   # character_{open,mid,closed}.png, transparent cutouts
AVATAR_CROP = 640                               # px from the top; below this the cutout's legs fade out

# Each topic is something the model's own inputs can speak to without quoting a number.
TOPICS = [
    "Things the League Table Doesn't Tell You",
    "Reasons Your Team's Form Is Lying to You",
    "Mistakes Fans Make When Predicting a Match",
    "Stats That Matter More Than Possession",
    "Things That Decide a Match Before Kickoff",
    "Reasons the Favourite Doesn't Win",
    "Signs a Team Is Better Than Its Results",
    "Signs a Team Is Worse Than Its Results",
    "Things Home Advantage Actually Changes",
    "Reasons Derbies Ignore the Form Book",
    "Things a Scoreline Hides",
    "Reasons Promoted Teams Surprise Everyone",
    "Things That Change After a Manager Is Sacked",
    "Reasons Late-Season Matches Are So Hard to Call",
]

_WRITER = """Write an Instagram carousel for football fans. Title: "{n} {topic}".

You are the solo developer of Epifani, an AI model that predicts football matches. You are sharing
what building it taught you about reading a match. The reader is a fan, not a developer. Talk to
them as "you" and "your team", the way a mate who knows the game would.

Write exactly {n} points. Every point must be one item of the title's list. Each point has:
- "headline": at most 7 words, a complete sentence a fan would say out loud to a mate, naming the
  mistake or the hidden thing. Start with "You" or "Your" where it fits. No number prefix.
- "lines": 3 or 4 lines, each a full sentence of at most 9 words, all in the present tense.
  Together they tell one small scene every fan has lived through, ending on the turn that proves
  the headline. The scene must match the headline exactly.
- "takeaway": one sentence of at most 16 words that says what to look at instead, in plain words a
  fan would say out loud. No "assess", "observe", "acknowledge", "understand" or "consider".
- "image": a cartoon panel to go under the text, in one sentence. Its hero is "the founder", a
  young man in a grey cardigan: say what he is doing and feeling in the point's scene, big and
  readable (head in hands on a sofa, pointing at a scoreboard, squinting at a laptop). No
  readable text, no badges or logos, no real people.

Example of one point, for the voice only (do not reuse it):
{{"headline": "You trust a winning streak too much",
  "lines": ["Your team won four in a row.", "Three of them came from a late deflection.",
            "You call it momentum.", "Then the luck stops and so do the wins."],
  "takeaway": "Check how the wins happened, not just how many there were.",
  "image": "The founder in the stands, arms wide in disbelief, as a deflected ball loops into the net."}}

Also write:
- "cover_image": the cover panel, same rules: the founder in one dramatic moment that fits the title.
- "caption": two short lines. The first restates the hook. The second asks the reader which point
  they disagree with. Do not say how many points there are.

Rules:
- Each point covers a different idea; no two points may make the same argument.
- Spell every number as a word. No statistics, percentages, scores, dates, club names, player
  names or manager names. General football truths only, and only ones that are actually true.
- Never use these words: bet, betting, odds, stake, tip, tipster, bookmaker, wager, lock, banker,
  guaranteed.
- No emojis, no hashtags, no exclamation marks.
{note}
Return only JSON: {{"points": [{{"headline": "", "lines": [""], "takeaway": "", "image": ""}}],
"cover_image": "", "caption": ""}}"""

_IMAGE_BRIEF = ("Draw a comic panel starring the character in the attached image. Keep him exactly: the "
                "same face, black quiff, grey cardigan and black t-shirt with the glowing teal E logo, "
                "in the same bold-outline cartoon style. Scene: {scene} He is the largest thing in the "
                "frame, in the middle, with an exaggerated expression. Night-time football setting, dark "
                "background with teal and cyan light. No text, no letters, no numbers, no speech bubbles, "
                "no club badges, no real people.")
HASHTAGS = "#football #soccer #footballfans #premierleague"


class SlideQualityError(RuntimeError):
    pass


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(_FONT_PATH), size)
    if bold:
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
    return f


# ── Copy ───────────────────────────────────────────────────────────

def _problems(copy: dict) -> str:
    """'' if the copy passes the code gates, else a note for the rewrite."""
    points = copy.get("points") or []
    if len(points) != N_POINTS:
        return f"write exactly {N_POINTS} points, not {len(points)}"
    out = []
    texts = [copy.get("caption", "")]
    for i, p in enumerate(points, 1):
        lines = p.get("lines") or []
        if not (p.get("headline") and p.get("takeaway") and p.get("image") and 2 <= len(lines) <= 4):
            out.append(f"point {i} needs a headline, 3 or 4 lines, a takeaway and an image")
            continue
        if len(p["headline"].split()) > 8:
            out.append(f"point {i}'s headline is over 7 words")
        if any(len(line.split()) > 11 for line in lines):
            out.append(f"point {i} has a line over 9 words")
        if len(p["takeaway"].split()) > 22:
            out.append(f"point {i}'s takeaway is over 18 words")
        texts += [p["headline"], p["takeaway"], *lines]
    blob = " ".join(texts)
    banned = sorted({m.lower() for m in _BANNED.findall(blob)})
    if banned:
        out.append(f"remove the betting words {banned}")
    if re.search(r"\b(five|six|seven|eight)\b", copy.get("caption", ""), re.I):
        out.append("the caption must not say how many points there are")  # the title counts the site too
    if re.search(r"\d", blob):
        out.append("remove every digit and statistic")
    return "; ".join(out)


def write_copy(topic: str, feedback: str = "", attempts: int = 3) -> dict:
    """{"title", "points": [...], "cover_image", "caption"} for one topic, gated."""
    client, model = _get_client(), os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    note = f"- The founder's note for this take: {feedback}\n" if feedback else ""
    problems = ""
    for _ in range(attempts):
        prompt = _WRITER.format(n=N_POINTS, topic=topic, note=note)
        if problems:
            prompt += f"\n\nYour last draft was rejected: {problems}. Fix that."
        raw = getattr(call_gemini_with_retry(client, model, prompt), "text", None) or ""
        try:
            copy = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        except ValueError:
            problems = "the reply was not valid JSON"
            continue
        problems = _problems(copy)
        if not problems:
            for p in copy["points"]:
                p["headline"] = _strip_emoji(p["headline"]).strip().rstrip(".")
            copy["title"] = f"{N_POINTS + 1} {topic}"   # the site is the last point
            copy["caption"] = _strip_emoji(copy["caption"]).strip()
            return copy
    raise SlideQualityError(f"Slide copy for '{topic}' kept failing the gates: {problems}")


def caption_for(copy: dict) -> str:
    tags = " ".join(t for t in HASHTAGS.split() if not _BANNED_TAG.search(t))
    return f"{copy['caption']}\n\nThe model's calls are public and free at {SITE}\n\n{tags}"


# ── Pictures ───────────────────────────────────────────────────────

_picture_client = None


def _image_client() -> genai.Client:
    global _picture_client
    if _picture_client is None:
        key = os.getenv("SLIDE_GEMINI_API_KEY", "").strip()
        _picture_client = genai.Client(api_key=key) if key else _get_client()
    return _picture_client


def _picture(prompt: str, brief: str | None = None, aspect: str | None = None) -> Image.Image | None:
    """One generated picture with the avatar as reference, or None (model off, API error, or no
    image in the reply). brief is the art direction around the scene; aspect e.g. "9:16"."""
    if IMAGE_MODEL.lower() == "off" or not prompt:
        return None
    try:
        contents = [(brief or _IMAGE_BRIEF).format(scene=prompt), Image.open(AVATAR_DIR / "character_open.png")]
        config = types.GenerateContentConfig(image_config=types.ImageConfig(aspect_ratio=aspect)) if aspect else None
        resp = _image_client().models.generate_content(model=IMAGE_MODEL, contents=contents, config=config)
        for part in resp.candidates[0].content.parts:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                return Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
    except Exception as e:
        print(f"  ⚠ slide picture failed ({IMAGE_MODEL}): {str(e)[:160]}")
    return None


def _cta_picture() -> Image.Image | None:
    if CTA_PICTURE.exists():
        return Image.open(CTA_PICTURE).convert("RGB")
    pic = _picture("The founder smiling and pointing at his open laptop, an empty floodlit pitch behind him.")
    if pic:
        CTA_PICTURE.parent.mkdir(parents=True, exist_ok=True)
        pic.save(CTA_PICTURE, "JPEG", quality=92)
    return pic


def _avatar_card(w: int, h: int, i: int = 0) -> Image.Image | None:
    """The avatar cutout on a spotlit brand background, for slides with no generated picture.
    i varies the mouth pose and the side he stands on, so a swipe doesn't show the same frame
    twice. He is never mirrored: that would flip the E on his shirt."""
    path = AVATAR_DIR / f"character_{('open', 'closed', 'mid')[i % 3]}.png"
    if not path.exists():
        return None
    av = Image.open(path).convert("RGBA")
    av = av.crop((0, 0, av.width, AVATAR_CROP)).crop(av.getbbox()[:2] + (av.getbbox()[2], AVATAR_CROP))
    scale = h * 0.94 / av.height
    av = av.resize((round(av.width * scale), round(av.height * scale)), Image.LANCZOS)
    cx = w // 2 + ((0, -150, 150)[i % 3] if i else 0)
    card = Image.new("RGBA", (w, h), BG)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    for r in range(int(h * 0.75), 0, -8):   # spotlight behind him
        d.ellipse([cx - r, h * 0.55 - r, cx + r, h * 0.55 + r],
                  fill=CYAN[:3] + (int(70 * (1 - r / (h * 0.75)) ** 2),))
    card = Image.alpha_composite(card, glow)
    card.alpha_composite(av, (cx - av.width // 2, h - av.height))
    return card.convert("RGB")


def _cover_fit(img: Image.Image, w: int, h: int) -> Image.Image:
    """Scale and centre-crop to exactly w x h."""
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s) + 1, round(img.height * s) + 1), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def _fade(w: int, h: int, top_alpha: int, bottom_alpha: int) -> Image.Image:
    """Vertical BG-coloured gradient, for melting a picture into the slide."""
    col = Image.linear_gradient("L").resize((w, h))            # 0 at the top, 255 at the bottom
    alpha = col.point(lambda v: round(top_alpha + (bottom_alpha - top_alpha) * v / 255))
    layer = Image.new("RGBA", (w, h), BG[:3] + (0,))
    layer.putalpha(alpha)
    return layer


# ── Drawing ────────────────────────────────────────────────────────

def _wrap(draw, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and _tlen(draw, trial, font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def _centered(draw, y: int, lines: list[str], font, fill, gap: int) -> int:
    """Draw centred lines from y; returns the y under the last one."""
    for line in lines:
        draw.text(((W - _tlen(draw, line, font)) // 2, y), line, font=font, fill=fill)
        y += font.size + gap
    return y


def _brand(draw, y: int) -> None:
    """EPIFANI AI between two rules."""
    f = _font(34, bold=True)
    a, b = "EPIFANI ", "AI"
    tw = _tlen(draw, a + b, f)
    x = (W - tw) // 2
    draw.text((x, y), a, font=f, fill=WHITE)
    draw.text((x + _tlen(draw, a, f), y), b, font=f, fill=CYAN)
    for x0, x1 in ((x - 150, x - 28), (x + tw + 28, x + tw + 150)):
        draw.line([(x0, y + 22), (x1, y + 22)], fill=CYAN[:3] + (150,), width=3)


def _base() -> Image.Image:
    return Image.alpha_composite(Image.new("RGBA", (W, H), BG), _glow_layer(W, H, CYAN[:3], 0.06))


def _with_picture(picture: Image.Image | None, pic_h: int = 600) -> Image.Image:
    """Brand background with the picture along the bottom, faded in from the top."""
    img = _base()
    if picture:
        img.paste(_cover_fit(picture, W, pic_h), (0, H - pic_h))
        img.alpha_composite(_fade(W, 300, 255, 0), (0, H - pic_h))
    return img


def _save(img: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, "JPEG", quality=92)  # Instagram's API only takes JPEG
    return path


def build_cover(title: str, picture: Image.Image | None, path: Path) -> Path:
    img = _base()
    if picture:
        img.paste(_cover_fit(picture, W, H) if picture.height >= H else picture)
        img.alpha_composite(_fade(W, 900, 0, 255), (0, H - 900))
        img.alpha_composite(Image.new("RGBA", (W, 360), BG[:3] + (170,)), (0, H - 360))
    draw = ImageDraw.Draw(img)
    f = _font(84, bold=True)
    lines = _wrap(draw, title, f, W - 2 * PAD)
    y = H - 110 - len(lines) * (f.size + 12)
    _brand(draw, y - 84)
    _centered(draw, y, lines, f, WHITE, 12)
    return _save(img, path)


def _body(picture: Image.Image | None, headline: str, blocks: list[tuple], path: Path) -> Path:
    """A numbered slide: headline, then (text, font, fill, space above) blocks, each wrapped and
    centred. With a picture the text sits at the top; without one it is centred on the slide."""
    img = _with_picture(picture)
    draw = ImageDraw.Draw(img)
    fh = _font(68, bold=True)
    rows = [(_wrap(draw, headline, fh, W - 2 * PAD), fh, WHITE, 0)]
    rows += [(_wrap(draw, text, font, W - 2 * PAD - 40), font, fill, above) for text, font, fill, above in blocks]
    height = sum(above + len(lines) * (font.size + 12) for lines, font, _, above in rows)
    y = 170 if picture else max(170, (H - height) // 2)
    _brand(draw, y - 100)
    for lines, font, fill, above in rows:
        y = _centered(draw, y + above, lines, font, fill, 12)
    return _save(img, path)


def build_point(n: int, point: dict, picture: Image.Image | None, path: Path) -> Path:
    fl, soft = _font(40), (255, 255, 255, 215)
    blocks = [(line, fl, soft, 34 if i == 0 else 0) for i, line in enumerate(point["lines"])]
    blocks.append((point["takeaway"], _font(40, bold=True), CYAN, 22))
    return _body(picture, f"{n}. {point['headline']}", blocks, path)


def build_cta(n: int, picture: Image.Image | None, path: Path) -> Path:
    fl, soft = _font(40), (255, 255, 255, 215)
    return _body(picture, f"{n}. Check Your Read Against the Model", [
        ("I built an AI that reads every match this way.", fl, soft, 34),
        ("Every call goes public before kickoff.", fl, soft, 0),
        ("The misses stay up too.", fl, soft, 0),
        ("Free at", _font(40, bold=True), CYAN, 22),
        (SITE, _font(84, bold=True), WHITE, 0),
    ], path)


def build_slideshow(topic: str, feedback: str = "", out_dir: Path | None = None) -> dict:
    """Write, illustrate and render one slideshow.
    Returns {"topic", "title", "paths": [jpg...], "caption", "copy"}."""
    copy = write_copy(topic, feedback)
    out_dir = out_dir or SLIDES_DIR / f"{date.today():%Y-%m-%d}"
    cover = _picture(copy.get("cover_image", "")) or _avatar_card(W, H - 330)
    paths = [build_cover(copy["title"], cover, out_dir / "slide_00.jpg")]
    for i, p in enumerate(copy["points"], 1):
        pic = _picture(p.get("image", "")) or _avatar_card(W, 600, i)
        paths.append(build_point(i, p, pic, out_dir / f"slide_{i:02d}.jpg"))
    cta = _cta_picture() or _avatar_card(W, 600)
    paths.append(build_cta(N_POINTS + 1, cta, out_dir / f"slide_{N_POINTS + 1:02d}.jpg"))
    return {"topic": topic, "title": copy["title"], "paths": [str(p) for p in paths],
            "caption": caption_for(copy), "copy": copy}
