"""
"Myth or Data" reel #1: does the team top at Christmas win the league?

Every figure on screen is computed here from Epifani's own match database (storage/leagues/*/data/dataset.csv
in the engine repo): no number is typed by hand or written by a language model. The league table is rebuilt
from results (3/1/0 points, then goal difference, then goals scored); points deductions and head-to-head
tie-breaks are ignored, and the caption says so.

Frames are drawn with PIL and piped to ffmpeg, so the reel needs nothing the engine does not already have.

    python -m core.reels.xmas_leader            # -> assets/output/reels/xmas_leader.mp4 (+ .json with the data)
"""
import json
import math
import os
import subprocess
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from core.reels import sound

ENGINE = Path(__file__).resolve().parents[2]
OUT_DIR = ENGINE / "assets" / "output" / "reels"
FONT = ENGINE / "assets" / "fonts" / "UbuntuSans-VariableFont.ttf"
AVATAR = ENGINE / "assets" / "character" / "character_open.png"
_ROOTS = [os.getenv("EPIFANI_ROOT", ""), str(Path.home() / "epifani"), str(Path.home() / "dev/python/epifani")]

# European leagues with an August-May season and a champion decided by the full table.
# Left out: Belgium, Austria and Switzerland (split rounds with halved or play-off points).
LEAGUES = {
    "Premier-League-England-01": "Premier League", "La-Liga-Spain-01": "LaLiga",
    "Serie-A-Italy-01": "Serie A", "Bundesliga-1-Germany-01": "Bundesliga",
    "Ligue-1-France-01": "Ligue 1", "Eredivisie-Netherlands-01": "Eredivisie",
    "Liga-1-Portugal-01": "Liga Portugal", "Premiership-Scotland-01": "Scottish Prem",
    "Super-Lig-Turkey-01": "Süper Lig", "Championship-England-01": "Championship",
    "Bundesliga-2-Germany-01": "2. Bundesliga", "Segunda-Division-Spain-01": "Segunda",
    "Serie-B-Italy-01": "Serie B", "Ligue-2-France-01": "Ligue 2",
}

W, H, FPS = 1080, 1920, 30
BG = (10, 10, 12)
CYAN = (0, 242, 255)
GREEN = (0, 255, 136)
RED = (255, 72, 96)
WHITE = (255, 255, 255)
GREY = (140, 140, 150)
DIM = (40, 40, 48)


# ----------------------------------------------------------------------------- data

def _leagues_dir() -> Path:
    for root in _ROOTS:
        p = Path(root) / "storage" / "leagues"
        if root and p.is_dir():
            return p
    raise FileNotFoundError("Epifani league data not found: set EPIFANI_ROOT to the engine repo")


def _table(m: pd.DataFrame) -> pd.DataFrame:
    hp = (m.HG > m.AG) * 3 + (m.HG == m.AG)
    ap = (m.AG > m.HG) * 3 + (m.HG == m.AG)
    rows = pd.concat([
        pd.DataFrame({"team": m.Home, "pts": hp, "gd": m.HG - m.AG, "gf": m.HG}),
        pd.DataFrame({"team": m.Away, "pts": ap, "gd": m.AG - m.HG, "gf": m.AG}),
    ])
    return rows.groupby("team").sum().sort_values(["pts", "gd", "gf"], ascending=False)


def title_races(last_seasons: int = 5) -> pd.DataFrame:
    """One row per complete league season: who led on 25 December and who finished first."""
    base, out = _leagues_dir(), []
    for folder, name in LEAGUES.items():
        f = base / folder / "data" / "dataset.csv"
        if not f.exists():
            continue
        df = pd.read_csv(f, usecols=["Date", "Season", "Home", "Away", "HG", "AG"]).dropna()
        df["Date"] = pd.to_datetime(df.Date)
        for season, g in df.groupby("Season"):
            season = int(season)
            n = g.Home.nunique()
            complete = (len(g) >= 0.97 * n * (n - 1) and g.Date.min() < pd.Timestamp(f"{season}-09-15")
                        and g.Date.max() >= pd.Timestamp(f"{season + 1}-05-01"))
            before = g[g.Date <= pd.Timestamp(f"{season}-12-25")]
            if not complete or len(before) < n * 5:
                continue
            lead, final = _table(before), _table(g)
            out.append({"league": name, "season": season, "label": f"{str(season)[2:]}/{str(season + 1)[2:]}",
                        "leader": lead.index[0], "gap": int(lead.pts.iloc[0] - lead.pts.iloc[1]),
                        "champion": final.index[0], "won": bool(lead.index[0] == final.index[0])})
    r = pd.DataFrame(out)
    keep = sorted(r.season.unique())[-last_seasons:]
    r = r[r.season.isin(keep)]
    # only leagues with every one of the chosen seasons, so the grid has no holes
    full = r.groupby("league").season.nunique()
    return r[r.league.isin(full[full == len(keep)].index)].reset_index(drop=True)


