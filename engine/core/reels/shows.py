"""
More ways to show the working-out in a reel, so it isn't always a grid of balls. Same contract as the
scenes in kit.py (dur, draw(d, img, t), events(t0), optional say/say_at), each with its own sounds:

    Slips      bet slips landing on a pile and stamped WON / DRAW / LOST       (paper, stamp)
    ScoreRace  a split-flap scoreboard flicking through real results while the
               scorelines race each other in a ranking                          (flaps, whistle, crowd)
    Plinko     matches dropping through a peg board into result bins            (peg taps, clinks)
    Tug        a tug of war between two answers, one real case per pull         (pops, riser, whistles)
    Gauge      a dial whose needle swings to each value, ticking as it goes      (ticks, pops, riser)
    Ladder     teams dropping onto their points total, a line to beat           (pops, stamps)
    MapReveal  a map of Europe, leagues lighting up on their cities             (clinks, riser, bell)
"""
import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from core.reels import clubs, lang
from core.reels.lang import T
from core.reels.kit import (BG, CYAN, GREEN, GREY, RED, W, WHITE, ease, font, mix, pop, read_time,
                            text_c, ball)

AMBER = (255, 190, 60)
PAPER = (238, 236, 228)
INK = (28, 28, 34)


def _accel_times(n: int, start: float, span: float, shape: float = 0.55, slow: int = 0,
                 slow_gap: float = 1.0) -> list:
    """n moments: the first `slow` ones `slow_gap` apart (time to read them), the rest over what is left
    of `span`, far apart at first and quicker and quicker after (shape < 1)."""
    out = [start + i * slow_gap for i in range(min(slow, n))]
    rest = n - len(out)
    if rest:
        base = out[-1] + slow_gap if out else start
        left = max(1.0, span - len(out) * slow_gap)
        out += [base + left * (k / max(1, rest - 1)) ** shape for k in range(rest)]
    return out


def _rich(d, x, y, parts, f, alpha=1.0):
    """Draw [(text, colour)] on one line from x; returns the end x."""
    for s, col in parts:
        d.text((x, y), s, font=f, fill=mix(BG, col, alpha))
        x += d.textlength(s, font=f)
    return x


def _rich_c(d, y, parts, f, alpha=1.0):
    w = sum(d.textlength(s, font=f) for s, _ in parts)
    return _rich(d, (W - w) / 2, y, parts, f, alpha)


# ----------------------------------------------------------------------------- bet slips

