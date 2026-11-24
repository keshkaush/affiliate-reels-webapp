#!/usr/bin/env python
"""
Fast, browser-free smoke test for the Affiliate Reels webapp.

Use this when you only need to check that routes render / a backend change
didn't 500 -- it's ~2s instead of ~10s and needs no browser. It drives Flask's
test client through the same flow driver.py does.

    python .claude/skills/run-affiliate-reels-webapp/smoke.py

Exits non-zero on the first failed assertion.
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT_ROOT = HERE.parents[2]
sys.path.insert(0, str(UNIT_ROOT))
sys.path.insert(0, str(HERE))

# Isolated throwaway DB so the smoke run never mutates app.db.
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(tempfile.gettempdir()) / f'affiliate-smoke-{os.getpid()}.db').as_posix()}"

from run import stub_missing_siblings  # noqa: E402

stub_missing_siblings()

import app as A  # noqa: E402

A.app.config["TESTING"] = True
c = A.app.test_client()


def check(name, resp, needle=None):
    ok = resp.status_code == 200 and (needle is None or needle in resp.data)
    print(f"{'PASS' if ok else 'FAIL'}  {name}  (HTTP {resp.status_code})")
    if not ok:
        if needle is not None:
            print(f"      missing: {needle!r}")
        sys.exit(1)


check("GET /", c.get("/"), b"Content Discovery")
check("POST /discover_content",
      c.post("/discover_content", data={"niche": "gadgets", "limit": "5"}, follow_redirects=True),
      b"Discovery complete")
check("GET / (content listed)", c.get("/"), b"earbuds")
check("GET /content/1", c.get("/content/1"), b"Content Detail")
check("POST /add_affiliate_link",
      c.post("/add_affiliate_link/1/earbuds",
             data={"affiliate_link_url": "https://amzn.to/smoke-001",
                   "network": "Amazon", "commission": "5%", "cookie_duration": "30"},
             follow_redirects=True),
      b"added successfully")
check("GET /affiliate_programs", c.get("/affiliate_programs"), b"Amazon")
check("GET /product_affiliate_links", c.get("/product_affiliate_links"), b"smoke-001")

print("\nAll smoke checks passed.")
