"""Start Scream at login via a per-user LaunchAgent."""
from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

LABEL = "com.scream.dictation"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOG = Path.home() / "Library" / "Logs" / "scream.log"


def install() -> str:
    python = str(Path(sys.executable).resolve())
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(
        plistlib.dumps(
            {
                "Label": LABEL,
                "ProgramArguments": [str(Path(sys.executable)), "-m", "scream", "run"],
                "RunAtLoad": True,
                "KeepAlive": {"SuccessfulExit": False},  # restart if it crashes, not if you Quit
                "StandardOutPath": str(LOG),
                "StandardErrorPath": str(LOG),
                "ProcessType": "Interactive",
            }
        )
    )
    uid = os.getuid()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)], check=True)
    return python


def uninstall() -> None:
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
