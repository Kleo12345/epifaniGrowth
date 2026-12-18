"""
Soundtrack for the data reels, synthesised from scratch with numpy: a short music bed (pad, bass, kick,
hi-hat) plus sound effects placed on the animation's own timeline (a pop per ball, whooshes on scene
changes, a riser before the twist, a bell on the result).

Nothing is sampled or downloaded, so there is no licence to clear: the reels can be posted through the
platform APIs, which cannot attach the apps' own trending sounds.

    events = [(t_seconds, "pop", {"pitch": 0.5}), (t, "thud", {}), (t, "whoosh", {}), ...]
    write_wav(path, duration=18.0, events=events, drums_from=2.8)
"""
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 104

# A minor - F - C - G, two bars each
CHORDS = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]


def _rng() -> np.random.Generator:
    return np.random.default_rng(7)   # fixed seed: the same reel always gets the same soundtrack


def _t(n: int) -> np.ndarray:
    return np.arange(n) / SR


def _add(buf: np.ndarray, start: float, sig: np.ndarray, gain: float = 1.0) -> None:
    i = int(start * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def _lowpass(x: np.ndarray, k: int) -> np.ndarray:
    k = max(1, k)
    if k <= 64:
        return np.convolve(x, np.ones(k) / k, mode="same")
    c = np.cumsum(np.concatenate([np.zeros(k // 2 + 1), x, np.zeros(k)]))   # moving average, any k
    return (c[k:k + len(x)] - c[:len(x)]) / k


# ----------------------------------------------------------------------------- instruments

def kick() -> np.ndarray:
    t = _t(int(0.32 * SR))
    f = 45 + 95 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)


def hat() -> np.ndarray:
    n = _rng().standard_normal(int(0.035 * SR))
    hp = n - _lowpass(n, 6)
    return hp * np.exp(-_t(len(n)) * 120)


def bass(freq: float, length: float) -> np.ndarray:
    t = _t(int(length * SR))
    return (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * 3.2)


def pad(chord, length: float) -> np.ndarray:
    t = _t(int(length * SR))
    s = sum(np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.004 * t) for f in chord)
    env = np.minimum(1, t / 0.4) * np.minimum(1, (length - t) / 0.5)
    return s / (2 * len(chord)) * env


def pop(pitch: float = 0.5) -> np.ndarray:
    t = _t(int(0.09 * SR))
    f0 = 520 + 700 * pitch
    f = f0 * (1 + 0.6 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)


def thud() -> np.ndarray:
    t = _t(int(0.16 * SR))
    f = 90 + 120 * np.exp(-t * 40)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    noise = _lowpass(_rng().standard_normal(len(t)), 30) * 2.5
    return (tone + 0.5 * noise) * np.exp(-t * 26)


def whoosh(length: float = 0.45) -> np.ndarray:
    n = _rng().standard_normal(int(length * SR))
    t = _t(len(n))
    env = np.sin(np.pi * t / length) ** 2
    k = (4 + 40 * (1 - t / length)).astype(int)
    out = np.zeros_like(n)
    for a in range(0, len(n), 512):           # a sweeping low-pass, block by block
        blk = _lowpass(n[a:a + 1024], int(k[a]))
        m = min(512, len(n) - a)
        out[a:a + m] = blk[:m]
    return out * env * 1.6


def riser(length: float = 1.0) -> np.ndarray:
    t = _t(int(length * SR))
    f = 200 * (4 ** (t / length))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    raw = _rng().standard_normal(len(t))
    noise = raw - _lowpass(raw, 4)
    return (0.5 * tone + 0.3 * noise) * (t / length) ** 2


def bell(freq: float = 880.0) -> np.ndarray:
    t = _t(int(1.4 * SR))
    parts = [(1, 1.0), (2.76, 0.45), (5.4, 0.25), (8.93, 0.12)]
    return sum(a * np.sin(2 * np.pi * freq * r * t) for r, a in parts) * np.exp(-t * 3.5) / 1.8


def _band(x: np.ndarray, lo_k: int, hi_k: int) -> np.ndarray:
    """Rough band-pass: keep what a short average keeps, minus what a long one keeps."""
    return _lowpass(x, lo_k) - _lowpass(x, hi_k)


def flap(pitch: float = 0.5) -> np.ndarray:
    """One split-flap card falling: a dry plastic click."""
    t = _t(int(0.03 * SR))
    n = _rng().standard_normal(len(t))
    click = (n - _lowpass(n, 3)) * np.exp(-t * 260)
    tone = np.sin(2 * np.pi * (1600 + 900 * pitch) * t) * np.exp(-t * 300)
    return click * 0.9 + tone * 0.5


def stamp() -> np.ndarray:
    """A rubber stamp hitting paper on a desk: low knock plus a short paper slap."""
    t = _t(int(0.22 * SR))
    f = 70 + 90 * np.exp(-t * 50)
    knock = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
    n = _rng().standard_normal(len(t))
    slap = _band(n, 2, 18) * np.exp(-t * 90) * 1.6
    return knock + slap


def paper(length: float = 0.18) -> np.ndarray:
    """A slip sliding onto the pile."""
    n = _rng().standard_normal(int(length * SR))
    t = _t(len(n))
    return (n - _lowpass(n, 5)) * np.sin(np.pi * t / length) ** 2 * 0.8


def peg(pitch: float = 0.5) -> np.ndarray:
    """A ball tapping a peg."""
    t = _t(int(0.05 * SR))
    f = 1900 + 1500 * pitch
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 110)


def clink(pitch: float = 0.5) -> np.ndarray:
    """A ball landing in a bin: a short metallic ring."""
    t = _t(int(0.35 * SR))
    f0 = 1300 + 700 * pitch
    parts = [(1, 1.0), (1.59, 0.6), (2.41, 0.35), (3.9, 0.2)]
    return sum(a * np.sin(2 * np.pi * f0 * r * t) for r, a in parts) * np.exp(-t * 14) / 2.2


def crowd(length: float = 3.0, swell: float = 1.0) -> np.ndarray:
    """Stadium crowd: band-passed noise with a slow murmur; swell=1 rises to a roar at the end."""
    rng = _rng()
    n = rng.standard_normal(int(length * SR))
    t = _t(len(n))
    body = _band(n, 10, 120)
    slow = _lowpass(rng.standard_normal(len(n)), 4000)
    murmur = 1 + 0.3 * slow / max(1e-9, float(np.abs(slow).max()))
    env = np.minimum(1, t / 0.4) * np.minimum(1, (length - t) / 0.6)
    env *= (1 - swell) + swell * (0.35 + 0.65 * (t / length) ** 1.5)
    return body * murmur * env * 2.2


def whistle(length: float = 0.45) -> np.ndarray:
    """Referee's pea whistle: a bright tone with the pea's fast trill."""
    t = _t(int(length * SR))
    trill = 1 + 0.35 * np.sin(2 * np.pi * 34 * t)
    f = 2950 * (1 + 0.012 * np.sin(2 * np.pi * 34 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.02) * np.minimum(1, (length - t) / 0.05)
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * trill * env * 0.6


SFX = {"pop": (pop, 0.35), "thud": (thud, 0.45), "whoosh": (whoosh, 0.25), "riser": (riser, 0.22),
       "bell": (bell, 0.32), "flap": (flap, 0.30), "stamp": (stamp, 0.55), "paper": (paper, 0.22),
       "peg": (peg, 0.12), "clink": (clink, 0.22), "crowd": (crowd, 0.30), "whistle": (whistle, 0.28)}


# ----------------------------------------------------------------------------- mix

def music(duration: float, drums_from: float = 0.0) -> np.ndarray:
    beat = 60 / BPM
    m = np.zeros(int(duration * SR))
    bar = 4 * beat
    k, t0 = 0, 0.0
    while t0 < duration:
        chord = CHORDS[k % len(CHORDS)]
        _add(m, t0, pad(chord, 2 * bar), 0.20)
        for b in range(8):
            tb = t0 + b * beat
            if tb >= drums_from:
                if b % 2 == 0:
                    _add(m, tb, bass(chord[0] / 2, beat * 1.8), 0.22)
                _add(m, tb, kick(), 0.55)
                _add(m, tb + beat / 2, hat(), 0.10)
        t0 += 2 * bar
        k += 1
    return m


def _duck(n: int, spans: list, depth: float = 0.3, ramp: float = 0.15) -> np.ndarray:
    """Gain curve that dips to `depth` during each (start, end) span, with short ramps."""
    g = np.ones(n)
    r = int(ramp * SR)
    for a, b in spans:
        i, j = max(0, int(a * SR) - r), min(n, int(b * SR) + r)
        if i >= j:
            continue
        seg = np.full(j - i, depth)
        k = min(r, (j - i) // 2)
        if k:
            seg[:k] = np.linspace(1, depth, k)
            seg[-k:] = np.linspace(depth, 1, k)
        g[i:j] = np.minimum(g[i:j], seg)
    return g


def write_wav(path: Path, duration: float, events: list, drums_from: float = 0.0,
              voice: list | None = None) -> Path:
    """voice: [(t_seconds, samples, sample_rate)] spoken lines; music and effects dip under them."""
    m = music(duration, drums_from)
    hush = [(t, t + kw.get("length", 0.5)) for t, kind, kw in events if kind == "hush"]
    if hush:                                          # a beat of silence: the music drops out completely
        m = m * _duck(len(m), hush, depth=0.0, ramp=0.05)
    fx = np.zeros_like(m)
    for t, kind, kw in events:
        if kind == "hush":
            continue
        fn, gain = SFX[kind]
        _add(fx, t, fn(**kw), gain)
    vo, spans = np.zeros_like(m), []
    for t, samples, sr in voice or []:
        s = np.asarray(samples, dtype=float)
        if sr != SR:   # band-limited resample (linear interpolation dulls and roughens speech)
            from math import gcd
            from scipy.signal import resample_poly
            g = gcd(SR, sr)
            s = resample_poly(s, SR // g, sr // g)
        s = s / max(1e-9, float(np.abs(s).max()))
        _add(vo, t, s, 0.9)
        spans.append((t, t + len(s) / SR))
    mix = (0.75 * m + fx) * _duck(len(m), spans) + vo
    fade = int(1.2 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)          # soft limiter
    mix *= 0.89 / max(1e-9, float(np.abs(mix).max()))  # about -1 dBFS peak
    right = np.roll(mix, int(0.0006 * SR))           # a touch of stereo width
    pcm = (np.stack([mix, right], axis=1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path
