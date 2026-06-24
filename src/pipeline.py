from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from .config import Config
from .render import captions, video
from .text import news, scripts
from .text.llm import LLM
from .visual import footage, images
from .voice import tts


def _build_one(cfg: Config, v: scripts.VideoScript, out_dir: Path) -> dict:
    img_prompt = v.image_prompt or f"{cfg.topic}, cinematic news background"
    bg_image = images.get_image(img_prompt, v.index, cfg.ai_images)
    clip = footage.get_clip(cfg.pexels_api_key, cfg.topic, v.index)

    name = f"video_{v.index:02d}"
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        audio, ass = tmp / "voice.mp3", tmp / "subs.ass"
        words = tts.synthesize(
            v.voiceover, audio,
            provider=cfg.tts_provider,
            edge_voice=cfg.voice,
            el_key=cfg.elevenlabs.api_key,
            el_voice_id=cfg.elevenlabs.voice_id,
            el_model=cfg.elevenlabs.model_id,
        )
        captions.write_ass(words, v.hook, video.audio_duration(audio), ass)
        video.build(audio, ass, clip, out_dir / f"{name}.mp4", index=v.index, bg_image=bg_image)

    (out_dir / f"{name}.txt").write_text(f"{v.caption}\n\n{v.hashtags}", encoding="utf-8")
    return {
        "file": f"{name}.mp4",
        "hook": v.hook,
        "caption": v.caption,
        "hashtags": v.hashtags,
        "image_prompt": v.image_prompt,
    }


def _stack(cfg: Config, llm: LLM) -> dict:
    text_tool = f"Groq ({cfg.llm.model})" if llm.available else "офлайн-шаблони"
    if cfg.ai_images:
        visual_tool = "Pollinations.ai (flux)"
    elif cfg.pexels_api_key:
        visual_tool = "Pexels"
    else:
        visual_tool = "анімований градієнт"
    use_eleven = cfg.tts_provider == "elevenlabs" and cfg.elevenlabs.api_key
    voice_tool = "ElevenLabs (людський голос)" if use_eleven else f"edge-tts ({cfg.voice})"
    return {
        "news": "RSS (feedparser)",
        "text": text_tool,
        "visual": visual_tool,
        "voice": voice_tool,
        "captions": "ASS / libass (TikTok-стиль)",
        "render": "ffmpeg",
    }


def run(cfg: Config) -> None:
    video.ensure_ffmpeg()
    t_start = time.time()
    out_dir = Path(cfg.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"📰 Шукаю інфопривід за темою «{cfg.topic}»...")
    hook = news.fetch_hook(cfg.rss_feeds, cfg.topic)
    print(f"   Обрано: {hook.title}\n   Джерело: {hook.source}\n")

    llm = LLM(cfg.llm.provider, cfg.llm.api_key, cfg.llm.model)
    variants = scripts.generate(hook, cfg.num_videos, cfg.words_per_video, llm)
    print(f"✅ Готово {len(variants)} сценаріїв.\n")

    manifest: list[dict] = []
    for v in variants:
        print(f"🎬 [{v.index}/{len(variants)}] {v.hook[:60]}...")
        try:
            manifest.append(_build_one(cfg, v, out_dir))
            print("   ✔ збережено\n")
        except Exception as e:
            print(f"   ✖ пропущено: {e}\n")

    elapsed = time.time() - t_start
    stack = _stack(cfg, llm)
    report = {
        "source": hook.title,
        "generated": len(manifest),
        "seconds": round(elapsed, 1),
        "cost_usd": 0.0,
        "stack": stack,
        "videos": manifest,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"🏁 Готово: {len(manifest)}/{len(variants)} відео за {elapsed:.0f} с у «{out_dir}/»")
    print(f"   💸 Вартість: $0.00  (текст: {stack['text']}, візуал: {stack['visual']})")
    print("   Поряд із кожним .mp4 — .txt із підписом і хештегами.")
