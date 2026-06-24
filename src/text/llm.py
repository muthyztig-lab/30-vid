from __future__ import annotations

import requests


class LLM:
    def __init__(self, provider: str, api_key: str = "", model: str = ""):
        self.provider = (provider or "template").lower()
        self.api_key = api_key
        self.model = model

    @property
    def available(self) -> bool:
        if self.provider == "groq":
            return bool(self.api_key)
        if self.provider == "ollama":
            return True
        return False

    def generate(self, system: str, prompt: str, max_tokens: int = 4096) -> str:
        if self.provider == "groq":
            return self._groq(system, prompt, max_tokens)
        if self.provider == "ollama":
            return self._ollama(system, prompt)
        raise RuntimeError("LLM.generate викликано для provider=template")

    def _groq(self, system: str, prompt: str, max_tokens: int) -> str:
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model or "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.9,
                "max_tokens": max_tokens,
            },
            timeout=120,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def _ollama(self, system: str, prompt: str) -> str:
        r = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": self.model or "llama3.1",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
                "options": {"temperature": 0.9},
            },
            timeout=300,
        )
        r.raise_for_status()
        return r.json()["message"]["content"]
