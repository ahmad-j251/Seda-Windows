"""Seda — Windows voice assistant. Usage:
    python main.py            GUI (default)
    python main.py --cli      type commands in the terminal
    python main.py --ptt      also enable push-to-talk (default key F9)
"""
import argparse
import sys


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Seda voice assistant")
    parser.add_argument("--cli", action="store_true", help="terminal text mode")
    parser.add_argument("--ptt", action="store_true",
                        help="enable push-to-talk key (config ptt_key, default F9)")
    args = parser.parse_args()

    from assistant.app import Assistant

    if args.cli:
        app = Assistant(ptt=args.ptt)
        app.start()
        print("حالت متنی. بنویس و Enter بزن (exit برای خروج)")
        while True:
            try:
                line = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if line in ("exit", "quit", "خروج"):
                break
            if line:
                app.handle_text(line)
    else:
        from assistant.gui import AssistantGUI
        AssistantGUI(Assistant(ptt=args.ptt)).run()


if __name__ == "__main__":
    main()
