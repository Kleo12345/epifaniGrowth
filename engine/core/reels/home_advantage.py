"""
Reel: where is home advantage biggest?

Home-win share of every match with a result in each league the engine tracks (leagues with at least
1,000 matches), from 2021/22 on. Bars are drawn on the true 0-100% scale.
"""
from core.reels import data, kit
from core.reels.lang import T, league as L, n as N, share as P

NAME = "home_advantage"
TITLE = "Home advantage: where is it biggest?"
MIN_MATCHES = 1000


def compute() -> dict:
    rows = []
    for folder, name in data.NAMES.items():
        df = data.load(folder)
        df = df[df.Season >= 2021]
        if len(df) < MIN_MATCHES:
            continue
        rows.append({"league": name, "n": len(df), "home": float((df.HG > df.AG).mean()),
                     "away": float((df.HG < df.AG).mean())})
    rows.sort(key=lambda r: -r["home"])
    return {"rows": rows, "leagues": len(rows), "matches": sum(r["n"] for r in rows)}


def _bar(r, good):
    return {"label": L(r["league"]), "frac": r["home"], "value": P(r["home"]),
            "sub": T("home wins · away {p}", p=P(r["away"])), "good": good}


def build() -> dict:
    F = compute()
    rows, k = F["rows"], F["leagues"]
    top, bottom = rows[:5], rows[-5:][::-1]
    sa = next((i for i, r in enumerate(rows) if r["league"] == "Serie A"), None)
    sa_note = (T("Serie A: {p}, {o} of {k}.", p=P(rows[sa]["home"]), o=kit.ordinal(sa + 1), k=k) if sa is not None
               else T("Smallest: {lg}.", lg=L(rows[-1]["league"])))
    t0 = top[0]
    scenes = [
        kit.Hook([(T("Home advantage:"), 104, kit.WHITE), (T("where is it biggest?"), 100, kit.CYAN)],
                 [(T("We checked {n} matches.", n=N(F["matches"])), 52, kit.WHITE),
                  (T("{k} leagues · 2021/22 to today", k=k), 42, kit.GREY)],
                 say=T("Where is home advantage biggest in football?")),
        kit.Bars(T("Biggest home advantage"), [_bar(r, True) for r in top],
                 note=T("{lg}: home teams win {p} of matches.", lg=L(t0["league"]), p=P(t0["home"])), dur=5.0,
                 gap=0.4, say=T("{lg}. Home teams win {x} percent.", lg=L(t0["league"]), x=round(t0["home"] * 100)),
                 say_at=2.4),
        kit.Bars(T("Smallest home advantage"), [_bar(r, False) for r in bottom], note=sa_note, dur=5.0, gap=0.4),
        kit.End([(T("Hardest away ground"), 64, kit.WHITE), (T("you've ever been to?"), 92, kit.CYAN)],
                cta=T("Comment it"), say=T("What's the hardest away ground you've ever been to?")),
    ]
    source = T("Data: Epifani match database · {k} leagues · {n} matches since 2021/22 · share of home wins",
               k=k, n=N(F["matches"]))
    lst = lambda rs: ", ".join(f"{L(r['league'])} {P(r['home'])}" for r in rs)
    long = T("Home-win share across {n} matches in {k} leagues since 2021/22. Biggest: {top}. Smallest: {bot}.",
             n=N(F["matches"]), k=k, top=lst(top[:3]), bot=lst(bottom[:3]))
    short = T("Biggest: {lg} {p} home wins. Smallest: {lg2} {p2}. {sa}", lg=L(t0["league"]), p=P(t0["home"]),
              lg2=L(bottom[0]["league"]), p2=P(bottom[0]["home"]), sa=sa_note)
    caps = kit.make_captions(T("Home advantage: where is it biggest?"), long, short,
                             T("Hardest away ground you've ever been to?"),
                             T("Where is home advantage biggest in football?"),
                             T("#football #seriea #premierleague #brasileirao #footballstats"))
    return kit.finish(NAME, TITLE, scenes, source, caps, F)


if __name__ == "__main__":
    print(build())
