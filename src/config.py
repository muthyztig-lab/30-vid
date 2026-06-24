from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv


@dataclass
class LLMConfig:
    provider: str = "template"
    api_key: str = ""
    model: str = "llama-3.3-70b-versatile"


@dataclass
class ElevenConfig:
    api_key: str = ""
    voice_id: str = "TxGEqnHWrfWFTfGW9XjX"
    model_id: str = "eleven_multilingual_v2"


@dataclass
class Config:
    topic: str = "штучний інтелект"
    rss_feeds: list[str] = field(default_factory=list)
    num_videos: int = 30
    language: str = "uk"
    tts_provider: str = "edge"
    voice: str = "uk-UA-OstapNeural"
    words_per_video: int = 85
    output_dir: str = "output"
    ai_images: bool = True
    pexels_api_key: str = ""
    llm: LLMConfig = field(default_factory=LLMConfig)
    elevenlabs: ElevenConfig = field(default_factory=ElevenConfig)

    @classmethod
    def load(cls, path: str | Path = "config.yaml") -> "Config":
        load_dotenv()
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Не знайдено {path}. Скопіюй config.yaml у корінь проєкту.")
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        llm_data = data.pop("llm", {}) or {}
        el_data = data.pop("elevenlabs", {}) or {}
        cfg = cls(**{k: v for k, v in data.items() if k in cls.__annotations__})
        cfg.llm = LLMConfig(**{k: v for k, v in llm_data.items() if k in LLMConfig.__annotations__})
        cfg.elevenlabs = ElevenConfig(
            **{k: v for k, v in el_data.items() if k in ElevenConfig.__annotations__}
        )

        cfg.pexels_api_key = cfg.pexels_api_key or os.getenv("PEXELS_API_KEY", "")
        cfg.llm.api_key = cfg.llm.api_key or os.getenv("GROQ_API_KEY", "")
        cfg.elevenlabs.api_key = cfg.elevenlabs.api_key or os.getenv("ELEVENLABS_API_KEY", "")
        return cfg
