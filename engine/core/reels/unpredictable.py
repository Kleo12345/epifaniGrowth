"""
Reel: Europe's most unpredictable league?

For each of the 17 European leagues, how often the bookies' favourite (shorter closing 1X2 price)
won, over every finished match 2021/22 to 2025/26. Lower = harder to predict.
"""
import numpy as np

from core.reels import data, kit

NAME = "unpredictable"
TITLE = "Europe's most unpredictable league?"
STARS = ["Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1"]


def compute() -> dict:
    rows = []
    for folder in data.EUROPE:
        d = data.load(folder)
        d = d[(d.Season <= 2025) & d["1"].notna() & d["2"].notna()]
        h = d["1"] <= d["2"]
        fav_won = np.where(h, d.HG > d.AG, d.AG > d.HG)
        rows.append({"league": data.NAMES[folder], "n": len(d), "fav": float(fav_won.mean()),
                     "draws": float((d.HG == d.AG).mean())})
    rows.sort(key=lambda r: r["fav"])
    return {"rows": rows, "n": sum(r["n"] for r in rows), "most": rows[0], "least": rows[-1],
            "leagues": len(rows)}


def build() -> dict:
    F = compute()
    rows, most, least = F["rows"], F["most"], F["least"]
    by = {r["league"]: r for r in rows}
    stars = sorted((by[s] for s in STARS if s in by), key=lambda r: r["fav"])
    big3 = [by[s] for s in ("Premier League", "LaLiga", "Serie A") if s in by]
    show = [most] + big3 + [least]   # five rows: more crowd the labels
    show = sorted({r["league"]: r for r in show}.values(), key=lambda r: r["fav"])
    scenes = [
        kit.Hook([("Europe's most", 100, kit.WHITE), ("unpredictable league?", 92, kit.CYAN)],
                 [(f"How often the favourite wins: {F['leagues']} leagues.", 48, kit.WHITE),
                  (f"{F['n']:,} matches · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="Which league in Europe is the hardest to predict?"),
        kit.Bars("How often the bookies' favourite wins", [
            {"label": r["league"], "frac": r["fav"] / 0.65, "value": f"{r['fav']:.0%}",
             "good": r is not most} for r in reversed(show)
        ], note=f"In {most['league']}, the favourite wins less than half its games.", last_pause=1.0,
            say=f"{most['league']}. The favourite wins only {most['fav']:.0%}.", say_at=4.1),
        kit.End([("Which league", 70, kit.WHITE), ("feels most chaotic?", 90, kit.CYAN)],
                cta="Comment the league", say="Which league feels the most chaotic to you?"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} European leagues · 2021/22 to 2025/26 "
              "· favourite = shorter closing 1X2 price")
    long = (f"How often the bookies' favourite won in {F['leagues']} European leagues ({F['n']:,} matches, "
            f"2021/22 to 2025/26). Least: {most['league']}, {most['fav']:.0%}. Most: {least['league']}, "
            f"{least['fav']:.0%}. Top five: " + ", ".join(f"{r['league']} {r['fav']:.0%}" for r in stars) + ".")
    short = f"Favourite wins only {most['fav']:.0%} in {most['league']}, {least['fav']:.0%} in {least['league']}."
    caps = kit.make_captions("Europe's most unpredictable league?", long, short,
                             "Which league feels most chaotic to you? Comment the league",
                             "Which football league is the hardest to predict?",
                             "#football #serieb #premierleague #seriea #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items()})


if __name__ == "__main__":
    print(build())
