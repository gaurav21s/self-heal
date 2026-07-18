#!/usr/bin/env python3
"""Inspect or approve a Bright Data Scraper Studio Self-Healing job."""
from __future__ import annotations

import argparse
import json
import os

import httpx
from dotenv import load_dotenv


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("status", "approve"))
    parser.add_argument("--collector", default=os.getenv("BRIGHTDATA_COLLECTOR_ID"))
    args = parser.parse_args()
    load_dotenv()
    token = os.getenv("BRIGHTDATA_API_TOKEN")
    collector = args.collector or os.getenv("BRIGHTDATA_COLLECTOR_ID")
    if not token or not collector:
        parser.error("BRIGHTDATA_API_TOKEN and BRIGHTDATA_COLLECTOR_ID are required")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    base = f"https://api.brightdata.com/dca/collectors/{collector}"
    if args.action == "status":
        response = httpx.get(f"{base}/refactor_template/progress", headers=headers, timeout=30)
    else:
        response = httpx.post(f"{base}/resume_automation_job", headers=headers, json={"message": True, "auto_save": True}, timeout=30)
    response.raise_for_status()
    print(json.dumps(response.json(), indent=2) if response.content else "{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
