"""
Reusable scenes for the data reels, so a new reel is a short file: compute the figures, then list
scenes. Each scene draws itself for a time t (seconds since it started) and lists its own sound effects.

    render([Hook(...), Balls(...), Bars(...), End(...)], out_path, source="Data: ...")

Layout: 1080x1920. Text stays between y=180 and y=1560 (Reels, TikTok and Shorts cover the bottom with
their own captions) and left of x=880 for anything that matters (their buttons sit on the right edge).
"""
import math
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.reels import lang, sound, voice
from core.reels.lang import T

ENGINE = Path(__file__).resolve().parents[2]
OUT_DIR = ENGINE / "assets" / "output" / "reels"
FONT = ENGINE / "assets" / "fonts" / "UbuntuSans-VariableFont.ttf"
AVATAR = ENGINE / "assets" / "character" / "character_open.png"

W, H, FPS = 1080, 1920, 30
BG = (10, 10, 12)
CYAN = (0, 242, 255)
GREEN = (0, 255, 136)
RED = (255, 72, 96)
WHITE = (255, 255, 255)
GREY = (140, 140, 150)
DIM = (40, 40, 48)
MAX_TEXT_W = 900

_fonts: dict = {}


def font(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    key = (size, weight)
    if key not in _fonts:
        f = ImageFont.truetype(str(FONT), size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        _fonts[key] = f
    return _fonts[key]


def ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def direction() -> bool:
    """REEL_DIRECTION=on turns on the directed look (wind-up and settle on moves, one bright spot, a slow camera,
    a silent beat before the answer). Off by default, so the reels that post every day only change when it is set."""
    return os.getenv("REEL_DIRECTION", "off").strip().lower() in ("on", "1", "true", "yes")


def ease_io(t: float) -> float:
    """Slow start and slow stop (things in real life speed up and slow down)."""
    t = min(max(t, 0.0), 1.0)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def spring(u: float) -> float:
    """0 -> 1 like a damped spring: about 5% past the end, one small swing back, settled by u = 1."""
    if u <= 0:
        return 0.0
    if u >= 1.2:
        return 1.0
    return 1 - math.exp(-7 * u) * (math.cos(7.14 * u) + 0.98 * math.sin(7.14 * u))


def grow(t: float, dur: float = 0.8) -> float:
    """A growing move with direction: a short pull-back first (negative values), then out on a spring that
    overshoots a little and settles. Ends near the same time as ease(t / dur)."""
    wind = 0.14
    if t <= 0:
        return 0.0
    if t < wind:
        return -0.06 * math.sin(math.pi * t / wind)
    return spring((t - wind) / dur * 1.25)


def pop(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def mix(c1, c2, a: float):
    a = min(max(a, 0.0), 1.0)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def wrap(d: ImageDraw.ImageDraw, text: str, f, max_w: int = MAX_TEXT_W) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        nxt = f"{cur} {w}".strip()
        if cur and d.textlength(nxt, font=f) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + ([cur] if cur else [])


def text_c(d, y: float, s: str, f, fill, alpha: float = 1.0, max_w: int = MAX_TEXT_W) -> float:
    """Centred, wrapped text; returns the y below it."""
    for line in wrap(d, s, f, max_w):
        w = d.textlength(line, font=f)
        d.text(((W - w) / 2, y), line, font=f, fill=mix(BG, fill, alpha))
        y += f.size * 1.18
    return y


def read_time(text: str) -> float:
    """Seconds a line must stay fully on screen to be read: a second to notice it, then ~3 words a second."""
    return 1.0 + 0.33 * len(text.split()) if text else 0.0


def ball(d, cx: float, cy: float, r: float, col, good: bool) -> None:
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    k, wd = r * 0.45, max(3, int(r / 5))
    if good:
        d.line([(cx - k, cy), (cx - k * 0.25, cy + k * 0.7), (cx + k, cy - k * 0.6)], fill=BG, width=wd)
    else:
        d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=BG, width=wd)
        d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=BG, width=wd)


# ----------------------------------------------------------------------------- scenes

@dataclass
class Hook:
    """Big title lines popping in, then a smaller line or two. Visible from frame 1."""
    lines: list            # [(text, size, color)]
    subs: list = field(default_factory=list)   # [(text, size, color)]
    dur: float = 2.8
    y: int = 520
    say: str = ""          # spoken line (only when REEL_VOICE is on)
    say_at: float = 0.15

    def __post_init__(self):
        # the first sub-line fades in by ~1.25 s; give it reading time, but keep the opening quick
        if self.subs:
            self.dur = min(3.5, max(self.dur, 1.25 + read_time(self.subs[0][0])))

    def draw(self, d, img, t):
        t += 0.45                      # already on screen in the first frame (the feed starts there)
        y = self.y
        for i, (s, size, col) in enumerate(self.lines):
            st = i * 0.35
            f = font(max(8, int(size * pop((t - st) / 0.6))))
            # wrap at the final size and only scale the letters, so the pop's overshoot never adds a line
            for line in wrap(d, s, font(size)):
                w = d.textlength(line, font=f)
                d.text(((W - w) / 2, y + (size - f.size) / 2), line, font=f,
                       fill=mix(BG, col, ease((t - st) / 0.5)))
                y += size * 1.18
            y += size * 0.1
        y += 60
        for s, size, col in self.subs:
            y = text_c(d, y, s, font(size, "Medium"), col, ease((t - 1.2) / 0.5)) + 10

    def cam(self, t):
        """(zoom, x, y): the reel opens slightly close and pulls back."""
        return 1.06 - 0.06 * ease_io(t / 1.6), W / 2, self.y + 150

    def events(self, t0):
        return []


@dataclass
class Balls:
    """A grid of results dropping in one by one (tick = good, cross = bad) with a running counter."""
    title: str
    counter: object         # callable (shown, bad_so_far) -> str
    items: list             # [bool good]
    caption: str = ""       # line under the grid once it's full
    circle: list = field(default_factory=list)   # indexes to ring at the end
    cols: int = 10
    fill_secs: float = 4.5
    dur: float = 8.0
    good_word: str = ""
    bad_word: str = ""
    say: str = ""
    say_at: float = 0.3
    counter_color: tuple = RED   # GREEN when the counter counts the good outcome

    def __post_init__(self):
        # the final count lands at 0.6 + fill_secs; the caption fades in a second later
        tail = (1.4 + read_time(self.caption)) if self.caption else 2.2
        self.dur = max(self.dur, 0.6 + self.fill_secs + tail)

    def _xy(self, k):
        cell = 74
        x0 = (W - cell * (self.cols - 1)) / 2 - 40
        return x0 + (k % self.cols) * cell, 560 + (k // self.cols) * cell

    def draw(self, d, img, t):
        n = len(self.items)
        shown = min(n, int(max(t - 0.6, 0) / self.fill_secs * n) + (1 if t > 0.6 else 0))
        bad = sum(1 for g in self.items[:shown] if not g)
        a = ease(t / 0.4)
        y = text_c(d, 200, self.title, font(50, "Medium"), WHITE, a)
        text_c(d, max(280, y + 10), self.counter(shown, bad), font(104), self.counter_color, a)
        for k, good in enumerate(self.items):
            cx, cy = self._xy(k)
            p = pop((t - (0.6 + k / n * self.fill_secs)) / 0.25)
            if p <= 0:
                d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=DIM)
            else:
                ball(d, cx, cy, 28 * p, GREEN if good else RED, good)
        rows = (n - 1) // self.cols + 1
        c = ease((t - self.fill_secs - 1.0) / 0.4)
        if c > 0:
            for k in self.circle:
                cx, cy = self._xy(k)
                d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), outline=mix(BG, WHITE, c), width=4)
            if self.caption:
                text_c(d, 560 + rows * 74 + 10, self.caption, font(44), WHITE, c)
        if self.good_word:            # legend: a small ball of each colour (the font has no tick/cross glyphs)
            yl = 560 + rows * 74 + (150 if self.caption else 30)
            lf = font(34, "Regular")
            w1, w2 = d.textlength(self.good_word, font=lf), d.textlength(self.bad_word, font=lf)
            x = (W - (w1 + w2 + 2 * 44 + 60)) / 2
            ball(d, x + 16, yl + 20, 16, mix(BG, GREEN, a), True)
            d.text((x + 44, yl), self.good_word, font=lf, fill=mix(BG, GREY, a))
            x += 44 + w1 + 60
            ball(d, x + 16, yl + 20, 16, mix(BG, RED, a), False)
            d.text((x + 44, yl), self.bad_word, font=lf, fill=mix(BG, GREY, a))

    def events(self, t0):
        n, ev, good_n = len(self.items), [], 0
        total_good = max(1, sum(self.items))
        for k, good in enumerate(self.items):
            t = t0 + 0.6 + k / n * self.fill_secs
            if good:
                good_n += 1
                ev.append((t, "pop", {"pitch": good_n / total_good}))
            else:
                ev.append((t, "thud", {}))
        ev.append((t0 + 0.6 + self.fill_secs + 0.2, "bell", {"freq": 880.0}))
        if self.circle:
            ev.append((t0 + self.fill_secs + 1.0, "whoosh", {}))
        return ev


