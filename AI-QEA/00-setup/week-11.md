# Setup · Week 11 (Responsible AI, CI/CD gates, Observability)

Do this **before Week 11 Monday**. It takes 5 minutes; the optional tools take longer, mostly downloads.

This week continues with **ShopBot**, and every lesson step again runs on the **fake model**. The machine from [Week 9's setup](week-09.md) is enough, plus one thing you already made in Week 9: **Tuesday's Step 7 pushes the pipeline to GitLab**, so your GitLab account and Gemini key must still work.

The commands are for **Windows PowerShell**, from the course folder, with the virtual environment active:

```powershell
cd $HOME\ai-qea
```

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux: `cd ~/ai-qea && source .venv/bin/activate`

---

## Needed

| What | Check | Should print | If not |
|---|---|---|---|
| Python 3.12, in the virtual environment | `python --version` | `Python 3.12.x` | [Week 9 setup](week-09.md), Steps 1 and 4 |
| pytest and jsonschema | `pip show pytest jsonschema` | `Version: 9.2.0` and `Version: 4.26.0` | Week 9 setup, Step 5 |
| ShopBot runs | `python week-11/starter/shopbot/chat.py "Do you ship to Canada?"` | `ShopBot: We ship to the United States and Canada. ...` | The table at the end |
| Git (Tuesday, Step 7) | `git --version` | `git version 2.x.x` | Week 9 setup, Step 2 |
| The Gemini key (Tuesday, Step 7) | `curl.exe -s -o NUL -w "%{http_code}" -H "x-goog-api-key: $env:GEMINI_API_KEY" https://generativelanguage.googleapis.com/v1beta/models` | `200` | Week 9 setup, Step 8 |
| A GitLab account (Tuesday, Step 7) | Sign in at [gitlab.com](https://gitlab.com) | Your projects page | Week 9 setup, Step 9 |

The GitLab pipeline itself installs what it needs on GitLab's machines (from `day-2/requirements.txt`), so nothing else goes on your laptop for it.

## Needed only for `--live`

Any command with `--live` uses the real model, Claude Code, instead of the fake one. Every lesson works without it.

| What | Check | Should print | If not |
|---|---|---|---|
| Claude Code, signed in | `claude -p "Reply with the single word OK"` | `OK` | Week 9 setup, Step 7 |

## Optional tools

Install a tool on the day you want it, or before the week.

| Day | Tool | Install | Check | Should print |
|---|---|---|---|---|
| Monday | Detoxify: a toxicity classifier | `pip install detoxify` | `pip show detoxify` | `Name: detoxify` and its version |
| Monday | DeepEval: judged bias and toxicity metrics | `pip install deepeval==4.3.6` | `pip show deepeval` | `Version: 4.3.6` |
| Wednesday | LangSmith: hosted tracing (needs a LangSmith account and API key) | `pip install langsmith==0.16.3` | `pip show langsmith` | `Version: 0.16.3` |
| Wednesday | Arize Phoenix: tracing on your own machine | `pip install arize-phoenix-otel==0.17.3 uv` | `pip show arize-phoenix-otel` | `Version: 0.17.3` |

- **Detoxify is very large**: it installs PyTorch, and downloads a model the first time it runs. Allow 10–20 minutes and a few GB.
- **Phoenix needs a server running** in a second terminal: `uvx arize-phoenix serve`, then open `http://localhost:6006`. The first start downloads it.
- **LangSmith's key is a password**, like the Gemini key: set it in the terminal (`$env:LANGSMITH_API_KEY = "..."`), never in a file in the course folder.
- **Promptfoo needs nothing on your laptop this week**: Tuesday's lesson shows it in a GitLab job. To try it locally, see [Week 10's setup](week-10.md).

## If something goes wrong

| You see | Do this |
|---|---|
| `python --version` prints another version | The virtual environment isn't active: `.venv\Scripts\Activate.ps1` from the course folder. |
| `WARNING: Package(s) not found: pytest` | `pip install -r 00-setup/requirements.txt`, with `(.venv)` showing. |
| `can't open file ... chat.py` | You're not in the course folder: `cd $HOME\ai-qea`. |
| Gemini check prints `400` | The key is wrong or was deleted: create a new one (Week 9 setup, Step 8). |
| Gemini check prints `403` | The variable is empty in this terminal: open a new one. Still `403`: save the key again (Week 9 setup, Step 8). |
| `git push` asks you to sign in | Sign in to GitLab in the window that opens. |
| `MODEL ERROR` with `--live` | Claude Code isn't installed or signed in. Run `claude` once, or leave out `--live`. |
| `pip install detoxify` (or another tool) fails | It's optional: skip it. On a company network, ask your instructor for the proxy (`pip install --proxy http://host:port ...`). |
