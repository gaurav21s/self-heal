from __future__ import annotations

from bs4 import BeautifulSoup, Tag


def _value(node: Tag | None, field: str) -> str | None:
    if node is None:
        return None
    if field == "link":
        return node.get("href") or None
    if field == "published_at":
        return node.get("datetime") or node.get_text(" ", strip=True) or None
    return node.get_text(" ", strip=True) or None


def extract(html: str, selectors: dict[str, str]) -> list[dict[str, str | None]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict[str, str | None]] = []
    for card in soup.select(selectors["card"]):
        rows.append({field: _value(card.select_one(selector), field) for field, selector in selectors.items() if field != "card"})
    return rows