@dataclass
class Bars:
    """Horizontal bars growing one after another; good bars green, bad bars red."""
    title: str
    bars: list              # [{"label", "frac" 0-1, "value" text, "sub" text, "good" bool}]
    note: str = ""
    dur: float = 5.0
    gap: float = 0.55
    say: str = ""
    say_at: float = 0.3
    last_pause: float = 0.0   # extra wait before the last bar, so the answer lands on its own

    def __post_init__(self):
        n = len(self.bars)
        last_bar = self.start(n - 1) + 0.9 + 2.0          # last value shown and read
        note = (self.start(n - 1) + self.gap + 0.6 + 0.5 + read_time(self.note)) if self.note else 0.0
        self.dur = max(self.dur, last_bar, note)

    def start(self, k: int) -> float:
        """When bar k starts growing."""
        return 0.4 + k * self.gap + (self.last_pause if k == len(self.bars) - 1 else 0.0)

    def winner(self) -> int:
        """The bar the reel is about: the last one when it is held back for the answer, else the longest."""
        n = len(self.bars)
        return n - 1 if self.last_pause > 0 else max(range(n), key=lambda k: self.bars[k]["frac"])

    def focus(self, t: float) -> float:
        """0 -> 1 as the answer lands; with direction on, the other bars dim and the camera moves in."""
        if not direction():
            return 0.0
        return ease_io((t - self.start(self.winner()) - 0.9) / 0.5)

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        y = text_c(d, 220, self.title, font(58), WHITE, a)
        n = len(self.bars)
        row = min(300, int((1380 - y) / max(1, n)))
        big = row >= 260
        full = 760
        directed, win, foc = direction(), self.winner(), self.focus(t)
        for k, b in enumerate(self.bars):
            yy = y + 40 + k * row
            st = self.start(k)
            dim = 0.6 * foc if k != win else 0.0          # one bright spot: the rest fall back
            col = mix(GREEN if b.get("good") else RED, BG, dim)
            d.text((100, yy), b["label"], font=font(48 if big else 40, "Medium"),
                   fill=mix(BG, mix(WHITE, BG, dim), ease((t - st) / 0.3)))
            bh = 90 if big else 60
            by = yy + (70 if big else 56)
            d.rounded_rectangle((100, by, 100 + full, by + bh), radius=bh // 4, fill=DIM)
            stub, target = bh // 2, max(bh // 2, full * b["frac"])
            if directed:
                g = grow(t - st, 0.8)
                width = stub * (1 + 5 * g) if g < 0 else stub + (target - stub) * g
                if t > st:
                    d.rounded_rectangle((100, by, 100 + max(stub * 0.6, width), by + bh), radius=bh // 4, fill=col)
                if k == win:
                    self._spot = (100 + target / 2, by + bh / 2)
            else:
                g = ease((t - st) / 0.8)
                if g > 0:
                    d.rounded_rectangle((100, by, 100 + max(bh // 2, full * b["frac"] * g), by + bh),
                                        radius=bh // 4, fill=col)
            ta = ease((t - st - 0.5) / 0.4)
            vf = font(56 if big else 44)
            if directed and k == win:                      # the answer's number lands with a little pop
                vf = font(max(8, int((56 if big else 44) * (0.6 + 0.4 * pop((t - st - 0.5) / 0.45)))))
            d.text((100, by + bh + 12), b["value"], font=vf, fill=mix(BG, col, ta))
            if b.get("sub"):
                d.text((100 + d.textlength(b["value"], font=vf) + 28, by + bh + 22), b["sub"],
                       font=font(38 if big else 32, "Regular"), fill=mix(BG, mix(GREY, BG, dim), ta))
        if self.note:
            text_c(d, 1400, self.note, font(46, "Medium"), CYAN, ease((t - self.start(n - 1) - self.gap - 0.6) / 0.5))

    def spot(self, t):
        """(x, y, strength) of the one bright spot, for the vignette in render()."""
        x, y = getattr(self, "_spot", (W / 2, H / 2))
        return x, y, self.focus(t)

    def cam(self, t):
        """(zoom, x, y): a slow push in toward the answer once it has landed."""
        x, y = getattr(self, "_spot", (W / 2, H / 2))
        return 1 + 0.06 * ease_io((t - self.start(self.winner()) - 0.7) / 2.4), x, y

    def events(self, t0):
        ev = [(t0, "whoosh", {})]
        n = len(self.bars)
        if self.last_pause >= 0.6 and direction():   # build-up, then a beat of silence, then the answer hits
            ev.append((t0 + self.start(n - 1) - 1.05, "riser", {"length": 0.8}))
            ev.append((t0 + self.start(n - 1) - 0.25, "hush", {"length": 0.95}))
        elif self.last_pause >= 0.6:   # build-up before the answer
            ev.append((t0 + self.start(n - 1) - 0.8, "riser", {"length": 0.8}))
        for k, b in enumerate(self.bars):
            ev.append((t0 + self.start(k) + 0.8, "pop" if b.get("good") else "thud",
                       {"pitch": 0.8} if b.get("good") else {}))
        if self.last_pause >= 0.6:
            ev.append((t0 + self.start(n - 1) + 0.8, "bell", {"freq": 880.0}))
        return ev


@dataclass
class End:
    """The question for the comments, a bouncing arrow, the avatar and the site."""
    lines: list            # [(text, size, color)]
    cta: str = ""          # default: "Comment below" in the reel's language
    dur: float = 3.6
    say: str = ""
    say_at: float = 0.3

    def draw(self, d, img, t):
        y = 470
        for i, (s, size, col) in enumerate(self.lines):
            y = text_c(d, y, s, font(size, "Bold" if i else "Medium"), col, ease((t - i * 0.3) / 0.5)) + 8
        c = ease((t - 1.0) / 0.5)
        y = text_c(d, y + 40, self.cta or T("Comment below"), font(58, "Medium"), WHITE, c)
        yb = y + 30 + 14 * math.sin(t * 6)
        d.polygon([(W / 2 - 34, yb), (W / 2 + 34, yb), (W / 2, yb + 44)], fill=mix(BG, WHITE, c))
        av = _avatar()
        if av is not None:
            p = pop((t - 0.6) / 0.5)
            if p > 0:
                a2 = av.resize((max(1, int(av.width * p)), max(1, int(av.height * p))))
                img.paste(a2, (int(W / 2 - a2.width / 2), int(1560 - a2.height)), a2)
        text_c(d, 1580, "epifanii.com", font(44, "Medium"), GREY, ease((t - 1.2) / 0.5))

    def events(self, t0):
        return [(t0 - 0.1, "whoosh", {}), (t0 + 1.0, "bell", {"freq": 660.0})]


_avatar_cache: list = []


def _avatar():
    if not _avatar_cache:
        im = None
        if AVATAR.exists():
            av = Image.open(AVATAR).convert("RGBA")
            w = int(av.width * 460 / av.height)
            im = av.resize((w, 460)).crop((0, 0, w, 420))
        _avatar_cache.append(im)
    return _avatar_cache[0]


# ----------------------------------------------------------------------------- render

def _voice_lines(scenes: list) -> list:
    """Speak each scene's `say` when REEL_VOICE is on; a scene is
    lengthened when its speech would run past its end. Returns [(scene_index, at, samples, sr)]."""
    if not voice.enabled():
        return []
    out = []
    for i, s in enumerate(scenes):
        for at, text in [(getattr(s, "say_at", 0.3), getattr(s, "say", ""))]:
            r = voice.speak(text)
            if r is None:
                continue
            smp, sr = r
            out.append((i, at, smp, sr))
            s.dur = max(s.dur, at + len(smp) / sr + 0.5)
    return out


_masks: dict = {}


def _spot_mask(x: float, y: float) -> Image.Image:
    """Grey-level mask: white in an oval around (x, y), falling to black away from it (cached per spot)."""
    key = (int(x) // 8, int(y) // 8)
    if key not in _masks:
        small = Image.new("L", (W // 8, H // 8), 0)
        sd = ImageDraw.Draw(small)
        cx, cy = x / 8, y / 8
        for i in range(24, 0, -1):                 # soft-edged oval, built from rings
            rx, ry = 62 + i * 3.2, 34 + i * 2.6
            sd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=int(255 * (1 - i / 24) ** 0.7))
        _masks[key] = small.resize((W, H), Image.BILINEAR)
    return _masks[key]


def _direct(img: Image.Image, scene, t: float) -> Image.Image:
    """Directed look on a finished frame: darken around the scene's bright spot, then the camera move."""
    spot = getattr(scene, "spot", None)
    if spot:
        x, y, s = spot(t)
        if s > 0.01:
            dark = Image.blend(Image.new("RGB", (W, H), BG), img, 1 - 0.45 * s)
            img = Image.composite(img, dark, _spot_mask(x, y))
    cam = getattr(scene, "cam", None)
    if cam:
        z, x, y = cam(t)
        if z > 1.001:
            cw, ch = W / z, H / z
            x0 = min(max(x - cw / 2, 0), W - cw)
            y0 = min(max(y - ch / 2, 0), H - ch)
            img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    return img


def render(scenes: list, out: Path, source: str = "") -> Path:
    """Draw every scene in order, add the soundtrack, write an H.264 MP4 (what all three platforms take)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    spoken = _voice_lines(scenes)
    starts, t0 = [], 0.0
    for s in scenes:
        starts.append(t0)
        t0 += s.dur
    total = t0
    events = [e for s, st in zip(scenes, starts) for e in s.events(st)]
    first_beat = scenes[0].dur if isinstance(scenes[0], Hook) else 0.0
    voice_track = [(starts[i] + at, smp, sr) for i, at, smp, sr in spoken]
    wav = sound.write_wav(out.with_suffix(".wav"), total, events, drums_from=first_beat, voice=voice_track)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav), "-shortest",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac",
         "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    assert ff.stdin is not None
    k = 0
    for n in range(int(total * FPS)):
        t = n / FPS
        while k + 1 < len(scenes) and t >= starts[k + 1]:
            k += 1
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        scenes[k].draw(d, img, t - starts[k])
        if direction():
            img = _direct(img, scenes[k], t - starts[k])
            d = ImageDraw.Draw(img)
        if source and not isinstance(scenes[k], (Hook, End)):
            text_c(d, 1610, source, font(24, "Regular"), (90, 90, 100), max_w=980)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    wav.unlink(missing_ok=True)
    return out


pct = lang.pct            # 45% / 45 %
ordinal = lang.ordinal    # 17th / 17.º


DATA_NOTE = "Data: Epifani's match database, tables rebuilt from results (points deductions ignored)."


def make_captions(hook: str, long: str, short: str, question: str, yt_title: str, tags: str) -> dict:
    """Per platform, in the shape core/social_publish.publish() posts: {platform: {caption, hashtags}}.
    YouTube takes the caption's first line as the Short's title. Spanish captions link the Spanish site."""
    note, site = T(DATA_NOTE), ("epifanii.com/es" if lang.es() else "epifanii.com")
    if lang.es() and voice.enabled() and not os.getenv("REEL_VOICE_ES", voice.ES_DEFAULT).startswith(("ef_", "em_")):
        site += f"\n{voice.VOICE_CREDIT}"     # the Spanish voice's licence asks for a credit
    return {
        "instagram": {"caption": f"{hook} {long}\n\n{question} 👇\n\n{note} {site}",
                      "hashtags": tags},
        "tiktok": {"caption": f"{hook} {short} {question} 👇", "hashtags": tags + " #fyp"},
        "youtube": {"caption": f"{yt_title} #shorts\n\n{long}\n\n{question}\n\n{note} {site}",
                    "hashtags": tags},
    }


def finish(name: str, title: str, scenes: list, source: str, caps: dict, facts: dict) -> dict:
    """Render the reel and save its figures; returns what the daemon needs."""
    import json
    out = render(scenes, OUT_DIR / f"{name}{lang.suffix()}.mp4", source)
    (OUT_DIR / f"{name}{lang.suffix()}.json").write_text(json.dumps({"facts": facts, "captions": caps}, indent=1, default=str))
    return {"name": name, "title": title, "video_path": str(out), "captions": caps, "facts": facts}
