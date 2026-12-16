"""
Reel: is 40 points enough to stay up?

Every complete 20-team, 38-game season in the database. "Relegated" means the bottom three of the
table rebuilt from results (the same line everywhere, so play-offs and deductions are ignored).
"""
import numpy as np

from core.reels import clubs, data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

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
    drop = [down[i] for i in np.random.default_rng(4).permutation(n)]   # same order every build
    wl = f"{L(w['league'])} {w['season']}"
    ladder = shows.Ladder(T("All {n} relegated teams, by points", n=n),
                          [{"team": r["team"], "pts": r["pts"]} for r in drop],
                          lambda shown, over: T("{over} of {shown} had 40+", over=over, shown=shown),
                          highlight=drop.index(w),
                          caption=T("{team}: {pts} points and still down ({lg})", team=clubs.name(w["team"]),
                                    pts=w["pts"], lg=wl))
    ladder.say = T("{k} teams went down with forty or more.", k=F["over40"])
    ladder.say_at = ladder._end + 0.4
    scenes = [
        kit.Hook([(T("40 points"), 140, kit.CYAN), (T("= safe?"), 120, kit.WHITE)],
                 [(T("We checked {k} seasons of 38 games.", k=F["seasons"]), 52, kit.WHITE),
                  (T("{k} European leagues · 2021/22 to 2025/26", k=F["leagues"]), 42, kit.GREY)],
                 say=T("Is forty points enough to stay up?")),
        ladder,
        kit.Bars(T("Points the 17th-placed team had"), [
            {"label": L(lg), "frac": v / 50, "value": T("{p} pts", p=round(v)), "good": v < 40} for lg, v in order
        ], note=T("In {lo}, {lv} was enough. In {hi}, you need {hv}.", lo=L(lo[0]), lv=round(lo[1]),
                  hi=L(hi[0]), hv=round(hi[1]))),
        kit.End([(T("How many points will"), 60, kit.WHITE), (T("your team need?"), 100, kit.CYAN)],
                cta=T("Comment team + number"), say=T("How many will your team need?")),
    ]
    source = T("Data: Epifani match database · {k} leagues with 20 teams · 2021/22 to 2025/26 "
               "· relegated = bottom three, points from results only", k=F["leagues"])
    long = T("We checked every relegated team in {s} seasons of 38 games ({k} European leagues). {o} of {n} "
             "went down with 40 points or more, the worst {team} with {pts} ({lg}). The 17th-placed team "
             "averaged {lv} points in {lo} but {hv} in {hi}.", s=F["seasons"], k=F["leagues"], o=F["over40"],
             n=n, team=clubs.name(w["team"]), pts=w["pts"], lg=wl, lv=round(lo[1]), lo=L(lo[0]),
             hv=round(hi[1]), hi=L(hi[0]))
    short = T("{o} of {n} relegated teams had 40+. {team} went down with {pts}.", o=F["over40"], n=n,
              team=clubs.name(w["team"]), pts=w["pts"])
    caps = kit.make_captions(T("40 points = safe?"), long, short,
                             T("How many points will your team need? Team + number"),
                             T("Is 40 points enough to stay up?"),
                             T("#football #premierleague #seriea #laliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "down"})


if __name__ == "__main__":
    print(build())
