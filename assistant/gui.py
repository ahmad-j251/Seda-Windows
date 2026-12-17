"""Tkinter GUI: status, live transcript log, and a text box for typed commands."""
import queue
import tkinter as tk
from tkinter import scrolledtext

BG = "#141420"
PANEL = "#1e1e2e"
FG = "#eaeaf0"
DIM = "#8b8b9e"
ACCENT = "#7c6cff"
GREEN, BLUE, GREY = "#4cc38a", "#4c9eff", "#55556a"

STATE_LABEL = {"idle": "در انتظار کلمه‌ی بیدارباش",
               "listening": "گوش می‌کنم…", "speaking": "صحبت می‌کنم…"}


class AssistantGUI:
    def __init__(self, app):
        self.app = app
        self.q = queue.Queue()
        app.event_cb = lambda who, text: self.q.put((who, text))

        self.root = tk.Tk()
        self.root.title("Seda")
        self.root.geometry("440x520")
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)

        self.dot = tk.Canvas(self.root, width=18, height=18, bg=PANEL,
                             highlightthickness=0)
        self.dot.grid(row=0, column=0, padx=14, pady=(14, 6), sticky="w")
        self._dot = self.dot.create_oval(2, 2, 16, 16, fill=GREY, outline="")

        self.status = tk.Label(self.root, text="در حال آماده‌سازی…", bg=PANEL,
                               fg=DIM, font=("Segoe UI", 10))
        self.status.grid(row=0, column=1, padx=4, pady=(14, 6), sticky="w")

        self.log = scrolledtext.ScrolledText(
            self.root, bg=PANEL, fg=FG, font=("Segoe UI", 11),
            wrap="word", state="disabled", bd=0, padx=14, pady=10)
        self.log.grid(row=1, column=0, columnspan=2, sticky="nsew",
                      padx=14, pady=8)
        for who, color in (("user", BLUE), ("assistant", ACCENT), ("system", DIM)):
            self.log.tag_configure(who, foreground=color)
        self.log.tag_configure("system", foreground=DIM, font=("Segoe UI", 9))

        bar = tk.Frame(self.root, bg=BG)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=12)
        self.entry = tk.Entry(bar, bg=PANEL, fg=FG, insertbackground=FG,
                              font=("Segoe UI", 11), bd=0, relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.entry.bind("<Return>", self._send)
        send = tk.Button(bar, text="بپرس", bg=ACCENT, fg="white", bd=0,
                         font=("Segoe UI", 10, "bold"), command=self._send)
        send.pack(side="right", ipadx=14, ipady=6)

        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(1, weight=1)
        self.entry.focus_set()
        self._poll()

    def _send(self, _=None):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.app.handle_text(text)

    def _append(self, who, text):
        self.log.configure(state="normal")
        self.log.insert("end", {"user": "شما  ", "assistant": "سِدا  ",
                                "system": "—  "}[who] + text + "\n\n", who)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _poll(self):
        try:
            while True:
                who, text = self.q.get_nowait()
                self._append(who, text)
                if who == "system":
                    color = GREY
                elif who == "assistant":
                    color = ACCENT
                else:
                    color = BLUE
                self.dot.itemconfigure(self._dot, fill=color)
        except queue.Empty:
            pass
        self.status.config(text=STATE_LABEL.get(self.app.state, self.app.state))
        self.root.after(120, self._poll)

    def run(self):
        self.app.start()
        self.root.mainloop()
