"""
Reel: the bookies' "sure thing" (favourite at odds under 1.20): how often does it fail?

All finished league matches 2021/22 to 2025/26 in 17 European leagues, closing 1X2 odds from the
league files. The favourite is the side with the shorter price.
"""
import numpy as np
import pandas as pd

from core.reels import data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

NAME = "sure_thing"
TITLE = "Odds under 1.20 = sure thing?"
LIMIT = 1.20
SHOW = {"Buyuksehyr": "Başakşehir", "Ad. Demirspor": "Adana Demirspor"}   # names as fans know them


def compute() -> dict:
    ms = []
    for folder in data.EUROPE:
        d = data.load(folder)
        d = d[(d.Season <= 2025) & d["1"].notna() & d["2"].notna()].copy()
        d["league"] = data.NAMES[folder]
        ms.append(d)
    m = pd.concat(ms)
    home_fav = m["1"] <= m["2"]
    m["fav_odds"] = np.where(home_fav, m["1"], m["2"])
    m["fav"] = np.where(home_fav, m.Home, m.Away)
    m["dog"] = np.where(home_fav, m.Away, m.Home)
    m["won"] = np.where(home_fav, m.HG > m.AG, m.AG > m.HG)
    m["lost"] = np.where(home_fav, m.HG < m.AG, m.AG < m.HG)
    s = m[m.fav_odds < LIMIT]
    n = len(s)
    won, lost = int(s.won.sum()), int(s.lost.sum())
    shocks = s[s.lost].sort_values("fav_odds").head(3)
    sh = [{"fav": SHOW.get(r.fav, r.fav), "dog": SHOW.get(r.dog, r.dog), "odds": float(r.fav_odds),
           "score": f"{int(r.HG)}-{int(r.AG)}", "home": SHOW.get(r.Home, r.Home), "away": SHOW.get(r.Away, r.Away),
           "season": data.season_label(int(r.Season)), "league": r.league} for r in shocks.itertuples()]
    # 30 real slips, with draws and losses in the same share as all of them
    rng = np.random.default_rng(3)
    k_bad = round(30 * (n - won) / n)
    k_lost = round(30 * lost / n)
    pick = pd.concat([s[s.won].sample(30 - k_bad, random_state=1), s[s.lost].sample(k_lost, random_state=2),
                      s[~s.won & ~s.lost].sample(k_bad - k_lost, random_state=3)])
    slips = [{"home": r.Home, "away": r.Away, "odds": float(r.fav_odds), "score": f"{int(r.HG)}-{int(r.AG)}",
              "res": "W" if r.won else ("L" if r.lost else "D"),
              "meta": f"{r.league} · {data.season_label(int(r.Season))}"} for r in pick.itertuples()]
    order = list(rng.permutation(len(slips)))
    first_loss = next(i for i, j in enumerate(order) if slips[j]["res"] == "L")
    order.insert(1, order.pop(first_loss))     # one of the first three, readable slips is a loss
    slips = [slips[j] for j in order]
    return {"n": n, "won": won, "lost": lost, "draw": n - won - lost, "slips": slips,
            "implied": float((1 / s.fav_odds).mean()), "shocks": sh, "leagues": m.league.nunique()}


def build() -> dict:
    F = compute()
    n, won, lost, draw = F["n"], F["won"], F["lost"], F["draw"]
    per100_bad = round(100 * (n - won) / n)
    per100_lost = round(100 * lost / n)
    s0 = F["shocks"][0]
    lg = F["leagues"]
    slips = [dict(s, meta=f"{L(s['meta'].split(' · ')[0])} · {s['meta'].split(' · ')[1]}") for s in F["slips"]]
    show = shows.Slips(T("Real bets on the favourite under 1.20:"), slips,
                       lambda shown, bad: T("{bad} of {shown} didn't win", bad=bad, shown=shown),
                       caption=T("All {n}: {k} in 100 didn't win.", n=N(n), k=per100_bad))
    show.say = T("{k} in a hundred don't win. {j} lose outright.", k=per100_bad, j=per100_lost)
    show.say_at = show._end + 0.8
    scenes = [
        kit.Hook([(T("Odds under 1.20"), 110, kit.CYAN), (T("= sure thing?"), 110, kit.WHITE)],
                 [(T("We checked {n} of them.", n=N(n)), 52, kit.WHITE),
                  (T("{k} European leagues · 2021/22 to 2025/26", k=lg), 42, kit.GREY)],
                 say=T("Odds under one twenty. Is it a sure thing?")),
        show,
        kit.Bars(T("The biggest shocks"), [
            {"label": f"{r['home']} {r['score']} {r['away']}", "frac": 1 / r["odds"],
             "value": f"{r['odds']:.2f}", "sub": T("{fav} lost · {season}", fav=r["fav"], season=r["season"]),
             "good": False}
            for r in F["shocks"]
        ], note=T("Priced at {p} to win. They won {w}. The odds were honest.", p=P(F["implied"]), w=P(won / n))),
        kit.End([(T("Biggest shock"), 70, kit.WHITE), (T("you've ever seen?"), 90, kit.CYAN)],
                cta=T("Comment the match"), say=T("What's the biggest shock you've ever seen?")),
    ]
    source = T("Data: Epifani match database · {k} leagues · 2021/22 to 2025/26 "
               "· closing 1X2 odds, favourite under 1.20", k=lg)
    long = T("We checked {n} matches where the favourite was priced under 1.20 ({k} European leagues, "
             "2021/22 to 2025/26). {won} won ({wp}), {draw} drew, {lost} lost. Biggest shock: {home} {score} "
             "{away} ({season}), {fav} at {odds}.", n=N(n), k=lg, won=N(won), wp=P(won / n), draw=N(draw),
             lost=N(lost), home=s0["home"], score=s0["score"], away=s0["away"], season=s0["season"],
             fav=s0["fav"], odds=f"{s0['odds']:.2f}")
    short = T("{lost} of {n} 'sure things' lost outright. {fav} lost at {odds}.", lost=N(lost), n=N(n),
              fav=s0["fav"], odds=f"{s0['odds']:.2f}")
    caps = kit.make_captions(T("Odds under 1.20 = sure thing?"), long, short,
                             T("Biggest shock you've ever seen? Comment the match"),
                             T("How often does a 'sure thing' lose?"),
                             T("#football #bundesliga #premierleague #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
