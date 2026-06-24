from __future__ import annotations

import time
import urllib.parse
from pathlib import Path

import requests

CACHE_DIR = Path(".cache/images")
ENDPOINT = "https://image.pollinations.ai/prompt/"
STYLE = (
    "cinematic, dramatic moody lighting, dark atmospheric background, "
    "shallow depth of field, ultra detailed, 8k, professional photography, "
    "vertical composition, no text, no watermark, no letters"
)


def _build_url(prompt: str, seed: int) -> str:
    full = urllib.parse.quote(f"{prompt}, {STYLE}")
    return f"{ENDPOINT}{full}?width=1080&height=1920&seed={seed}&nologo=true&model=flux"


def get_image(prompt: str, index: int, enabled: bool = True) -> Path | None:
    if not enabled or not prompt.strip():
        return None

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = CACHE_DIR / f"img_{index:02d}.jpg"
    if dest.exists() and dest.stat().st_size > 5000:
        return dest

    url = _build_url(prompt, seed=1000 + index)
    for attempt in range(2):
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            if r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                dest.write_bytes(r.content)
                return dest
        except Exception as e:
            if attempt == 0:
                time.sleep(2)
                continue
            print(f"  ⚠️  AI-картинку не згенеровано ({e}) — буде градієнтний фон.")
    return None
