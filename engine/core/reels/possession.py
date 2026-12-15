"""
Reel: does more possession win matches?

Every finished league match 2021/22 to 2025/26 in the 17 European leagues that has a possession
figure for both sides (not all leagues and seasons have one) and where one side had more of the ball.
"""
import numpy as np
import pandas as pd

from core.reels import data, kit

NAME = "possession"
TITLE = "More possession = more wins?"
BIG = 65


def compute() -> dict:
    ms = []
    for folder in data.EUROPE:
        d = data.load(folder)
        if "POSS_H" not in d:
            continue
        d = d[(d.Season <= 2025)].dropna(subset=["POSS_H", "POSS_A"])
        d = d[d.POSS_H != d.POSS_A].copy()
        d["league"] = data.NAMES[folder]
        ms.append(d)
    m = pd.concat(ms)
    h = m.POSS_H > m.POSS_A
    won = np.where(h, m.HG > m.AG, m.AG > m.HG)
    lost = np.where(h, m.HG < m.AG, m.AG < m.HG)
    big = (m.POSS_H >= BIG) | (m.POSS_A >= BIG)
    bh = m.POSS_H[big] >= BIG
    bw = np.where(bh, m.HG[big] > m.AG[big], m.AG[big] > m.HG[big])
    bl = np.where(bh, m.HG[big] < m.AG[big], m.AG[big] < m.HG[big])
    n = len(m)
    rng = np.random.default_rng(5)   # the same 100 matches every build
    sample = [bool(x) for x in rng.choice(won, size=min(100, n), replace=False)]
    return {"sample": sample, "n": n, "won": int(won.sum()), "lost": int(lost.sum()), "drew": int(n - won.sum() - lost.sum()),
            "big_n": int(big.sum()), "big_won": int(bw.sum()), "big_lost": int(bl.sum()),
            "leagues": m.league.nunique()}


def build() -> dict:
    F = compute()
    n, won, lost, drew = F["n"], F["won"], F["lost"], F["drew"]
    bn = F["big_n"]
    w = won / n
    scenes = [
        kit.Hook([("More possession", 104, kit.WHITE), ("= more wins?", 120, kit.CYAN)],
                 [(f"We checked {n:,} matches.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="Does more possession win you more matches?"),
        kit.Balls("100 random matches. The team with more of the ball won:",
                  lambda shown, bad: f"{shown - bad} of {shown}", F["sample"],
                  good_word="won", bad_word="drew or lost", counter_color=kit.GREEN),
        kit.Bars("All the matches. The team with more of the ball...", [
            {"label": "Drew", "frac": drew / n, "value": kit.pct(drew, n), "sub": f"{drew:,}", "good": False},
            {"label": "Lost", "frac": lost / n, "value": kit.pct(lost, n), "sub": f"{lost:,}", "good": False},
            {"label": "Won", "frac": won / n, "value": kit.pct(won, n), "sub": f"{won:,} matches", "good": True},
        ], note=f"Even with {BIG}%+ of the ball: won {kit.pct(F['big_won'], bn)}, lost {kit.pct(F['big_lost'], bn)}.",
            last_pause=1.0, say=f"It won only {w:.0%}. It lost {lost / n:.0%}. A coin flip.", say_at=3.0),
        kit.End([("Keep the ball", 70, kit.WHITE), ("or hit on the break?", 90, kit.CYAN)],
                cta="Comment ball or break", say="So, keep the ball, or hit them on the break?"),
    ]
    source = (f"Data: Epifani match database · {n:,} matches with possession stats · {F['leagues']} leagues "
              "· 2021/22 to 2025/26")
    long = (f"We checked {n:,} league matches with possession stats ({F['leagues']} European leagues, 2021/22 to "
            f"2025/26). The team with more of the ball won {kit.pct(won, n)}, drew {kit.pct(drew, n)} and lost "
            f"{kit.pct(lost, n)}. Even with {BIG}% or more: won {kit.pct(F['big_won'], bn)}, lost "
            f"{kit.pct(F['big_lost'], bn)} ({bn} matches).")
    short = f"More possession won {kit.pct(won, n)} and lost {kit.pct(lost, n)} of {n:,} matches. A coin flip."
    caps = kit.make_captions("More possession = more wins?", long, short,
                             "Keep the ball or hit on the break? Comment ball or break",
                             "Does more possession win matches?",
                             "#football #tactics #premierleague #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
