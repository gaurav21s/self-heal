#!/usr/bin/env python3
"""Produce an evidence-led report from the saved scraper experiment outputs."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def _a_rows(path: Path) -> list[str]:
    rows = []
    for event in (json.loads(line) for line in path.read_text().splitlines()):
        rows.append(f"| {path.stem.removeprefix('pipeline-a-')} / {event['phase']} | A | {event['status']} | {event['valid_count']} |")
    return rows


def _b_row(path: Path) -> str:
    payload = json.loads(path.read_text())
    records = payload.get("records", [])
    valid = [record for record in records if isinstance(record, dict) and not record.get("error") and all(record.get(field) is not None for field in ("title", "price", "published_at", "link"))]
    if records and len(valid) == len(records):
        outcome = "pass"
    elif not records:
        outcome = "fail — empty output"
    else:
        outcome = "fail — error rows"
    return f"| {path.stem.removeprefix('pipeline-b-')} | B | {outcome} | {len(valid)} |"


def main() -> None:
    pipeline_a = sorted(RESULTS.glob("pipeline-a-*.jsonl"))
    pipeline_b = sorted(RESULTS.glob("pipeline-b-*.json"))
    lines = [
        "# Scraper recovery experiment — results",
        "",
        "## Scope",
        "",
        "This is a controlled, public six-listing catalog evaluation. Pipeline A uses the free `direct` HTTP fetcher because this Bright Data account has no active Web Unlocker zone; therefore the comparison measures **DOM-extraction recovery**, not anti-bot resilience. Pipeline B uses the configured Bright Data trial collector through its real-time endpoint.",
        "",
        "The original baseline URL was claimed into a here.now account and could not be changed without a here.now API key. The two breaks were therefore published at fresh controlled URLs. They carry the same six records and intentionally differ only in structure. This is a reproducibility compromise that should be eliminated in a production benchmark by owning one mutable staging URL.",
        "",
        "## Source data",
        "",
        "| title | price | published_at | relative link |",
        "| --- | ---: | --- | --- |",
        "| Orbit Wireless Headphones | $79.99 | 2026-07-18 | /products/orbit |",
        "| Field Notes Notebook | $12.50 | 2026-07-17 | /products/field-notes |",
        "| Drift Linen Tote | $34.00 | 2026-07-15 | /products/drift-tote |",
        "| Tidal Desk Lamp | $128.00 | 2026-07-13 | /products/tidal-lamp |",
        "| Ember Travel Flask | $26.75 | 2026-07-10 | /products/ember-flask |",
        "| Analog Alarm Clock | $46.00 | 2026-07-08 | /products/analog-clock |",
        "",
        "## Evidence summary",
        "",
        "| Run | Pipeline | Outcome | Valid records |",
        "| --- | --- | --- | ---: |",
    ]
    for path in pipeline_a:
        lines.extend(_a_rows(path))
    for path in pipeline_b:
        lines.append(_b_row(path))
    lines.extend([
        "",
        "## Observations",
        "",
        "1. **Pipeline A recovered both breaks:** the initial hardcoded selector map found zero cards for both the class rename and full DOM restructure. The offline deterministic eval healer swapped the five selectors, then Pydantic validation accepted all six records.",
        "2. **Pipeline B recovered both breaks after native Self-Healing:** the class rename and full-restructure collector runs returned an empty result, then Bright Data generated, previewed, and auto-saved a corrected collector. Each subsequent run returned all six records.",
        "3. **The first native baseline run uncovered an unrelated generation defect:** it followed all product links and returned six `dead_page` errors. Bright Data Self-Healing corrected the collector to listing-only extraction; the post-heal baseline produced all six records.",
        "4. **Output normalization differs:** Pipeline A validated currency into decimal values and dates into ISO dates. Pipeline B returned structured money objects and display-date strings such as `18 Jul 2026`; add a post-processing normalizer if consumers require one canonical contract.",
        "5. **Link syntax is validated, not reachability:** the fixture deliberately has no product-detail pages. Both pipelines returned well-formed links, but a production validator should optionally check their HTTP status separately.",
        "",
        "## Practical use cases",
        "",
        "- Public catalog, job-board, or article-listing monitors where a stable record schema matters more than page markup.",
        "- Regression testing a scraper before a vendor site redesign reaches production.",
        "- Comparing operational trade-offs: DIY control and fast local selector swaps versus managed code generation, preview, approval, and persistence.",
        "",
        "## Raw evidence",
        "",
        "- `pipeline-a-*.jsonl` — validation events, selector diffs, and normalized records.",
        "- `pipeline-a-*.html` — fetched public HTML snapshots.",
        "- `pipeline-b-*.json` — Bright Data trigger metadata and native collector output before/after healing.",
    ])
    (RESULTS / "analysis.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
