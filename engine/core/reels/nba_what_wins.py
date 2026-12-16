"""
Reel (NBA): which stat wins NBA games?

Team game logs of every regular season 2015-16 to 2025-26 from NBA.com (fetched with nba_api into
assets/data/nba_team_games.csv; refresh with `python -m core.reels.nba_what_wins --fetch` on a machine
NBA.com answers, it often blocks cloud servers). For each stat: of the games where one side had more
of it (fewer, for turnovers), how often that side won. Ties are left out.
"""
import sys
from pathlib import Path

import pandas as pd

from core.reels import kit, shows
from core.reels.lang import T, league as L, n as N, share as P

NAME = "nba_what_wins"
TITLE = "What wins NBA games?"
CSV = Path(__file__).resolve().parents[2] / "assets" / "data" / "nba_team_games.csv"
STATS = [  # (column, label, fewer is better)
    ("AST", "More assists", False), ("REB", "More rebounds", False), ("FG3M", "More 3s made", False),
    ("TOV", "Fewer turnovers", True), ("FG3A", "More 3s taken", False)]


def fetch(first: int = 2015, last: int = 2025) -> None:
    import time
    from nba_api.stats.endpoints import LeagueGameLog
    keep = ["SEASON_ID", "TEAM_ABBREVIATION", "GAME_ID", "GAME_DATE", "WL", "FGM", "FGA", "FG3M", "FG3A",
            "FTM", "FTA", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TOV", "PF", "PTS"]
    out = []
    for y in range(first, last + 1):
        s = f"{y}-{str(y + 1)[2:]}"
        df = LeagueGameLog(season=s, season_type_all_star="Regular Season", timeout=60).get_data_frames()[0]
        df["SEASON"] = s
        out.append(df[keep + ["SEASON"]])
        time.sleep(1.5)
    CSV.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(out).to_csv(CSV, index=False)


def compute() -> dict:
    d = pd.read_csv(CSV)
    g = d.merge(d, on="GAME_ID", suffixes=("", "_o"))
    g = g[g.TEAM_ABBREVIATION != g.TEAM_ABBREVIATION_o]
    res = []
    for col, label, fewer in STATS:
        side = g[g[col] < g[col + "_o"]] if fewer else g[g[col] > g[col + "_o"]]
        res.append({"col": col, "label": label, "n": len(side), "win": float((side.WL == "W").mean())})
    fg = g[(g.FGM / g.FGA) > (g.FGM_o / g.FGA_o)]
    att = d.groupby("SEASON").FG3A.mean()
    seasons = sorted(d.SEASON.unique())
    return {"stats": res, "games": int(d.GAME_ID.nunique()), "seasons": [seasons[0], seasons[-1]],
            "n_seasons": len(seasons), "fg_win": float((fg.WL == "W").mean()),
            "threes_first": float(att[seasons[0]]), "threes_last": float(att[seasons[-1]])}


def build() -> dict:
    F = compute()
    st = {s["col"]: s for s in F["stats"]}
    taken = st["FG3A"]
    order = sorted(F["stats"], key=lambda s: -s["win"])
    a, b = F["seasons"]
    f0, f1 = round(F["threes_first"]), round(F["threes_last"])
    dial = shows.Gauge(T("How often the team with... won"),
                       [{"label": T(s["label"]), "value": s["win"]} for s in reversed(order)],
                       note=T("3s per game: {f0} in {a}, {f1} now. Taking more? A coin flip.", f0=f0, a=a, f1=f1))
    dial.say = T("{stat}. They win {p} of the time.", stat=T(order[0]["label"]), p=P(order[0]["win"]))
    dial.say_at = dial._s[-1] + 1.0
    scenes = [
        kit.Hook([(T("What wins"), 120, kit.WHITE), (T("NBA games?"), 130, kit.CYAN)],
                 [(T("We checked {n} games.", n=N(F["games"])), 52, kit.WHITE),
                  (T("Every regular season · {a} to {b}", a=a, b=b), 42, kit.GREY)],
                 say=T("What actually wins NBA games?")),
        dial,
        kit.End([(T("What does your team"), 60, kit.WHITE), (T("need most?"), 110, kit.CYAN)],
                cta=T("Comment team + stat"), say=T("So what does your team need most?")),
    ]
    source = T("Data: NBA.com team game logs · {n} regular-season games · {a} to {b} · ties left out",
               n=N(F["games"]), a=a, b=b)
    long = T("We checked {n} NBA regular-season games ({a} to {b}). The team with more assists won {ast}, "
             "more rebounds {reb}, more 3s made {fg3}, fewer turnovers {tov}. More 3s taken: {tk}, a coin flip, "
             "even though teams now take {f1} a game (from {f0}).", n=N(F["games"]), a=a, b=b,
             ast=P(st["AST"]["win"]), reb=P(st["REB"]["win"]), fg3=P(st["FG3M"]["win"]),
             tov=P(st["TOV"]["win"]), tk=P(taken["win"]), f1=f1, f0=f0)
    short = T("More assists won {ast} of NBA games. More 3s taken: {tk}. Coin flip.",
              ast=P(st["AST"]["win"]), tk=P(taken["win"]))
    caps = kit.make_captions(T("What wins NBA games?"), long, short,
                             T("What does your team need most? Team + stat"),
                             T("What actually wins NBA games?"), T("#nba #basketball #nbastats"))
    for p in caps.values():   # football data note doesn't apply here
        p["caption"] = p["caption"].replace(T(kit.DATA_NOTE), T("Data: NBA.com team game logs."))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    print(build())
