"""
Reel: where is home advantage biggest?

Home-win share of every match with a result in each league the engine tracks (leagues with at least
1,000 matches), from 2021/22 on. Bars are drawn on the true 0-100% scale.
"""
from core.reels import data, kit

NAME = "home_advantage"
TITLE = "Home advantage: where is it biggest?"
MIN_MATCHES = 1000


def compute() -> dict:
    rows = []
    for folder, name in data.NAMES.items():
        df = data.load(folder)
        df = df[df.Season >= 2021]
        if len(df) < MIN_MATCHES:
            continue
        rows.append({"league": name, "n": len(df), "home": float((df.HG > df.AG).mean()),
                     "away": float((df.HG < df.AG).mean())})
    rows.sort(key=lambda r: -r["home"])
    return {"rows": rows, "leagues": len(rows), "matches": sum(r["n"] for r in rows)}


def _bar(r, good):
    return {"label": r["league"], "frac": r["home"], "value": f"{r['home'] * 100:.0f}%",
            "sub": f"home wins · away {r['away'] * 100:.0f}%", "good": good}


def build() -> dict:
    F = compute()
    rows, k = F["rows"], F["leagues"]
    top, bottom = rows[:5], rows[-5:][::-1]
    sa = next((i for i, r in enumerate(rows) if r["league"] == "Serie A"), None)
    sa_note = (f"Serie A: {rows[sa]['home'] * 100:.0f}%, {kit.ordinal(sa + 1)} of {k}." if sa is not None
               else f"Smallest: {rows[-1]['league']}.")
    scenes = [
        kit.Hook([("Home advantage:", 104, kit.WHITE), ("where is it biggest?", 100, kit.CYAN)],
                 [(f"We checked {F['matches']:,} matches.", 52, kit.WHITE),
                  (f"{k} leagues · 2021/22 to today", 42, kit.GREY)],
                 say="Where is home advantage biggest in football?"),
        kit.Bars("Biggest home advantage", [_bar(r, True) for r in top],
                 note=f"{top[0]['league']}: home teams win {top[0]['home'] * 100:.0f}% of matches.", dur=5.0,
                 gap=0.4, say=f"{top[0]['league']}. Home teams win {top[0]['home'] * 100:.0f} percent.",
                 say_at=2.4),
        kit.Bars("Smallest home advantage", [_bar(r, False) for r in bottom], note=sa_note, dur=5.0, gap=0.4),
        kit.End([("Hardest away ground", 64, kit.WHITE), ("you've ever been to?", 92, kit.CYAN)],
                cta="Comment it", say="What's the hardest away ground you've ever been to?"),
    ]
    source = f"Data: Epifani match database · {k} leagues · {F['matches']:,} matches since 2021/22 · share of home wins"
    long = (f"Home-win share across {F['matches']:,} matches in {k} leagues since 2021/22. Biggest: "
            + ", ".join(f"{r['league']} {r['home'] * 100:.0f}%" for r in top[:3]) + ". Smallest: "
            + ", ".join(f"{r['league']} {r['home'] * 100:.0f}%" for r in bottom[:3]) + ".")
    short = (f"Biggest: {top[0]['league']} {top[0]['home'] * 100:.0f}% home wins. "
             f"Smallest: {bottom[0]['league']} {bottom[0]['home'] * 100:.0f}%. {sa_note}")
    caps = kit.make_captions("Home advantage: where is it biggest?", long, short,
                             "Hardest away ground you've ever been to?",
                             "Where is home advantage biggest in football?",
                             "#football #seriea #premierleague #brasileirao #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
