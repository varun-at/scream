"""macOS privacy permissions Scream needs: Accessibility (paste), Input Monitoring (hotkey), Microphone."""
from __future__ import annotations

import subprocess

import Quartz
from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt

PANES = {
    "accessibility": "Privacy_Accessibility",
    "input": "Privacy_ListenEvent",
    "microphone": "Privacy_Microphone",
}


def accessibility(prompt: bool = False) -> bool:
    return bool(AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: prompt}))


def input_monitoring(request: bool = False) -> bool:
    if Quartz.CGPreflightListenEventAccess():
        return True
    if request:
        Quartz.CGRequestListenEventAccess()
    return False


def keyboard_ready() -> bool:
    return accessibility() and input_monitoring()


def request_all() -> None:
    accessibility(prompt=True)
    input_monitoring(request=True)


def trigger_microphone_prompt() -> None:
    """Opening an input stream makes macOS show the microphone permission dialog."""
    try:
        import sounddevice as sd

        with sd.InputStream(samplerate=16000, channels=1):
            pass
    except Exception:
        pass


def open_settings(pane: str = "accessibility") -> None:
    subprocess.run(["open", f"x-apple.systempreferences:com.apple.preference.security?{PANES[pane]}"])
