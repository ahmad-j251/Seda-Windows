import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(*parts: str) -> str:
    """Path next to the exe when frozen, else relative to the project root."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = ROOT
    return os.path.join(base, *parts)


def _deep_merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


DEFAULTS = {
    "assistant_name": "سِدا",
    "language": "fa",
    "wake_words": ["دستیار", "سدا", "assistant"],
    "vosk_model": "models/vosk-model-small-fa-0.42",
    "vosk_model_en": "models/vosk-model-small-en-us-0.15",
    "sample_rate": 16000,
    "command_timeout_sec": 12,
    "beep_on_wake": True,
    "tts": {"prefer_online": True, "online_voice": "fa-IR-FaridNeural",
            "offline_voice_hint": "persian|farsi|fa", "rate": 185},
    "online": {"enabled": True, "stt_fallback": True, "stt_language": "fa-IR",
               "llm_api_key": "", "llm_base_url": "https://api.openai.com/v1",
               "llm_model": "gpt-4o-mini"},
    "music_engine": "youtube",
    "ptt_key": "f9",
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    path = resource_path("config.json")
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                cfg = _deep_merge(cfg, json.load(f))
        except Exception as e:
            print(f"[config] bad config.json, using defaults: {e}", file=sys.stderr)
    return cfg
