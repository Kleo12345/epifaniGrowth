"""
Reel: what is the most common score in football? (Guess-first.)

Final scores of every finished league match 2021/22 to 2025/26 in 17 European leagues, written
home-away. The options are the four most common results.
"""
import pandas as pd

from core.reels import data, kit, shows
from core.reels.lang import T, league as L, n as N, share as P

NAME = "common_score"
TITLE = "The most common score in football?"


def compute() -> dict:
    ms = []
    for folder in data.EUROPE:
        d = data.load(folder)
        ms.append(d[d.Season <= 2025])
    m = pd.concat(ms).sort_values("Date", kind="stable").reset_index(drop=True)
    sc = (m.HG.astype(int).astype(str) + "-" + m.AG.astype(int).astype(str)).value_counts()
    n = int(sc.sum())
    top = [{"score": s, "n": int(c), "share": c / n} for s, c in sc.head(6).items()]
    # the options: the answer plus the usual guesses (0-0 included), four in all
    names = list(dict.fromkeys([top[0]["score"], "1-0", "2-1", "0-0"] + [r["score"] for r in top]))[:4]
    options = [{"score": s, "n": int(sc[s]), "share": sc[s] / n} for s in names]
    nil = int(sc.get("0-0", 0))
    big = int(((m.HG + m.AG) >= 7).sum())
    # the race: counts of the final top 6, cumulative in date order, from the 400th match on
    labels = [r["score"] for r in top]
    ss = (m.HG.astype(int).astype(str) + "-" + m.AG.astype(int).astype(str))
    hits = {lab: (ss == lab).cumsum().to_numpy() for lab in labels}
    marks = [int(x) for x in pd.Series(range(90)).map(lambda k: 400 + (n - 400) * k / 89).round()]
    curves = [[int(hits[lab][i - 1]) for lab in labels] for i in marks]
    step = max(1, n // 70)
    board = [(m.Home[i], m.Away[i], ss[i]) for i in range(0, n, step)][:70]
    race = {"labels": labels, "curves": curves, "totals": marks, "board": board}
    return {"n": n, "top": top, "race": race, "options": options, "nil": nil, "nil_share": nil / n, "seven_plus": big, "leagues": len(data.EUROPE)}


def build() -> dict:
    F = compute()
    n, top = F["n"], F["top"]
    first = top[0]
    every_nil = round(1 / F["nil_share"])
    R = F["race"]
    race = shows.ScoreRace(T("Every final score, counted in date order"), R["labels"], R["curves"], R["totals"],
                           R["board"], note=T("0-0? Only 1 game in {k}.", k=every_nil))
    h, g = first["score"].split("-")
    race.say = T("{h} {a}. One game in {k}.", h=h, a=g, k=round(1 / first["share"]))   # es: "1 a 1"
    race.say_at = race._end + 0.4
    lg = F["leagues"]
    scenes = [
        kit.Hook([(T("The most common"), 100, kit.WHITE), (T("score in football?"), 100, kit.CYAN)],
                 [(T("We counted {n} matches.", n=N(n)), 52, kit.WHITE),
                  (T("{k} European leagues · 2021/22 to 2025/26", k=lg), 42, kit.GREY)],
                 say=T("What's the most common score in football?")),
        race,
        kit.End([(T("Your team's most"), 60, kit.WHITE), (T("common score?"), 100, kit.CYAN)],
                cta=T("Comment your guess"), say=T("Now guess your team's most common score.")),
    ]
    source = T("Data: Epifani match database · {k} European leagues · 2021/22 to 2025/26 · final scores", k=lg)
    long = T("We counted {n} league matches in {k} European leagues (2021/22 to 2025/26). The most common "
             "score is {score} ({p}), then {next}. 0-0 is only 1 game in {e}.", n=N(n), k=lg,
             score=first["score"], p=P(first["share"], 1), next=", ".join(r["score"] for r in top[1:4]), e=every_nil)
    short = T("Most common score: {score} ({p} of {n} matches). 0-0? 1 in {e}.", score=first["score"],
              p=P(first["share"], 1), n=N(n), e=every_nil)
    caps = kit.make_captions(T("The most common score in football?"), long, short,
                             T("Guess your team's most common score"),
                             T("What is the most common score in football?"),
                             T("#football #premierleague #seriea #laliga #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
