"""
Reel: attack wins games, defence wins titles?

Every complete season of 17 European leagues: was the champion (top of the table rebuilt from
results) the league's best attack (most goals scored), its best defence (fewest conceded), both,
or neither? Ties for most/fewest count for every team on that number.
"""
from core.reels import data, kit, shows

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
    items = [{"team": r["team"], "label": f"{r['league']} {r['season']}", "l": r["attack"], "r": r["defence"]}
             for r in sorted(rows, key=lambda r: (r["season"], order.get(r["league"], 99)))]
    tug = shows.Tug("Every champion. Did it have the best...", ("Attack", kit.CYAN), ("Defence", shows.AMBER),
                    items, caption=f"Both: {F['both']}.  Neither: {F['neither']}.")
    tug.say = ("Attack wins titles." if win_att else "Defence wins titles.")
    tug.say_at = tug._end + 0.9
    scenes = [
        kit.Hook([("Attack wins games.", 92, kit.WHITE), ("Defence wins titles?", 92, kit.CYAN)],
                 [(f"We checked {n} title races.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="Attack wins games. But does defence win titles?"),
        tug,
        kit.End([("Your team needs one thing.", 56, kit.WHITE), ("Attack or defence?", 100, kit.CYAN)],
                cta="Comment A or D", say="Your team can only fix one. Attack, or defence?"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} leagues · 2021/22 to 2025/26 "
              "· tables rebuilt from results")
    long = (f"We checked {n} title races in {F['leagues']} European leagues. {att} champions ({kit.pct(att, n)}) "
            f"had the league's best attack, {dfn} ({kit.pct(dfn, n)}) its best defence. {F['both']} had both, "
            f"{F['neither']} had neither.")
    short = f"Best attack: {att} of {n} champions. Best defence: {dfn} of {n}."
    caps = kit.make_captions("Attack wins games, defence wins titles?", long, short,
                             "Your team can only fix one: attack or defence? Comment A or D",
                             "Attack or defence: which wins titles?",
                             "#football #premierleague #seriea #laliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, {k: v for k, v in F.items() if k != "rows"})


if __name__ == "__main__":
    print(build())
