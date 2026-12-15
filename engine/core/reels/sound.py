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
    return np.convolve(x, np.ones(max(1, k)) / max(1, k), mode="same")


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


SFX = {"pop": (pop, 0.35), "thud": (thud, 0.45), "whoosh": (whoosh, 0.25), "riser": (riser, 0.22),
       "bell": (bell, 0.32)}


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
    fx = np.zeros_like(m)
    for t, kind, kw in events:
        fn, gain = SFX[kind]
        _add(fx, t, fn(**kw), gain)
    vo, spans = np.zeros_like(m), []
    for t, samples, sr in voice or []:
        s = np.asarray(samples, dtype=float)
        if sr != SR:   # plain linear resample; fine for speech
            s = np.interp(np.arange(int(len(s) * SR / sr)) * sr / SR, np.arange(len(s)), s)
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
