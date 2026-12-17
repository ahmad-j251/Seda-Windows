"""Text-to-speech: Edge neural voices online (great Persian), SAPI5 offline."""
import os
import tempfile
import threading


class Speaker:
    def __init__(self, cfg: dict, is_online: bool):
        self.cfg = cfg
        self.tts_cfg = cfg.get("tts", {})
        self.online = is_online and self.tts_cfg.get("prefer_online", True)
        self._lock = threading.Lock()

    def speak(self, text: str):
        if not text:
            return
        with self._lock:
            if self.online:
                try:
                    self._speak_edge(text)
                    return
                except Exception as e:
                    print(f"[tts] edge-tts failed ({e}); falling back to offline")
            self._speak_sapi(text)

    # ---- online: Microsoft Edge neural TTS (free, no API key) --------------
    def _speak_edge(self, text: str):
        import asyncio
        import edge_tts
        import playsound

        path = os.path.join(tempfile.gettempdir(), "seda_tts.mp3")
        voice = self.tts_cfg.get("online_voice", "fa-IR-FaridNeural")

        async def gen():
            await edge_tts.Communicate(text, voice).save(path)

        asyncio.run(gen())
        playsound.playsound(path)
        try:
            os.remove(path)
        except OSError:
            pass

    # ---- offline: Windows SAPI5 via pyttsx3 --------------------------------
    def _speak_sapi(self, text: str):
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", self.tts_cfg.get("rate", 185))
        hint = (self.tts_cfg.get("offline_voice_hint") or "").lower()
        try:
            for v in engine.getProperty("voices"):
                name = (v.name or "").lower()
                vid = (v.id or "").lower()
                if any(k in name or k in vid for k in hint.split("|")):
                    engine.setProperty("voice", v.id)
                    break
        except Exception:
            pass
        engine.say(text)
        engine.runAndWait()
        engine.stop()
