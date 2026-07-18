#!/usr/bin/env python3
"""Pipeline B runner: triggers a published Bright Data Scraper Studio collector."""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="The same public target URL used by Pipeline A")
    parser.add_argument("--collector", default=os.getenv("BRIGHTDATA_COLLECTOR_ID"))
    parser.add_argument("--wait", action="store_true", help="Poll until dataset is ready")
    parser.add_argument("--output", type=Path, help="Write trigger metadata and resulting records to JSON")
    args = parser.parse_args()
    load_dotenv()
    token, collector = os.getenv("BRIGHTDATA_API_TOKEN"), args.collector or os.getenv("BRIGHTDATA_COLLECTOR_ID")
    if not token or not collector:
        parser.error("BRIGHTDATA_API_TOKEN and BRIGHTDATA_COLLECTOR_ID are required")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = httpx.post(f"https://api.brightdata.com/dca/trigger?collector={collector}&queue_next=1", headers=headers, json=[{"url": args.url}], timeout=30)
    mode = "batch"
    # Trial collectors cannot queue jobs; Bright Data exposes those through the real-time API.
    if response.status_code == 400 and "Trial collectors don't support queuing jobs" in response.text:
        response = httpx.post(f"https://api.brightdata.com/dca/trigger_immediate?collector={collector}", headers=headers, json={"url": args.url}, timeout=30)
        mode = "realtime"
    response.raise_for_status()
    created = response.json()
    print(json.dumps(created, indent=2))
    if not args.wait:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "pipeline": "B", "mode": mode, "target": args.url, "collector_id": collector, "trigger": created}, indent=2) + "\n")
        return 0
    result_url = (f"https://api.brightdata.com/dca/get_result?response_id={created['response_id']}" if mode == "realtime" else f"https://api.brightdata.com/dca/dataset?id={created['collection_id']}")
    while True:
        result = httpx.get(result_url, headers=headers, timeout=30)
        if result.status_code in (202, 204):
            time.sleep(5)
            continue
        result.raise_for_status()
        payload = result.json()
        if isinstance(payload, list) or mode == "realtime":
            records = payload if isinstance(payload, list) else [payload]
            print(json.dumps(records, indent=2))
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "pipeline": "B", "mode": mode, "target": args.url, "collector_id": collector, "trigger": created, "records": records}, indent=2) + "\n")
            return 0
        time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
