from scream import processing as p

CFG = {
    "style": "clean", "ai_clean": False, "groq_key": "",
    "dictionary": [{"from": "n eight n", "to": "n8n"}],
    "snippets": [{"trigger": "my link", "text": "https://x.io"}],
}


def test_basic_clean():
    assert p.basic_clean("um so like send it tomorrow") == "So like send it tomorrow."


def test_voice_commands():
    s, enter = p.voice_commands("hello new line world, press enter")
    assert enter and p.fix_tokens(s) == "hello\nWorld"


def test_wake():
    assert p.wake_match("Hey Scream, make this formal", "Scream") == "make this formal"
    assert p.wake_match("hello there", "Scream") is None


def test_dict_and_snippet_offline():
    out, _ = p.process("use n eight n and my link", CFG)
    assert "n8n" in out and "https://x.io" in out


def test_need_ai_trigger():
    assert p.NEED_AI.search("coffee at 2 actually 3")
    assert not p.NEED_AI.search("send it tomorrow")


def test_trailing_space():
    out, _ = p.process("send it tomorrow", CFG)
    assert out == "Send it tomorrow. "
    out, enter = p.process("send it tomorrow press enter", CFG)
    assert enter and not out.endswith(" ")
    out, _ = p.process("send it tomorrow", {**CFG, "trailing_space": False})
    assert out == "Send it tomorrow."
