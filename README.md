# Self-healing scraper comparison — reproducible mini-eval

This is a small, honest experiment for comparing recovery from *DOM-selector breakage*, while keeping anti-bot mechanics out of scope. The target is a local static listing-page harness that we control. It has a baseline, a class-rename break, and a full DOM-restructure break. That makes each recovery repeatable; it is not a claim about recovery on arbitrary public sites.

## What is included

| Pipeline | Implementation | Recovery / redeploy |
| --- | --- | --- |
| A — DIY | Bright Data async SDK fetch adapter + BeautifulSoup hardcoded CSS selectors + Pydantic watchdog | Groq returns selector JSON; candidates are verified against the HTML, written to `selectors.json`, then re-extracted and re-validated. |
| B — Bright Data native | `scripts/brightdata_native.py` triggers a published Scraper Studio collector and optionally waits for its dataset | Use Scraper Studio Self-Healing to produce a draft code diff, review/accept it, preview, then publish before re-running the collector. |

Pipeline A’s default `deterministic` healer is an **offline eval oracle** based on deliberate semantic fixture markers. It exists so every checkout can demonstrate the complete failure/recovery loop without API credentials or LLM variability. Switch to `--healer groq` for the actual LLM selector proposal.

## Run Pipeline A locally

```bash
cd self-healing-scraper-eval
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add keys only when using external services

# Baseline: pass. This leaves selectors.json as the known-good map.
python -m scraper_eval.run --fixture baseline

# Class rename: fail -> heal -> hot-swap -> pass.
python -m scraper_eval.run --fixture class_rename --healer deterministic

# Reset known-good selectors before an independent second test.
cp fixtures/selectors.initial.json selectors.json
python -m scraper_eval.run --fixture full_restructure --healer deterministic
```

The evaluation trail is JSON Lines at `artifacts/pipeline-a.jsonl`: it records validation errors, selector differences, and post-recovery validation outcome.

### Run it with Groq

Put `GROQ_API_KEY` in `.env` (never commit it), then run the same break with `--healer groq`.

```bash
python -m scraper_eval.run --fixture class_rename --healer groq
```

The response is constrained to a five-key JSON selector map and is rejected unless each selector actually finds an element in the supplied page. It is still an LLM suggestion, not an authorization-free production deploy mechanism.

### Run the controlled public fixture without Bright Data cost

```bash
python -m scraper_eval.run --fetcher direct --url 'https://your-public-fixture.example/' --healer deterministic
```

`direct` is deliberately a zero-cost control for this public fixture. It does **not** provide Bright Data’s unblocking; use it only when anti-bot behavior is out of scope for a reproducible DOM-change evaluation.

### Run it against a permitted public target through Bright Data

```bash
python -m scraper_eval.run \
  --fetcher brightdata --url 'https://public-example.invalid/listing' \
  --healer groq
```

The fetch adapter uses the official async SDK’s `BrightDataClient().scrape_url()` and expects HTML. Define a target-specific selector baseline and output model before using an actual site. Only collect public data where you have a lawful basis and respect the site’s terms and Bright Data policy.

## Set up and run Pipeline B

1. In Bright Data Scraper Studio, create a **Discovery** scraper for the same public listing URL with this prompt:

   > Extract each listing’s title (string), price (number), published_at (ISO date), and link (absolute URL). Return one row per listing.

2. Save/publish it and copy its collector ID into `.env` as `BRIGHTDATA_COLLECTOR_ID`.
3. Run the same input URL:

```bash
python scripts/brightdata_native.py 'https://your-public-target.example/listing' --wait
```

For the break comparison, change the local harness deployment (or use a controlled public staging URL), run the collector, then in Scraper Studio’s Self-Healing panel request: “The title, price, published_at, and link fields stopped returning expected values after a DOM change. Repair the extractor; preserve the output schema.” Review the generated draft, preview it, accept, publish, and run the same command again. Record start/end timestamps and output quality alongside Pipeline A’s JSONL log.

Bright Data’s current docs describe this as an async refactor that can take up to 15 minutes and requires review plus a production save—not an unattended automatic redeploy. The helper uses `POST /dca/trigger` and polls `GET /dca/dataset` as their current API quickstart documents.

## Suggested scorecard

| break | pipeline | first validation | recovery result | time to valid output | selector/code diff | human intervention |
| --- | --- | --- | --- | --- | --- | --- |
| class rename | A | fail | pass/fail | seconds | JSON selectors | none (eval mode) / review recommended (Groq) |
| class rename | B | fail | pass/fail | measure | Studio draft | review + publish |
| full restructure | A | fail | pass/fail | seconds | JSON selectors | none (eval mode) / review recommended (Groq) |
| full restructure | B | fail | pass/fail | measure | Studio draft | review + publish |

## References

- [Bright Data Python SDK](https://docs.brightdata.com/api-reference/SDK) — async `BrightDataClient` and `scrape_url`.
- [Bright Data Scraper Studio Self-Healing](https://docs.brightdata.com/datasets/scraper-studio/self-healing-tool) — draft, preview, and publish flow.
- [Bright Data Scraper Studio API quickstart](https://docs.brightdata.com/datasets/scraper-studio/quickstart) — trigger and dataset polling endpoints.
