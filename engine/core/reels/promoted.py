"""
Reel: do promoted teams go straight back down?

Europe's top five leagues. A promoted team is one in season S that was not in the league in S-1
(so the first season in the data has none). "Straight back down" means finishing in the bottom three
of the table rebuilt from results, the same line for every league.
"""
from core.reels import clubs, data, kit
from core.reels.lang import T, league as L, n as N, share as P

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
    all3 = (T("Premier League {seasons}: all three went down.", seasons=T(" and ").join(F["pl_all3"]))
            if F["pl_all3"] else "")
    of = lambda a, z: T("{a} of {b}", a=a, b=z)
    s0, s1 = F["seasons"]
    new = ", ".join(clubs.name(t) for t in F["current"])
    scenes = [
        kit.Hook([(T("Promoted teams"), 110, kit.WHITE), (T("= straight back down?"), 96, kit.CYAN)],
                 [(T("Every promoted team in Europe's top 5 leagues: {n} of them.", n=n), 48, kit.WHITE),
                  (T("{a} to {b}", a=s0, b=s1), 42, kit.GREY)],
                 say=T("Do promoted teams go straight back down?")),
        kit.Balls(T("Finished in the bottom three:"),
                  lambda shown, bad: of(bad, shown) if shown < n else of(down, n),
                  [not r["down"] for r in rows], caption=all3, circle=circle,
                  good_word=T("stayed up"), bad_word=T("bottom three")),
        kit.Bars(T("Straight back down, by league"), [
            {"label": L(lg), "frac": v["down"] / v["n"], "value": kit.pct(v["down"], v["n"]),
             "sub": of(v["down"], v["n"]), "good": False} for lg, v in order
        ], note=T("Toughest league to stay up in: {lg}.", lg=L(order[0][0])), dur=5.6, gap=0.45),
        kit.End(([(T("This season's new boys:"), 58, kit.WHITE), (new, 64, kit.CYAN)]
                 if F["current"] else [(T("Your promoted team:"), 60, kit.WHITE),
                                       (T("stay up or go down?"), 92, kit.CYAN)]),
                cta=T("Who stays up? Comment"), say=T("Who stays up this season?")),
    ]
    source = T("Data: Epifani match database · top 5 leagues · {a} to {b} · bottom three of the final table",
               a=s0, b=s1)
    long = T("{d} of {n} promoted teams in Europe's top five leagues ({a} to {b}) finished in the bottom three. "
             "By league: {by}.", d=down, n=n, a=s0, b=s1,
             by=", ".join(f"{L(lg)} {of(v['down'], v['n'])}" for lg, v in order)) + (f" {all3}" if all3 else "")
    short = (T("{d} of {n} finished bottom three.", d=down, n=n) + f" {all3}").strip()
    question = (T("{teams}: who stays up?", teams=new) if F["current"] else T("Will your promoted team stay up?"))
    caps = kit.make_captions(T("Promoted teams = straight back down?"), long, short, question,
                             T("Do promoted teams go straight back down?"),
                             T("#football #premierleague #seriea #laliga #bundesliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
