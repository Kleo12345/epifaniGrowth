"""
Reel: is 40 points enough to stay up?

Every complete 20-team, 38-game season in the database. "Relegated" means the bottom three of the
table rebuilt from results (the same line everywhere, so play-offs and deductions are ignored).
"""
from core.reels import data, kit

NAME = "forty_points"
TITLE = "Is 40 points enough to stay up?"


def compute() -> dict:
    down, by_league = [], {}
    for folder, season, g in data.complete_seasons(data.EUROPE):
        if g.Home.nunique() != 20:
            continue
        t = data.table(data.per_team(g))
        lg = data.NAMES[folder]
        for team, row in t.iloc[-3:].iterrows():
            down.append({"league": lg, "season": data.season_label(season), "team": team, "pts": int(row.pts)})
        by_league.setdefault(lg, []).append(int(t.pts.iloc[-4]))     # 17th: the last safe place
    over40 = [r for r in down if r["pts"] >= 40]
    worst = max(down, key=lambda r: r["pts"])
    safe = {lg: sum(v) / len(v) for lg, v in by_league.items() if len(v) >= 3}
    return {"down": down, "n": len(down), "over40": len(over40), "worst": worst, "safe": safe,
            "seasons": sum(len(v) for v in by_league.values()), "leagues": len(by_league)}


def build() -> dict:
    F = compute()
    down, n, w = F["down"], F["n"], F["worst"]
    order = sorted(F["safe"].items(), key=lambda kv: kv[1])
    lo, hi = order[0], order[-1]
    scenes = [
        kit.Hook([("40 points", 140, kit.CYAN), ("= safe?", 120, kit.WHITE)],
                 [(f"We checked {F['seasons']} seasons of 38 games.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="Is forty points enough to stay up?"),
        kit.Balls(f"All {n} relegated teams. Down with 40 or more:",
                  lambda shown, bad: f"{bad} of {shown}" if shown < n else f"{F['over40']} of {n}",
                  [r["pts"] < 40 for r in down],
                  caption=f"{w['team']}: {w['pts']} points and still down ({w['league']} {w['season']})",
                  circle=[down.index(w)], good_word="under 40", bad_word="40+ and down",
                  say=f"{F['over40']} teams went down with forty or more."),
        kit.Bars("Points the 17th-placed team had", [
            {"label": lg, "frac": v / 50, "value": f"{v:.0f} pts", "good": v < 40} for lg, v in order
        ], note=f"In {lo[0]}, {lo[1]:.0f} was enough. In {hi[0]}, you need {hi[1]:.0f}."),
        kit.End([("How many points will", 60, kit.WHITE), ("your team need?", 100, kit.CYAN)],
                cta="Comment team + number", say="How many will your team need?"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} leagues with 20 teams · 2021/22 to 2025/26 "
              "· relegated = bottom three, points from results only")
    long = (f"We checked every relegated team in {F['seasons']} seasons of 38 games ({F['leagues']} European "
            f"leagues). {F['over40']} of {n} went down with 40 points or more, the worst {w['team']} with "
            f"{w['pts']} ({w['league']} {w['season']}). The 17th-placed team averaged {lo[1]:.0f} points in "
            f"{lo[0]} but {hi[1]:.0f} in {hi[0]}.")
    short = f"{F['over40']} of {n} relegated teams had 40+. {w['team']} went down with {w['pts']}."
    caps = kit.make_captions("40 points = safe?", long, short,
                             "How many points will your team need? Team + number",
                             "Is 40 points enough to stay up?",
                             "#football #premierleague #seriea #laliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "down"})


if __name__ == "__main__":
    print(build())
