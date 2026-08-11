"""Reflex app entry point.

Reflex discovers the app at `<app_name>/<app_name>.py`, so this module is the
discoverable entry that re-exports the real app assembled in app.py. Keeping the
assembly in app.py (not here) lets the module stay a clean one-line seam.
"""

from valoric.app import app  # noqa: F401  (Reflex needs `app` at module scope)
