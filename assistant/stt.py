"""Speech-to-text: Vosk (offline) with an optional Google fallback (online)."""
import json
import os

from .config import resource_path


def _model_path(cfg, key):
    return resource_path(cfg.get(key, ""))


class STT:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.model = None
        self.online_cfg = cfg.get("online", {})
        try:
            from vosk import Model
            path = _model_path(cfg, "vosk_model")
            if path and os.path.isdir(path):
                self.model = Model(path, cfg.get("sample_rate", 16000))
        except Exception as e:
            print(f"[stt] vosk unavailable: {e}")
        if self.model is None:
            print("[stt] WARNING: no Vosk model found. Run: python tools/download_models.py")

    @property
    def offline_ready(self) -> bool:
        return self.model is not None

    def recognizer(self) -> "object":
        from vosk import KaldiRecognizer
        return KaldiRecognizer(self.model, self.cfg.get("sample_rate", 16000))

    # ---- streaming helpers -------------------------------------------------
    def feed(self, rec, data: bytes, tag: str = ""):
        """Feed raw PCM16 audio into a recognizer; return partial/final events."""
        events = []
        if rec.AcceptWaveform(data):
            res = json.loads(rec.Result())
            if res.get("text"):
                events.append({"tag": tag, "type": "final", "text": res["text"]})
        else:
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if partial:
                events.append({"tag": tag, "type": "partial", "text": partial})
        return events

    # ---- online fallback ---------------------------------------------------
    def recognize_online(self, raw_audio: bytes) -> str:
        """Google STT on buffered PCM16 mono audio (no PyAudio needed)."""
        if not (self.online_cfg.get("stt_fallback") and self.online_cfg.get("enabled", True)):
            return ""
        try:
            import speech_recognition as sr
            audio = sr.AudioData(raw_audio, self.cfg.get("sample_rate", 16000), 2)
            return sr.Recognizer().recognize_google(
                audio, language=self.online_cfg.get("stt_language", "fa-IR"))
        except Exception:
            return ""
