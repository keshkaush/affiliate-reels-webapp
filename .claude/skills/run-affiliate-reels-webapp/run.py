#!/usr/bin/env python
"""
Launcher for the Affiliate Reels webapp.

Why this exists (and why `python app.py` does NOT work):
  app.py imports four sibling-package modules by name:

      from trend_hunter import TrendHunter
      from affiliate_manager import AffiliateManager
      from social_bot import SocialBot
      from dm_handler import DMHandler

  But those packages live on disk under HYPHENATED directory names
  (`src/trend-hunter`, `src/affiliate-manager`, ...). Hyphens are not valid
  in Python import paths, so `import trend_hunter` raises ImportError and the
  app never starts. The `sys.path.insert(... 'src')` in app.py does not help:
  `src/` has no `trend_hunter/` directory either, and the sibling project it
  points at has only a partial copy of the same hyphenated layout.

  The four classes are instantiated at import time but NEVER called by any
  route (discovery is mocked -- see app.py `discover_content`). So this
  launcher registers lightweight stand-in modules for the missing names and
  then imports app. If a real, importable package ever appears on sys.path
  it is used instead (we only stub what actually fails to import).

Usage:
    python .claude/skills/run-affiliate-reels-webapp/run.py          # port 5055
    PORT=5099 python .claude/skills/run-affiliate-reels-webapp/run.py
    # then open http://127.0.0.1:5055/
"""
import importlib
import os
import sys
import types
from pathlib import Path

UNIT_ROOT = Path(__file__).resolve().parents[3]  # <unit>/.claude/skills/run-x/ -> <unit>
sys.path.insert(0, str(UNIT_ROOT))


# name -> (class name, no-op module docstring)
_STUBS = {
    "trend_hunter": ("TrendHunter", "stub: discovery is mocked in app.discover_content"),
    "affiliate_manager": ("AffiliateManager", "stub: not called by any route"),
    "social_bot": ("SocialBot", "stub: not called by any route"),
    "dm_handler": ("DMHandler", "stub: not called by any route"),
}


def _make_stub(name, class_name, why):
    mod = types.ModuleType(name)
    mod.__doc__ = why

    def _init(self, *args, **kwargs):
        pass

    cls = type(class_name, (), {"__init__": _init, "__doc__": why})
    setattr(mod, class_name, cls)
    return mod


def stub_missing_siblings():
    """Import each sibling module; substitute a stub only if import fails."""
    stubbed = []
    for name, (class_name, why) in _STUBS.items():
        try:
            importlib.import_module(name)
        except Exception:  # ImportError, or the package exists but its own imports fail
            sys.modules[name] = _make_stub(name, class_name, why)
            stubbed.append(name)
    return stubbed


def main():
    stubbed = stub_missing_siblings()
    if stubbed:
        print(f"[run.py] stubbed unavailable sibling modules: {', '.join(stubbed)}")

    import app as flask_app  # noqa: E402  (must come after sys.path + stubs)

    port = int(os.environ.get("PORT", "5055"))
    host = os.environ.get("HOST", "127.0.0.1")
    # use_reloader=False: the reloader re-execs and would double-launch.
    flask_app.app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
