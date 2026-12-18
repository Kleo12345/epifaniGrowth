"""
Which set of social accounts the publishers talk to: "en" (the main Epifani accounts) or "es" (the Spain
mirror, @epifani_esp). The app keys (TIKTOK_CLIENT_KEY, YOUTUBE_CLIENT_ID, ...) are shared; only the
per-account login keys differ, and the Spanish ones live in engine/.env with an _ES suffix:

    INSTAGRAM_ACCESS_TOKEN_ES  INSTAGRAM_BUSINESS_ACCOUNT_ID_ES  TIKTOK_REFRESH_TOKEN_ES
    TIKTOK_ACCESS_TOKEN_ES     YOUTUBE_REFRESH_TOKEN_ES

    with accounts.use("es"):
        social_publish.publish(...)          # posts to @epifani_esp; rotated tokens saved as *_ES

The choice is per thread, so the daemon's other jobs (stats, comment alerts) keep using the English
accounts while a Spanish post is going out.
"""
import os
import threading
from contextlib import contextmanager

ACCOUNTS = ("en", "es")
PER_ACCOUNT = {"INSTAGRAM_ACCESS_TOKEN", "INSTAGRAM_BUSINESS_ACCOUNT_ID", "TIKTOK_REFRESH_TOKEN",
               "TIKTOK_ACCESS_TOKEN", "YOUTUBE_REFRESH_TOKEN"}
_local = threading.local()


def current() -> str:
    return getattr(_local, "acc", "en")


@contextmanager
def use(acc: str):
    if acc not in ACCOUNTS:
        raise ValueError(f"unknown account {acc!r}")
    old = current()
    _local.acc = acc
    try:
        yield
    finally:
        _local.acc = old


def key(name: str) -> str:
    """The .env name of `name` for the current account."""
    return f"{name}_ES" if current() == "es" and name in PER_ACCOUNT else name


def env(name: str, default: str = "") -> str:
    return os.getenv(key(name), default)