@dataclass
class Slips:
    """Real bet slips landing one by one (slow, then a flurry), each stamped with how it ended."""
    title: str
    slips: list             # [{"home", "away" (file names), "odds" float, "score" "2-1", "res" "W"/"D"/"L", "meta"}]
    counter: object         # callable (stamped, not_won) -> str
    caption: str = ""
    span: float = 6.0       # seconds from the first slip to the last
    dur: float = 8.0
    say: str = ""
    say_at: float = 0.3

    def __post_init__(self):
        n = len(self.slips)
        self._t = _accel_times(n, 0.7, self.span, 0.5, slow=3, slow_gap=1.1)
        gaps = [b - a for a, b in zip(self._t, self._t[1:])] + [0.6]
        self._st = [t + min(0.5, 0.55 * g) for t, g in zip(self._t, gaps)]     # when each gets its stamp
        self._end = self._st[-1]
        tail = (1.3 + read_time(self.caption)) if self.caption else 2.0
        self.dur = max(self.dur, self._end + tail)
        rng = np.random.default_rng(11)
        self._jit = [(int(rng.integers(-26, 27)), int(rng.integers(-14, 15))) for _ in range(n)]
        self._cache: dict = {}

    def _slip(self, k: int, done: bool) -> Image.Image:
        key = (k, done)
        if key not in self._cache:
            s = self.slips[k]
            im = Image.new("RGBA", (860, 380), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, 859, 379), radius=24, fill=PAPER + (255,))
            d.text((36, 22), s.get("meta", ""), font=font(30, "Medium"), fill=(110, 110, 118))
            for row, team in ((0, s["home"]), (1, s["away"])):
                y = 76 + row * 72
                d.rounded_rectangle((36, y + 6, 58, y + 52), radius=6, fill=clubs.colour(team), outline=(150, 150, 156), width=2)
                nm = clubs.name(team)
                f = font(46)
                while d.textlength(nm, font=f) > 520 and f.size > 30:
                    f = font(f.size - 2)
                d.text((74, y + (46 - f.size) // 2), nm, font=f, fill=INK)
            d.rounded_rectangle((640, 78, 824, 204), radius=18, fill=(20, 20, 26))
            d.text((662, 86), T("ODDS"), font=font(24, "Medium"), fill=(150, 150, 160))
            of = font(62)
            o = f"{s['odds']:.2f}"
            d.text((732 - d.textlength(o, font=of) / 2, 116), o, font=of, fill=CYAN)
            for x in range(36, 824, 22):
                d.line((x, 232, x + 11, 232), fill=(190, 188, 180), width=3)
            if done:
                d.text((36, 252), T("Full time"), font=font(32, "Medium"), fill=(110, 110, 118))
                d.text((36, 290), s["score"], font=font(64), fill=INK)
            self._cache[key] = im
        return self._cache[key]

    def _stamp(self, res: str, scale: float) -> Image.Image:
        key = ("stamp", res, round(scale, 2))
        if key not in self._cache:
            word, col = {"W": (T("WON"), GREEN), "D": (T("DRAW"), AMBER), "L": (T("LOST"), RED)}[res]
            col = tuple(int(c * 0.85) for c in col) if res == "W" else col
            f = font(70)
            while f.size > 40 and ImageDraw.Draw(Image.new("L", (1, 1))).textlength(word, font=f) > 290:
                f = font(f.size - 4)          # longer words (PERDIDA) shrink to fit the stamp
            im = Image.new("RGBA", (330, 126), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((6, 6, 323, 119), radius=16, outline=col + (235,), width=10)
            tw = d.textlength(word, font=f)
            d.text(((330 - tw) / 2, 16), word, font=f, fill=col + (235,))
            im = im.rotate(-13 if res != "W" else 9, resample=Image.BICUBIC, expand=True)
            if scale != 1:
                im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
            self._cache[key] = im
        return self._cache[key]

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        y = text_c(d, 200, self.title, font(50, "Medium"), WHITE, a)
        stamped = [k for k, st in enumerate(self._st) if t >= st]
        res = [self.slips[k]["res"] for k in stamped]
        text_c(d, max(280, y + 10), self.counter(len(stamped), sum(r != "W" for r in res)), font(96), RED, a)
        shown = [k for k, t0 in enumerate(self._t) if t >= t0]
        for k in shown[-5:]:
            jx, jy = self._jit[k]
            slide = ease((t - self._t[k]) / 0.22)
            cx = 540 + jx + (1 - slide) * 900
            cy = 760 + jy
            done = t >= self._st[k]
            sl = self._slip(k, done)
            img.paste(sl, (int(cx - 430), int(cy - 190)), sl)
            if done:
                sc = 1 + 0.6 * (1 - ease((t - self._st[k]) / 0.12))
                stp = self._stamp(self.slips[k]["res"], round(sc, 1))
                img.paste(stp, (int(cx + 160 - stp.width / 2), int(cy + 110 - stp.height / 2)), stp)
        f = font(46, "Medium")
        won, dr, lost = res.count("W"), res.count("D"), res.count("L")
        _rich_c(d, 1030, [(T("Won {k}", k=won), GREEN), ("   ·   ", GREY), (T("Draw {k}", k=dr), AMBER),
                          ("   ·   ", GREY), (T("Lost {k}", k=lost), RED)], f, a)
        if self.caption:
            text_c(d, 1130, self.caption, font(50), WHITE, ease((t - self._end - 0.6) / 0.4))

    def events(self, t0):
        ev = []
        for k, (t, st) in enumerate(zip(self._t, self._st)):
            gap = (self._t[k + 1] - t) if k + 1 < len(self._t) else 1.0
            if gap > 0.16 or k % 3 == 0:
                ev.append((t0 + t, "paper", {}))
            ev.append((t0 + st, "stamp", {}))
            if self.slips[k]["res"] == "L" and gap > 0.25:
                ev.append((t0 + st + 0.05, "thud", {}))
        ev.append((t0 + self._end + 0.3, "bell", {"freq": 880.0}))
        return ev


# ----------------------------------------------------------------------------- scoreboard race

@dataclass
class ScoreRace:
    """A split-flap scoreboard flicks through real results while the scorelines race in a ranking
    (counts in date order, so the lead can change hands); the winner is held, then lit."""
    title: str
    labels: list            # scorelines, e.g. ["1-1", "1-0", ...]
    curves: list            # [[count per label] per checkpoint], cumulative, in date order
    totals: list            # matches counted at each checkpoint
    board: list             # [(home, away, "2-1")] real results in date order, shown on the flap board
    note: str = ""
    race_secs: float = 7.0
    dur: float = 10.0
    say: str = ""
    say_at: float = 0.3

    def __post_init__(self):
        self._end = 0.9 + self.race_secs
        tail = 1.6 + (0.6 + read_time(self.note) if self.note else 1.5)
        self.dur = max(self.dur, self._end + tail)
        self._c = np.asarray(self.curves, dtype=float)
        self._win = int(np.argmax(self._c[-1]))
        self._flip = [0.9 + self.race_secs * (k / len(self.board)) for k in range(len(self.board))]

    def _u(self, t):
        return min(max((t - 0.9) / self.race_secs, 0.0), 1.0)

    def _counts(self, t):
        x = self._u(t) * (len(self._c) - 1)
        i = int(min(x, len(self._c) - 2))
        f = x - i
        c = self._c[i] * (1 - f) + self._c[i + 1] * f
        tot = self.totals[i] * (1 - f) + self.totals[i + 1] * f
        return c, tot

    def _hard_rank(self, t):
        c, _ = self._counts(t)
        order = sorted(range(len(c)), key=lambda i: (-c[i], i))
        r = np.empty(len(c))
        r[order] = np.arange(len(c))
        return r

    def _rank(self, t):
        """Places, averaged over the last 0.3 s, so a swap glides instead of jumping."""
        return np.mean([self._hard_rank(t - 0.03 * k) for k in range(10)], axis=0)

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        text_c(d, 190, self.title, font(50, "Medium"), WHITE, a)
        # flap board
        d.rounded_rectangle((70, 290, 1010, 430), radius=20, fill=(22, 22, 28))
        k = max(0, min(len(self.board) - 1, int(np.searchsorted(self._flip, t, side="right")) - 1))
        if t >= self._flip[0]:
            h, aw, sc = self.board[k] if t < self._end else self.board[-1]
            fl = ease((t - self._flip[k]) / 0.07) if t < self._end else 1.0
            nf, sf = font(42), font(64)
            hn, an = clubs.name(h), clubs.name(aw)
            while max(d.textlength(hn, font=nf), d.textlength(an, font=nf)) > 300 and nf.size > 28:
                nf = font(nf.size - 2)
            yy = 360 - 10 * (1 - fl)
            d.rounded_rectangle((96, 338, 110, 382), radius=4, fill=clubs.colour(h))
            d.text((124, yy - nf.size / 2 - 6), hn, font=nf, fill=mix(BG, WHITE, fl))
            sw = d.textlength(sc, font=sf)
            d.rounded_rectangle((540 - sw / 2 - 22, 312, 540 + sw / 2 + 22, 408), radius=12, fill=(8, 8, 10))
            d.text((540 - sw / 2, yy - 40), sc, font=sf, fill=mix(BG, AMBER, fl))
            aw_w = d.textlength(an, font=nf)
            d.text((956 - aw_w, yy - nf.size / 2 - 6), an, font=nf, fill=mix(BG, WHITE, fl))
            d.rounded_rectangle((970, 338, 984, 382), radius=4, fill=clubs.colour(aw))
        d.line((80, 360, 1000, 360), fill=(10, 10, 12), width=3)
        c, tot = self._counts(t)
        _rich_c(d, 450, [(T("Matches counted") + "  ", GREY), (lang.n(tot), WHITE)], font(44, "Medium"), a)
        # race
        top = max(1.0, float(c.max()))
        y0, row = 560, 128
        lit = ease((t - self._end - 0.4) / 0.3)
        lead = int(np.argmax(c))
        for i, lab in enumerate(self.labels):
            y = y0 + self._rank(t)[i] * row
            is_lead = i == lead
            col = GREEN if (i == self._win and lit > 0) else (CYAN if is_lead else (88, 92, 110))
            lf = font(int(64 * (1 + 0.15 * math.sin(math.pi * min(1, lit))) if i == self._win else 64))
            d.text((90, y + 14), lab, font=lf, fill=mix(BG, WHITE if is_lead else GREY, a))
            wbar = 620 * c[i] / top
            d.rounded_rectangle((270, y + 18, 270 + max(20, wbar), y + 86), radius=14, fill=mix(BG, col, a))
            share = c[i] / max(1.0, tot)
            d.text((270 + max(20, wbar) + 18, y + 26), lang.share(share, 1), font=font(44, "Medium"),
                   fill=mix(BG, WHITE if is_lead else GREY, a))
        if self.note:
            text_c(d, 1370, self.note, font(46, "Medium"), CYAN, ease((t - self._end - 1.0) / 0.5))

    def events(self, t0):
        ev = [(t0 + 0.6, "whistle", {"length": 0.5})]
        for k, ft in enumerate(self._flip):
            ev.append((t0 + ft, "flap", {"pitch": (k % 5) / 5}))
        lead = [int(np.argmax(r)) for r in self._c]
        for i in range(1, len(lead)):
            if lead[i] != lead[i - 1]:
                ev.append((t0 + 0.9 + self.race_secs * i / (len(lead) - 1), "whoosh", {}))
        ev.append((t0 + self._end - 1.2, "crowd", {"length": 3.2, "swell": 1.0}))
        ev.append((t0 + self._end + 0.4, "bell", {"freq": 880.0}))
        return ev


# ----------------------------------------------------------------------------- plinko

@dataclass
class Plinko:
    """Real matches dropping through a peg board, each into the bin of how it ended."""
    title: str
    outcomes: list          # bin index per ball, in drop order
    bins: list              # [(label, colour)] left to right
    caption: str = ""
    span: float = 6.0
    rows: int = 10
    dur: float = 9.0
    say: str = ""
    say_at: float = 0.3

    STEP = 0.085            # seconds per peg row
    FALL = 0.35             # last row to the pile

    def __post_init__(self):
        n, nb = len(self.outcomes), len(self.bins)
        self._t = _accel_times(n, 0.8, self.span, 0.55)
        self._land = [t + self.rows * self.STEP + self.FALL for t in self._t]
        self._end = max(self._land)
        tail = (1.3 + read_time(self.caption)) if self.caption else 2.0
        self.dur = max(self.dur, self._end + tail)
        rng = np.random.default_rng(7)
        self._dx = 62
        self._bx0, self._bw = 110, (W - 220) / nb
        self._paths, self._slot = [], []
        filled = [0] * nb
        for b in self.outcomes:
            while True:   # a random bounce path that ends over the right bin
                steps = rng.integers(0, 2, self.rows)
                x = 540 + (steps.sum() - self.rows / 2) * self._dx
                if self._bin_of(x) == b:
                    break
            self._paths.append(np.concatenate([[0], np.cumsum(steps)]))
            self._slot.append(filled[b])
            filled[b] += 1

    def _bin_of(self, x):
        return int(min(len(self.bins) - 1, max(0, (x - self._bx0) // self._bw)))

    def _peg_y(self, r):
        return 470 + r * 54

    def _slot_xy(self, b, k):
        per = int((self._bw - 30) // 26)
        x0 = self._bx0 + b * self._bw + (self._bw - per * 26) / 2 + 13
        return x0 + (k % per) * 26, 1388 - (k // per) * 25

    def _pos(self, i, u):
        """Ball i, u seconds after it was dropped."""
        p = self._paths[i]
        if u < self.rows * self.STEP:
            r = int(u / self.STEP)
            f = (u - r * self.STEP) / self.STEP
            xa = 540 + (p[r] - r / 2) * self._dx
            xb = 540 + (p[r + 1] - (r + 1) / 2) * self._dx
            ya, yb = self._peg_y(r) - 22, self._peg_y(r + 1) - 22
            return xa + (xb - xa) * f, ya + (yb - ya) * f - 16 * math.sin(math.pi * f)
        f = min(1.0, (u - self.rows * self.STEP) / self.FALL)
        x0 = 540 + (p[-1] - self.rows / 2) * self._dx
        y0 = self._peg_y(self.rows) - 22
        sx, sy = self._slot_xy(self.outcomes[i], self._slot[i])
        return x0 + (sx - x0) * ease(f), y0 + (sy - y0) * f * f

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        text_c(d, 200, self.title, font(50, "Medium"), WHITE, a)
        for r in range(self.rows):
            for j in range(r + 1):
                x = 540 + (j - r / 2) * self._dx
                y = self._peg_y(r)
                d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=mix(BG, (90, 94, 110), a))
        nb = len(self.bins)
        counts = [0] * nb
        for i, b in enumerate(self.outcomes):
            if t >= self._land[i]:
                counts[b] += 1
        for b, (lab, col) in enumerate(self.bins):
            x0 = self._bx0 + b * self._bw
            d.line((x0 + 6, 1240, x0 + 6, 1408), fill=mix(BG, (70, 72, 86), a), width=4)
            d.line((x0 + self._bw - 6, 1240, x0 + self._bw - 6, 1408), fill=mix(BG, (70, 72, 86), a), width=4)
            d.line((x0 + 6, 1408, x0 + self._bw - 6, 1408), fill=mix(BG, (70, 72, 86), a), width=4)
            f = font(44)
            hd = f"{lab} {counts[b]}"
            d.text((x0 + (self._bw - d.textlength(hd, font=f)) / 2, 1110), hd, font=f, fill=mix(BG, col, a))
        for i, b in enumerate(self.outcomes):
            u = t - self._t[i]
            if u < 0:
                continue
            x, y = self._pos(i, u)
            landed = t >= self._land[i]
            col = self.bins[b][1] if landed else WHITE
            d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=col)
        if self.caption:
            text_c(d, 1440, self.caption, font(44), WHITE, ease((t - self._end - 0.5) / 0.4))

    def events(self, t0):
        ev = []
        for i, t in enumerate(self._t):
            if i < 5:      # the first few balls: every peg tap; after that the clinks carry it
                for r in range(self.rows):
                    ev.append((t0 + t + r * self.STEP, "peg", {"pitch": (self._paths[i][r] % 4) / 4}))
            ev.append((t0 + self._land[i], "clink", {"pitch": self.outcomes[i] / max(1, len(self.bins) - 1)}))
        ev.append((t0 + self._end + 0.3, "bell", {"freq": 880.0}))
        return ev


# ----------------------------------------------------------------------------- tug of war

@dataclass
class Tug:
    """A tug of war between two answers: each real case pulls the knot to the side(s) it backs."""
    title: str
    left: tuple             # (label, colour)
    right: tuple
    items: list             # [{"label", "team" (file name), "l" bool, "r" bool}]
    caption: str = ""
    span: float = 6.5
    dur: float = 9.0
    say: str = ""
    say_at: float = 0.3

    def __post_init__(self):
        n = len(self.items)
        self._t = _accel_times(n, 0.9, self.span, 0.5, slow=3, slow_gap=1.0)
        self._end = self._t[-1] + 0.3
        tail = (1.6 + read_time(self.caption)) if self.caption else 2.2
        self.dur = max(self.dur, self._end + tail)
        diff, worst = 0, 1
        for it in self.items:
            diff += int(it["r"]) - int(it["l"])
            worst = max(worst, abs(diff))
        self._k = 260 / worst

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        text_c(d, 200, self.title, font(50, "Medium"), WHITE, a)
        live = [it for it, t0 in zip(self.items, self._t) if t >= t0]
        L, R = sum(it["l"] for it in live), sum(it["r"] for it in live)
        done = ease((t - self._end - 0.3) / 0.4)
        lwin, rwin = L > R, R > L
        for (lab, col), val, win, cx in ((self.left, L, lwin, 270), (self.right, R, rwin, 810)):
            big = font(int(150 * (1 + 0.18 * math.sin(math.pi * min(1, done))) if win else 150))
            s = str(val)
            d.text((cx - d.textlength(s, font=big) / 2, 470 - big.size / 2), s, font=big, fill=mix(BG, col, a))
            lf = font(44, "Medium")
            d.text((cx - d.textlength(lab, font=lf) / 2, 580), lab, font=lf, fill=mix(BG, WHITE, a))
        off = sum((int(it["r"]) - int(it["l"])) * self._k * ease((t - t0) / 0.25)
                  for it, t0 in zip(self.items, self._t) if t >= t0)
        ry = 880
        d.line((540, ry - 80, 540, ry + 80), fill=mix(BG, (90, 90, 100), a), width=4)
        x0, x1 = 60 + off, 1020 + off
        d.rounded_rectangle((x0, ry - 9, x1, ry + 9), radius=9, fill=mix(BG, (196, 164, 112), a))
        for x in range(int(x0) + 10, int(x1), 34):
            d.line((x, ry - 9, x + 14, ry + 9), fill=mix(BG, (150, 122, 80), a), width=4)
        kx = 540 + off
        d.polygon([(kx - 8, ry - 70), (kx + 8, ry - 70), (kx + 8, ry), (kx - 8, ry)], fill=mix(BG, WHITE, a))
        d.polygon([(kx + 8, ry - 70), (kx + 70, ry - 52), (kx + 8, ry - 34)], fill=mix(BG, RED, a))
        for (lab, col), x in ((self.left, x0), (self.right, x1)):
            d.ellipse((x - 26, ry - 26, x + 26, ry + 26), fill=mix(BG, col, a))
        if live and t < self._end + 0.3:
            it = live[-1]
            d.rounded_rectangle((90, 1020, 990, 1220), radius=24, fill=(24, 24, 30))
            d.rounded_rectangle((120, 1054, 140, 1104), radius=5, fill=clubs.colour(it["team"]))
            nf = font(50)
            d.text((160, 1050), clubs.name(it["team"]), font=nf, fill=WHITE)
            d.text((160 + d.textlength(clubs.name(it["team"]), font=nf) + 20, 1064), it["label"],
                   font=font(34, "Regular"), fill=GREY)
            sf = font(38, "Medium")
            x = 130
            for (lab, col), ok in ((self.left, it["l"]), (self.right, it["r"])):
                ball(d, x + 20, 1170, 20, GREEN if ok else RED, ok)
                d.text((x + 52, 1148), lab, font=sf, fill=WHITE if ok else GREY)
                x += 430
        n = len(self.items)
        _rich_c(d, 1270, [(T("Champions checked") + "  ", GREY), (T("{a} of {b}", a=len(live), b=n), WHITE)], font(42, "Medium"), a)
        if self.caption:
            text_c(d, 1370, self.caption, font(50, "Medium"), CYAN, done)

    def events(self, t0):
        ev = [(t0 + 0.5, "whistle", {"length": 0.5}),
              (t0 + self._end - 1.2, "riser", {"length": 1.2})]   # build-up to the final whistle
        for k, (it, t) in enumerate(zip(self.items, self._t)):
            gap = (self._t[k + 1] - t) if k + 1 < len(self._t) else 1.0
            if it["l"] != it["r"]:
                ev.append((t0 + t, "pop", {"pitch": 0.9 if it["l"] else 0.25}))
            elif gap > 0.2:
                ev.append((t0 + t, "thud", {}))
        e = t0 + self._end
        ev += [(e, "whistle", {"length": 0.22}), (e + 0.32, "whistle", {"length": 0.22}),
               (e + 0.64, "whistle", {"length": 0.7}), (e + 0.7, "bell", {"freq": 880.0})]
        return ev


# ----------------------------------------------------------------------------- dial

@dataclass
class Gauge:
    """A big dial: for each item the needle swings to its value (ticking as it goes); results pile up
    in a list below. The last item is the answer and waits a beat before its swing."""
    title: str
    items: list             # [{"label", "value" 0-1}] in order; the last is the answer
    lo: float = 0.3
    hi: float = 0.8
    mark: tuple = (0.5, "")      # label "" = "COIN FLIP" in the reel's language
    per: float = 1.7
    last_pause: float = 1.0
    note: str = ""
    dur: float = 8.0
    say: str = ""
    say_at: float = 0.3

    CX, CY, R = 540, 960, 360

    def __post_init__(self):
        n = len(self.items)
        self._s = [0.6 + k * self.per + (self.last_pause if k == n - 1 else 0.0) for k in range(n)]
        self._end = self._s[-1] + 1.0
        tail = (0.8 + read_time(self.note)) if self.note else 2.0
        self.dur = max(self.dur, self._end + tail)

    def _ang(self, v):
        f = min(max((v - self.lo) / (self.hi - self.lo), 0.0), 1.0)
        return math.pi * (1 - f)          # pi = left end, 0 = right end

    def _xy(self, v, r):
        a = self._ang(v)
        return self.CX + r * math.cos(a), self.CY - r * math.sin(a)

    def _swing(self, k, u):
        """Needle value u seconds after item k starts: from the previous value, overshoot, settle."""
        v0 = self.items[k - 1]["value"] if k else self.lo
        v1 = self.items[k]["value"]
        return v0 + (v1 - v0) * pop(u / 0.9)

    def _needle(self, t):
        k = max([i for i, s in enumerate(self._s) if t >= s], default=-1)
        if k < 0:
            return self.lo, -1
        return self._swing(k, t - self._s[k]), k

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        text_c(d, 200, self.title, font(50, "Medium"), WHITE, a)
        v, k = self._needle(t)
        if k >= 0:
            lab = self.items[k]["label"]
            text_c(d, 330, lab, font(70), CYAN, ease((t - self._s[k]) / 0.25))
        cx, cy, r = self.CX, self.CY, self.R
        steps = 60
        for i in range(steps):
            v0 = self.lo + (self.hi - self.lo) * i / steps
            v1 = self.lo + (self.hi - self.lo) * (i + 1) / steps
            col = mix(RED, GREEN, min(1, max(0, (v0 - self.mark[0]) / (self.hi - self.mark[0]))))
            col = mix(BG, mix((60, 60, 72), col, 0.85 if v0 >= self.mark[0] else 0.25), a)
            d.line([self._xy(v0, r), self._xy(v1, r)], fill=col, width=34)
        tf = font(34, "Medium")
        x = self.lo
        while x <= self.hi + 1e-9:
            p0, p1 = self._xy(x, r - 30), self._xy(x, r + 24)
            d.line([p0, p1], fill=mix(BG, GREY, a), width=4)
            s = f"{x:.0%}"
            lx, ly = self._xy(x, r + 64)
            d.text((lx - d.textlength(s, font=tf) / 2, ly - 18), s, font=tf, fill=mix(BG, GREY, a))
            x += 0.1
        mx, my = self._xy(self.mark[0], r - 74)
        mf = font(30, "Medium")
        ml = self.mark[1] or T("COIN FLIP")
        d.text((mx - d.textlength(ml, font=mf) / 2, my - 10), ml, font=mf, fill=mix(BG, AMBER, a))
        nx, ny = self._xy(v, r - 40)
        d.line([(cx, cy), (nx, ny)], fill=WHITE, width=12)
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=WHITE)
        if k >= 0:
            landed = ease((t - self._s[k] - 0.5) / 0.3)
            win = k == len(self.items) - 1
            col = GREEN if self.items[k]["value"] >= self.mark[0] + 0.05 else AMBER
            text_c(d, cy + 60, f"{v:.0%}", font(120), mix(WHITE, col, landed) if not win else mix(WHITE, GREEN, landed))
        done = [i for i, s in enumerate(self._s) if t >= s + 1.0]
        y = 1250
        lf = font(38, "Medium")
        for i in done[-5:] if len(done) <= 5 else done[-5:]:
            it = self.items[i]
            c = GREEN if it["value"] >= self.mark[0] + 0.05 else AMBER
            d.text((150, y), it["label"], font=lf, fill=WHITE)
            s = lang.share(it['value'])
            d.text((930 - d.textlength(s, font=lf), y), s, font=lf, fill=c)
            y += 56
        if self.note:
            text_c(d, 1250 + 56 * min(5, len(done)) + 20, self.note, font(42, "Medium"), CYAN,
                   ease((t - self._end - 0.3) / 0.5))

    def events(self, t0):
        ev = []
        n = len(self.items)
        for k, s in enumerate(self._s):
            if k == n - 1 and self.last_pause >= 0.6:
                ev.append((t0 + s - 0.9, "riser", {"length": 0.9}))
            last = None
            for j in range(1, 46):           # a tick every 2 points the needle passes
                u = j * 0.02
                bucket = int(self._swing(k, u) * 50)
                if last is not None and bucket != last:
                    ev.append((t0 + s + u, "flap", {"pitch": (bucket % 10) / 10}))
                last = bucket
            ev.append((t0 + s + 0.9, "pop", {"pitch": min(1.0, self.items[k]["value"])}))
        ev.append((t0 + self._s[-1] + 0.95, "bell", {"freq": 880.0}))
        return ev


# ----------------------------------------------------------------------------- points ladder

@dataclass
class Ladder:
    """A points ladder: each team drops onto its total as a chip in its club colour; chips past the
    line flash red with a stamp. The highlighted case gets its name at the end."""
    title: str
    items: list             # [{"team" (file name), "pts" int}] in drop order
    counter: object         # callable (shown, over_line) -> str
    line: float = 40
    highlight: int = -1     # index into items
    caption: str = ""
    span: float = 6.0
    dur: float = 9.0
    say: str = ""
    say_at: float = 0.3

    def __post_init__(self):
        pts = [it["pts"] for it in self.items]
        self._lo = 5 * (min(pts) // 5)
        self._hi = max(max(pts), self.line) + 3
        self._t = _accel_times(len(self.items), 0.7, self.span, 0.55, slow=2, slow_gap=0.8)
        self._land = [t + 0.35 for t in self._t]
        self._end = self._land[-1]
        tail = (1.4 + read_time(self.caption)) if self.caption else 2.0
        self.dur = max(self.dur, self._end + tail)
        seen: dict = {}
        self._slot = []
        for it in self.items:
            self._slot.append(seen.get(it["pts"], 0))
            seen[it["pts"]] = seen.get(it["pts"], 0) + 1
        self._step = 860 / (self._hi - self._lo)

    def _y(self, p):
        return 1420 - (p - self._lo) * self._step

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        y = text_c(d, 190, self.title, font(48, "Medium"), WHITE, a)
        landed = [i for i, l in enumerate(self._land) if t >= l]
        over = sum(self.items[i]["pts"] >= self.line for i in landed)
        text_c(d, max(270, y + 6), self.counter(len(landed), over), font(80), RED, a)
        tf = font(30, "Medium")
        p = self._lo
        while p <= self._hi:
            yy = self._y(p)
            d.line((150, yy, 175, yy), fill=mix(BG, GREY, a), width=3)
            d.text((140 - d.textlength(str(p), font=tf), yy - 17), str(p), font=tf, fill=mix(BG, GREY, a))
            p += 5
        d.line((175, self._y(self._hi), 175, self._y(self._lo)), fill=mix(BG, (70, 72, 86), a), width=3)
        ly = self._y(self.line)
        for x in range(185, 1000, 28):
            d.line((x, ly, x + 16, ly), fill=mix(BG, RED, a), width=4)
        lf = font(36)
        pl = T("{p} pts", p=f"{self.line:g}")
        d.text((990 - d.textlength(pl, font=lf), ly - 46), pl, font=lf,
               fill=mix(BG, RED, a))
        r = max(8, min(13, self._step * 0.48))
        for i, it in enumerate(self.items):
            u = t - self._t[i]
            if u < 0:
                continue
            ty = self._y(it["pts"])
            yy = 470 + (ty - 470) * min(1.0, u / 0.35) ** 2
            x = 210 + self._slot[i] * (2 * r + 16)
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=clubs.colour(it["team"]), outline=(150, 150, 156), width=2)
            if t >= self._land[i] and it["pts"] >= self.line:
                g = 1 - ease((t - self._land[i]) / 0.5)
                rr = r + 5 + 10 * g
                d.ellipse((x - rr, yy - rr, x + rr, yy + rr), outline=RED, width=4)
        if 0 <= self.highlight < len(self.items):
            h = ease((t - self._end - 0.4) / 0.4)
            if h > 0:
                it = self.items[self.highlight]
                x = 210 + self._slot[self.highlight] * (2 * r + 16)
                yy = self._y(it["pts"])
                d.ellipse((x - r - 14, yy - r - 14, x + r + 14, yy + r + 14), outline=mix(BG, WHITE, h), width=5)
                s = f"{clubs.name(it['team'])}  " + T("{p} pts", p=it["pts"])
                nf = font(40)
                d.text((x + r + 30, yy - 60), s, font=nf, fill=mix(BG, WHITE, h))
        if self.caption:
            text_c(d, 1470, self.caption, font(40, "Medium"), CYAN, ease((t - self._end - 0.9) / 0.4))

    def events(self, t0):
        ev = []
        span = max(1, self._hi - self._lo)
        for i, (it, l) in enumerate(zip(self.items, self._land)):
            gap = (self._t[i + 1] - self._t[i]) if i + 1 < len(self._t) else 1.0
            if it["pts"] >= self.line:
                ev.append((t0 + l, "stamp", {}))
            elif gap > 0.12 or i % 2 == 0:
                ev.append((t0 + l, "pop", {"pitch": (it["pts"] - self._lo) / span}))
        if 0 <= self.highlight:
            ev.append((t0 + self._end + 0.4, "whoosh", {}))
        ev.append((t0 + self._end + 0.2, "bell", {"freq": 660.0}))
        return ev


# ----------------------------------------------------------------------------- map

_MAP: dict = {}
LON0, LON1, LAT0, LAT1 = -11.0, 31.0, 35.0, 60.8
_KX = math.cos(math.radians(48))
_S = 990 / ((LON1 - LON0) * _KX)
MAP_TOP = 360


def _proj(lon, lat):
    return 45 + (lon - LON0) * _KX * _S, MAP_TOP + (LAT1 - lat) * _S


def _countries():
    if not _MAP:
        import json
        from core.reels.kit import ENGINE
        g = json.loads((ENGINE / "assets" / "data" / "geo" / "europe.json").read_text())
        _MAP["c"] = {c["iso"]: [[_proj(x, y) for x, y in r] for r in c["rings"]] for c in g["countries"]}
    return _MAP["c"]


def _base_map():
    if "img" not in _MAP:
        im = Image.new("RGB", (W, 1920), BG)
        d = ImageDraw.Draw(im)
        for rings in _countries().values():
            for r in rings:
                if len(r) >= 3:
                    d.polygon(r, fill=(30, 31, 38), outline=(66, 68, 82))
        _MAP["img"] = im.crop((0, MAP_TOP - 40, W, MAP_TOP + 960))
    return _MAP["img"]


@dataclass
class MapReveal:
    """A map of Europe: leagues light up one by one on their city with their number, coloured from the
    best value (green) to the worst (red); the answer comes last and its country glows."""
    title: str
    items: list             # [{"league", "iso", "lat", "lon", "value" 0-1}] in reveal order; last = answer
    note: str = ""
    span: float = 6.0
    last_pause: float = 1.2
    dur: float = 9.0
    say: str = ""
    say_at: float = 0.3

    def __post_init__(self):
        n = len(self.items)
        self._t = _accel_times(n - 1, 0.8, self.span, 0.6, slow=3, slow_gap=0.9) + [0.0]
        self._t[-1] = self._t[-2] + 0.4 + self.last_pause
        self._end = self._t[-1]
        tail = 1.0 + (read_time(self.note) if self.note else 1.5)
        self.dur = max(self.dur, self._end + tail)
        vals = [it["value"] for it in self.items]
        self._vlo, self._vhi = min(vals), max(vals)

    def _col(self, v):
        f = (v - self._vlo) / max(1e-9, self._vhi - self._vlo)
        return mix(RED, GREEN, f)

    def draw(self, d, img, t):
        a = ease(t / 0.4)
        text_c(d, 190, self.title, font(50, "Medium"), WHITE, a)
        img.paste(_base_map(), (0, MAP_TOP - 40))
        shown = [i for i, t0 in enumerate(self._t) if t >= t0]
        last = len(self.items) - 1
        if last in shown:   # the answer's country glows
            g = 0.55 + 0.25 * math.sin((t - self._end) * 5)
            for r in _countries().get(self.items[last]["iso"], []):
                if len(r) >= 3:
                    d.polygon(r, fill=mix((30, 31, 38), RED, g * ease((t - self._end) / 0.4)), outline=(255, 120, 130))
        lf = font(30)
        for i in shown:
            it = self.items[i]
            x, y = _proj(it["lon"], it["lat"])
            p = pop((t - self._t[i]) / 0.35)
            col = self._col(it["value"])
            rr = 13 * max(0.0, p)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col, outline=WHITE, width=2)
            ring = (t - self._t[i]) / 0.6
            if ring < 1:
                q = 13 + 40 * ring
                d.ellipse((x - q, y - q, x + q, y + q), outline=mix(BG, col, 1 - ring), width=3)
            s = lang.share(it['value'])
            sw = d.textlength(s, font=lf)
            tx = x - sw - 20 if x > 820 else x + 18
            d.text((tx, y - 17), s, font=lf, fill=mix(BG, WHITE, ease((t - self._t[i]) / 0.3)))
        if shown:
            it = self.items[shown[-1]]
            d.rounded_rectangle((90, 1350, 990, 1470), radius=22, fill=(24, 24, 30))
            nf, vf = font(54), font(60)
            d.text((130, 1378), it["league"], font=nf, fill=WHITE)
            s = lang.share(it['value'])
            d.text((950 - d.textlength(s, font=vf), 1372), s, font=vf, fill=self._col(it["value"]))
        if self.note:
            text_c(d, 1490, self.note, font(40, "Medium"), CYAN, ease((t - self._end - 0.6) / 0.5))

    def events(self, t0):
        ev = []
        n = len(self.items)
        for i, (it, t) in enumerate(zip(self.items, self._t)):
            if i == n - 1:
                ev.append((t0 + t - 0.9, "riser", {"length": 0.9}))
                ev.append((t0 + t, "bell", {"freq": 880.0}))
            else:
                f = (it["value"] - self._vlo) / max(1e-9, self._vhi - self._vlo)
                ev.append((t0 + t, "clink", {"pitch": f}))
        return ev
