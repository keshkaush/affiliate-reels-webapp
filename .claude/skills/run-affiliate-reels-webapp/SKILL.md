---
name: run-affiliate-reels-webapp
description: Build, run, and drive the Affiliate Reels Flask webapp. Use when asked to start this app, run it, take a screenshot of its UI, check that routes work, or interact with the content-discovery / affiliate-link flow.
---

# Run: Affiliate Reels webapp

A small Flask + SQLAlchemy + SQLite app that lists "discovered" reels and lets
you attach affiliate links to the products found in them. Discovery is
**mocked** in-process (`app.py: discover_content`) — no network, no real
scraping, no Gemini call in the normal flow.

Drive it with **`driver.py`** (Playwright, real browser, writes screenshots) or
**`smoke.py`** (Flask test client, no browser, ~2s). Do **not** run
`python app.py` — it does not start (see Gotchas).

All paths below are relative to the repo root.

## Prerequisites

Python 3.11+ and these packages (versions this skill was verified against):

```bash
pip install flask sqlalchemy python-dotenv google-generativeai playwright
python -m playwright install chromium
```

> On a fresh machine `pip install -r requirements.txt` does not exist here; the
> list above is the actual working set. `google-generativeai` is only needed
> because `omniroute_ai.py` imports it at module load — the discovery flow never
> calls the API.

## Run (agent path)

Full browser flow + screenshots to `shots/`:

```bash
python .claude/skills/run-affiliate-reels-webapp/driver.py
```

Screenshots land in `shots/` (`01_home.png` … `06_programs.png`). Each run uses
its own throwaway SQLite DB, so it is repeatable — run it twice, same result.

Fast route-only check (no browser, much faster):

```bash
python .claude/skills/run-affiliate-reels-webapp/smoke.py
```

Expected: seven `PASS` lines and `All smoke checks passed.`

Just start the server and poke it yourself with `curl`:

```bash
python .claude/skills/run-affiliate-reels-webapp/run.py    # http://127.0.0.1:5055
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5055/
```

`run.py` accepts `PORT` (default 5055) and `HOST` env vars.

### What the driver exercises

| step | route | assertion |
|---|---|---|
| 01 | `GET /` | "Content Discovery" heading |
| 02 | `POST /discover_content` | "Discovery complete", "earbuds" in table |
| 03 | `GET /content/1` | "Content Detail" |
| 04 | `POST /add_affiliate_link/…` | "added successfully" |
| 05 | `GET /product_affiliate_links` | link + network present |
| 06 | `GET /affiliate_programs` | "Amazon" present |

## Run (human path)

```bash
python .claude/skills/run-affiliate-reels-webapp/run.py
```

Then open `http://127.0.0.1:5055/` in a browser. Ctrl-C to stop.

## Gotchas

- **`python app.py` never starts.** It does `from trend_hunter import
  TrendHunter` (plus `affiliate_manager`, `social_bot`, `dm_handler`), but
  those packages sit in **hyphenated** dirs (`src/trend-hunter`, …) which are
  not importable Python names — and `src/` contains no importable copies
  either. Nothing in any route calls these four classes, so `run.py` installs
  no-op stand-ins for exactly the names that fail to import, then imports the
  app. Use `run.py`, `smoke.py`, or `driver.py`; never `app.py` directly.
- **`.env` has a placeholder key.** `GEMINI_API_KEY=YOUR_GEMINI_API_KEY` is
  truthy, so `OmnirouteAI()` initialises and the mocked discovery works. Don't
  "fix" it to empty — an empty key makes `OmnirouteAI()` raise and discovery
  flashes "AI service not initialized".
- **Stale server holds `app.db` (Windows).** Killing a previous `run.py` is not
  always immediate; deleting `app.db` then fails with `WinError 32`. `driver.py`
  avoids this entirely by pointing `DATABASE_URL` at a unique temp DB.
- **A warm `app.db` breaks the driver flow.** Discovery inserts fixed
  `video_url`s (`unique=True`), so a second run adds 0 items and no "Add
  Affiliate Link" button appears. `driver.py` and `smoke.py` both use fresh
  per-run DBs for this reason — if you bring your own `BASE_URL`, delete
  `app.db` first.
- **Deprecated `google.generativeai`.** Every run prints a loud FutureWarning
  about support ending. It is harmless here; the flow never calls Gemini.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'trend_hunter'`** — you ran
  `app.py` (or imported it) directly. Use `run.py`/`smoke.py`/`driver.py`.
- **`RuntimeError: The session is unavailable because no secret key was set`** —
  `flash()` needs `SECRET_KEY`. `config.py` now sets a dev default; if you see
  this, `config.py` was reverted.
- **`TemplateSyntaxError: expected token 'end of statement block', got '%'`** in
  `product_affiliate_links.html` — the final `{% endif %}` was truncated to
  `{% endif %`. Restore the closing brace.
- **`DetachedInstanceError: … 'affiliate_program' cannot proceed`** — the
  template reads `link.affiliate_program` after the session closed. Both
  `list_product_affiliate_links` and `view_content` must `joinedload` that
  relationship (already fixed in `app.py`).
- **Playwright: "Executable doesn't exist … playwright install"** — run
  `python -m playwright install chromium`.
