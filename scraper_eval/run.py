from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .config import load_selectors, save_selectors
from .extract import extract
from .fetch import fetch_direct, fetch_fixture, fetch_via_brightdata
from .heal import deterministic_heal, groq_heal
from .validate import validate_rows

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = {name: ROOT / "fixtures" / f"{name}.html" for name in ("baseline", "class_rename", "full_restructure")}


def log_event(path: Path, event: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.open("a").write(json.dumps(event, default=str) + "\n")


async def main() -> int:
    parser = argparse.ArgumentParser(description="Run the DIY self-healing scraper evaluation.")
    parser.add_argument("--fixture", choices=FIXTURES, default="baseline")
    parser.add_argument("--fetcher", choices=("fixture", "direct", "brightdata"), default="fixture")
    parser.add_argument("--url", help="Public target URL; required with --fetcher direct or brightdata")
    parser.add_argument("--healer", choices=("deterministic", "groq", "off"), default="deterministic")
    parser.add_argument("--selectors", type=Path, default=ROOT / "selectors.json")
    parser.add_argument("--log", type=Path, default=ROOT / "artifacts" / "pipeline-a.jsonl")
    parser.add_argument("--html-output", type=Path, help="Optional path to save the fetched HTML snapshot")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    if args.fetcher in ("direct", "brightdata"):
        if not args.url:
            parser.error("--url is required with --fetcher direct or brightdata")
        html = await (fetch_via_brightdata(args.url) if args.fetcher == "brightdata" else fetch_direct(args.url))
        target = args.url
    else:
        html = await fetch_fixture(FIXTURES[args.fixture])
        target = str(FIXTURES[args.fixture])
    if args.html_output:
        args.html_output.parent.mkdir(parents=True, exist_ok=True)
        args.html_output.write_text(html)

    before = load_selectors(args.selectors)
    rows = extract(html, before)
    valid, errors = validate_rows(rows)
    event: dict[str, object] = {"at": datetime.now(timezone.utc).isoformat(), "pipeline": "A", "target": target, "fixture": args.fixture, "phase": "initial", "selectors": before, "row_count": len(rows), "valid_count": len(valid), "records": [record.model_dump(mode="json") for record in valid], "errors": errors, "status": "pass" if not errors else "fail"}
    log_event(args.log, event)
    print(json.dumps(event, indent=2, default=str))
    if not errors:
        return 0
    if args.healer == "off":
        return 1

    after = await (groq_heal(html, before) if args.healer == "groq" else asyncio.to_thread(deterministic_heal, html))
    save_selectors(args.selectors, after)
    recovered_rows = extract(html, after)
    recovered, recovery_errors = validate_rows(recovered_rows)
    recovery = {"at": datetime.now(timezone.utc).isoformat(), "pipeline": "A", "target": target, "fixture": args.fixture, "phase": "recovery", "status": "pass" if not recovery_errors else "fail", "selector_diff": {key: {"before": before[key], "after": after[key]} for key in before if before[key] != after[key]}, "row_count": len(recovered_rows), "valid_count": len(recovered), "records": [record.model_dump(mode="json") for record in recovered], "errors": recovery_errors}
    log_event(args.log, recovery)
    print(json.dumps(recovery, indent=2, default=str))
    return 0 if not recovery_errors else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
