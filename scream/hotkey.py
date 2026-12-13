"""Global hold-to-talk hotkey. 'fn' uses a Quartz event tap (pynput can't see Fn); others use pynput."""
from __future__ import annotations

import threading
from typing import Callable

import Quartz
from pynput import keyboard

FN_KEYCODE = 63  # the Fn / Globe key on Mac keyboards (there is only one)


class HotkeyError(RuntimeError):
    pass


class FnListener:
    def __init__(self, on_down: Callable[[], None], on_up: Callable[[], None]) -> None:
        self.on_down, self.on_up = on_down, on_up
        self._down = False
        self._tap = None
        self.ready = threading.Event()
        self.ok = False

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()
        self.ready.wait(3)
        if not self.ok:
            raise HotkeyError(
                "Could not listen for the Fn key. Grant Accessibility and Input Monitoring "
                "permission to the app running Scream, then restart it."
            )

    def _callback(self, _proxy, etype, event, _refcon):
        if etype in (Quartz.kCGEventTapDisabledByTimeout, Quartz.kCGEventTapDisabledByUserInput):
            Quartz.CGEventTapEnable(self._tap, True)
            return event
        if Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode) == FN_KEYCODE:
            pressed = bool(Quartz.CGEventGetFlags(event) & Quartz.kCGEventFlagMaskSecondaryFn)
            if pressed and not self._down:
                self._down = True
                self.on_down()
            elif not pressed and self._down:
                self._down = False
                self.on_up()
        return event

    def _run(self) -> None:
        self._tap = Quartz.CGEventTapCreate(
            Quartz.kCGSessionEventTap,
            Quartz.kCGHeadInsertEventTap,
            Quartz.kCGEventTapOptionListenOnly,
            Quartz.CGEventMaskBit(Quartz.kCGEventFlagsChanged),
            self._callback,
            None,
        )
        if self._tap is None:
            self.ready.set()
            return
        src = Quartz.CFMachPortCreateRunLoopSource(None, self._tap, 0)
        Quartz.CFRunLoopAddSource(Quartz.CFRunLoopGetCurrent(), src, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(self._tap, True)
        self.ok = True
        self.ready.set()
        Quartz.CFRunLoopRun()


def start_listener(name: str, on_down: Callable[[], None], on_up: Callable[[], None],
                   on_other: Callable[[], None] | None = None):
    if name == "fn":
        FnListener(on_down, on_up).start()
        return
    key = getattr(keyboard.Key, name, None) or (
        keyboard.KeyCode.from_char(name) if len(name) == 1 else None
    )
    if key is None:
        raise HotkeyError(f"Unknown hotkey '{name}'. Use 'fn', or run `scream detect-key`.")
    def pressed(k):
        if k == key:
            on_down()
        elif on_other:
            on_other()  # another key while held, e.g. Ctrl+C: not dictation

    keyboard.Listener(
        on_press=pressed,
        on_release=lambda k: on_up() if k == key else None,
    ).start()
