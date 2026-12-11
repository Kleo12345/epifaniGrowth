"""
Reel: does sacking the manager bring a bounce?

A "bad run" is 3 points or fewer from 5 league games. Changes: the manager named in the match data
differs from the previous game's (caretakers count), with 5 games on each side inside the season.
Control: the same bad run with no change in the 5 games before or after, counted once per spell
(windows do not overlap). Compares points per game in the 5 games before and the 5 after.
"""
from core.reels import data, kit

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
    return kit.Bars(title, [
        {"label": "5 games before", "frac": v["before"] / 3, "value": f"{v['before']:.2f}",
         "sub": "points per game", "good": False},
        {"label": "5 games after", "frac": v["after"] / 3, "value": f"{v['after']:.2f}",
         "sub": "points per game", "good": True},
    ], note=note, dur=5.2, gap=0.9)


def build() -> dict:
    F = compute()
    c, k = F["changed"], F["kept"]
    scenes = [
        kit.Hook([("Sack the manager", 108, kit.WHITE), ("= instant bounce?", 118, kit.CYAN)],
                 [(f"We checked {c['n']} changes after a bad run.", 52, kit.WHITE),
                  (f"{F['leagues']} leagues · {F['seasons'][0]} to {F['seasons'][1]}", 42, kit.GREY)]),
        _bars("Changed manager after a bad run", c, "More than double. Bounce confirmed?"),
        _bars("Same bad run, KEPT the manager", k, "They bounced too. Bad runs end on their own."),
        kit.End([("Your club's manager:", 60, kit.WHITE), ("keep or sack?", 100, kit.CYAN)],
                cta="Comment KEEP or SACK"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} leagues · bad run = 3 points or fewer in 5 games "
              "· points per game, 5 games each side")
    long = (f"After a bad run (3 points or fewer in 5 games), {c['n']} teams changed manager: they went from "
            f"{c['before']:.2f} to {c['after']:.2f} points per game. Teams on the same bad run that kept "
            f"their manager went from {k['before']:.2f} to {k['after']:.2f}. The bounce comes anyway.")
    short = (f"Changed manager: {c['before']:.2f} → {c['after']:.2f} points per game. "
             f"Kept the manager: {k['before']:.2f} → {k['after']:.2f}.")
    caps = kit.make_captions("Sack the manager = instant bounce?", long, short,
                             "Your club's manager: keep or sack?",
                             "Does sacking the manager really work?",
                             "#football #premierleague #seriea #laliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
