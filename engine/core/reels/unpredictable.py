"""
Reel: Europe's most unpredictable league?

For each of the 17 European leagues, how often the bookies' favourite (shorter closing 1X2 price)
won, over every finished match 2021/22 to 2025/26. Lower = harder to predict.
"""
import numpy as np

from core.reels import data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

NAME = "unpredictable"
TITLE = "Europe's most unpredictable league?"
STARS = ["Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1"]
GEO = {  # where each league sits on the map: (country code, lat, lon of a city in it)
    "Premier League": ("GBR", 51.5, -0.1), "Championship": ("GBR", 52.9, -2.2), "Scottish Prem": ("GBR", 55.9, -4.3),
    "LaLiga": ("ESP", 40.4, -3.7), "Segunda": ("ESP", 41.7, -0.9), "Serie A": ("ITA", 41.9, 12.5),
    "Serie B": ("ITA", 44.5, 11.3), "Bundesliga": ("DEU", 48.1, 11.6), "2. Bundesliga": ("DEU", 53.6, 10.0),
    "Ligue 1": ("FRA", 48.9, 2.35), "Ligue 2": ("FRA", 45.8, 4.8), "Eredivisie": ("NLD", 52.4, 4.9),
    "Liga Portugal": ("PRT", 38.7, -9.1), "Süper Lig": ("TUR", 41.0, 28.9), "Austria": ("AUT", 48.2, 16.4),
    "Belgium": ("BEL", 50.85, 4.35), "Switzerland": ("CHE", 46.95, 7.45)}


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
    reveal = [r for r in reversed(rows) if r["league"] in GEO]          # most predictable first, answer last
    europe = shows.MapReveal(T("How often the bookies' favourite wins"), [
        {"league": L(r["league"]), "iso": GEO[r["league"]][0], "lat": GEO[r["league"]][1],
         "lon": GEO[r["league"]][2], "value": r["fav"]} for r in reveal],
        note=T("In {k} of {n} leagues, the favourite wins less than half.", k=sum(r["fav"] < 0.5 for r in rows),
               n=len(rows)))
    europe.say = T("{lg}. The favourite wins only {p}.", lg=L(most["league"]), p=P(most["fav"]))
    europe.say_at = europe._end + 0.4
    scenes = [
        kit.Hook([(T("Europe's most"), 100, kit.WHITE), (T("unpredictable league?"), 92, kit.CYAN)],
                 [(T("How often the favourite wins: {k} leagues.", k=F["leagues"]), 48, kit.WHITE),
                  (T("{n} matches · 2021/22 to 2025/26", n=N(F["n"])), 42, kit.GREY)],
                 say=T("Which league in Europe is the hardest to predict?")),
        europe,
        kit.End([(T("Which league"), 70, kit.WHITE), (T("feels most chaotic?"), 90, kit.CYAN)],
                cta=T("Comment the league"), say=T("Which league feels the most chaotic to you?")),
    ]
    source = T("Data: Epifani match database · {k} European leagues · 2021/22 to 2025/26 "
               "· favourite = shorter closing 1X2 price", k=F["leagues"])
    long = T("How often the bookies' favourite won in {k} European leagues ({n} matches, 2021/22 to 2025/26). "
             "Least: {lg1}, {p1}. Most: {lg2}, {p2}. Top five: {top}.", k=F["leagues"], n=N(F["n"]),
             lg1=L(most["league"]), p1=P(most["fav"]), lg2=L(least["league"]), p2=P(least["fav"]),
             top=", ".join(f"{L(r['league'])} {P(r['fav'])}" for r in stars))
    short = T("Favourite wins only {p1} in {lg1}, {p2} in {lg2}.", p1=P(most["fav"]), lg1=L(most["league"]),
              p2=P(least["fav"]), lg2=L(least["league"]))
    caps = kit.make_captions(T("Europe's most unpredictable league?"), long, short,
                             T("Which league feels most chaotic to you? Comment the league"),
                             T("Which football league is the hardest to predict?"),
                             T("#football #serieb #premierleague #seriea #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items()})


if __name__ == "__main__":
    print(build())
