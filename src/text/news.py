from __future__ import annotations

import html
import re
from dataclasses import dataclass

import feedparser


@dataclass
class NewsItem:
    title: str
    summary: str
    link: str
    source: str


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _matches_topic(item: NewsItem, topic: str) -> bool:
    if not topic:
        return True
    words = [w.lower() for w in re.findall(r"\w+", topic) if len(w) > 2]
    blob = f"{item.title} {item.summary}".lower()
    return any(w in blob for w in words) if words else True


def fetch_hook(feeds: list[str], topic: str = "") -> NewsItem:
    candidates: list[NewsItem] = []
    for url in feeds:
        try:
            parsed = feedparser.parse(url)
        except Exception as e:
            print(f"  ⚠️  Не вдалося прочитати {url}: {e}")
            continue
        source = _clean(parsed.feed.get("title", url))
        for entry in parsed.entries[:25]:
            item = NewsItem(
                title=_clean(entry.get("title", "")),
                summary=_clean(entry.get("summary", entry.get("description", "")))[:600],
                link=entry.get("link", ""),
                source=source,
            )
            if item.title:
                candidates.append(item)

    if not candidates:
        raise RuntimeError("Не знайдено жодної новини. Перевір RSS-стрічки та інтернет.")

    relevant = [c for c in candidates if _matches_topic(c, topic)]
    return (relevant or candidates)[0]
