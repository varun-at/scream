"""Scream for Mac: menu-bar app. Hold the hotkey, speak, release; text is pasted at the cursor."""
from __future__ import annotations

import getpass
import os
import sys
import threading
import time
from pathlib import Path

import rumps
from pynput import keyboard

from scream import __version__, config, groq, hotkey, login, permissions, processing, system, updater
from scream.audio import SILENCE_RMS, Recorder

TAP_MAX = 0.25  # a press shorter than this counts as a "tap" (for double-tap lock)
DOUBLE_TAP = 0.6

_ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "assets" / "menu"
ICONS = {n: str(_ASSETS / f"{n}.png") for n in ("idle", "rec", "locked", "busy", "warn")}


class Scream(rumps.App):
    def __init__(self) -> None:
        super().__init__("Scream", icon=ICONS["idle"], template=False, quit_button=None)
        self._shown = "idle"
        self.cfg = config.load()
        self.rec = Recorder()
        self.state = "idle"  # idle | hold | locked | busy
        self.press_t = 0.0
        self.last_tap = 0.0
        self.last_result = ""

        self.style_items: dict[str, rumps.MenuItem] = {}
        style_menu = rumps.MenuItem("Style")
        for sid, spec in processing.STYLES.items():
            item = rumps.MenuItem(spec["name"], callback=self._pick_style(sid))
            item.state = int(sid == self.cfg["style"])
            self.style_items[sid] = item
            style_menu.add(item)
        self.ai_item = rumps.MenuItem("AI clean-up", callback=self._toggle_ai)
        self.ai_item.state = int(self.cfg["ai_clean"])
        self.perm_item = rumps.MenuItem("Permissions OK", callback=self._open_missing_permission)
        self.login_item = rumps.MenuItem("Launch at login", callback=self._toggle_login)
        self.login_item.state = int(login.is_enabled())
        self.pending_update: updater.Release | None = None
        self._update_msg: str | None = None
        self.hotkey_ok = False
        self._asked_perms = False
        self._asked_input = False
        self._update_item = None
        self.menu = [
            style_menu,
            self.ai_item,
            rumps.MenuItem("Copy last result", callback=self._copy_last),
            None,
            self.perm_item,
            rumps.MenuItem("Set Groq API key…", callback=self._ask_key),
            self.login_item,
            rumps.MenuItem("Check for updates…", callback=lambda _: self._check_updates(manual=True)),
            rumps.MenuItem(f"Scream {__version__}"),
            rumps.MenuItem("Open config file", callback=lambda _: system.subprocess.run(["open", str(config.CONFIG_PATH)])),
            rumps.MenuItem("Quit Scream", callback=lambda _: rumps.quit_application()),
        ]
        self._tick_timer = rumps.Timer(self._tick, 2)
        self._tick_timer.start()
        rumps.Timer(self._first_run_check, 1).start()
        threading.Thread(target=permissions.trigger_microphone_prompt, daemon=True).start()
        if self.cfg["auto_update"] and updater.app_path():
            rumps.Timer(lambda t: (t.stop(), self._check_updates()), 20).start()
            rumps.Timer(lambda t: self._check_updates(), 6 * 3600).start()

    # ---- permissions + hotkey (retries until macOS permissions are granted) ----
    def _tick(self, _) -> None:
        perms = (permissions.accessibility(), permissions.input_monitoring())
        if perms != getattr(self, "_last_perms", None):
            self._last_perms = perms
            print(f"[scream] accessibility={perms[0]} input_monitoring={perms[1]}", file=sys.stderr)
        if not self.hotkey_ok:
            if permissions.keyboard_ready():
                try:
                    hotkey.start_listener(self.cfg["hotkey"], self._on_press, self._on_release, self._on_other)
                    self.hotkey_ok = True
                except hotkey.HotkeyError as e:
                    self._notify(str(e))
            elif permissions.accessibility() and not self._asked_input:
                self._asked_input = True  # Accessibility is done; now ask for Input Monitoring on its own
                permissions.input_monitoring(request=True)
            elif not self._asked_perms:  # ask once per launch; the menu item reopens Settings later
                self._asked_perms = True
                permissions.request_all()
        if self.hotkey_ok:
            self.perm_item.title = "Permissions OK"
        else:
            self.perm_item.title = f"⚠️ Grant {'Accessibility' if not permissions.accessibility() else 'Input Monitoring'}…"
        if self.state == "idle":
            self._status("idle" if self.hotkey_ok else "warn")
        if self.pending_update and self._update_item is None:  # menu changes stay on the main thread
            self._update_item = rumps.MenuItem(f"⬆️ Update to {self.pending_update.version}…", callback=self._do_update)
            self.menu.insert_before("Check for updates…", self._update_item)
        if self._update_msg:
            msg, self._update_msg = self._update_msg, None
            self._notify(msg)

    def _open_missing_permission(self, _) -> None:
        if not permissions.accessibility():
            permissions.open_settings("accessibility")
        elif not permissions.input_monitoring():
            permissions.input_monitoring(request=True)  # adds Scream to the Input Monitoring list
            permissions.open_settings("input")

    def _status(self, name: str) -> None:
        """Menu-bar icon for the current state: idle, rec, locked, busy or warn."""
        if name != self._shown:
            self._shown = name
            self.icon = ICONS[name]

    def _toggle_login(self, item) -> None:
        err = login.set_enabled(not item.state)
        if err:
            rumps.alert("Scream", err)
        item.state = int(login.is_enabled())
        if login.needs_approval():
            rumps.alert("Scream", "Approve Scream in System Settings → General → Login Items.")

    # ---- updates ----
    def _check_updates(self, manual: bool = False) -> None:
        def work() -> None:
            try:
                rel = updater.check()
            except Exception as e:
                self._update_msg = f"Update check failed: {e}" if manual else None
                return
            self.pending_update = rel
            if rel is None:
                self._update_msg = "You're on the latest version." if manual else None
                return
            self._update_msg = f"Scream {rel.version} is available. Click the menu to update."
        threading.Thread(target=work, daemon=True).start()

    def _do_update(self, _) -> None:
        rel = self.pending_update
        if not rel or not rumps.alert("Scream", f"Update to {rel.version}? Scream will restart.", ok="Update", cancel="Later"):
            return
        self._status("busy")
        def work() -> None:
            try:
                updater.install(rel)
            except Exception as e:
                self._update_msg = f"Update failed: {e}"
                return
            os._exit(0)  # the detached script swaps the app and relaunches it
        threading.Thread(target=work, daemon=True).start()

    # ---- menu callbacks ----
    def _pick_style(self, sid: str):
        def cb(_):
            self.cfg["style"] = sid
            config.save(self.cfg)
            for k, it in self.style_items.items():
                it.state = int(k == sid)
        return cb

    def _toggle_ai(self, item) -> None:
        item.state = not item.state
        self.cfg["ai_clean"] = bool(item.state)
        config.save(self.cfg)

    def _first_run_check(self, timer) -> None:
        timer.stop()
        if not self.cfg["groq_key"]:
            self._ask_key(None)

    def _ask_key(self, _) -> None:
        w = rumps.Window(
            "Paste your free Groq API key (console.groq.com/keys). It is saved once and kept private.",
            "Scream", "", ok="Save", cancel="Cancel", dimensions=(340, 24), secure=True,
        )
        r = w.run()
        if r.clicked and r.text.strip():
            self.cfg["groq_key"] = r.text.strip()
            config.save(self.cfg)

    def _copy_last(self, _) -> None:
        if self.last_result:
            system.set_clipboard(self.last_result)

    # ---- hotkey state machine ----
    def _on_press(self) -> None:
        if self.state == "idle":
            self._start()
        elif self.state == "locked":
            self._stop_and_process()

    def _on_other(self) -> None:
        """A different key was pressed while the talk key is held (e.g. Ctrl+C): cancel."""
        if self.state == "hold":
            self.rec.stop()
            self.state = "idle"; self._status("idle")

    def _on_release(self) -> None:
        if self.state != "hold":
            return
        held = time.monotonic() - self.press_t
        if held < TAP_MAX:  # a tap, not a hold
            now = time.monotonic()
            if self.cfg["hands_free"] and now - self.last_tap < DOUBLE_TAP:
                self.state = "locked"; self._status("locked")  # double-tap: keep recording
                self.last_tap = 0.0
            else:
                self.last_tap = now
                self.rec.stop()  # discard
                self.state = "idle"; self._status("idle")
            return
        self._stop_and_process()

    def _start(self) -> None:
        try:
            self.rec.start()
        except Exception as e:  # mic permission, no device, ...
            self._notify(f"Microphone unavailable: {e}")
            return
        self.state, self.press_t = "hold", time.monotonic(); self._status("rec")
        if self.cfg["sounds"]:
            # Only after a real hold, so quick taps and shortcuts (Ctrl+C) stay silent.
            t = self.press_t
            threading.Timer(0.25, lambda: self.state == "hold" and self.press_t == t and self._chime(self.cfg["sound_start"])).start()

    def _stop_and_process(self) -> None:
        wav, secs, rms = self.rec.stop()
        self.state = "busy"; self._status("busy")
        if self.cfg["sounds"]:
            self._chime(self.cfg["sound_stop"])
        threading.Thread(target=self._process, args=(wav, secs, rms), daemon=True).start()

    def _chime(self, name: str) -> None:
        if name.lower() != "none":
            system.sound(name, self.cfg["sound_volume"])

    # ---- pipeline ----
    def _process(self, wav: bytes, secs: float, rms: float) -> None:
        try:
            if secs < 0.4:
                return self._notify("Too short. Hold a bit longer.")
            if rms < SILENCE_RMS:
                return self._notify("Heard nothing. Check your microphone.")
            if not self.cfg["groq_key"]:
                return self._notify("No Groq key. Click the menu bar icon → Set Groq API key.")
            hint = ", ".join(d["to"] for d in self.cfg["dictionary"])
            raw = groq.transcribe(self.cfg["groq_key"], wav, self.cfg["lang"], hint)
            if not raw:
                return self._notify("Heard nothing.")
            instruction = processing.wake_match(raw, self.cfg["wake"])
            if instruction is not None:  # Command Mode
                selection = system.grab_selection()
                out = processing.command_mode(self.cfg["groq_key"], instruction, selection)
                enter = False
            else:
                out, enter = processing.process(raw, self.cfg)
            self.last_result = out
            system.paste(out)
            if enter:
                time.sleep(0.1)
                system.press_enter()
        except groq.GroqError as e:
            self._notify(f"Groq error: {e}")
        except Exception as e:
            self._notify(f"Something went wrong: {e}")
        finally:
            self.state = "idle"; self._status("idle")

    @staticmethod
    def _notify(msg: str) -> None:
        print(f"[scream] {msg}", file=sys.stderr)
        try:
            rumps.notification("Scream", "", msg)
        except Exception:
            pass