def facts(r: pd.DataFrame) -> dict:
    big, tight = r[r.gap >= 4], r[r.gap <= 1]
    pl = r[(r.league == "Premier League") & ~r.won]
    return {
        "races": len(r), "won": int(r.won.sum()), "leagues": r.league.nunique(),
        "seasons": [r.label.min(), r.label.max()], "n_seasons": r.season.nunique(),
        "big_lead": {"n": len(big), "won": int(big.won.sum())},
        "tight_lead": {"n": len(tight), "won": int(tight.won.sum())},
        "pl_blown": [{"season": x.label, "leader": x.leader, "champion": x.champion} for x in pl.itertuples()],
    }


# ----------------------------------------------------------------------------- drawing helpers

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


def pop(t: float) -> float:
    """0 -> 1 with a small overshoot (back-out)."""
    t = min(max(t, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def mix(c1, c2, a: float):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def text_c(d: ImageDraw.ImageDraw, y: int, s: str, f, fill, alpha: float = 1.0, x: int | None = None):
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=mix(BG, fill, alpha))


def ball(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, col, mark: str):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    k = r * 0.45
    if mark == "win":   # tick
        d.line([(cx - k, cy), (cx - k * 0.25, cy + k * 0.7), (cx + k, cy - k * 0.6)], fill=BG, width=max(3, int(r / 5)))
    else:               # cross
        d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=BG, width=max(3, int(r / 5)))
        d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=BG, width=max(3, int(r / 5)))


# ----------------------------------------------------------------------------- scenes
# Times in seconds. Text stays between y=180 and y=1560: Reels covers the bottom ~350 px with its own UI.

# Each scene holds its last line for its reading time (kit.read_time: 1 s + ~3 words a second):
# the Arsenal line appears 6.5 s into the grid, the twist's closing line 3.1 s into the twist.
T_HOOK, T_GRID, T_TWIST, T_END, T_STOP = 0.0, 3.4, 13.2, 20.0, 23.6


def scene_hook(d, t, F):
    a = ease(t / 0.5)
    s = pop(t / 0.6)
    f = font(int(118 * max(s, 0.01)))
    text_c(d, 560, "Top at Christmas", f, WHITE, a)
    f2 = font(int(140 * max(pop((t - 0.35) / 0.6), 0.01)))
    text_c(d, 720, "= champions?", f2, CYAN, ease((t - 0.35) / 0.5))
    b = ease((t - 1.2) / 0.5)
    text_c(d, 960, f"We checked {F['races']} title races.", font(56, "Medium"), WHITE, b)
    text_c(d, 1040, f"{F['leagues']} European leagues  ·  {F['n_seasons']} seasons", font(44, "Regular"), GREY, b)


def grid_geom(r):
    leagues = list(dict.fromkeys(r.league))
    seasons = sorted(r.season.unique())
    x0, y0, cw, rh = 400, 470, 105, 72   # last column ends near x=850: clear of TikTok's and Shorts' right-hand buttons
    return leagues, seasons, x0, y0, cw, rh


def scene_grid(d, t, r, F, fade: float = 1.0):
    leagues, seasons, x0, y0, cw, rh = grid_geom(r)
    labels = {s: lab for s, lab in zip(r.season, r.label)}
    # header + counter
    shown = min(len(r), int(max(t - 0.6, 0) / 5.0 * len(r)) + (1 if t > 0.6 else 0))
    won_so_far = int(r.iloc[:shown].won.sum()) if shown else 0
    text_c(d, 190, "Christmas leader won the league:", font(50, "Medium"), WHITE, fade * ease(t / 0.4))
    big = f"{won_so_far} of {shown}" if shown < len(r) else f"{F['won']} of {F['races']}"
    text_c(d, 260, big, font(120), GREEN, fade * ease(t / 0.4))
    for j, s in enumerate(seasons):
        lab = labels[s]
        w = d.textlength(lab, font=font(34, "Medium"))
        d.text((x0 + j * cw - w / 2, y0 - 70), lab, font=font(34, "Medium"), fill=mix(BG, GREY, fade))
    for i, lg in enumerate(leagues):
        w = d.textlength(lg, font=font(38, "Medium"))
        d.text((x0 - 70 - w, y0 + i * rh - 24), lg, font=font(38, "Medium"), fill=mix(BG, WHITE, fade * 0.9))
    # balls drop in, row by row (the same order as the counter)
    order = {(x.league, x.season): k for k, x in enumerate(r.itertuples())}
    for x in r.itertuples():
        k = order[(x.league, x.season)]
        i, j = leagues.index(x.league), seasons.index(x.season)
        cx, cy = x0 + j * cw, y0 + i * rh
        appear = 0.6 + k / len(r) * 5.0
        p = pop((t - appear) / 0.25)
        if p <= 0:
            d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=mix(BG, DIM, fade))
            continue
        col = GREEN if x.won else RED
        ball(d, cx, cy, 27 * p, mix(BG, col, fade), "win" if x.won else "lose")
    # call-out: the Premier League's blown leads
    if F["pl_blown"] and "Premier League" in leagues:
        c = ease((t - 6.1) / 0.4) * fade
        if c > 0:
            i = leagues.index("Premier League")
            for b in F["pl_blown"]:
                s = int("20" + b["season"][:2])
                j = seasons.index(s)
                cx, cy = x0 + j * cw, y0 + i * rh
                d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), outline=mix(BG, WHITE, c), width=4)
            names = sorted({b["leader"] for b in F["pl_blown"]})
            if len(names) == 1 and len(F["pl_blown"]) == 2:
                msg = f"{names[0]}: top at Christmas. Twice. No title."
            else:
                msg = "Premier League: " + ", ".join(f"{b['leader']} {b['season']}" for b in F["pl_blown"])
            text_c(d, y0 + len(leagues) * rh + 10, msg, font(46), WHITE, c)


