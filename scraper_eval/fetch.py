from __future__ import annotations

from pathlib import Path

import httpx


async def fetch_fixture(path: Path) -> str:
    return path.read_text()


async def fetch_via_brightdata(url: str) -> str:
    """Fetch HTML through Bright Data Web Unlocker via the official async SDK."""
    try:
        from brightdata import BrightDataClient
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to use --fetcher brightdata") from exc

    async with BrightDataClient() as client:
        result = await client.scrape_url(url)
    data = result.data
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    if isinstance(data, str):
        return data
    # The generic endpoint normally returns HTML; preserve unexpected payloads for diagnosis.
    raise RuntimeError(f"Expected HTML from Bright Data, received {type(data).__name__}")


async def fetch_direct(url: str) -> str:
    """Zero-cost fetcher for public controlled fixtures; no anti-bot handling."""
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
    return response.text
