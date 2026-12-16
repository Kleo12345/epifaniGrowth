"""
Reel: attack wins games, defence wins titles?

Every complete season of 17 European leagues: was the champion (top of the table rebuilt from
results) the league's best attack (most goals scored), its best defence (fewest conceded), both,
or neither? Ties for most/fewest count for every team on that number.
"""
from core.reels import data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

NAME = "attack_defence"
TITLE = "Attack or defence: which wins titles?"


def compute() -> dict:
    rows = []
    for folder, season, g in data.complete_seasons(data.EUROPE):
        t = data.table(data.per_team(g))
        ch = t.index[0]
        rows.append({"league": data.NAMES[folder], "season": data.season_label(season), "team": ch,
                     "attack": bool(t.gf[ch] == t.gf.max()), "defence": bool(t.ga[ch] == t.ga.min())})
    n = len(rows)
    att = sum(r["attack"] for r in rows)
    dfn = sum(r["defence"] for r in rows)
    both = sum(r["attack"] and r["defence"] for r in rows)
    neither = [r for r in rows if not r["attack"] and not r["defence"]]
    return {"rows": rows, "n": n, "attack": att, "defence": dfn, "both": both, "neither": len(neither),
            "neither_ex": neither[-1] if neither else None, "leagues": len({r["league"] for r in rows})}


def build() -> dict:
    F = compute()
    rows, n = F["rows"], F["n"]
    att, dfn = F["attack"], F["defence"]
    win_att = att >= dfn
    order = {lg: i for i, lg in enumerate(data.NAMES[f] for f in data.EUROPE)}
    items = [{"team": r["team"], "label": f"{L(r['league'])} {r['season']}", "l": r["attack"], "r": r["defence"]}
             for r in sorted(rows, key=lambda r: (r["season"], order.get(r["league"], 99)))]
    tug = shows.Tug(T("Every champion. Did it have the best..."), (T("Attack"), kit.CYAN), (T("Defence"), shows.AMBER),
                    items, caption=T("Both: {b}.  Neither: {x}.", b=F["both"], x=F["neither"]))
    tug.say = T("Attack wins titles.") if win_att else T("Defence wins titles.")
    tug.say_at = tug._end + 0.9
    lg = F["leagues"]
    scenes = [
        kit.Hook([(T("Attack wins games."), 92, kit.WHITE), (T("Defence wins titles?"), 92, kit.CYAN)],
                 [(T("We checked {n} title races.", n=n), 52, kit.WHITE),
                  (T("{k} European leagues · 2021/22 to 2025/26", k=lg), 42, kit.GREY)],
                 say=T("Attack wins games. But does defence win titles?")),
        tug,
        kit.End([(T("Your team needs one thing."), 56, kit.WHITE), (T("Attack or defence?"), 100, kit.CYAN)],
                cta=T("Comment A or D"), say=T("Your team can only fix one. Attack, or defence?")),
    ]
    source = T("Data: Epifani match database · {k} leagues · 2021/22 to 2025/26 · tables rebuilt from results", k=lg)
    long = T("We checked {n} title races in {k} European leagues. {a} champions ({ap}) had the league's best "
             "attack, {d} ({dp}) its best defence. {b} had both, {x} had neither.", n=n, k=lg, a=att,
             ap=kit.pct(att, n), d=dfn, dp=kit.pct(dfn, n), b=F["both"], x=F["neither"])
    short = T("Best attack: {a} of {n} champions. Best defence: {d} of {n}.", a=att, d=dfn, n=n)
    caps = kit.make_captions(T("Attack wins games, defence wins titles?"), long, short,
                             T("Your team can only fix one: attack or defence? Comment A or D"),
                             T("Attack or defence: which wins titles?"),
                             T("#football #premierleague #seriea #laliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
