"""Slideshow gates, rendering and the daemon's post flow. No network.
Run with: python -m pytest core/test_slides.py"""
import copy as copylib
import itertools
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import journey_daemon as jd
from core import slides

POINT = {"headline": "You trust the table too early",
         "lines": ["Your team is top in autumn.", "The hard fixtures are still to come.", "Then winter arrives."],
         "takeaway": "Check who they have played so far.", "image": "A ball on a wet pitch."}
COPY = {"points": [dict(POINT) for _ in range(slides.N_POINTS)], "cover_image": "A stand at night.",
        "caption": "The table hides a lot.\nWhich one do you disagree with?"}


def _with(**change):
    c = copylib.deepcopy(COPY)
    c["points"][0].update(change)
    return c


def test_gates():
    assert slides._problems(COPY) == ""
    assert "betting words" in slides._problems(_with(takeaway="Check the odds first."))
    assert "digit" in slides._problems(_with(lines=["They won 4 in a row.", "Then lost.", "Twice."]))
    assert "headline" in slides._problems(_with(headline="This headline is far too long to fit on a slide"))
    assert "image" in slides._problems(_with(image=""))
    assert "how many" in slides._problems({**COPY, "caption": "Six reasons the table lies.\nAgree?"})
    assert "exactly" in slides._problems({**COPY, "points": COPY["points"][:3]})


def test_renders_every_slide_with_and_without_a_picture(tmp_path, monkeypatch):
    monkeypatch.setattr(slides, "write_copy", lambda topic, feedback="": {**COPY, "title": f"7 {topic}"})
    pics = itertools.cycle([None, Image.new("RGB", (1024, 1024), "navy")])
    asked = []
    monkeypatch.setattr(slides, "_picture", lambda prompt: (asked.append(prompt), next(pics))[1])
    monkeypatch.setattr(slides, "CTA_PICTURE", tmp_path / "cta_picture.jpg")
    show = slides.build_slideshow(slides.TOPICS[0], out_dir=tmp_path / "a")
    assert len(show["paths"]) == slides.N_POINTS + 2 and len(asked) == slides.N_POINTS + 2
    slides.build_slideshow(slides.TOPICS[0], out_dir=tmp_path / "b")
    assert len(asked) == 2 * slides.N_POINTS + 3  # the last slide's picture was reused, not regenerated
    assert all(Image.open(p).size == (slides.W, slides.H) for p in show["paths"])
    assert "epifanii.com" in show["caption"] and "#football" in show["caption"]


def _daemon(tmp_path, monkeypatch, post):
    sent, logged = [], []
    monkeypatch.setattr(jd, "SLIDES_STATE_PATH", tmp_path / "slides_state.json")
    monkeypatch.setattr(jd.slides, "build_slideshow", lambda topic: {
        "title": f"7 {topic}", "paths": ["a.jpg", "b.jpg"], "caption": "cap"})
    monkeypatch.setattr(jd.tg, "send_photos", lambda paths, caption="": sent.append(caption))
    monkeypatch.setattr(jd.tg, "send_message", lambda text, reply_markup=None: sent.append(text))
    monkeypatch.setattr(jd, "post_instagram_carousel", post)
    monkeypatch.setattr(jd, "_instagram_permalink", lambda media_id: "https://instagram.com/p/x")
    monkeypatch.setattr(jd.analytics, "log_social_post", lambda *a: logged.append(a))
    return sent, logged


def test_post_logs_once_and_moves_to_the_next_topic(tmp_path, monkeypatch):
    sent, logged = _daemon(tmp_path, monkeypatch, lambda paths, caption: "123")
    jd.job_slides()
    jd.job_slides()  # same day: no second build
    assert jd._slides_state()["status"] == "awaiting_approval" and len(sent) == 2
    jd._post_slides()
    jd._post_slides()  # double tap
    st = jd._slides_state()
    assert (st["status"], st["next_topic"], len(logged)) == ("posted", 1, 1)
    assert logged[0][0] == "instagram" and logged[0][3]["kind"] == "slides"


def test_failed_post_can_be_retried_on_the_same_topic(tmp_path, monkeypatch):
    def boom(paths, caption):
        raise RuntimeError("token expired")
    sent, logged = _daemon(tmp_path, monkeypatch, boom)
    jd.job_slides()
    jd._post_slides()
    st = jd._slides_state()
    assert st["status"] == "awaiting_approval" and "next_topic" not in st and not logged
    assert "token expired" in sent[-1]
