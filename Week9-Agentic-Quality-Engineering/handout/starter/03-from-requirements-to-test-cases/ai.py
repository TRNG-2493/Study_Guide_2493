# ai.py - how every agent gets its answer (ready-made, used all week)
import json
import os
import shutil
import subprocess

CLAUDE_CODE_MODEL = "sonnet"  # model for Claude Code mode
API_MODEL = "claude-opus-5-5"  # model for API mode (end of the week)


def call_ai(agent, instructions, user_input, case_id):
    """Return the AI's reply for one agent and one case, as text.

    Where the reply comes from, checked in this order:
      1. Offline mode (AI_OFFLINE is set): the saved reply in saved_replies/<agent>/<case_id>.txt
         (AI_OFFLINE=trouble reads saved_replies_trouble/ first: practice failures)
      2. Your reply: replies/<agent>/<case_id>.txt, if one has been saved
      3. Claude Code mode (AI_CLAUDE_CODE is set): Claude Code answers, using your Claude login
      4. API mode (ANTHROPIC_API_KEY is set): Claude is called with an API key (end of the week)
      5. Otherwise: the prompt is saved in prompts/<agent>/<case_id>.txt for you
         to paste into Claude, and None is returned ("waiting for your reply")
    Replies from modes 3 and 4 are saved in replies/, so the next run reuses them.
    """
    if os.environ.get("AI_OFFLINE"):
        return read_saved_reply(os.environ["AI_OFFLINE"], agent, case_id)

    reply_path = f"replies/{agent}/{case_id}.txt"
    if os.path.exists(reply_path):
        return read_file(reply_path)

    if os.environ.get("AI_CLAUDE_CODE"):
        reply = call_claude_code(instructions, user_input)
    elif os.environ.get("ANTHROPIC_API_KEY"):
        reply = call_claude_api(instructions, user_input)
    else:
        write_file(f"prompts/{agent}/{case_id}.txt", instructions + "\n\n" + user_input)
        return None

    write_file(reply_path, reply)
    return reply


_failed_once = set()


def read_saved_reply(offline, agent, case_id):
    """Offline mode. AI_OFFLINE=trouble uses saved_replies_trouble/ where it has a file.

    A practice file whose first line starts with "!FAIL" pretends the AI call itself
    failed: "!FAIL <message>" fails every time, "!FAIL_ONCE <message>" fails only the
    first time and then returns the rest of the file.
    """
    path = f"saved_replies/{agent}/{case_id}.txt"
    practice = f"saved_replies_{offline}/{agent}/{case_id}.txt"
    if offline != "1" and os.path.exists(practice):
        path = practice
    reply = read_file(path)
    if reply.startswith("!FAIL"):
        first_line, _, rest = reply.partition("\n")
        if first_line.startswith("!FAIL_ONCE") and path in _failed_once:
            return rest
        _failed_once.add(path)
        raise RuntimeError(first_line.split(" ", 1)[1])
    return reply


def call_claude_code(instructions, user_input):
    """Claude Code mode: run `claude -p` with your own Claude login (no API key)."""
    claude = shutil.which("claude")
    if claude is None:
        raise RuntimeError("Claude Code not found: install it and sign in once by running 'claude'")
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)     # never bill an API key by accident
    result = subprocess.run(
        [claude, "-p", "Answer the input on stdin, following your instructions.",
         "--system-prompt", instructions,  # the agent's standing orders
         "--tools", "",                     # no tools: just answer
         "--model", CLAUDE_CODE_MODEL],
        input=user_input,                   # this run's data
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=300,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Claude Code failed: {(result.stderr or result.stdout).strip()}")
    return result.stdout


def call_claude_api(instructions, user_input):
    """API mode: send the prompt to Claude with an API key (shown at the end of the week)."""
    import anthropic                       # pip install anthropic
    client = anthropic.Anthropic()         # reads ANTHROPIC_API_KEY for you
    response = client.beta.messages.create(
        model=API_MODEL,
        max_tokens=16000,
        system=instructions,                                  # the agent's standing orders
        messages=[{"role": "user", "content": user_input}],   # this run's data
        betas=["server-side-fallback-2026-07-01"],            # if Claude declines, the API
        fallbacks="default",                                  # tries a fallback model
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined to answer this prompt")
    return "".join(block.text for block in response.content if block.type == "text")


def read_json(reply_text):
    """Keep only the JSON part of a reply (first { to last }) and read it."""
    start, end = reply_text.find("{"), reply_text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found in the reply")
    return json.loads(reply_text[start:end + 1])


def read_file(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_file(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
