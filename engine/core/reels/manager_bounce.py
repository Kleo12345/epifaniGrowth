"""
Reel: does sacking the manager bring a bounce?

A "bad run" is 3 points or fewer from 5 league games. Changes: the manager named in the match data
differs from the previous game's (caretakers count), with 5 games on each side inside the season.
Control: the same bad run with no change in the 5 games before or after, counted once per spell
(windows do not overlap). Compares points per game in the 5 games before and the 5 after.
"""
from core.reels import data, kit, lang
from core.reels.lang import T, league as L, n as N, share as P

NAME = "manager_bounce"
TITLE = "Sack the manager = instant bounce?"
BAD_RUN_MAX_PTS = 3


def compute() -> dict:
    changed, kept, leagues, seasons = [], [], set(), set()
    for folder in data.NAMES:
        df = data.load(folder)
        if "Manager_H" not in df or df.empty:
            continue
        for season, g in df.groupby("Season"):
            if not data.complete(g, season) or g.Manager_H.notna().mean() < 0.9:
                continue
            x = data.per_team(g)
            for _, t in x.groupby("team"):
                p = t.pts.to_numpy()
                m = t.mgr.ffill().to_numpy()
                ch = {i for i in range(1, len(t)) if m[i] != m[i - 1] and m[i] == m[i] and m[i - 1] == m[i - 1]}
                for i in sorted(ch):
                    if i >= 5 and i + 5 <= len(t) and p[i - 5:i].sum() <= BAD_RUN_MAX_PTS:
                        changed.append((p[i - 5:i].mean(), p[i:i + 5].mean()))
                        leagues.add(folder)
                        seasons.add(season)
                i = 5
                while i + 5 <= len(t):
                    if p[i - 5:i].sum() <= BAD_RUN_MAX_PTS and not any(i - 5 < c < i + 5 for c in ch):
                        kept.append((p[i - 5:i].mean(), p[i:i + 5].mean()))
                        i += 5
                    else:
                        i += 1

    def avg(rows, k):
        return round(sum(r[k] for r in rows) / len(rows), 2)
    s = sorted(seasons)
    return {"changed": {"n": len(changed), "before": avg(changed, 0), "after": avg(changed, 1)},
            "kept": {"n": len(kept), "before": avg(kept, 0), "after": avg(kept, 1)},
            "leagues": len(leagues), "seasons": [f"{s[0]}/{str(s[0] + 1)[2:]}", f"{s[-1]}/{str(s[-1] + 1)[2:]}"]}


def _bars(title, v, note):
    f = lambda x: lang.dec(x, 2)
    return kit.Bars(title, [
        {"label": T("5 games before"), "frac": v["before"] / 3, "value": f(v["before"]),
         "sub": T("points per game"), "good": False},
        {"label": T("5 games after"), "frac": v["after"] / 3, "value": f(v["after"]),
         "sub": T("points per game"), "good": True},
    ], note=note, dur=5.2, gap=0.9)


def build() -> dict:
    F = compute()
    c, k = F["changed"], F["kept"]
    f = lambda x: lang.dec(x, 2)
    scenes = [
        kit.Hook([(T("Sack the manager"), 108, kit.WHITE), (T("= instant bounce?"), 118, kit.CYAN)],
                 [(T("We checked {n} changes after a bad run.", n=c["n"]), 52, kit.WHITE),
                  (T("{k} leagues · {a} to {b}", k=F["leagues"], a=F["seasons"][0], b=F["seasons"][1]), 42, kit.GREY)],
                 say=T("Sack the manager. Do you get an instant bounce?")),
        _bars(T("Changed manager after a bad run"), c, T("More than double. Bounce confirmed?")),
        _bars(T("Same bad run, KEPT the manager"), k, T("They bounced too. Bad runs end on their own.")),
        kit.End([(T("Your club's manager:"), 60, kit.WHITE), (T("keep or sack?"), 100, kit.CYAN)],
                cta=T("Comment KEEP or SACK"), say=T("Your club's manager. Keep, or sack?")),
    ]
    source = T("Data: Epifani match database · {k} leagues · bad run = 3 points or fewer in 5 games "
               "· points per game, 5 games each side", k=F["leagues"])
    long = T("After a bad run (3 points or fewer in 5 games), {n} teams changed manager: they went from {cb} to "
             "{ca} points per game. Teams on the same bad run that kept their manager went from {kb} to {ka}. "
             "The bounce comes anyway.", n=c["n"], cb=f(c["before"]), ca=f(c["after"]), kb=f(k["before"]),
             ka=f(k["after"]))
    short = T("Changed manager: {cb} → {ca} points per game. Kept the manager: {kb} → {ka}.",
              cb=f(c["before"]), ca=f(c["after"]), kb=f(k["before"]), ka=f(k["after"]))
    caps = kit.make_captions(T("Sack the manager = instant bounce?"), long, short,
                             T("Your club's manager: keep or sack?"),
                             T("Does sacking the manager really work?"),
                             T("#football #premierleague #seriea #laliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
