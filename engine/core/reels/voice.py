"""
Spoken lines for the data reels: Kokoro (open model, Apache-2.0, commercial use allowed), run locally
with onnxruntime, so no API key and no monthly cost.

Off unless REEL_VOICE names a voice (e.g. af_heart, af_bella, am_michael, bm_george); "off" or unset
keeps the reels silent apart from the music. Model files live in assets/models/kokoro/:
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
"""
import os
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parents[2] / "assets" / "models" / "kokoro"
_k: list = []


def name() -> str:
    v = os.getenv("REEL_VOICE", "off").strip()
    return "" if v.lower() in ("", "off", "0", "none") else v


def enabled() -> bool:
    return bool(name())


def speak(text: str):
    """(samples float32, sample_rate) for one line, or None when the voice is off."""
    v = name()
    if not v or not text.strip():
        return None
    if not _k:
        from kokoro_onnx import Kokoro
        _k.append(Kokoro(str(MODEL_DIR / "kokoro-v1.0.onnx"), str(MODEL_DIR / "voices-v1.0.bin")))
    speed = float(os.getenv("REEL_VOICE_SPEED", "1.05"))
    lang = "en-gb" if v.startswith("b") else "en-us"   # bf_/bm_ voices are British
    return _k[0].create(text, voice=v, speed=speed, lang=lang)
