from __future__ import annotations

import json
from pathlib import Path

REQUIRED_SELECTORS = {"card", "title", "price", "published_at", "link"}


def load_selectors(path: Path) -> dict[str, str]:
    selectors = json.loads(path.read_text())
    if set(selectors) != REQUIRED_SELECTORS or not all(isinstance(v, str) and v for v in selectors.values()):
        raise ValueError(f"Selector map must contain exactly: {sorted(REQUIRED_SELECTORS)}")
    return selectors


def save_selectors(path: Path, selectors: dict[str, str]) -> None:
    if set(selectors) != REQUIRED_SELECTORS:
        raise ValueError("Refusing to save an incomplete selector map")
    path.write_text(json.dumps(selectors, indent=2) + "\n")

