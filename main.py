from __future__ import annotations

import argparse
import sys

from src.config import Config
from src.pipeline import run

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def main() -> int:
    p = argparse.ArgumentParser(description="Генератор 30+ коротких відео з одного інфоприводу")
    p.add_argument("--config", default="config.yaml", help="шлях до config.yaml")
    p.add_argument("--topic", help="перевизначити тему пошуку новин")
    p.add_argument("--count", type=int, help="скільки відео згенерувати")
    args = p.parse_args()

    cfg = Config.load(args.config)
    if args.topic:
        cfg.topic = args.topic
    if args.count:
        cfg.num_videos = args.count

    try:
        run(cfg)
    except KeyboardInterrupt:
        print("\nПерервано користувачем.")
        return 130
    except Exception as e:
        print(f"\n❌ Помилка: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
