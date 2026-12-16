"""Checks for the reel languages (core/reels/lang.py, core/reels/es.py): every phrase a reel wraps in T()
has a Spanish entry with the same {fields}, and numbers read the local way."""
import ast
import string
from pathlib import Path

import pytest

from core.reels import lang
from core.reels.es import ES

REELS = Path(__file__).resolve().parent / "reels"


def _phrases():
    """Every T("literal") in the reel code, with the file it's in."""
    for f in sorted(REELS.glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text())):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "T"
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                yield f.name, node.args[0].value


def _fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def test_every_phrase_has_spanish():
    found = list(_phrases())
    assert len(found) > 200
    missing = [(f, p) for f, p in found if p not in ES]
    assert not missing, f"add to core/reels/es.py: {missing}"


def test_spanish_keeps_the_fields():
    bad = [(en, es) for en, es in ES.items() if _fields(en) != _fields(es)]
    assert not bad, bad


def test_numbers():
    assert (lang.n(12345), lang.share(0.453), lang.share(0.1234, 1), lang.ordinal(17)) == ("12,345", "45%", "12.3%", "17th")
    with lang.use("es"):
        assert (lang.n(12345), lang.n(2334), lang.share(0.1234, 1), lang.ordinal(17)) == ("12.345", "2334", "12,3%", "17.º")
        assert lang.T("{a} of {b}", a=3, b=9) == "3 de 9"
        assert lang.suffix() == "_es"
        with pytest.raises(lang.MissingTranslation):
            lang.T("a phrase nobody translated")
    assert lang.LANG == "en" and lang.T("{a} of {b}", a=3, b=9) == "3 of 9" and lang.suffix() == ""
