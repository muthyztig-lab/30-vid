from __future__ import annotations

from pathlib import Path

Word = tuple[float, float, str]

WHITE = "&H00FFFFFF"
ACCENT = "&H0000E5FF"
OUTLINE = "&H00000000"
FONT = "Arial"
WORDS_PER_GROUP = 3
_STRIP = ".,:;!?…\"'«»“”„()[]{}<>—–·*"


def _ts(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs == 100:
        cs, s = 0, s + 1
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def _esc(text: str) -> str:
    return text.replace("{", "(").replace("}", ")").replace("\n", " ")


def _clean_word(w: str) -> str:
    return _esc(w).strip(_STRIP).lower()


def _wrap(text: str, max_chars: int = 18, max_lines: int = 3) -> str:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
        if len(lines) == max_lines:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return r"\N".join(lines)


def _header() -> str:
    return (
        "[Script Info]\n"
        "ScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
        "WrapStyle: 0\nScaledBorderAndShadow: yes\nYCbCr Matrix: TV.709\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,{FONT},104,{ACCENT},{WHITE},{OUTLINE},&H64000000,-1,0,0,0,"
        "100,100,0.5,0,1,7,0,5,60,60,0,1\n"
        f"Style: Title,{FONT},62,{WHITE},{WHITE},{OUTLINE},&H00000000,-1,0,0,0,"
        "100,100,0,0,1,5,0,8,90,90,150,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text\n"
    )


def _groups(words: list[Word]) -> list[list[Word]]:
    return [words[i : i + WORDS_PER_GROUP] for i in range(0, len(words), WORDS_PER_GROUP)]


def _phrase_line(g: list[Word], end: float, pos: str) -> str | None:
    parts = []
    for wi, (ws, _we, word) in enumerate(g):
        disp = _clean_word(word)
        if not disp:
            continue
        nxt = g[wi + 1][0] if wi + 1 < len(g) else end
        k = max(int(round((nxt - ws) * 100)), 1)
        parts.append(r"{\k%d}%s " % (k, disp))
    return pos + "".join(parts).rstrip() if parts else None


def build_ass(words: list[Word], title: str, total: float, accent: str = ACCENT) -> str:
    out = [_header()]
    if title:
        t = _wrap(_esc(title.strip().rstrip(_STRIP)).lower())
        out.append(
            f"Dialogue: 0,{_ts(0)},{_ts(total)},Title,,0,0,0,,"
            r"{\fad(250,250)\bord5\3c&H000000&}" + t + "\n"
        )

    groups = _groups(words)
    pos = r"{\an5\pos(540,1230)\1c" + accent + r"}"
    for gi, g in enumerate(groups):
        start, end = g[0][0], g[-1][1]
        if gi + 1 < len(groups):
            end = min(end, groups[gi + 1][0][0])
        if end <= start:
            end = start + 0.30
        line = _phrase_line(g, end, pos)
        if line:
            out.append(f"Dialogue: 1,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{line}\n")
    return "".join(out)


def write_ass(words: list[Word], title: str, total: float, path: str | Path,
              accent: str = ACCENT) -> Path:
    path = Path(path)
    path.write_text(build_ass(words, title, total, accent), encoding="utf-8")
    return path