def scene_twist(d, t, F):
    a = ease(t / 0.4)
    text_c(d, 300, "But it depends on the gap.", font(64), WHITE, a)
    bars = [
        ("Led by 4+ points", F["big_lead"], GREEN),
        ("Led by 1 point or less", F["tight_lead"], RED),
    ]
    for k, (label, v, col) in enumerate(bars):
        y = 560 + k * 380
        st = 0.5 + k * 0.9
        b = ease((t - st) / 0.9)
        d.text((120, y), label, font=font(52, "Medium"), fill=mix(BG, WHITE, ease((t - st) / 0.3)))
        pct = v["won"] / v["n"] if v["n"] else 0
        full = W - 240
        d.rounded_rectangle((120, y + 90, 120 + full, y + 190), radius=22, fill=DIM)
        if b > 0:
            d.rounded_rectangle((120, y + 90, 120 + max(44, full * pct * b), y + 190), radius=22, fill=col)
        num = f"{round(pct * 100 * b)}%"
        d.text((120, y + 210), num, font=font(64), fill=mix(BG, col, ease((t - st) / 0.3)))
        sub = f"{v['won']} of {v['n']} won it"
        d.text((360, y + 228), sub, font=font(42, "Regular"), fill=mix(BG, GREY, ease((t - st - 0.6) / 0.4)))
    text_c(d, 1380, "A tight Christmas lead means almost nothing.", font(44, "Medium"), CYAN, ease((t - 2.6) / 0.5))


def scene_end(d, t, img, avatar):
    a = ease(t / 0.4)
    text_c(d, 520, "This season,", font(72, "Medium"), WHITE, a)
    text_c(d, 620, "which leader blows it?", font(92), CYAN, ease((t - 0.3) / 0.5))
    c = ease((t - 1.0) / 0.5)
    text_c(d, 800, "Comment the team", font(60, "Medium"), WHITE, c)
    # bouncing arrow
    yb = 900 + 14 * math.sin(t * 6)
    col = mix(BG, WHITE, c)
    d.polygon([(W / 2 - 34, yb), (W / 2 + 34, yb), (W / 2, yb + 44)], fill=col)
    if avatar is not None:
        p = pop((t - 0.6) / 0.5)
        if p > 0:
            av = avatar.resize((max(1, int(avatar.width * p)), max(1, int(avatar.height * p))))
            img.paste(av, (int(W / 2 - av.width / 2), int(1560 - av.height)), av)
    text_c(d, 1580, "epifanii.com", font(44, "Medium"), GREY, ease((t - 1.2) / 0.5))


def render(r: pd.DataFrame, F: dict, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    avatar = None
    if AVATAR.exists():
        av = Image.open(AVATAR).convert("RGBA")
        avatar = av.resize((int(av.width * 520 / av.height), 520)).crop((0, 0, int(av.width * 520 / av.height), 470))
    source = (f"Data: Epifani match database · {F['leagues']} leagues · {F['seasons'][0]} to {F['seasons'][1]} · "
              "league table on 25 Dec vs final table")
    wav = sound.write_wav(out.with_suffix(".wav"), T_STOP, sound_events(r), drums_from=T_GRID)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav), "-shortest",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac",
         "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    assert ff.stdin is not None
    for n in range(int(T_STOP * FPS)):
        t = n / FPS
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        if t < T_GRID:
            scene_hook(d, t - T_HOOK + 0.45, F)   # title already on screen in frame 1 (the feed starts there)
        elif t < T_TWIST:
            scene_grid(d, t - T_GRID, r, F)
        elif t < T_TWIST + 0.35:  # grid fades out
            scene_grid(d, 99, r, F, fade=1 - ease((t - T_TWIST) / 0.35))
        elif t < T_END:
            scene_twist(d, t - T_TWIST - 0.35, F)
        else:
            scene_end(d, t - T_END, img, avatar)
        if T_GRID <= t < T_END:
            w = d.textlength(source, font=font(24, "Regular"))
            d.text(((W - w) / 2, 1610), source, font=font(24, "Regular"), fill=(90, 90, 100))
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    wav.unlink(missing_ok=True)
    return out


