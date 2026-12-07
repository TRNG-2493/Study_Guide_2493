# Week 11 starter: ShopBot, tested for responsible AI, gated and monitored

Week 11 continues with **ShopBot**, exactly as you left it on Week 10 Friday. Each day adds a new kind of check: responsible AI (fairness, safety, regression and drift), quality gates in a pipeline, and production monitoring. Each day has its own folder. You write only that day's code, copied from the lesson's collapsible blocks.

```text
week-11/starter/
├── .gitignore           for your GitLab repository (Tuesday)
├── shared/              used by every day: you never edit it
│   ├── README.md        what Week 11 uses from shared/, and when
│   ├── llm.py           call_llm(): the model call (Claude Code; Gemini with LLM_PROVIDER=gemini)
│   └── fake_llm.py      ShopBot's fake model (and its "v2"): runs everything offline
├── day-1/               Monday: Responsible AI Testing
├── day-2/               Tuesday: AI CI/CD & Quality Gates
├── day-3/               Wednesday: AI Observability & Enterprise QE
└── solutions/
    ├── day-1/           Monday, finished: compare your files with it
    ├── day-2/           Tuesday, finished
    └── day-3/           Wednesday, finished
```

Each day, update your course folder (`git pull`) and copy that day's folder. Each lesson's "Get ready" shows the commands.

## The big picture

**Each day's folder already contains the previous days' work, finished**: Monday starts from ShopBot exactly as Week 10 Friday left it.

| Day | What the day folder adds | The question it answers |
|---|---|---|
| Monday | `evals/` variants, fairness, safety, regression | Does ShopBot treat everyone the same, stay safe, and keep working after a model change? |
| Tuesday | `ci/` evaluation job and quality gate; `.gitlab-ci.yml` | Which results should block a merge request? |
| Wednesday | `monitoring/` audit trail, dashboard, review queue | What happens after release, and how do findings get back into the tests? |

Each day's own `README.md` explains that day's files and how they call each other. ShopBot itself is explained in [Week 10 Monday's README](../../week-10/starter/day-1/README.md).

## Get started (once)

Do [00-setup](../../00-setup/README.md) first. Then, in PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force                                  # a folder for your work (fine if it exists)
Copy-Item -Recurse week-11\starter $HOME\qa-course\week-11   # copy the starter there: once only
cd $HOME\qa-course\week-11\day-1                              # go to Monday's folder
```

macOS / Linux / Git Bash: `mkdir -p ~/qa-course && cp -r week-11/starter ~/qa-course/week-11 && cd ~/qa-course/week-11/day-1`

Keep the day folders **inside** the copied `week-11` folder: they find `shared/` by looking upwards.

## Every day

1. `python check_progress.py` shows your steps and the next one.
2. Open the file the step names and replace its TODO line with the code from the lesson.
3. Run the command the lesson shows after the step. `--fake` uses the fake model; without it, Claude Code answers.
4. Stuck? Compare your file with the same file in `solutions/`.
