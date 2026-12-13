"""Text processing: voice commands, dictionary, snippets, clean-up and Command Mode."""
from __future__ import annotations

import re

from scream import groq

STYLES: dict[str, dict] = {
    "clean": {
        "name": "Clean",
        "big": False,
        "prompt": (
            "Clean up this dictated text: remove filler words (um, uh, like, you know), false starts "
            "and repetitions, fix punctuation, capitalization and obvious mis-hearings. Keep the "
            "speaker's wording, tone and meaning."
        ),
    },
    "email": {
        "name": "Email",
        "big": True,
        "prompt": (
            "Turn this dictated text into a polished, friendly, professional email body. Use short "
            "paragraphs. Keep every fact and request. Do not invent a subject, names or a signature "
            "that were not said."
        ),
    },
    "chat": {
        "name": "Chat",
        "big": False,
        "prompt": (
            "Turn this dictated text into a short, casual chat message for Slack or a text. Lowercase "
            "is fine, no greeting or sign-off, keep it brief and natural."
        ),
    },
    "prompt": {
        "name": "AI prompt",
        "big": False,
        "prompt": (
            "Turn this dictated text into a clear, well-structured prompt for an AI coding assistant. "
            "Keep every requirement, file name and technical term exactly. Use short paragraphs or a "
            "numbered list of steps where it helps. Do not add requirements that were not said."
        ),
    },
    "notes": {
        "name": "Notes",
        "big": False,
        "prompt": (
            'Turn this dictated text into concise bullet-point notes using "- " bullets. Keep every '
            "fact, number, name and action item."
        ),
    },
    "custom": {"name": "Custom", "big": True, "prompt": ""},
    "raw": {"name": "Raw (no AI)", "big": False, "prompt": ""},
}

# Appended to every clean-up prompt: this is what makes "backtrack" and smart lists work.
SMART = (
    'Also: if the speaker corrects themselves ("actually", "I mean", "no wait", "scratch that"), '
    "keep only the corrected version. If they list things with number or sequence words "
    '("one ... two ...", "first ... second ..."), format them as a numbered list with one item per '
    "line. Keep the tokens [[NL]] and [[NP]] exactly as written."
)

# Short sentences skip the LLM unless they contain one of these triggers.
NEED_AI = re.compile(
    r"\b(actually|i mean|no wait|scratch that|rather)\b|\b(one|first)\b.*\b(two|second)\b", re.I
)
FILLER = re.compile(r"\b(um+|uh+|erm|uhm|you know|sort of|kind of)\b[,.]?\s*", re.I)


def word_count(s: str) -> int:
    return len(s.split())


def basic_clean(s: str) -> str:
    """Offline fallback: strip fillers, fix spacing, capitalise, end with a full stop."""
    s = FILLER.sub("", s)
    s = re.sub(r"\s+([,.!?])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    if not s:
        return s
    s = s[0].upper() + s[1:]
    if not re.search(r"[.!?]$", s):
        s += "."
    return s


def apply_dictionary(s: str, entries: list[dict]) -> str:
    for e in entries:
        if e.get("from"):
            s = re.sub(rf"\b{re.escape(e['from'])}\b", lambda _m, t=e["to"]: t, s, flags=re.I)
    return s


def apply_snippets(s: str, entries: list[dict]) -> str:
    for e in entries:
        if e.get("trigger"):
            s = re.sub(
                rf"\b{re.escape(e['trigger'])}\b[.!]?", lambda _m, t=e["text"]: t, s, flags=re.I
            )
    return s


def voice_commands(s: str) -> tuple[str, bool]:
    """Handle 'new line', 'new paragraph' and a trailing 'press enter'. Returns (text, press_enter)."""
    enter = False
    new, n = re.subn(r"[\s,.]*\b(press|hit)\s+enter\b[\s.!]*$", "", s, flags=re.I)
    if n:
        enter, s = True, new
    s = re.sub(r"[\s,.]*\bnew\s+paragraph\b[\s,.]*", " [[NP]] ", s, flags=re.I)
    s = re.sub(r"[\s,.]*\b(new\s+line|next\s+line)\b[\s,.]*", " [[NL]] ", s, flags=re.I)
    return s.strip(), enter


def fix_tokens(s: str) -> str:
    s = re.sub(r"\s*\[\[NP\]\]\s*", "\n\n", s)
    s = re.sub(r"\s*\[\[NL\]\]\s*", "\n", s)
    s = re.sub(r"(\n)([a-z])", lambda m: m.group(1) + m.group(2).upper(), s)
    return s.strip()


def wake_match(raw: str, wake: str) -> str | None:
    """If the transcript starts with 'hey/ok Scream', return the spoken instruction after it."""
    name = re.sub(r"[^\w]", "", wake)
    m = re.match(rf"^\s*(hey|ok|okay)[,]?\s+{name}[,.!]?\s*", raw, re.I)
    return raw[m.end():] if m else None


def command_mode(key: str, instruction: str, selection: str) -> str:
    if selection:
        prompt = (
            "You are a writing assistant inside a dictation app. Apply this spoken instruction to "
            "the selected text and return ONLY the rewritten text, nothing else.\n"
            f"Instruction: {instruction}\nSelected text:\n\"\"\"{selection}\"\"\""
        )
    else:
        prompt = (
            "You are a writing assistant inside a dictation app. Do what this spoken instruction "
            "asks and return ONLY the text to insert at the cursor, nothing else (no preamble, no "
            f"quotes).\nInstruction: {instruction}"
        )
    return groq.chat(key, prompt, big=True)


def process(raw: str, cfg: dict) -> tuple[str, bool]:
    """Turn a raw transcript into final text. Returns (text, press_enter_after)."""
    style = cfg["style"] if cfg["style"] in STYLES else "clean"
    vc, enter = voice_commands(raw)
    s = apply_snippets(apply_dictionary(vc, cfg["dictionary"]), cfg["snippets"])

    trail = ""
    m = re.search(r"(\[\[N[PL]\]\]\s*)+$", s)
    if m:
        trail = "\n\n" if "NP" in m.group(0) else "\n"
        s = s[: m.start()]

    skip_ai = (
        style == "raw"
        or not cfg["ai_clean"]
        or not cfg["groq_key"]
        or (style == "clean" and word_count(s) < 7 and not NEED_AI.search(s))
    )
    if skip_ai:
        out = s if style == "raw" else basic_clean(s)
    else:
        spec = STYLES[style]
        instr = cfg["custom_style"] if style == "custom" else spec["prompt"]
        terms = ", ".join(d["to"] for d in cfg["dictionary"]) or "(none)"
        prompt = (
            f"{instr}\nSpell these terms exactly: {terms}.\n"
            f"Keep any URLs or snippet text exactly as written. {SMART}\n"
            "Return ONLY the final text with no preamble, quotes or explanation.\n"
            f'Dictated text:\n"""{s}"""'
        )
        try:
            out = apply_dictionary(groq.chat(cfg["groq_key"], prompt, big=spec["big"]), cfg["dictionary"])
        except groq.GroqError:
            out = basic_clean(s)
    out = fix_tokens(out) + trail
    # Leave a space after the text so the next dictation doesn't run into the period.
    if cfg.get("trailing_space", True) and not enter and out and not out[-1].isspace():
        out += " "
    return out, enter
