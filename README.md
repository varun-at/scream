# Scream

**An open-source, bare-bones Wispr Flow alternative for macOS that runs on a free Groq API key.**

Hold a key, speak, release. Cleaned-up text is pasted at your cursor in any app.
Transcription and clean-up use [Groq](https://console.groq.com/keys), whose free tier needs no credit card.
No subscription, no account with us, under 800 lines of Python.

## Install (the app)
1. Download `Scream-<version>.zip` from the [latest release](https://github.com/varun-at/scream/releases/latest), unzip, and drag **Scream.app** to Applications.
2. Open it. Because it isn't notarized by Apple, the first launch may need right-click → **Open**
   (or System Settings → Privacy & Security → **Open Anyway**).
3. Paste your free Groq key in the dialog (once).
4. Allow **Microphone**, **Accessibility** and **Input Monitoring** when macOS asks (Scream asks for each). The menu-bar icon shows ⚠️ until the keyboard permissions are granted, then starts working with no restart.
5. Menu-bar icon → **Launch at login** to start it automatically.

### Updates
Scream checks GitHub Releases at launch and every 6 hours. When there's a newer version, the menu shows
**⬆️ Update to x.y.z…**. It downloads the release, verifies its SHA-256 and the app's code signature,
swaps itself in place and relaunches. Turn off with `"auto_update": false` in the config.
Builds are ad-hoc signed (no Apple Developer ID) with a fixed designated requirement (the bundle id),
so macOS keeps your permissions across updates.

### Talk key
Default is left Control. Pressing any other key while it's held (Ctrl+C, Ctrl+A...) cancels the recording,
so normal shortcuts still work. Change it with `hotkey` in the config (`fn`, `alt_r`, ...).
For `fn`, set System Settings → Keyboard → "Press 🌐 key to" → Do Nothing.

## Develop
```bash
poetry install
poetry run scream            # run from source (grant permissions to your terminal app)
poetry run pytest
./scripts/build.sh           # builds dist/Scream.app and dist/Scream-<version>.zip (+ .sha256)
```
**Release:** bump the version in `scream/__init__.py` and `pyproject.toml`, run `./scripts/build.sh`, then
```bash
gh release create vX.Y.Z dist/Scream-X.Y.Z.zip dist/Scream-X.Y.Z.zip.sha256 --title "Scream X.Y.Z" --notes "..."
```
The updater requires both files to be attached to the release.

## Use
- **Hold left Control**, speak, release. Text is pasted.
- **Double-tap** for hands-free; tap once more to stop.
- Say "new line", "new paragraph", or end with "press enter".
- "2, actually 3" keeps only the correction.
- **Command Mode:** select text, hold the key, say "Hey Scream, make this more formal".
- Menu-bar icon: pick a style (Clean, Email, Chat, AI prompt, Notes, Custom, Raw), toggle AI clean-up.

Change the key: `poetry run scream detect-key`, then set `hotkey` in `~/.config/scream/config.json`
(also holds your dictionary, snippets, language and wake word).

## Privacy
Audio goes to Groq for transcription. With AI clean-up on, the transcript also goes to Groq's
chat models, and Command Mode sends your selected text. The API key lives in
`~/.config/scream/config.json` (mode 600) and is sent in an HTTPS header, never on a command line.
Your clipboard is restored after each paste.

## Tests
```bash
poetry run pytest
```

## Sounds
`poetry run scream sounds` previews every macOS system sound. Set `sound_start`, `sound_stop`
(or `"none"`) and `sound_volume` in the config.

## Notes
Scream is an independent project and is not affiliated with Wispr Flow or Groq.
macOS 13+ only. Logs are in `~/Library/Logs/scream.log`. Not notarized.

## License
MIT
