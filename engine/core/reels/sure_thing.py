"""
Reel: the bookies' "sure thing" (favourite at odds under 1.20): how often does it fail?

All finished league matches 2021/22 to 2025/26 in 17 European leagues, closing 1X2 odds from the
league files. The favourite is the side with the shorter price.
"""
import numpy as np
import pandas as pd

from core.reels import data, kit, shows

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
    slips = shows.Slips("Real bets on the favourite under 1.20:", F["slips"],
                        lambda shown, bad: f"{bad} of {shown} didn't win",
                        caption=f"All {n}: {per100_bad} in 100 didn't win.")
    slips.say = f"{per100_bad} in a hundred don't win. {per100_lost} lose outright."
    slips.say_at = slips._end + 0.8
    scenes = [
        kit.Hook([("Odds under 1.20", 110, kit.CYAN), ("= sure thing?", 110, kit.WHITE)],
                 [(f"We checked {n} of them.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="Odds under one twenty. Is it a sure thing?"),
        slips,
        kit.Bars("The biggest shocks", [
            {"label": f"{r['home']} {r['score']} {r['away']}", "frac": 1 / r["odds"],
             "value": f"{r['odds']:.2f}", "sub": f"{r['fav']} lost · {r['season']}", "good": False}
            for r in F["shocks"]
        ], note=f"Priced at {F['implied']:.0%} to win. They won {won / n:.0%}. The odds were honest."),
        kit.End([("Biggest shock", 70, kit.WHITE), ("you've ever seen?", 90, kit.CYAN)],
                cta="Comment the match", say="What's the biggest shock you've ever seen?"),
    ]
    source = (f"Data: Epifani match database · {F['leagues']} leagues · 2021/22 to 2025/26 "
              "· closing 1X2 odds, favourite under 1.20")
    long = (f"We checked {n} matches where the favourite was priced under 1.20 ({F['leagues']} European "
            f"leagues, 2021/22 to 2025/26). {won} won ({won / n:.0%}), {draw} drew, {lost} lost. Biggest "
            f"shock: {s0['home']} {s0['score']} {s0['away']} ({s0['season']}), {s0['fav']} at {s0['odds']:.2f}.")
    short = f"{lost} of {n} 'sure things' lost outright. {s0['fav']} lost at {s0['odds']:.2f}."
    caps = kit.make_captions("Odds under 1.20 = sure thing?", long, short,
                             "Biggest shock you've ever seen? Comment the match",
                             "How often does a 'sure thing' lose?",
                             "#football #bundesliga #premierleague #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