def sound_events(r: pd.DataFrame) -> list:
    """Sound effects on the same clock as the scenes above."""
    ev = [(T_GRID - 0.15, "whoosh", {})]
    wins = 0
    for k, x in enumerate(r.itertuples()):
        t = T_GRID + 0.6 + k / len(r) * 5.0
        if x.won:
            wins += 1
            ev.append((t, "pop", {"pitch": wins / max(1, int(r.won.sum()))}))   # climbs with the counter
        else:
            ev.append((t, "thud", {}))
    ev += [(T_GRID + 5.75, "bell", {"freq": 880.0}),          # counter lands on its final figure
           (T_GRID + 6.1, "thud", {}), (T_GRID + 6.25, "thud", {}),   # Arsenal's two circles
           (T_TWIST - 0.9, "riser", {"length": 0.9}), (T_TWIST + 0.2, "whoosh", {}),
           (T_TWIST + 0.35 + 1.3, "pop", {"pitch": 1.0}),      # green bar lands
           (T_TWIST + 0.35 + 2.2, "thud", {}),                 # red bar lands
           (T_END - 0.1, "whoosh", {}), (T_END + 1.0, "bell", {"freq": 660.0})]
    return ev


def caption(F: dict) -> str:
    t, b = F["tight_lead"], F["big_lead"]
    return (f"Top at Christmas = champions? We rebuilt the table on 25 December for {F['races']} title races "
            f"({F['leagues']} European leagues, {F['seasons'][0]} to {F['seasons'][1]}).\n\n"
            f"{F['won']} of {F['races']} Christmas leaders won the league. With a lead of 4+ points: "
            f"{b['won']} of {b['n']}. With 1 point or less: {t['won']} of {t['n']}.\n\n"
            "Which leader blows it this season? Comment the team 👇\n\n"
            "Data: Epifani's match database, points from results only (deductions ignored). epifanii.com\n\n"
            "#football #premierleague #laliga #seriea #bundesliga #footballstats")


def captions(F: dict) -> dict:
    """Per platform, in the shape core/social_publish.publish() posts: {platform: {caption, hashtags}}.
    The same video goes to Instagram Reels, TikTok and YouTube Shorts; only the words around it differ.
    YouTube takes the caption's first line as the Short's title."""
    t, b = F["tight_lead"], F["big_lead"]
    short = (f"{F['won']} of {F['races']} Christmas leaders won the league. "
             f"With a 1-point lead: only {t['won']} of {t['n']}.")
    ig = caption(F)
    return {
        "instagram": {"caption": ig.rsplit("\n\n", 1)[0], "hashtags": ig.rsplit("\n\n", 1)[1]},
        "tiktok": {"caption": f"Top at Christmas = champions? {short} Which leader blows it this season? 👇",
                   "hashtags": "#football #premierleague #footballstats #arsenal #fyp"},
        "youtube": {"caption": ("Does the team top at Christmas win the league? #shorts\n\n"
                                f"We rebuilt the league table on 25 December for {F['races']} title races "
                                f"({F['leagues']} European leagues, {F['seasons'][0]} to {F['seasons'][1]}). "
                                f"{short} With a lead of 4+ points: {b['won']} of {b['n']}.\n\n"
                                "Which leader blows it this season? Comment the team.\n\n"
                                "Data: Epifani's match database, points from results only (deductions "
                                "ignored). epifanii.com"),
                    "hashtags": "#football #premierleague #footballstats"},
    }


NAME = "xmas_leader"
TITLE = "Top at Christmas = champions?"


def build() -> dict:
    """Build the reel. Returns {name, title, video_path, captions, facts} for the daemon."""
    r = title_races()
    F = facts(r)
    out = render(r, F, OUT_DIR / f"{NAME}.mp4")
    caps = captions(F)
    meta = {"facts": F, "captions": caps, "rows": r.to_dict("records")}
    (OUT_DIR / f"{NAME}.json").write_text(json.dumps(meta, indent=1, default=str))
    return {"name": NAME, "title": TITLE, "video_path": str(out), "captions": caps, "facts": F}


def main():
    res = build()
    print(json.dumps(res["facts"], indent=1))
    print(res["video_path"])


if __name__ == "__main__":
    main()
