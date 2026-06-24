from __future__ import annotations

import asyncio
import base64
from pathlib import Path

import edge_tts
import requests

Word = tuple[float, float, str]


def _distribute(start: float, dur: float, text: str) -> list[Word]:
    words = [w for w in text.split() if w]
    if not words:
        return []
    weights = [max(len(w), 1) for w in words]
    total = sum(weights)
    res, t = [], start
    for w, wt in zip(words, weights):
        d = dur * wt / total
        res.append((t, t + d, w))
        t += d
    return res


async def _edge(text: str, voice: str, audio_path: Path) -> list[Word]:
    communicate = edge_tts.Communicate(text, voice, rate="+0%", pitch="-2Hz")
    word_events: list[Word] = []
    sent_events: list[Word] = []
    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype in ("WordBoundary", "SentenceBoundary"):
                pieces = _distribute(
                    chunk["offset"] / 10_000_000, chunk["duration"] / 10_000_000, chunk["text"]
                )
                (word_events if ctype == "WordBoundary" else sent_events).extend(pieces)
    words = word_events or sent_events
    words.sort(key=lambda w: w[0])
    return words


def synthesize_edge(text: str, voice: str, audio_path: str | Path) -> list[Word]:
    return asyncio.run(_edge(text, voice, Path(audio_path)))


def _words_from_chars(chars: list[str], starts: list[float], ends: list[float]) -> list[Word]:
    words: list[Word] = []
    cur, w_start, w_end = "", 0.0, 0.0
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append((w_start, w_end, cur))
                cur = ""
        else:
            if not cur:
                w_start = s
            cur += ch
            w_end = e
    if cur:
        words.append((w_start, w_end, cur))
    return words


def synthesize_elevenlabs(
    text: str, api_key: str, voice_id: str, model_id: str, audio_path: Path
) -> list[Word]:
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        json={
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": 0.4,
                "similarity_boost": 0.85,
                "style": 0.15,
                "use_speaker_boost": True,
                "speed": 1.1,
            },
        },
        timeout=120,
    )
    r.raise_for_status()
    data = r.json()
    audio_path.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data.get("alignment") or data.get("normalized_alignment") or {}
    chars = al.get("characters", [])
    starts = al.get("character_start_times_seconds", [])
    ends = al.get("character_end_times_seconds", [])
    if chars and starts and ends:
        return _words_from_chars(chars, starts, ends)
    return []


def synthesize(
    text: str,
    audio_path: str | Path,
    *,
    provider: str = "edge",
    edge_voice: str = "uk-UA-OstapNeural",
    el_key: str = "",
    el_voice_id: str = "",
    el_model: str = "eleven_multilingual_v2",
) -> list[Word]:
    audio_path = Path(audio_path)
    if provider == "elevenlabs" and el_key:
        try:
            words = synthesize_elevenlabs(text, el_key, el_voice_id, el_model, audio_path)
            if audio_path.exists() and audio_path.stat().st_size > 1000:
                return words
        except Exception as e:
            print(f"  ⚠️  ElevenLabs недоступний ({e}) — використовую edge-tts.")
    return synthesize_edge(text, edge_voice, audio_path)
