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
    dial = shows.Gauge("How often the team with... won",
                       [{"label": s["label"], "value": s["win"]} for s in reversed(order)],
                       note=f"3s per game: {F['threes_first']:.0f} in {a}, {F['threes_last']:.0f} now. "
                            f"Taking more? A coin flip.")
    dial.say = f"{order[0]['label']}. They win {order[0]['win']:.0%} of the time."
    dial.say_at = dial._s[-1] + 1.0
    scenes = [
        kit.Hook([("What wins", 120, kit.WHITE), ("NBA games?", 130, kit.CYAN)],
                 [(f"We checked {F['games']:,} games.", 52, kit.WHITE),
                  (f"Every regular season · {a} to {b}", 42, kit.GREY)],
                 say="What actually wins NBA games?"),
        dial,
        kit.End([("What does your team", 60, kit.WHITE), ("need most?", 110, kit.CYAN)],
                cta="Comment team + stat", say="So what does your team need most?"),
    ]
    source = f"Data: NBA.com team game logs · {F['games']:,} regular-season games · {a} to {b} · ties left out"
    long = (f"We checked {F['games']:,} NBA regular-season games ({a} to {b}). The team with more assists won "
            f"{st['AST']['win']:.0%}, more rebounds {st['REB']['win']:.0%}, more 3s made {st['FG3M']['win']:.0%}, "
            f"fewer turnovers {st['TOV']['win']:.0%}. More 3s taken: {taken['win']:.0%}, a coin flip, even though "
            f"teams now take {F['threes_last']:.0f} a game (from {F['threes_first']:.0f}).")
    short = (f"More assists won {st['AST']['win']:.0%} of NBA games. More 3s taken: {taken['win']:.0%}. "
             f"Coin flip.")
    caps = kit.make_captions("What wins NBA games?", long, short,
                             "What does your team need most? Team + stat",
                             "What actually wins NBA games?", "#nba #basketball #nbastats")
    for p in caps.values():   # football data note doesn't apply here
        p["caption"] = p["caption"].replace(kit.DATA_NOTE, "Data: NBA.com team game logs.")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    print(build())
