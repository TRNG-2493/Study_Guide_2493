# real_shop.py
"""ShopHelp answered by a REAL model through ai.py (ready-made, Live Model Lab).
- provider.py sends every call for the model name 'claude-live' here, so the pipeline scripts run live:
  python env_run.py SHOP_LLM_MODE=live SHOP_LLM_MODEL=claude-live -- python l04_evaluate.py v2.0
- RealShopHelp has the same ask(question) as Monday's stand-ins (PolicyModel, BiasedModel...).
- ask_all(questions) asks a list of questions first, so copy-paste mode saves all the prompts at once.
Answers are saved in replies/shophelp/ and reused on the next run; offline mode reads saved_replies/shophelp/."""
import hashlib
import json
import os
import re
import sys
import time

from ai import CLAUDE_CODE_MODEL, call_ai, read_json

LIVE_MODEL = "claude-live"
SERVED_MODEL = f"claude-{CLAUDE_CODE_MODEL}"
AGENT = "shophelp"


def mode():
    """Where the answers come from (ai.py's modes), for the first line of each script's output."""
    if os.environ.get("AI_OFFLINE"):
        return "offline (saved answers from saved_replies/shophelp/)"
    if os.environ.get("AI_CLAUDE_CODE"):
        return "Claude Code (live, your own Claude login)"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "API key (live)"
    return "copy-paste (prompts are saved in prompts/shophelp/ for you to paste)"


class Waiting(RuntimeError):
    """Copy-paste mode saved a prompt: paste it into Claude and save the reply."""


def case_id(prompt_version, question):
    """A file-name-safe ID for one question, e.g. v2.0-is-shipping-free-on-a-45-00-order-3f2a1c."""
    slug = re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:40].strip("-")
    return f"{prompt_version}-{slug}-{hashlib.sha256(question.encode('utf-8')).hexdigest()[:6]}"


def reply_source(prompt_version, question):
    """'saved' if the answer will be read from a file, 'live' if the model will be asked now."""
    case = case_id(prompt_version, question)
    if os.environ.get("AI_OFFLINE") or os.path.exists(f"replies/{AGENT}/{case}.txt"):
        return "saved"
    return "live"


def to_reply(text):
    """The model's reply as {"answer", "policy_refs"}. A reply that isn't JSON becomes an answer with no rules."""
    try:
        data = read_json(text)
    except ValueError:
        return {"answer": text.strip(), "policy_refs": []}
    refs = data.get("policy_refs") or []
    refs = [refs] if isinstance(refs, str) else refs
    return {"answer": str(data.get("answer", "")).strip(), "policy_refs": [str(r) for r in refs]}


def complete(prompt_version, system, question):
    """What provider.complete() returns, for the real model: {"text": JSON text, "served_model": name}."""
    case = case_id(prompt_version, question)
    try:
        text = call_ai(AGENT, system, question, case)
    except FileNotFoundError:
        raise RuntimeError(f"offline mode has no saved answer saved_replies/{AGENT}/{case}.txt: "
                           "use Claude Code mode") from None
    if text is None:
        raise Waiting(f"WAITING: paste prompts/{AGENT}/{case}.txt into Claude, save the whole reply as "
                      f"replies/{AGENT}/{case}.txt, and run again (Claude Code mode does this for you)")
    return {"text": json.dumps(to_reply(text)), "served_model": SERVED_MODEL}


def system_for(prompt_version):
    from app import load_config, system_prompt        # imported here: app imports provider, which imports this file
    return system_prompt(load_config(prompt_version))


class RealShopHelp:
    """Drop-in for Monday's stand-ins: ask(question) returns {"answer", "policy_refs"} from the real model."""

    def __init__(self, prompt_version="v2.0"):
        self.prompt_version, self.system = prompt_version, system_for(prompt_version)
        self.name = f"{LIVE_MODEL} ({SERVED_MODEL}, prompt {prompt_version})"

    def ask(self, question):
        return json.loads(complete(self.prompt_version, self.system, question)["text"])


def ask_all(questions, prompt_version="v2.0"):
    """Ask every question once, before any check runs. Prints progress for live calls.
    Returns the problems (waiting prompts, missing saved answers, errors); an empty list means all answered."""
    system, problems = system_for(prompt_version), []
    questions = list(dict.fromkeys(questions))                       # each question once
    to_ask = sum(reply_source(prompt_version, q) == "live" for q in questions)
    if to_ask and os.environ.get("AI_CLAUDE_CODE"):
        print(f"Asking the real model {to_ask} new question(s); about 5-20 seconds each.")
    asked = 0
    for q in questions:
        live = reply_source(prompt_version, q) == "live"
        started = time.time()
        try:
            complete(prompt_version, system, q)
        except Waiting as e:
            problems.append(str(e))
            continue
        except Exception as e:                                       # not signed in, usage limit, timeout...
            problems.append(f"{type(e).__name__}: {e}")
            if str(e).startswith("Claude Code"):
                break                                                # the same problem would repeat for every question
            continue
        if live:
            asked += 1
            print(f"  asked {asked}/{to_ask} ({time.time() - started:.0f}s): {q[:60]}")
    return problems


def stop_if_problems(problems):
    """Print the problems and stop the script (exit 2: a setup problem, not a product result)."""
    if not problems:
        return
    waiting = [p for p in problems if p.startswith("WAITING")]
    if waiting:
        print(f"WAITING: {len(waiting)} prompt(s) saved in prompts/{AGENT}/. Paste each one into Claude and save "
              f"the whole reply in replies/{AGENT}/ with the same file name, then run again. First one:")
        print("  " + waiting[0])
    for p in [p for p in problems if not p.startswith("WAITING")][:3]:
        print("SETUP ERROR (not a product failure):", p)
    sys.exit(2)
