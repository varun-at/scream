"""macOS glue: clipboard, paste, copy-selection, sounds. Restores the user's clipboard."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from pynput.keyboard import Controller, Key

_kb = Controller()
SOUNDS_DIR = Path("/System/Library/Sounds")


def get_clipboard() -> str:
    return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout


def set_clipboard(text: str) -> None:
    subprocess.run(["pbcopy"], input=text, text=True)


def _cmd(char: str) -> None:
    with _kb.pressed(Key.cmd):
        _kb.press(char)
        _kb.release(char)


def paste(text: str) -> None:
    previous = get_clipboard()
    set_clipboard(text)
    time.sleep(0.05)
    _cmd("v")
    time.sleep(0.25)  # let the target app read the clipboard before we restore it
    set_clipboard(previous)


def grab_selection() -> str:
    """Copy the current selection via Cmd+C. Returns '' if nothing selected. Restores clipboard."""
    previous = get_clipboard()
    set_clipboard("")
    _cmd("c")
    time.sleep(0.2)
    selected = get_clipboard()
    set_clipboard(previous)
    return selected.strip()


def press_enter() -> None:
    _kb.press(Key.enter)
    _kb.release(Key.enter)


def sound(name: str, volume: float = 0.12) -> None:
    """Play a system sound quietly. afplay -v: 1.0 is full volume."""
    subprocess.Popen(
        ["afplay", "-v", str(volume), f"/System/Library/Sounds/{name}.aiff"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
