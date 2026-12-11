"""
Reel: is the team bottom after 10 games doomed?

For each complete season, the team last after each side's 10th league game (table from results),
and where it finished. "Doomed" means finishing in the bottom three: the same line for every league,
so it is not the exact relegation rule (play-offs, two or four places) in each one.
"""
from core.reels import data, kit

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
    scenes = [
        kit.Hook([("Bottom after 10 games", 96, kit.WHITE), ("= doomed?", 140, kit.CYAN)],
                 [(f"We checked {n} seasons.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · {F['seasons'][0]} to {F['seasons'][1]}", 42, kit.GREY)]),
        kit.Balls("Then finished in the bottom three:",
                  lambda shown, bad: f"{bad} of {shown}" if shown < n else f"{down} of {n}",
                  [not r["down"] for r in rows],
                  caption=f"{b['team']}: bottom after 10, finished {kit.ordinal(b['final'])} ({b['season']})",
                  circle=[rows.index(b)], good_word="escaped", bad_word="bottom three"),
        kit.Bars("Where they finished", [
            {"label": "Bottom three", "frac": down / n, "value": kit.pct(down, n), "sub": f"{down} of {n}",
             "good": False},
            {"label": "Escaped", "frac": survived / n, "value": kit.pct(survived, n),
             "sub": f"{survived} of {n}", "good": True},
            {"label": "All the way to the top half", "frac": F["top_half"] / n, "value": kit.pct(F["top_half"], n),
             "sub": f"{F['top_half']} of {n}", "good": True},
        ], note="Doomed? Mostly. Not always.", dur=5.0),
        kit.End([("Who's bottom in your league?", 60, kit.WHITE), ("Can they escape?", 100, kit.CYAN)],
                cta="Comment the team"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} leagues · {F['seasons'][0]} to {F['seasons'][1]} "
              "· bottom three of the final table")
    long = (f"We found the team bottom after 10 games in {n} seasons ({F['leagues']} European leagues). "
            f"{down} of {n} finished in the bottom three. {F['top_half']} climbed into the top half, "
            f"best of all {b['team']}: bottom after 10, {kit.ordinal(b['final'])} at the end ({b['season']}).")
    short = f"{down} of {n} finished bottom three. {b['team']} went from bottom to {kit.ordinal(b['final'])}."
    caps = kit.make_captions("Bottom after 10 games = doomed?", long, short,
                             "Who's bottom in your league right now? Can they escape?",
                             "Is the team bottom after 10 games doomed?",
                             "#football #premierleague #seriea #laliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
