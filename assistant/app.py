"""The assistant loop: microphone -> wake word -> command -> brain -> speech."""
import queue
import threading
import time

import sounddevice as sd

from .brain import Brain
from .config import load as load_cfg
from .stt import STT
from .tts import Speaker
from .utils import net_ok, normalize


class Assistant:
    def __init__(self, event_cb=None, ptt=False):
        self.cfg = load_cfg()
        self.online = (net_ok()
                       if self.cfg.get("online", {}).get("enabled", True) else False)
        self.stt = STT(self.cfg)
        self.speaker = Speaker(self.cfg, self.online)
        self.brain = Brain(self)
        self.event_cb = event_cb or (lambda *a, **k: None)
        self.wake_words = [normalize(w) for w in self.cfg.get("wake_words", [])]

        self.state = "idle"          # idle | listening | speaking
        self._mode = "wake"          # wake | command
        self._rec = None             # active KaldiRecognizer
        self._cmd_start = 0.0
        self._cmd_buf = []
        self._cmd_partial = ""
        self._stop = threading.Event()
        self._audio_q = queue.Queue()
        self._ptt = ptt
        self._speak_lock = threading.Lock()

    # ---------------------------------------------------------------- events
    def emit(self, who: str, text: str):
        try:
            self.event_cb(who, text)
        except Exception:
            pass

    def say(self, text: str, emit=True):
        if not text:
            return
        if emit:
            self.emit("assistant", text)
        with self._speak_lock:
            self.state = "speaking"
            try:
                self.speaker.speak(text)
            finally:
                self.state = "idle"
                self._to_wake()

    # ------------------------------------------------------------ audio loop
    def start(self):
        threading.Thread(target=self._run_audio, daemon=True).start()
        if self._ptt:
            threading.Thread(target=self._run_ptt, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _run_audio(self):
        if not self.stt.offline_ready and not self.online:
            self.emit("system",
                      "هیچ مدل آفلاینی نصب نیست و اینترنت هم قطعه؛ "
                      "فقط حالت متنی کار میکنه. مدل رو با install.bat نصب کن")
        rate = self.cfg.get("sample_rate", 16000)
        try:
            with sd.RawInputStream(samplerate=rate, blocksize=4000,
                                   dtype="int16", channels=1,
                                   callback=self._audio_cb):
                self.emit("system",
                          "شنیدن روشنه. بگو «" + self.cfg["assistant_name"] +
                          "» تا شروع کنم" if self.stt.offline_ready else
                          "مدل آفلاین نصب نیست؛ از دکمه یا جعبه متن استفاده کن "
                          "(یا ptt_key رو نگه دار)")
                while not self._stop.is_set():
                    try:
                        data = self._audio_q.get(timeout=0.5)
                    except queue.Empty:
                        continue
                    self._feed(data)
        except Exception as e:
            self.emit("system", f"میکروفون باز نشد: {e}")

    def _audio_cb(self, indata, frames, t, status):
        self._audio_q.put(bytes(indata))

    # ------------------------------------------------------------- state flow
    def _to_wake(self):
        self._mode = "wake"
        self._rec = None
        self._cmd_buf = []
        self._cmd_partial = ""

    def _on_wake(self):
        if self.cfg.get("beep_on_wake", True):
            try:
                import winsound
                winsound.Beep(880, 120)
            except Exception:
                pass
        self.state = "listening"
        self.emit("system", "شنیدم! گوش میکنم...")
        self._mode = "command"
        self._rec = self.stt.recognizer() if self.stt.offline_ready else None
        self._cmd_start = time.time()
        self._cmd_buf = []
        self._cmd_partial = ""

    def _feed(self, data: bytes):
        if self.state == "speaking":
            return
        if self._mode == "wake":
            self._feed_wake(data)
        else:
            self._feed_command(data)

    def _feed_wake(self, data: bytes):
        if not self.stt.offline_ready:
            return  # wake word needs the offline model
        if self._rec is None:
            self._rec = self.stt.recognizer()
        for ev in self.stt.feed(self._rec, data, "wake"):
            text = ev["text"]
            if self._contains_wake(text):
                rest = self._strip_wake(text)
                if ev["type"] == "final" and rest:
                    self._on_wake()
                    self._dispatch(rest)
                else:
                    self._on_wake()
                return

    def _feed_command(self, data: bytes):
        self._cmd_buf.append(data)
        if self._rec is None:
            # no offline model: buffer for the online fallback only
            if time.time() - self._cmd_start > 6:
                self._finish_command("")
            return
        for ev in self.stt.feed(self._rec, data, "cmd"):
            if ev["type"] == "partial":
                self._cmd_partial = ev["text"]
            elif ev["type"] == "final" and ev["text"]:
                self._finish_command(ev["text"])
                return
        if time.time() - self._cmd_start > self.cfg.get("command_timeout_sec", 12):
            self._finish_command(self._cmd_partial)

    def _finish_command(self, text: str):
        self._rec = None
        if not text and self._cmd_buf and self.online:
            text = self.stt.recognize_online(b"".join(self._cmd_buf)).strip()
        if not text:
            self.say("صدایی نشنیدم؛ دوباره بگو", emit=True)
            return
        self._dispatch(text)

    def _dispatch(self, text: str):
        self.emit("user", text)
        self.state = "idle"
        try:
            resp = self.brain.handle(text)
        except Exception as e:
            resp = f"یه خطای غیرمنتظره پیش اومد: {e}"
        self.say(resp)

    # --------------------------------------------------------------- wake fn
    def _contains_wake(self, text: str) -> bool:
        n = normalize(text)
        return any(w and w in n for w in self.wake_words)

    def _strip_wake(self, text: str) -> str:
        n = normalize(text)
        for w in self.wake_words:
            if w and w in n:
                n = n.replace(w, " ", 1)
        return n.strip()

    # ------------------------------------------------------------ direct use
    def handle_text(self, text: str):
        """Run a command typed in the GUI/CLI (thread-safe)."""
        threading.Thread(target=self._dispatch, args=(text,), daemon=True).start()

    # ------------------------------------------------------------------- ptt
    def _run_ptt(self):
        key = self.cfg.get("ptt_key", "f9")
        try:
            import keyboard
        except Exception as e:
            self.emit("system", f"push-to-talk نصب نیست: {e}")
            return
        keyboard.on_press_key(key, lambda _: (
            self._mode == "wake" and self.state == "idle" and self._on_wake()))
