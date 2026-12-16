"""
Reel: does more possession win matches?

Every finished league match 2021/22 to 2025/26 in the 17 European leagues that has a possession
figure for both sides (not all leagues and seasons have one) and where one side had more of the ball.
"""
import numpy as np
import pandas as pd

from core.reels import data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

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
    res = np.where(won, 0, np.where(lost, 2, 1))          # 0 won, 1 drew, 2 lost (the side with more ball)
    sample = [int(x) for x in rng.choice(res, size=min(100, n), replace=False)]
    return {"sample": sample, "n": n, "won": int(won.sum()), "lost": int(lost.sum()), "drew": int(n - won.sum() - lost.sum()),
            "big_n": int(big.sum()), "big_won": int(bw.sum()), "big_lost": int(bl.sum()),
            "leagues": m.league.nunique()}


def build() -> dict:
    F = compute()
    n, won, lost, drew = F["n"], F["won"], F["lost"], F["drew"]
    bn = F["big_n"]
    w = won / n
    plinko = shows.Plinko(T("100 random matches. The team with more of the ball..."), F["sample"],
                          [(T("Won"), kit.GREEN), (T("Drew"), kit.GREY), (T("Lost"), kit.RED)],
                          caption=T("All {n} matches: won {w}, lost {l}.", n=N(n), w=kit.pct(won, n),
                                    l=kit.pct(lost, n)))
    plinko.say = T("It won only {w}. It lost {l}. A coin flip.", w=P(w), l=P(lost / n))
    plinko.say_at = plinko._end + 0.4
    scenes = [
        kit.Hook([(T("More possession"), 104, kit.WHITE), (T("= more wins?"), 120, kit.CYAN)],
                 [(T("We checked {n} matches.", n=N(n)), 52, kit.WHITE),
                  (T("{k} European leagues · 2021/22 to 2025/26", k=F["leagues"]), 42, kit.GREY)],
                 say=T("Does more possession win you more matches?")),
        plinko,
        kit.End([(T("Keep the ball"), 70, kit.WHITE), (T("or hit on the break?"), 90, kit.CYAN)],
                cta=T("Comment ball or break"), say=T("So, keep the ball, or hit them on the break?")),
    ]
    source = T("Data: Epifani match database · {n} matches with possession stats · {k} leagues "
               "· 2021/22 to 2025/26", n=N(n), k=F["leagues"])
    long = T("We checked {n} league matches with possession stats ({k} European leagues, 2021/22 to "
             "2025/26). The team with more of the ball won {w}, drew {d} and lost {l}. Even with {big}% or "
             "more: won {bw}, lost {bl} ({bn} matches).", n=N(n), k=F["leagues"], w=kit.pct(won, n),
             d=kit.pct(drew, n), l=kit.pct(lost, n), big=BIG, bw=kit.pct(F["big_won"], bn),
             bl=kit.pct(F["big_lost"], bn), bn=N(bn))
    short = T("More possession won {w} and lost {l} of {n} matches. A coin flip.", w=kit.pct(won, n),
              l=kit.pct(lost, n), n=N(n))
    caps = kit.make_captions(T("More possession = more wins?"), long, short,
                             T("Keep the ball or hit on the break? Comment ball or break"),
                             T("Does more possession win matches?"),
                             T("#football #tactics #premierleague #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
