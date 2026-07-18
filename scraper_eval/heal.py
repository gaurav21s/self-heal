from __future__ import annotations

import json
import os
import re
from typing import Final

import httpx
from bs4 import BeautifulSoup

from .config import REQUIRED_SELECTORS

GROQ_URL: Final = "https://api.groq.com/openai/v1/chat/completions"


def _selector_map_from_json(text: str) -> dict[str, str]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("LLM did not return a JSON object")
    candidate = json.loads(match.group(0))
    if set(candidate) != REQUIRED_SELECTORS or not all(isinstance(v, str) and v.strip() for v in candidate.values()):
        raise ValueError("LLM returned an incomplete or invalid selector map")
    return candidate


def _verify(html: str, selectors: dict[str, str]) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(selectors["card"])
    if not cards:
        raise ValueError("Candidate card selector returned no elements")
    for field, selector in selectors.items():
        if field != "card" and not cards[0].select_one(selector):
            raise ValueError(f"Candidate {field!r} selector returned no element inside first card")
    return selectors


def deterministic_heal(html: str) -> dict[str, str]:
    """Offline eval oracle: fixture semantic markers simulate a correct LLM answer."""
    selectors = {
        "card": "[data-eval-card]",
        "title": '[data-eval-field="title"]',
        "price": '[data-eval-field="price"]',
        "published_at": '[data-eval-field="published_at"]',
        "link": '[data-eval-field="link"]',
    }
    return _verify(html, selectors)


async def groq_heal(html: str, old: dict[str, str]) -> dict[str, str]:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is required for --healer groq")
    schema = {"title": "non-empty string", "price": "currency decimal", "published_at": "ISO-8601 date", "link": "non-empty href"}
    prompt = f"""You repair CSS selectors for one listing-card extractor. Return ONLY a JSON object with exactly these keys: card, title, price, published_at, link. Selectors for fields must be relative to each card. Do not use positional selectors.\nTarget schema: {json.dumps(schema)}\nBroken selector map: {json.dumps(old)}\nCurrent HTML:\n{html}"""
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    payload = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": prompt}]}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(GROQ_URL, headers={"Authorization": f"Bearer {key}"}, json=payload)
        response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    return _verify(html, _selector_map_from_json(content))

