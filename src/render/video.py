from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

GRADIENTS = [
    ("0x140a2e", "0x3a0ca3", "0x0b1f4d", "0x06b6d4"),
    ("0x1a0533", "0x7c1d6f", "0x2a0845", "0xdb2777"),
    ("0x05202e", "0x065f63", "0x0a3a2a", "0x10b981"),
    ("0x2b0a0a", "0x7c2d12", "0x431407", "0xf59e0b"),
    ("0x0a0f2c", "0x1e3a8a", "0x0c1e4a", "0x3b82f6"),
    ("0x1c0533", "0x4c1d95", "0x0f0a2e", "0x8b5cf6"),
]


def _ffmpeg_bin() -> str:
    return shutil.which("ffmpeg") or "ffmpeg"


def ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError(
            "Не знайдено ffmpeg/ffprobe у PATH.\n"
            "Встанови:  winget install Gyan.FFmpeg   і перезапусти термінал."
        )


def audio_duration(path: str | Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


def _bg_inputs(
    bg_image: Path | None, bg_clip: Path | None, dur: float, index: int
) -> tuple[list[str], str]:
    frames = max(int(dur * 30), 1)

    if bg_image and bg_image.exists():
        inputs = ["-loop", "1", "-t", f"{dur:.2f}", "-i", str(bg_image.resolve())]
        z = ("z='min(zoom+0.0004,1.20)'" if index % 2 == 0
             else "z='if(eq(on,0),1.20,max(1.001,zoom-0.0004))'")
        bg = (
            "[0:v]scale=1300:2311:force_original_aspect_ratio=increase,"
            "crop=1300:2311,setsar=1,"
            f"zoompan={z}:d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "s=1080x1920:fps=30,eq=brightness=-0.04:saturation=1.08[bg]"
        )
        return inputs, bg

    if bg_clip and bg_clip.exists():
        inputs = ["-stream_loop", "-1", "-i", str(bg_clip.resolve())]
        bg = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,eq=brightness=-0.06:saturation=1.12,"
            "zoompan=z='min(1+0.0006*on,1.12)':d=1:s=1080x1920:fps=30[bg]"
        )
        return inputs, bg

    c0, c1, c2, c3 = GRADIENTS[index % len(GRADIENTS)]
    speed = 0.010 + 0.004 * (index % 3)
    grad = (
        f"gradients=s=1080x1920:c0={c0}:c1={c1}:c2={c2}:c3={c3}:"
        f"x0=0:y0=0:x1=1080:y1=1920:nb_colors=4:speed={speed:.3f}:"
        f"seed={1000 + index}:duration={dur:.2f}"
    )
    return ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", grad], "[0:v]format=yuv420p[bg]"


def build(
    audio_path: Path,
    ass_path: Path,
    bg_clip: Path | None,
    out_path: Path,
    index: int = 0,
    bg_image: Path | None = None,
) -> None:
    audio_path, ass_path, out_path = audio_path.resolve(), ass_path.resolve(), out_path.resolve()
    dur = audio_duration(audio_path)

    inputs, bg = _bg_inputs(bg_image, bg_clip, dur, index)
    has_media = (bg_image and bg_image.exists()) or (bg_clip and bg_clip.exists())
    dark = 0.34 if has_media else 0.22

    segs = 40
    bar = "".join(
        f"drawbox=x={round(i * 1080 / segs)}:y=1894:w={round(1080 / segs) + 2}:h=24:"
        f"color=0xFFE500:t=fill:enable='gte(t,{i * dur / segs:.2f})',"
        for i in range(segs)
    )
    overlay = (
        f"[bg]drawbox=x=0:y=0:w=1080:h=1920:color=black@{dark}:t=fill,"
        f"{bar}ass={ass_path.name}[v]"
    )

    cmd = [
        _ffmpeg_bin(), "-y", *inputs, "-i", str(audio_path),
        "-filter_complex", f"{bg};{overlay}",
        "-map", "[v]", "-map", "1:a", "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, cwd=str(ass_path.parent), check=True, capture_output=True, text=True)
