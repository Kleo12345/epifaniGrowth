"""
Reel: what is the most common score in football? (Guess-first.)

Final scores of every finished league match 2021/22 to 2025/26 in 17 European leagues, written
home-away. The options are the four most common results.
"""
import pandas as pd

from core.reels import data, kit, shows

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
    race = shows.ScoreRace("Every final score, counted in date order", R["labels"], R["curves"], R["totals"],
                           R["board"], note=f"0-0? Only 1 game in {every_nil}.")
    race.say = f"{first['score'].replace('-', ' ')}. One game in {round(1 / first['share'])}."
    race.say_at = race._end + 0.4
    scenes = [
        kit.Hook([("The most common", 100, kit.WHITE), ("score in football?", 100, kit.CYAN)],
                 [(f"We counted {n:,} matches.", 52, kit.WHITE),
                  (f"{F['leagues']} European leagues · 2021/22 to 2025/26", 42, kit.GREY)],
                 say="What's the most common score in football?"),
        race,
        kit.End([("Your team's most", 60, kit.WHITE), ("common score?", 100, kit.CYAN)],
                cta="Comment your guess", say="Now guess your team's most common score."),
    ]
    source = f"Data: Epifani match database · {F['leagues']} European leagues · 2021/22 to 2025/26 · final scores"
    long = (f"We counted {n:,} league matches in {F['leagues']} European leagues (2021/22 to 2025/26). "
            f"The most common score is {first['score']} ({first['share']:.1%}), then "
            f"{', '.join(r['score'] for r in top[1:4])}. 0-0 is only 1 game in {every_nil}.")
    short = f"Most common score: {first['score']} ({first['share']:.1%} of {n:,} matches). 0-0? 1 in {every_nil}."
    caps = kit.make_captions("The most common score in football?", long, short,
                             "Guess your team's most common score",
                             "What is the most common score in football?",
                             "#football #premierleague #seriea #laliga #footballstats")
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
