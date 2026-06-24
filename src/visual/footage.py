from __future__ import annotations

from pathlib import Path

import requests

CACHE_DIR = Path(".cache/footage")


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 16):
                f.write(chunk)
    return dest


def get_clip(api_key: str, query: str, index: int) -> Path | None:
    if not api_key:
        return None

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        r = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": api_key},
            params={"query": query, "orientation": "portrait", "per_page": 30, "size": "medium"},
            timeout=60,
        )
        r.raise_for_status()
        videos = r.json().get("videos", [])
    except Exception as e:
        print(f"  ⚠️  Pexels недоступний ({e}) — буде градієнтний фон.")
        return None

    if not videos:
        return None

    video = videos[index % len(videos)]
    files = sorted(
        [f for f in video["video_files"] if f.get("height", 0) >= f.get("width", 1)],
        key=lambda f: abs(f.get("height", 0) - 1920),
    ) or video["video_files"]

    dest = CACHE_DIR / f"clip_{video['id']}.mp4"
    if dest.exists():
        return dest
    try:
        return _download(files[0]["link"], dest)
    except Exception as e:
        print(f"  ⚠️  Не вдалося завантажити кліп ({e}) — градієнтний фон.")
        return None
