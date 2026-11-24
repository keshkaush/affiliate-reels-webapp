#!/usr/bin/env python
"""
Playwright driver for the Affiliate Reels webapp.

Launches the Flask app (via run.py), drives a real browser through the full
flow, and writes screenshots to ./shots/.

Usage:
    python .claude/skills/run-affiliate-reels-webapp/driver.py

Requires:
    pip install playwright && python -m playwright install chromium

Env:
    BASE_URL   use an already-running server instead of launching one
    PORT       port for the launched server (default 5055)
    SHOTS_DIR  output dir (default <unit>/shots)
"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
UNIT_ROOT = HERE.parents[2]  # <unit>/.claude/skills/run-x/ -> <unit>
SHOTS = Path(os.environ.get("SHOTS_DIR", UNIT_ROOT / "shots"))
PORT = os.environ.get("PORT", "5055")
BASE_URL = os.environ.get("BASE_URL", f"http://127.0.0.1:{PORT}")


def wait_for_server(url, timeout=30.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.4)
    return False


def start_server():
    """Start run.py in the background; return the Popen or None if BASE_URL given."""
    if os.environ.get("BASE_URL"):
        return None
    # Fresh, unique DB per run so the flow is deterministic: a warm app.db
    # means discovery's unique video_urls already exist (0 added) and products
    # already have links, so "Add Affiliate Link" never appears. A unique name
    # sidesteps Windows locking app.db when a stale server still holds it.
    db = Path(tempfile.gettempdir()) / f"affiliate-reels-driver-{os.getpid()}.db"
    env = dict(os.environ, PORT=PORT, DATABASE_URL=f"sqlite:///{db.as_posix()}")
    proc = subprocess.Popen(
        [sys.executable, str(HERE / "run.py")],
        cwd=str(UNIT_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not wait_for_server(BASE_URL):
        proc.terminate()
        raise SystemExit(f"Server at {BASE_URL} did not become ready")
    return proc


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1100, "height": 900})

            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))

            # 1. Home
            page.goto(BASE_URL + "/", wait_until="networkidle")
            assert "Content Discovery" in page.inner_text("h1")
            page.screenshot(path=str(SHOTS / "01_home.png"), full_page=True)
            print("01 home ok")

            # 2. Run discovery (form POST)
            page.select_option("#niche", "gadgets")
            page.fill("#limit", "5")
            page.click("button[type=submit]")
            page.wait_for_load_state("networkidle")
            body = page.inner_text("body")
            assert "Discovery complete" in body, body[:300]
            assert "earbuds" in body.lower()
            page.screenshot(path=str(SHOTS / "02_after_discovery.png"), full_page=True)
            print("02 discovery ok")

            # 3. Open the first row's detail (rows are newest-first; either works)
            page.locator("text=View Details").first.click()
            page.wait_for_load_state("networkidle")
            assert "Content Detail" in page.inner_text("h1")
            page.screenshot(path=str(SHOTS / "03_detail.png"), full_page=True)
            print("03 detail ok")

            # 4. Add an affiliate link for the first flagged product
            page.click("text=Add Affiliate Link")
            page.wait_for_load_state("networkidle")
            page.fill("#affiliate_link_url", "https://amzn.to/testlink-001")
            page.fill("#network", "Amazon")
            page.fill("#commission", "5%")
            page.fill("#cookie_duration", "30")
            page.click("button[type=submit]")
            page.wait_for_load_state("networkidle")
            assert "added successfully" in page.inner_text("body")
            page.screenshot(path=str(SHOTS / "04_link_added.png"), full_page=True)
            print("04 add link ok")

            # 5. Verify it appears in the Product Links table
            page.goto(BASE_URL + "/product_affiliate_links", wait_until="networkidle")
            assert "testlink-001" in page.content()
            assert "Amazon" in page.content()
            page.screenshot(path=str(SHOTS / "05_product_links.png"), full_page=True)
            print("05 product links ok")

            # 6. Affiliate Programs table
            page.goto(BASE_URL + "/affiliate_programs", wait_until="networkidle")
            assert "Amazon" in page.content()
            page.screenshot(path=str(SHOTS / "06_programs.png"), full_page=True)
            print("06 programs ok")

            if errors:
                print("PAGE JS ERRORS:", errors)

            browser.close()
        print(f"\nAll steps passed. Screenshots in {SHOTS}")
    finally:
        if server:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()


if __name__ == "__main__":
    main()
