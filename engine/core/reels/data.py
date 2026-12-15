"""
Match-data helpers shared by the reels. Reads the engine's league files
(storage/leagues/<folder>/data/dataset.csv: Date YYYY-MM-DD, Season = start year, Home, Away, HG, AG,
and Manager_H / Manager_A in some leagues). Tables are rebuilt from results only: 3/1/0 points,
then goal difference; deductions and head-to-head rules are ignored.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

_ROOTS = [os.getenv("EPIFANI_ROOT", ""), str(Path.home() / "epifani"), str(Path.home() / "dev/python/epifani")]

NAMES = {
    "Premier-League-England-01": "Premier League", "La-Liga-Spain-01": "LaLiga",
    "Serie-A-Italy-01": "Serie A", "Bundesliga-1-Germany-01": "Bundesliga",
    "Ligue-1-France-01": "Ligue 1", "Eredivisie-Netherlands-01": "Eredivisie",
    "Liga-1-Portugal-01": "Liga Portugal", "Premiership-Scotland-01": "Scottish Prem",
    "Super-Lig-Turkey-01": "Süper Lig", "Championship-England-01": "Championship",
    "Bundesliga-2-Germany-01": "2. Bundesliga", "Segunda-Division-Spain-01": "Segunda",
    "Serie-B-Italy-01": "Serie B", "Ligue-2-France-01": "Ligue 2",
    "Bundesliga-Austria-01": "Austria", "Jupiler-League-Belgium-01": "Belgium",
    "Super-League-Switzerland-01": "Switzerland", "Allsvenskan-Sweden-01": "Sweden",
    "Eliteserien-Norway-01": "Norway", "Veikkausliiga-Finland-01": "Finland",
    "Premier-Division-Ireland-01": "Ireland", "Serie-A-Brazil-01": "Brazil",
    "Primera-Division-Argentina-01": "Argentina", "MLS-USA-01": "MLS",
    "Liga-MX-Mexico-01": "Liga MX", "J-1-Japan-01": "Japan",
    "Saudi-Professional-League-Saudi-Arabia-01": "Saudi Pro League",
}
TOP5 = ["Premier-League-England-01", "La-Liga-Spain-01", "Serie-A-Italy-01", "Bundesliga-1-Germany-01",
        "Ligue-1-France-01"]


def leagues_dir() -> Path:
    for root in _ROOTS:
        p = Path(root) / "storage" / "leagues"
        if root and p.is_dir():
            return p
    raise FileNotFoundError("Epifani league data not found: set EPIFANI_ROOT to the engine repo")


def load(folder: str) -> pd.DataFrame:
    """One league's matches with a result, oldest first. Empty frame when the league has no file."""
    f = leagues_dir() / folder / "data" / "dataset.csv"
    if not f.exists():
        return pd.DataFrame(columns=["Date", "Season", "Home", "Away", "HG", "AG"])
    df = pd.read_csv(f).dropna(subset=["HG", "AG", "Home", "Away"])
    df["Date"] = pd.to_datetime(df.Date)
    df["Season"] = df.Season.astype(int)
    return df.sort_values("Date").reset_index(drop=True)


def complete(g: pd.DataFrame, season: int) -> bool:
    """Every fixture played (allowing 3% missing rows) and the season ran into May."""
    n = g.Home.nunique()
    return (len(g) >= 0.97 * n * (n - 1) and g.Date.min() < pd.Timestamp(f"{season}-09-15")
            and g.Date.max() >= pd.Timestamp(f"{season + 1}-05-01"))


def per_team(g: pd.DataFrame) -> pd.DataFrame:
    """One row per team per match: date, team, gf, ga, pts, mgr (None where the league has no names)."""
    mh = g["Manager_H"] if "Manager_H" in g else None
    ma = g["Manager_A"] if "Manager_A" in g else None
    x = pd.concat([
        pd.DataFrame({"date": g.Date, "team": g.Home, "gf": g.HG, "ga": g.AG, "mgr": mh}),
        pd.DataFrame({"date": g.Date, "team": g.Away, "gf": g.AG, "ga": g.HG, "mgr": ma}),
    ])
    x["pts"] = np.where(x.gf > x.ga, 3, np.where(x.gf == x.ga, 1, 0))
    return x.sort_values(["date", "team"]).reset_index(drop=True)


def table(x: pd.DataFrame) -> pd.DataFrame:
    """League table from per_team rows, best first."""
    t = x.groupby("team").agg(pts=("pts", "sum"), gf=("gf", "sum"), ga=("ga", "sum"))
    t["gd"] = t.gf - t.ga
    return t.sort_values(["pts", "gd", "gf"], ascending=False)


# The European leagues with five complete seasons (Belgium three); used by the reels that pool leagues.
EUROPE = [f for f in NAMES if NAMES[f] in (
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1", "Eredivisie", "Liga Portugal",
    "Scottish Prem", "Süper Lig", "Championship", "2. Bundesliga", "Segunda", "Serie B", "Ligue 2",
    "Austria", "Belgium", "Switzerland")]


def complete_seasons(folders: list):
    """Yield (folder, season, matches) for every complete season of the given leagues."""
    for folder in folders:
        df = load(folder)
        for season, g in df.groupby("Season"):
            if complete(g, season):
                yield folder, int(season), g


def season_label(season: int) -> str:
    return f"{season}/{str(season + 1)[2:]}"
