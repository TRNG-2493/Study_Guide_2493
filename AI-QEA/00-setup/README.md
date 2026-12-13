# 00 · Setup

One setup file per week. Each step ends with a **check**: one command, and what it should print.

| Before | Open | What it sets up | Time |
|---|---|---|---|
| Week 9 (and Week 8 Thursday–Friday) | [`week-09.md`](week-09.md) | The whole machine, from scratch: Python, Git, the course folder, a virtual environment, the packages, Playwright's browser, Claude Code, a Gemini key, GitLab | 30–45 minutes |
| Week 10 | [`week-10.md`](week-10.md) | Nothing new is needed; checks, and the optional evaluation tools (DeepEval, Ragas, Promptfoo, Locust) | 5 minutes, plus optional tools |
| Week 11 | [`week-11.md`](week-11.md) | Checks, including the GitLab account and Gemini key for Tuesday; optional tools (Detoxify, DeepEval, LangSmith, Phoenix) | 5 minutes, plus optional tools |

`requirements.txt` holds the course's Python packages, at the versions the lessons were checked with. Week 9's Step 5 installs it.

## Every time you open a terminal for the course

```powershell
cd $HOME\ai-qea
```

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux: `cd ~/ai-qea && source .venv/bin/activate`
