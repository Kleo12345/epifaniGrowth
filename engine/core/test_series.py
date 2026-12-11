"""Voting serial: the vote count, the gates, panel timing and the state flow. No network.
Run with: python -m pytest core/test_series.py"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import series

EP = {"beats": [{"say": "You run onto the pitch with no idea what to do.", "scene": "The founder runs on.",
                 "chip": "THE PLAN: NONE"} for _ in range(series.ILLUSTRATED)],
      "choice": {"a": {"key": "SHOOT", "pitch": "Go for goal"}, "b": {"key": "PASS", "pitch": "Play it safe"}},
      "hud": {"minute": "63'", "score": "0-1", "suspicion": 35},
      "summary": "You came on as a substitute.", "hook_caption": "A developer on a pro pitch."}


def _with(**change):
    return {**copy.deepcopy(EP), **change}


def test_tally_counts_one_vote_per_clear_comment():
    texts = ["SHOOT!!", "shoot it", "pass", "Pass or shoot? no idea", "great video", "passing by"]
    assert series.tally(texts, "SHOOT", "PASS") == (2, 1)


def test_gates():
    assert series._problems(EP) == ""
    assert "betting words" in series._problems(_with(hook_caption="Place your bet."))
    assert "read in words" in series._problems(_with(hook_caption="The model says 0.2 chance."))
    assert "choice key" in series._problems(_with(choice={**EP["choice"], "a": {"key": "GO FOR IT", "pitch": "x"}}))
    assert "inside the other" in series._problems(
        _with(choice={"a": {"key": "PASS", "pitch": "x"}, "b": {"key": "PASSBACK", "pitch": "y"}}))
    assert "hud" in series._problems(_with(hud={"minute": "like 63'", "score": "0-1", "suspicion": 3}))
    assert "exactly" in series._problems(_with(beats=EP["beats"][:4]))


def test_panel_starts_follow_the_voice_not_an_even_split():
    texts = ["One two.", "Three four five six.", "Seven."]
    cues = [(0.0, 1.0, "One two."), (1.0, 5.0, "Three four five six."), (5.0, 6.0, "Seven.")]
    assert series.panel_starts(texts, cues, 6.0) == [0.0, 1.0, 5.0]
    assert series.panel_starts(texts, [], 6.0)[0] == 0.0  # no captions: by share of the text


def test_short_cues_keep_the_timeline():
    out = series.short_cues([(0.0, 4.0, "one two three four five six")])
    assert [t for _, _, t in out] == ["one two three", "four five six"]
    assert out[0][0] == 0.0 and out[-1][1] == 4.0 and out[0][1] == out[1][0]


def test_vote_decides_the_next_episode_and_no_votes_is_said_out_loud(tmp_path, monkeypatch):
    monkeypatch.setattr(series, "STATE_PATH", tmp_path / "series_state.json")
    monkeypatch.setattr(series, "_episode_instagram_id", lambda n: "m1")
    monkeypatch.setattr(series, "_instagram_comments", lambda media_id: ["pass", "PASS", "shoot"])
    series.commit({**EP, "episode": 1})
    st = series.load_state()
    assert (st["episode"], st["story"], st["choice"]["a"]["key"]) == (1, [EP["summary"]], "SHOOT")
    votes = series.count_votes(st)
    assert votes == {"a": 1, "b": 2, "voted": True, "winner": "b"}
    assert "Pass won with 2 of 3 comments" in series._vote_line(st, votes)
    series.add_votes(5, 0)  # typed in from TikTok
    assert series.count_votes(series.load_state())["winner"] == "a"

    monkeypatch.setattr(series, "_instagram_comments", lambda media_id: [])
    series.add_votes(0, 0)
    st = series.load_state()
    votes = series.count_votes(st)
    assert votes["voted"] is False and "Nobody voted" in series._vote_line(st, votes)
