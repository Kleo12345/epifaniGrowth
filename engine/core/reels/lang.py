"""
Language of the reel being built: English (the main channel) or Spanish (the Spain mirror channel).

Reel code writes its words in English and wraps them in T(); in Spanish, T() looks the English up in
core/reels/es.py and fills in the same {fields}. A phrase with no Spanish entry stops the build
(MissingTranslation), so a video never comes out half in English.

    with lang.use("es"):
        reel.build()                 # -> assets/output/reels/<name>_es.mp4, Spanish captions and voice

Numbers go through n(), pct(), share() and dec() so they read the local way:
    en 12,345 · 45% · 12.3%        es 12.345 · 45% · 12,3%   (Spanish groups thousands only from 5 digits;
    no space before % as Spanish sports media write it, so a figure never breaks across lines)
"""
from contextlib import contextmanager

LANG = "en"
LANGS = ("en", "es")


class MissingTranslation(KeyError):
    pass


@contextmanager
def use(code: str):
    global LANG
    if code not in LANGS:
        raise ValueError(f"unknown reel language {code!r}")
    old, LANG = LANG, code
    try:
        yield
    finally:
        LANG = old


def es() -> bool:
    return LANG == "es"


def T(text: str, **kw) -> str:
    """`text` (English, with {fields}) in the current language, fields filled in."""
    if LANG != "en":
        from core.reels.es import ES
        if text not in ES:
            raise MissingTranslation(f"no Spanish for: {text!r}")
        text = ES[text]
    return text.format(**kw) if kw else text


def n(x) -> str:
    """Whole number with thousands grouped: 12,345 / 12.345 (Spanish: 1234 stays 1234)."""
    x = int(round(x))
    if LANG == "es":
        return f"{x:,}".replace(",", ".") if abs(x) >= 10000 else str(x)
    return f"{x:,}"


def dec(x: float, places: int = 1) -> str:
    s = f"{x:.{places}f}"
    return s.replace(".", ",") if LANG == "es" else s


def share(x: float, places: int = 0) -> str:
    """0.453 -> 45%; 0.1234 with places=1 -> 12.3% / 12,3%."""
    return f"{dec(100 * x, places)}%"


def pct(a: int, b: int, places: int = 0) -> str:
    return share(a / b, places) if b else "n/a"


def ordinal(k: int) -> str:
    """17th / 17.º"""
    if LANG == "es":
        return f"{k}.º"
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def suffix() -> str:
    """File-name ending for the current language: '' or '_es'."""
    return "" if LANG == "en" else f"_{LANG}"


def league(name: str) -> str:
    """League or country label as shown in the reel's language (most league names stay as they are)."""
    if LANG == "es":
        from core.reels.es import LEAGUES
        return LEAGUES.get(name, name)
    return name
