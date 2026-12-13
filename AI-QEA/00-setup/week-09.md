# Setup · Week 9 (Agentic QE)

Do this **before Week 9 Monday** (Week 8 Thursday and Friday use steps 1–5 too). It takes 30–45 minutes, mostly downloads. Every step ends with a **check**: one command, and what it should print. If the check prints something else, the table at the end says what to do.

Every Week 9 lesson runs on a **fake model** by default: offline, instant, free. Claude Code (Step 7) is needed only when you add `--live`; Week 8 Friday works the same way.

The commands are for **Windows PowerShell** (search for "PowerShell" in the Start menu). The macOS / Linux command is under each one.

| Step | What | Why Week 9 needs it |
|---|---|---|
| 1 | Python 3.12 | Every agent is Python |
| 2 | Git | To get the course folder, and to push to GitLab on Thursday |
| 3 | The course folder | Lessons and starters |
| 4 | A virtual environment | Keeps the course's packages apart from everything else |
| 5 | The Python packages | pytest, jsonschema, requests and Playwright |
| 6 | Playwright's browser | The generated UI tests run in it (Tuesday, and Thursday's pipeline) |
| 7 | Claude Code, signed in | The real model, for `--live` runs (optional in Week 9) |
| 8 | A Gemini API key | The model the GitLab pipeline calls on Thursday |
| 9 | A GitLab account | Thursday's pipeline runs there |

Also recommended: **VS Code** with the **Python** extension, to edit files and run a terminal in one window: `winget install Microsoft.VisualStudioCode`.

---

## Step 1 · Python 3.12

```powershell
winget install Python.Python.3.12
```

macOS: `brew install python@3.12`. Ubuntu/Debian: `sudo apt install python3.12 python3.12-venv`.

Or use the installer from python.org, and tick **"Add python.exe to PATH"** on its first screen.

**Check.** Close PowerShell, open a new one:

```powershell
py -3.12 --version
```

```text
Python 3.12.x
```

macOS / Linux: `python3.12 --version`

## Step 2 · Git

```powershell
winget install Git.Git
```

macOS: `xcode-select --install`. Ubuntu/Debian: `sudo apt install git`.

**Check.** In a new PowerShell:

```powershell
git --version
```

```text
git version 2.x.x
```

## Step 3 · The course folder

Your instructor gives you the repository link. Clone it into your home folder:

```powershell
cd $HOME
```

```powershell
git clone <course repository link> ai-qea
```

```powershell
cd ai-qea
```

If you got a zip file instead, unzip it and `cd` into the folder that holds `README.md` and `00-setup`.

**Check:**

```powershell
ls 00-setup
```

```text
README.md  requirements.txt  week-09.md  week-10.md  week-11.md
```

(PowerShell lists them one per line, with dates.) **From now on, open PowerShell in this folder**, or use VS Code's terminal after *File → Open Folder*.

## Step 4 · A virtual environment

One virtual environment for the whole course, inside the course folder:

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux: `python3.12 -m venv .venv`, then `source .venv/bin/activate`

If PowerShell says *"running scripts is disabled on this system"*, allow scripts for your user once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Check.** Your prompt now starts with `(.venv)`, and `python` is the course's Python:

```powershell
python --version
```

```text
Python 3.12.x
```

**Activate it every time you open a new terminal** for the course: `cd $HOME\ai-qea`, then `.venv\Scripts\Activate.ps1`.

## Step 5 · The Python packages

With `(.venv)` showing:

```powershell
python -m pip install --upgrade pip
```

```powershell
pip install -r 00-setup/requirements.txt
```

**Check:**

```powershell
python -m pytest --version
```

```text
pytest 9.2.0
```

## Step 6 · Playwright's browser

Downloads a Chromium browser for Playwright (a few hundred MB):

```powershell
python -m playwright install chromium
```

**Check.** Take a screenshot of an empty page with it:

```powershell
python -m playwright screenshot about:blank blank.png
```

```text
Navigating to about:blank
Capturing screenshot into blank.png
```

Then delete it: `rm blank.png`

## Step 7 · Claude Code, signed in

