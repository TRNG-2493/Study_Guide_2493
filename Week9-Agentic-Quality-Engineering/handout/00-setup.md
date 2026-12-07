# Week 09 · 00: Setup

**Do this once, before Lecture 01.** It takes about 10 minutes. Every lecture this week runs real AI agents, so this setup must work before Monday's class.

**Topics:**

1. [Install Claude Code](#install)
2. [The five ways an agent gets its answer](#five-ways)
3. [Turn on Claude Code mode](#mode)

---

<a id="install"></a>

# 1. Install Claude Code

**Claude Code** is Anthropic's command-line tool. This week `ai.py` uses it to send each agent's prompt to Claude **with your own Claude account**: no API key and no extra cost. Do these steps once, on your own laptop.

### Step 0 (💻 Terminal): Is it already installed?

You may have Claude Code already (from another course, or from work). Open a terminal (in VS Code: *Terminal → New Terminal*) and run:

```bash
claude --version
```

| What you see | What it means | What to do next |
|---|---|---|
| A version number, e.g. `2.1.289 (Claude Code)` | It's installed | Skip Steps 1 and 2. Do **Step 4** (no API key set), then the one-line test in **Step 5**. If it prints `READY`, you're signed in and done. If it asks you to log in, do **Step 3**, then Step 5 again |
| `claude : The term 'claude' is not recognized` or `command not found` | It isn't installed (or this terminal can't find it) | Start at **Step 1** |

### Step 1 (💻 Terminal): Install it

In the terminal, run the command for your computer:

| Your computer | Terminal | Command |
|---|---|---|
| Windows | PowerShell | `irm https://claude.ai/install.ps1 \| iex` |
| macOS / Linux | Terminal | `curl -fsSL https://claude.ai/install.sh \| bash` |

Wait until it says the installation is complete.

### Step 2 (💻 Terminal): Open a new terminal and check it

A terminal that was already open doesn't know about the new `claude` command yet.

- **In VS Code:** close VS Code **completely** and open it again, then open a new terminal.
- **Outside VS Code:** close the terminal window and open a new one.

Then run:

```bash
claude --version
```

✅ It prints a version number, for example `2.1.289 (Claude Code)`.

### Step 3 (💻 Terminal): Sign in with your Claude account

```bash
claude
```

1. When it asks how you want to log in, choose your **Claude subscription** (Claude Pro, Max, Team or Enterprise). Don't choose an API key or Console account.
2. Your browser opens. Sign in with the **same account you use on claude.ai**, and approve.
3. Back in the terminal, Claude Code is ready. Type `/exit` and press Enter.

### Step 4 (💻 Terminal): Check there's no API key set

If an API key is set, Claude Code uses it instead of your subscription, and API use is billed separately.

| Terminal | Command | ✅ Expected |
|---|---|---|
| PowerShell | `$env:ANTHROPIC_API_KEY` | Nothing is printed |
| Git Bash / macOS / Linux | `echo $ANTHROPIC_API_KEY` | An empty line |

(`ai.py` also removes the key before it starts Claude Code, so it can't be billed by accident.)

### Step 5 (💻 Terminal): Try a one-line test

Run this in the **normal terminal** (PowerShell, or VS Code's terminal), where the prompt looks like `PS C:\...>`, **not** inside Claude Code's chat screen. If you still see Claude Code's input box from Step 3, type `/exit` first.

```bash
claude -p "Reply with the word READY and nothing else"
```

✅ After a few seconds it prints `READY` and you're back at the normal prompt. Claude Code works with your account, and you're set for the week.

**Why outside?** `claude -p` ("print mode") asks one question, prints the answer and exits, without opening the chat screen. This is exactly what `ai.py` does for every agent this week, which is why you never need to open Claude Code's chat yourself to run the chain.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `claude : The term 'claude' is not recognized` / `command not found` | The terminal was opened before the install | Step 2: open a **new** terminal (in VS Code, restart VS Code). If it still fails, see Claude Code's install troubleshooting page (code.claude.com/docs/en/troubleshoot-install) |
| PowerShell says running scripts is disabled | Your PC blocks downloaded scripts | Ask your instructor; on a managed laptop IT may need to allow it |
| The test asks you to log in | Step 3 wasn't finished | Run `claude` again and complete the sign-in |
| Claude replies with a long explanation instead of `READY` | You typed the command inside Claude Code's chat screen | Type `/exit`, then run it again at the normal prompt |
| A message about a usage limit | Your subscription's limit for now is used up | Wait for it to reset; in class, use offline mode meanwhile |

---

<a id="five-ways"></a>

# 2. The Five Ways an Agent Gets Its Answer

Every agent this week gets its answer through one function, `call_ai()` in `ai.py`. You don't write it; you only choose which way it works. Lecture 01 (Topic 1, Step 1) walks through the code.

| # | Way | When it's used | Turn it on with |
|---|---|---|---|
| 1 | **Claude Code** (the main way) | You're signed in to Claude Code | `AI_CLAUDE_CODE` |
| 2 | **Saved reply** | The agent already answered this story; the reply in `replies/` is reused, so a second run is instant and free | Automatic |
| 3 | **Offline** | Comparing with a checkpoint, or the "break it on purpose" exercises: uses the ready-made `saved_replies/` | `AI_OFFLINE` |
| 4 | **Copy-paste** | No Claude Code: the prompt is saved in `prompts/` for you to paste into Claude in your browser | Nothing set |
| 5 | **API key** | Shown at the end of the week (Lecture 08) | `ANTHROPIC_API_KEY` |

---

<a id="mode"></a>

# 3. Turn On Claude Code Mode

Do this **in every new terminal**, at the start of each lecture:

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Claude Code **on** | `$env:AI_CLAUDE_CODE = "1"` | `export AI_CLAUDE_CODE=1` |
| Claude Code **off** | `Remove-Item Env:AI_CLAUDE_CODE` | `unset AI_CLAUDE_CODE` |
| Offline **on** | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
| Offline **off** | `Remove-Item Env:AI_OFFLINE` | `unset AI_OFFLINE` |

✅ **You're ready for Lecture 01 when** (whichever steps you needed): `claude --version` prints a version, `claude -p "Reply with the word READY and nothing else"` prints `READY`, and `$env:ANTHROPIC_API_KEY` (or `echo $ANTHROPIC_API_KEY`) prints nothing.