def setup() -> None:
    cfg = config.load()
    print("Get a free key at https://console.groq.com/keys")
    key = getpass.getpass("Paste your Groq API key (hidden): ").strip()
    if key:
        cfg["groq_key"] = key
        config.save(cfg)
        print(f"Saved to {config.CONFIG_PATH} (readable only by you).")


def preview_sounds() -> None:
    cfg = config.load()
    names = sorted(p.stem for p in system.SOUNDS_DIR.glob("*.aiff"))
    print(f"Playing each sound at volume {cfg['sound_volume']}. Pick names for sound_start / sound_stop in {config.CONFIG_PATH}\n")
    for n in names:
        print(f"  {n}")
        system.sound(n, cfg["sound_volume"])
        time.sleep(1.3)


def detect_key() -> None:
    print("Press the key you want to use as the talk key (Ctrl+C to quit)...")

    def on_press(k):
        name = getattr(k, "name", None) or getattr(k, "char", None)
        print(f"  key name: {name}   (put this in `hotkey` in {config.CONFIG_PATH})")

    with keyboard.Listener(on_press=on_press) as l:
        l.join()


def main() -> None:
    if getattr(sys, "frozen", False):  # packaged app: log to a file, not a terminal
        log = open(os.path.expanduser("~/Library/Logs/scream.log"), "a", buffering=1)
        sys.stdout = sys.stderr = log
    args = [a for a in sys.argv[1:] if not a.startswith("-psn")]
    cmd = args[0] if args else "run"
    if cmd == "setup":
        setup()
    elif cmd == "sounds":
        preview_sounds()
    elif cmd == "detect-key":
        detect_key()
    elif cmd == "run":
        Scream().run()
    else:
        raise SystemExit("usage: scream [run|setup|sounds|detect-key]")


if __name__ == "__main__":
    main()
