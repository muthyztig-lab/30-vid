from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .llm import LLM
from .news import NewsItem

ANGLES = [
    "Головна новина простими словами",
    "Чому це важливо для звичайної людини",
    "3 ключові факти за 30 секунд",
    "Що це означає для України",
    "Несподіваний наслідок, про який не думають",
    "Хто від цього виграє, а хто програє",
    "Розвінчуємо головний міф навколо теми",
    "Що буде далі: прогноз",
    "Питання, яке всі бояться поставити",
    "Як це вплине на твоє життя вже завтра",
    "Порівняння: було vs стало",
    "Помилка, якої більшість не помічає",
    "Що про це кажуть експерти",
    "Коротко: суть за 15 секунд",
    "Гаряча думка / дискусійний погляд",
]

SYSTEM = (
    "Ти — український SMM-сценарист коротких вертикальних відео для TikTok та Reels. "
    "Пишеш живою розмовною українською, без води, чіпляєш у перші 2 секунди. "
    "ПИШИ ВИКЛЮЧНО українською мовою — жодних іноземних слів, ієрогліфів чи "
    "будь-яких неукраїнських символів. Не додавай ремарок про звук чи дії. "
    "Повертаєш ВИКЛЮЧНО валідний JSON без пояснень."
)

HOOKS = [
    "Ось що сталося: {t}",
    "Про це зараз говорять усі: {t}",
    "Ти точно це пропустив: {t}",
    "Коротко й по суті: {t}",
    "Це змінює правила гри: {t}",
    "Поки ти спав, сталося ось що: {t}",
    "Запамʼятай цю новину: {t}",
    "Не кажи потім, що не чув: {t}",
    "Головне за сьогодні: {t}",
    "Тут є нюанс, який усі прогавили: {t}",
]

CTAS = [
    "А ти що про це думаєш? Пиши в коментарях.",
    "Зберігай, щоб не загубити. Підписуйся на більше.",
    "Згоден? Став лайк і поширюй друзям.",
    "Розкажи в коментарях свою думку.",
    "Підписуйся — далі буде ще цікавіше.",
    "Як тобі таке? Напиши одним словом унизу.",
]

IMAGE_THEMES = [
    "abstract glowing neural network, blue and orange particles, technology",
    "dramatic stormy sky over a modern city skyline at dusk",
    "futuristic data flow, holographic interface, dark tech background",
    "lone figure looking at a giant digital screen, cyberpunk mood",
    "macro shot of glowing fiber optics, deep blue bokeh",
    "abstract swirling smoke and light, cinematic dark atmosphere",
    "modern newsroom with screens glowing in the dark",
    "globe made of light connections over a dark background",
    "dramatic portrait lighting, shadows, thoughtful mood",
    "golden hour over a misty landscape, epic cinematic scene",
]

_CJK = re.compile(r"[　-鿿가-힯＀-￯฀-๿؀-ۿ]")


def _sanitize(text: str) -> str:
    text = _CJK.sub("", text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


@dataclass
class VideoScript:
    index: int
    hook: str
    script: str
    caption: str
    hashtags: str
    image_prompt: str = ""

    @property
    def voiceover(self) -> str:
        return f"{self.hook} {self.script}".strip()


def _build_prompt(item: NewsItem, n: int, words: int) -> str:
    return f"""Інфопривід (одна новина):
НАЗВА: {item.title}
ОПИС: {item.summary}
ДЖЕРЕЛО: {item.source}

Створи {n} РІЗНИХ коротких відео-сценаріїв українською на основі цього інфоприводу.
Кожен — під своїм кутом подачі, не повторюй формулювання.
Довжина озвучки кожного: ~{words} слів (приблизно 30 секунд).

Поверни JSON-масив з рівно {n} обʼєктів такого вигляду:
[
  {{
    "hook": "інтригуючий перший рядок (до 12 слів)",
    "script": "основний текст озвучки розмовною мовою",
    "caption": "короткий опис під відео з 1 емодзі",
    "hashtags": "#україна #новини #..."  (5-7 релевантних хештегів),
    "image_prompt": "ENGLISH cinematic image prompt for the background (no text, moody, vertical)"
  }}
]
Тільки JSON, без коментарів."""


def _parse_json(raw: str) -> list[dict]:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    start, end = raw.find("["), raw.rfind("]")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return json.loads(raw)


def _short_topic(title: str, max_words: int = 8) -> str:
    title = re.sub(r"\s*[—–-]\s.*$", "", title).strip()
    words = title.split()
    if len(words) > max_words:
        title = " ".join(words[:max_words]) + "…"
    return title


def _template_variations(item: NewsItem, n: int) -> list[VideoScript]:
    topic = _short_topic(item.title)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", item.summary or "")
             if len(s.strip()) > 20] or [item.title]

    out: list[VideoScript] = []
    for i in range(n):
        angle = ANGLES[i % len(ANGLES)]
        script = f"{angle}. {sents[i % len(sents)]} {CTAS[i % len(CTAS)]}"
        out.append(VideoScript(
            index=i + 1,
            hook=HOOKS[i % len(HOOKS)].format(t=topic),
            script=script,
            caption=f"{topic} — {angle.lower()} 🔥",
            hashtags="#новини #україна #цікаве #тренди #fyp #reels #shorts",
            image_prompt=IMAGE_THEMES[i % len(IMAGE_THEMES)],
        ))
    return out


def generate(item: NewsItem, n: int, words: int, llm: LLM) -> list[VideoScript]:
    if not llm.available:
        print("  ℹ️  LLM не налаштовано — використовую шаблонний генератор.")
        return _template_variations(item, n)

    print(f"  🤖 Генерую {n} сценаріїв через {llm.provider}...")
    try:
        data = _parse_json(llm.generate(SYSTEM, _build_prompt(item, n, words)))
    except Exception as e:
        print(f"  ⚠️  LLM-помилка ({e}). Перемикаюсь на шаблони.")
        return _template_variations(item, n)

    scripts = [
        VideoScript(
            index=i + 1,
            hook=_sanitize(str(obj.get("hook", ""))),
            script=_sanitize(str(obj.get("script", ""))),
            caption=_sanitize(str(obj.get("caption", ""))),
            hashtags=_sanitize(str(obj.get("hashtags", ""))),
            image_prompt=str(obj.get("image_prompt", "")).strip(),
        )
        for i, obj in enumerate(data[:n])
    ]

    if len(scripts) < n:
        scripts += _template_variations(item, n - len(scripts))
        for i, s in enumerate(scripts):
            s.index = i + 1
    return scripts
