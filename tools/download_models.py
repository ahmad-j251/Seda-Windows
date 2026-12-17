"""Download the Vosk speech models into models/ (offline speech recognition).

Usage:
    python tools/download_models.py            # Persian small model
    python tools/download_models.py --en       # also the English small model
    python tools/download_models.py --full     # big Persian model (better accuracy, ~1 GB)
"""
import argparse
import os
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assistant.config import resource_path  # noqa: E402

MODELS = {
    "fa-small": ("vosk-model-small-fa-0.42",
                 "https://alphacephei.com/vosk/models/vosk-model-small-fa-0.42.zip"),
    "fa-full": ("vosk-model-fa-0.5",
                "https://alphacephei.com/vosk/models/vosk-model-fa-0.5.zip"),
    "en-small": ("vosk-model-small-en-us-0.15",
                 "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"),
}


def get(key: str) -> bool:
    name, url = MODELS[key]
    dest = resource_path("models", name)
    if os.path.isdir(dest) and os.listdir(dest):
        print(f"[ok] {name} already present")
        return True
    os.makedirs(resource_path("models"), exist_ok=True)
    zip_path = dest + ".zip"
    print(f"[..] downloading {name} ...")
    try:
        urllib.request.urlretrieve(url, zip_path)
    except Exception as e:
        print(f"[!] download failed: {e}\n    (needs internet; try a VPN if blocked)")
        return False
    print("[..] extracting ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(resource_path("models"))
    os.remove(zip_path)
    if not os.path.isdir(dest):
        print(f"[!] extracted to an unexpected folder; move it to {dest}")
        return False
    print(f"[ok] {name} ready")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--en", action="store_true", help="also the English model")
    ap.add_argument("--full", action="store_true", help="big Persian model (~1 GB)")
    args = ap.parse_args()
    keys = ["fa-small"]
    if args.full:
        keys = ["fa-full"]
    if args.en:
        keys.append("en-small")
    results = [get(k) for k in keys]
    if not all(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
