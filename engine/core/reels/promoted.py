"""
Reel: do promoted teams go straight back down?

Europe's top five leagues. A promoted team is one in season S that was not in the league in S-1
(so the first season in the data has none). "Straight back down" means finishing in the bottom three
of the table rebuilt from results, the same line for every league.
"""
from core.reels import data, kit

NAME = "promoted"
TITLE = "Promoted teams = straight back down?"


def compute() -> dict:
    rows, current = [], []
    for folder in data.TOP5:
        df = data.load(folder)
        seasons = sorted(df.Season.unique())
        for season in seasons[1:]:
            g, prev = df[df.Season == season], df[df.Season == season - 1]
            if prev.empty:
                continue
            new = sorted(set(g.Home) - set(prev.Home))
            if not data.complete(g, season):
                if folder == data.TOP5[0] and season == seasons[-1]:
                    current = new          # this season's promoted Premier League sides
                continue
            final = data.table(data.per_team(g))
            bottom = set(final.index[-3:])
            for t in new:
                rows.append({"league": data.NAMES[folder], "season": f"{season}/{str(season + 1)[2:]}",
                             "team": t, "down": t in bottom})
    by_league = {}
    for r in rows:
        v = by_league.setdefault(r["league"], {"n": 0, "down": 0})
        v["n"] += 1
        v["down"] += r["down"]
    pl_all3 = sorted({r["season"] for r in rows if r["league"] == "Premier League"
                      and all(x["down"] for x in rows if x["league"] == "Premier League" and x["season"] == r["season"])})
    seasons = sorted({r["season"] for r in rows})
    return {"rows": rows, "n": len(rows), "down": sum(r["down"] for r in rows), "by_league": by_league,
            "pl_all3": pl_all3, "current": current, "seasons": [seasons[0], seasons[-1]]}


def build() -> dict:
    F = compute()
    rows, n, down = F["rows"], F["n"], F["down"]
    order = sorted(F["by_league"].items(), key=lambda kv: -kv[1]["down"] / kv[1]["n"])
    circle = [i for i, r in enumerate(rows) if r["league"] == "Premier League" and r["season"] in F["pl_all3"]]
    all3 = (f"Premier League {' and '.join(F['pl_all3'])}: all three went down." if F["pl_all3"] else "")
    scenes = [
        kit.Hook([("Promoted teams", 110, kit.WHITE), ("= straight back down?", 96, kit.CYAN)],
                 [(f"Every promoted team in Europe's top 5 leagues: {n} of them.", 48, kit.WHITE),
                  (f"{F['seasons'][0]} to {F['seasons'][1]}", 42, kit.GREY)]),
        kit.Balls("Finished in the bottom three:",
                  lambda shown, bad: f"{bad} of {shown}" if shown < n else f"{down} of {n}",
                  [not r["down"] for r in rows], caption=all3, circle=circle,
                  good_word="stayed up", bad_word="bottom three"),
        kit.Bars("Straight back down, by league", [
            {"label": lg, "frac": v["down"] / v["n"], "value": kit.pct(v["down"], v["n"]),
             "sub": f"{v['down']} of {v['n']}", "good": False} for lg, v in order
        ], note=f"Toughest league to stay up in: {order[0][0]}.", dur=5.6, gap=0.45),
        kit.End(([("This season's new boys:", 58, kit.WHITE), (", ".join(F["current"]), 64, kit.CYAN)]
                 if F["current"] else [("Your promoted team:", 60, kit.WHITE), ("stay up or go down?", 92, kit.CYAN)]),
                cta="Who stays up? Comment"),
    ]
    source = (f"Data: Epifani match database · top 5 leagues · {F['seasons'][0]} to {F['seasons'][1]} "
              "· bottom three of the final table")
    long = (f"{down} of {n} promoted teams in Europe's top five leagues ({F['seasons'][0]} to "
            f"{F['seasons'][1]}) finished in the bottom three. By league: "
            + ", ".join(f"{lg} {v['down']} of {v['n']}" for lg, v in order) + "." + (f" {all3}" if all3 else ""))
    short = f"{down} of {n} finished bottom three. {all3}".strip()
    question = (f"{', '.join(F['current'])}: who stays up?" if F["current"] else "Will your promoted team stay up?")
    caps = kit.make_captions("Promoted teams = straight back down?", long, short, question,
                             "Do promoted teams go straight back down?",
                             "#football #premierleague #seriea #laliga #bundesliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
