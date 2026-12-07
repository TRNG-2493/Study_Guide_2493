# 00 · Setup: get your machine ready for the AI weeks

Do this **once, before Week 8 Day 5**. It takes about 30–45 minutes, mostly waiting for downloads. When you finish, one command (step 8) checks everything and tells you what, if anything, still needs fixing.

The steps are written for **Windows** with **PowerShell** (search for "PowerShell" in the Start menu). macOS and Linux commands are in the collapsible blocks under each step.

| Step | What | Why you need it |
|---|---|---|
| 1 | Python 3.12 | Every example is Python |
| 2 | Git | To get the course folder, and for GitLab in Week 9 |
| 3 | The course folder | Lessons, starters and examples |
| 4 | A virtual environment | Keeps the course's packages separate from everything else |
| 5 | Python packages and the Playwright browser | Test libraries; Playwright runs generated UI tests in Week 9 |
| 6 | Claude Code, signed in | The AI model your agents call in live runs |
| 7 | A Gemini API key | The AI model the GitLab pipeline calls in Week 9 |
| 8 | The setup check | Confirms all of the above |

Also recommended: **VS Code** with the **Python** extension, to edit files and run a terminal in one window (`winget install Microsoft.VisualStudioCode`).

---

## 1. Install Python 3.12

```powershell
winget install Python.Python.3.12
```

Or download the installer from python.org. If you use the installer, tick **"Add python.exe to PATH"** on the first screen.

Close PowerShell, open a new one, and check:

```powershell
py -3.12 --version
```

It should print `Python 3.12.x`.

<details>
<summary>macOS / Linux</summary>

macOS: `brew install python@3.12` (or the python.org installer). Ubuntu/Debian: `sudo apt install python3.12 python3.12-venv`. Check with `python3.12 --version`.

</details>

## 2. Install Git

```powershell
winget install Git.Git
```

Open a new PowerShell and check with `git --version`.

<details>
<summary>macOS / Linux</summary>

macOS: `xcode-select --install` (or `brew install git`). Ubuntu/Debian: `sudo apt install git`.

</details>

## 3. Get the course folder

Your instructor will give you the course repository link. Clone it into a folder you can find again, for example:

```powershell
cd $HOME
git clone <course repository link> ai-qea
cd ai-qea
```

If you received a zip file instead, unzip it and `cd` into the folder that contains `README.md` and `00-setup`.

**From now on, open PowerShell in this folder** (or use the terminal in VS Code after *File → Open Folder*).

## 4. Create and activate a virtual environment

One virtual environment for the whole course, inside the course folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Your prompt now starts with `(.venv)`. **Activate it every time you open a new terminal** for this course (the second line). After activation, `python` and `pip` mean the course's own Python.

If PowerShell says *"running scripts is disabled on this system"*, allow scripts for your user once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.venv\Scripts\Activate.ps1
```

<details>
<summary>macOS / Linux</summary>

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

</details>

## 5. Install the packages and the Playwright browser

With `(.venv)` showing:

```powershell
python -m pip install --upgrade pip
pip install -r 00-setup/requirements.txt
python -m playwright install chromium
```

The last command downloads a Chromium browser for Playwright (a few hundred MB). It is needed for the UI tests in Week 9.

## 6. Install Claude Code and sign in

Claude Code is the AI model your agents call when you run them **live** (without `--fake`). You need a Claude account that includes Claude Code; your instructor will tell you which one to use.

Install it in PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

The installer shows no progress while it downloads. When it finishes, **open a new PowerShell** and check:

```powershell
claude --version
```

Then sign in once: run `claude`, follow the prompts in your browser, and when Claude Code's screen appears, type `/exit` to leave.

```powershell
claude
```

If `claude` is "not recognized", the install folder is not on your PATH yet: open a new terminal first. If it still fails, see the [Claude Code installation troubleshooting](https://code.claude.com/docs/en/troubleshoot-install).

<details>
<summary>macOS / Linux / WSL, and Windows CMD</summary>

macOS, Linux, WSL: `curl -fsSL https://claude.ai/install.sh | bash`

Windows CMD (not PowerShell): `curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd`