Claude Code is the real model your agents call when you add **`--live`**. Every Week 8 and Week 9 lesson works without it, so you can skip this step for now. You need a Claude account that includes Claude Code; your instructor tells you which one. Install it:

```powershell
irm https://claude.ai/install.ps1 | iex
```

macOS / Linux: `curl -fsSL https://claude.ai/install.sh | bash`

The installer shows no progress while it downloads. When it finishes, **open a new PowerShell** and sign in once: run `claude`, follow the prompts in your browser, and when Claude Code's screen appears, type `/exit`.

```powershell
claude
```

**Check.** Ask it for one word:

```powershell
claude -p "Reply with the single word OK"
```

```text
OK
```

That's one small call on your Claude plan. The course runs Claude Code the same way, as `claude -p` with its tools turned off, so it can't read or change files on your machine.

## Step 8 · A Gemini API key

On Thursday the pipeline runs your agents on GitLab's machines, where there's no Claude Code login. It uses Google's Gemini model, with **your own** free key.

1. Open [Google AI Studio's API keys page](https://aistudio.google.com/apikey), sign in with a Google account, create a key, and copy it.
2. Save it as a user environment variable:

    ```powershell
    setx GEMINI_API_KEY "paste-your-key-here"
    ```

    macOS / Linux: add `export GEMINI_API_KEY="paste-your-key-here"` to `~/.zshrc` or `~/.bashrc`.
3. **Open a new PowerShell**: a variable only reaches new terminals.

**Check.** Ask Google whether the key is valid (the key travels in a header, not in the address):

```powershell
curl.exe -s -o NUL -w "%{http_code}" -H "x-goog-api-key: $env:GEMINI_API_KEY" https://generativelanguage.googleapis.com/v1beta/models
```

```text
200
```

macOS / Linux: the same command with `curl`, `/dev/null` and `$GEMINI_API_KEY`.

Rules for your key:

- **It's a password.** Never put it in a file in the course folder, a commit, a chat or a screenshot. On Thursday it goes into GitLab as a *masked* variable.
- **Free tier: course data only.** On the free tier, Google may use what you send to improve its products. The course uses made-up shop data; never send real company requirements or personal data.
- **"Too many requests"** means the free tier's per-minute limit: wait a minute.
- You must be 18 or older to use the Gemini API.

## Step 9 · A GitLab account

**Check.** Sign in at [gitlab.com](https://gitlab.com) (or your company's GitLab). Thursday's lesson creates the project.

---

## All the checks at once

Run these in a new PowerShell, from the course folder, after `.venv\Scripts\Activate.ps1`:

| Command | Should print |
|---|---|
| `python --version` | `Python 3.12.x` |
| `git --version` | `git version 2.x.x` |
| `python -m pytest --version` | `pytest 9.2.0` |
| `python -m playwright screenshot about:blank blank.png` | `Capturing screenshot into blank.png` |
| `claude -p "Reply with the single word OK"` (only for `--live`) | `OK` |
| The Gemini `curl.exe` command from Step 8 | `200` |

## If something goes wrong

| You see | Do this |
|---|---|
| `py` or `python` "is not recognized" | Python isn't on PATH. Re-run the installer and tick "Add python.exe to PATH", or use `winget` (Step 1). Open a new terminal. |
| `python --version` prints another version | The virtual environment isn't active: `.venv\Scripts\Activate.ps1` from the course folder. |
| "running scripts is disabled on this system" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again (Step 4). |
| `No module named pytest` | Step 5, with `(.venv)` showing. |
| `pip install` fails on a company network | Ask your instructor for the proxy, then `pip install --proxy http://host:port -r 00-setup/requirements.txt`. |
| `Executable doesn't exist` from the screenshot | Step 6: `python -m playwright install chromium`. |
| `claude` "is not recognized" | Open a new terminal. Still failing: [fix your PATH](https://code.claude.com/docs/en/troubleshoot-install). |
| `claude -p` asks you to sign in, or prints an error | Run `claude` once and sign in (Step 7). |
| Gemini check prints `400` | The key is wrong: copy it again from AI Studio and repeat Step 8. |
| Gemini check prints `403` | The variable is empty in this terminal: open a new one (Step 8). |
| Gemini check prints `000` | Your network blocks Google's API. Try another network, or tell your instructor. |
