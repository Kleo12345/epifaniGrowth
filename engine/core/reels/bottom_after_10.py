"""
Reel: is the team bottom after 10 games doomed?

For each complete season, the team last after each side's 10th league game (table from results),
and where it finished. "Doomed" means finishing in the bottom three: the same line for every league,
so it is not the exact relegation rule (play-offs, two or four places) in each one.
"""
from core.reels import clubs, data, kit
from core.reels.lang import T, league as L, n as N, share as P

NAME = "bottom_after_10"
TITLE = "Bottom after 10 games = doomed?"
LEAGUES = data.TOP5 + ["Championship-England-01", "Eredivisie-Netherlands-01", "Liga-1-Portugal-01",
                       "Serie-B-Italy-01", "Segunda-Division-Spain-01", "Ligue-2-France-01",
                       "Bundesliga-2-Germany-01", "Super-Lig-Turkey-01"]


def compute() -> dict:
    rows = []
    for folder in LEAGUES:
        df = data.load(folder)
        for season, g in df.groupby("Season"):
            if not data.complete(g, season):
                continue
            x = data.per_team(g)
            x["k"] = x.groupby("team").cumcount() + 1
            after10, final = data.table(x[x.k <= 10]), data.table(x)
            last = after10.index[-1]
            pos = list(final.index).index(last) + 1
            rows.append({"league": data.NAMES[folder], "season": f"{season}/{str(season + 1)[2:]}",
                         "team": last, "final": pos, "teams": len(final),
                         "down": last in set(final.index[-3:])})
    down = sum(r["down"] for r in rows)
    top_half = [r for r in rows if r["final"] <= r["teams"] / 2]
    best = min(rows, key=lambda r: r["final"] / r["teams"])
    seasons = sorted({r["season"] for r in rows})
    return {"rows": rows, "n": len(rows), "down": down, "top_half": len(top_half),
            "leagues": len({r["league"] for r in rows}), "seasons": [seasons[0], seasons[-1]], "best": best}


def build() -> dict:
    F = compute()
    rows, n, down = F["rows"], F["n"], F["down"]
    b = F["best"]
    survived = n - down
    s0, s1 = F["seasons"]
    of = lambda a, z: T("{a} of {b}", a=a, b=z)
    team = clubs.name(b["team"])
    scenes = [
        kit.Hook([(T("Bottom after 10 games"), 96, kit.WHITE), (T("= doomed?"), 140, kit.CYAN)],
                 [(T("We checked {n} seasons.", n=n), 52, kit.WHITE),
                  (T("{k} European leagues · {a} to {b}", k=F["leagues"], a=s0, b=s1), 42, kit.GREY)],
                 say=T("Bottom of the table after ten games. Are you doomed?")),
        kit.Balls(T("Then finished in the bottom three:"),
                  lambda shown, bad: of(bad, shown) if shown < n else of(down, n),
                  [not r["down"] for r in rows],
                  caption=T("{team}: bottom after 10, finished {o} ({season})", team=team,
                            o=kit.ordinal(b["final"]), season=b["season"]),
                  circle=[rows.index(b)], good_word=T("escaped"), bad_word=T("bottom three")),
        kit.Bars(T("Where they finished"), [
            {"label": T("Bottom three"), "frac": down / n, "value": kit.pct(down, n), "sub": of(down, n),
             "good": False},
            {"label": T("Escaped"), "frac": survived / n, "value": kit.pct(survived, n),
             "sub": of(survived, n), "good": True},
            {"label": T("All the way to the top half"), "frac": F["top_half"] / n,
             "value": kit.pct(F["top_half"], n), "sub": of(F["top_half"], n), "good": True},
        ], note=T("Doomed? Mostly. Not always."), dur=5.0),
        kit.End([(T("Who's bottom in your league?"), 60, kit.WHITE), (T("Can they escape?"), 100, kit.CYAN)],
                cta=T("Comment the team"), say=T("Who's bottom in your league? Can they escape?")),
    ]
    source = T("Data: Epifani match database · {k} leagues · {a} to {b} · bottom three of the final table",
               k=F["leagues"], a=s0, b=s1)
    long = T("We found the team bottom after 10 games in {n} seasons ({k} European leagues). {d} of {n} "
             "finished in the bottom three. {th} climbed into the top half, best of all {team}: bottom after 10, "
             "{o} at the end ({season}).", n=n, k=F["leagues"], d=down, th=F["top_half"], team=team,
             o=kit.ordinal(b["final"]), season=b["season"])
    short = T("{d} of {n} finished bottom three. {team} went from bottom to {o}.", d=down, n=n, team=team,
              o=kit.ordinal(b["final"]))
    caps = kit.make_captions(T("Bottom after 10 games = doomed?"), long, short,
                             T("Who's bottom in your league right now? Can they escape?"),
                             T("Is the team bottom after 10 games doomed?"),
                             T("#football #premierleague #seriea #laliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