All install options are in the [Claude Code setup guide](https://code.claude.com/docs/en/setup).

</details>

**How the course uses it.** The course code runs Claude Code as `claude -p` with all tools turned off, so it behaves like a plain model: it receives a prompt and returns text. It cannot read or change files on your machine. Every live run uses your Claude plan's usage, so start small (one story, one row) when you experiment.

## 7. Create your Gemini API key

In Week 9 the GitLab pipeline runs your agents on GitLab's machines, where there is no Claude Code login. It uses Google's Gemini model instead, with **your own** free API key.

1. Open [Google AI Studio's API keys page](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Create an API key and copy it.
3. Save it as a user environment variable called `GEMINI_API_KEY`:

   ```powershell
   setx GEMINI_API_KEY "paste-your-key-here"
   ```

   Or use Windows Settings: search for **"Environment Variables"**, then *Edit environment variables for your account* → **New** → name `GEMINI_API_KEY`, value your key.
4. **Open a new PowerShell** (variables only reach new terminals), activate the virtual environment again, and continue with step 8.

Rules for your key:

- **It is a password.** Never paste it into a file in the course folder, a commit, a chat or a screenshot. In Week 9 you will store it in GitLab as a *masked* variable.
- **Use the free tier only for course material.** On the free tier, Google may use what you send to improve its products, and people may review it. The course uses made-up shop stories; never send real company requirements or personal data.
- **Free-tier limits are per Google project.** If you see "too many requests", wait a minute and try again.
- You must be 18 or older to use the Gemini API.

<details>
<summary>macOS / Linux</summary>

Add this line to `~/.zshrc` (macOS) or `~/.bashrc` (Linux), then open a new terminal:

```bash
export GEMINI_API_KEY="paste-your-key-here"
```

</details>

## 8. Check everything

From the course folder, with `(.venv)` showing:

```powershell
python 00-setup/check_setup.py
```

Each line is `OK`, `WARN` (works, but read it) or `FAIL` (fix it before class), with the fix to apply. The check makes **one** tiny Claude Code call and asks Gemini whether your key is valid. It changes nothing on your machine. A ready machine ends with:

```text
Ready for class.
```

Run it again whenever something stops working. To check without contacting Claude Code or Gemini: `python 00-setup/check_setup.py --skip-live`.

**GitLab** is set up on Week 9 Day 4, when we need it. Just make sure you can sign in to your GitLab account.

---

## Every time you open a new terminal for the course

```powershell
cd $HOME\ai-qea
.venv\Scripts\Activate.ps1
```

---

## Troubleshooting

| What you see | Fix |
|---|---|
| `py` or `python` "is not recognized" | Python is not on PATH. Re-run the Python installer and tick "Add python.exe to PATH", or use `winget` (step 1). Open a new terminal. |
| "running scripts is disabled on this system" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again (step 4). |
| The prompt does not start with `(.venv)` | Activate the environment: `.venv\Scripts\Activate.ps1` from the course folder. |
| `pip install` fails behind a company network | Ask your instructor for the proxy settings, then `pip install --proxy http://host:port -r 00-setup/requirements.txt`. |
| `FAIL Playwright Chromium` | `python -m playwright install chromium`. |
| `claude` "is not recognized" | Open a new terminal. Still failing: [fix your PATH](https://code.claude.com/docs/en/troubleshoot-install). |
| `FAIL Claude Code live call` with a sign-in message | Run `claude` once and sign in (step 6). |
| `FAIL Gemini API key: GEMINI_API_KEY is not set` | You saved the key, but this terminal is older: open a new terminal and activate again. |
| `FAIL Gemini API key: HTTP 400 ... API key not valid` | Copy the key again from AI Studio and repeat step 7. |
| `FAIL Gemini API key: ... a network proxy or firewall may be blocking it` | Your network blocks Google's API. Try another network, or tell your instructor. |
| `WARN Package ...: X installed, course uses Y` | `pip install -r 00-setup/requirements.txt` with `(.venv)` active. |

---

## Before Week 10

Weeks 10–11 test a chatbot with evaluation tools that need more packages, and Promptfoo needs Node.js. Do this the week before:

```powershell
pip install -r examples/week-10/shopbot/requirements.txt
winget install OpenJS.NodeJS.LTS
```

Promptfoo needs Node.js 22.22 or later: check with `node --version` in a new terminal.
