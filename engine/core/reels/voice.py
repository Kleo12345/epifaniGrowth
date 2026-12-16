"""
Spoken lines for the data reels: Kokoro (open model, Apache-2.0, commercial use allowed), run locally
with onnxruntime, so no API key and no monthly cost.

Spanish reels (lang.use("es")) speak with Piper (MIT engine) and a voice recorded in Spain, chosen by the
user on 2026-12-15 over Kokoro's Spanish voices (those sound muffled): REEL_VOICE_ES, default
"es_ES-sharvard-medium:M". Format "<model>[:<speaker>]", model file in assets/models/piper/:
  https://huggingface.co/rhasspy/piper-voices/tree/main/es/es_ES/sharvard/medium
  sharvard voice data: CC BY 3.0 (University of Edinburgh), credited in the Spanish captions (VOICE_CREDIT).
REEL_VOICE still switches the voice on or off for both languages.

Off unless REEL_VOICE names a voice (e.g. af_heart, af_bella, am_michael, bm_george); "off" or unset
keeps the reels silent apart from the music. Model files live in assets/models/kokoro/:
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
"""
import os
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parents[2] / "assets" / "models" / "kokoro"
PIPER_DIR = MODEL_DIR.parent / "piper"
ES_DEFAULT = "es_ES-sharvard-medium:M"
VOICE_CREDIT = "Voz: Piper · sharvard (CC BY 3.0)"
_k: list = []
_piper: dict = {}


def _speak_piper(text: str, spec: str, speed: float):
    import numpy as np
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    model, _, spk = spec.partition(":")
    if model not in _piper:
        _piper[model] = PiperVoice.load(str(PIPER_DIR / f"{model}.onnx"))
    v = _piper[model]
    sid = v.config.speaker_id_map.get(spk, int(spk) if spk.isdigit() else None) if spk else None
    cfg = SynthesisConfig(speaker_id=sid, length_scale=1 / speed)
    audio = np.concatenate([c.audio_float_array for c in v.synthesize(text, syn_config=cfg)]).astype(np.float32)
    return audio, v.config.sample_rate


def name() -> str:
    v = os.getenv("REEL_VOICE", "off").strip()
    return "" if v.lower() in ("", "off", "0", "none") else v


def enabled() -> bool:
    return bool(name())


def speak(text: str):
    """(samples float32, sample_rate) for one line, or None when the voice is off."""
    from core.reels import lang
    v = name()
    if not v or not text.strip():
        return None
    speed = float(os.getenv("REEL_VOICE_SPEED", "1.05"))
    if lang.es():
        spec = os.getenv("REEL_VOICE_ES", ES_DEFAULT).strip() or ES_DEFAULT
        if not spec.startswith(("ef_", "em_")):          # a Kokoro Spanish voice can still be named
            return _speak_piper(text, spec, speed)
        v = spec
    if not _k:
        from kokoro_onnx import Kokoro
        _k.append(Kokoro(str(MODEL_DIR / "kokoro-v1.0.onnx"), str(MODEL_DIR / "voices-v1.0.bin")))
    code = "es" if lang.es() else ("en-gb" if v.startswith("b") else "en-us")   # bf_/bm_ voices are British
    return _k[0].create(text, voice=v, speed=speed, lang=code)
