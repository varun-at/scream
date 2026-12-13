"""Launch at login via the system login-item API (shows up in System Settings → Login Items)."""
from __future__ import annotations

import sys

ENABLED = 1  # SMAppServiceStatusEnabled
REQUIRES_APPROVAL = 3  # SMAppServiceStatusRequiresApproval


def available() -> bool:
    """Only works from the packaged app, not from `poetry run`."""
    return bool(getattr(sys, "frozen", False))


def _service():
    from ServiceManagement import SMAppService

    return SMAppService.mainAppService()


def is_enabled() -> bool:
    return available() and _service().status() == ENABLED


def needs_approval() -> bool:
    return available() and _service().status() == REQUIRES_APPROVAL


def set_enabled(on: bool) -> str | None:
    """Returns an error message, or None on success."""
    if not available():
        return "Launch at login only works in the packaged Scream.app."
    svc = _service()
    ok, err = (svc.registerAndReturnError_(None) if on else svc.unregisterAndReturnError_(None))
    return None if ok else str(err)
