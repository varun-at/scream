# Scream

**An open-source, bare-bones Wispr Flow alternative for macOS that runs on a free Groq API key.**

Hold a key, speak, release. Cleaned-up text is pasted at your cursor in any app.
Transcription and clean-up use [Groq](https://console.groq.com/keys), whose free tier needs no credit card.
No subscription, no account with us, under 800 lines of Python.

## Setup

```bash
poetry install
poetry run scream setup        # paste your free Groq key once (or just paste it in the dialog on first launch)
poetry run scream              # starts the menu-bar app (🎙)
```

### macOS permissions (required)
System Settings → Privacy & Security, then enable the app you launch from (Terminal / iTerm / your IDE) under:
- **Microphone**
- **Accessibility** (to paste) and **Input Monitoring** (to see the hotkey)

Restart the terminal after granting.

### Talk key
Default is left Control. Pressing any other key while it's held (Ctrl+C, Ctrl+A...) cancels the recording,
so normal shortcuts still work. Change it with `hotkey` in the config (`fn`, `alt_r`, ...).
For `fn`, set System Settings → Keyboard → "Press 🌐 key to" → Do Nothing.

### Start at login (once)
```bash
poetry run scream install     # remove with: poetry run scream uninstall
```
Then grant Microphone, Accessibility and Input Monitoring to the Python binary it prints.
Logs: `~/Library/Logs/scream.log`.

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
macOS only. It currently runs from a terminal (or as a LaunchAgent via `scream install`), not as a packaged app.

## License
MIT
