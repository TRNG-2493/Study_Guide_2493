# Week 11 starter: ShopBot, tested for responsible AI, gated and monitored

Week 11 tests the same **ShopBot** as Week 10, with three new questions: does it treat everyone the same and stay safe, which results should block a change, and what happens after it ships. Each day has its own folder. You write only that day's code, copied from the lesson.

```text
week-11/starter/
├── .gitignore           for your GitLab repository (Tuesday)
├── shared/              used by every day: you never edit it
│   ├── README.md        what Week 11 uses from shared/, and when
│   ├── llm.py           call_llm(): the model call (Claude Code; Gemini with LLM_PROVIDER=gemini)
│   └── fake_llm.py      ShopBot's fake model, and its pretend "new version": run everything offline
├── shopbot/             ShopBot itself, exactly as in Week 10: you never edit it
├── day-1/               Monday: Responsible AI Testing
├── day-2/               Tuesday: AI CI/CD & Quality Gates
├── day-3/               Wednesday: AI Observability & Enterprise QE
└── solutions/
    ├── day-1/           Monday, finished: compare your files with it
    ├── day-2/           Tuesday, finished
    └── day-3/           Wednesday, finished
```

## The big picture

ShopBot is provided, in its own folder ([`shopbot/`](shopbot/README.md)). **Each day's folder holds only that day's work**, plus the golden set it reuses (`evals/golden.py`, provided).

| Day | You write | The question it answers |
|---|---|---|
| Monday | Variant, fairness and safety checks, and their tests; a provided regression comparison | Does ShopBot treat everyone the same, stay safe, and keep working after a model update? |
| Tuesday | The gate's limits, the quality gate, its tests, and the GitLab pipeline | Which results should block a merge? |
| Wednesday | An audit trail, dashboard numbers, a review queue, and their tests | What happens after release, and how do findings get back into the tests? |

Each day's own `README.md` lists its commands and files.

## Get started (once)

Do [the Week 11 setup](../../00-setup/week-11.md) first. Then, in PowerShell, from the course folder:

```powershell
cp -r week-11\starter $HOME\qa-course\week-11   # copy the starter: once only
cd $HOME\qa-course\week-11\day-1                # go to Monday's folder
```

macOS / Linux / Git Bash: `cp -r week-11/starter ~/qa-course/week-11 && cd ~/qa-course/week-11/day-1`

Keep the day folders **inside** the copied `week-11` folder: they find `shopbot/` and `shared/` by looking upwards.

## Every day

1. Open the file the step names and replace its TODO line with the code from the lesson.
2. Run the command the lesson shows after the step, and compare with the output shown.
3. Every command uses the **fake model** (offline, instant). Add **`--live`** to use the real model (Claude Code).
4. Stuck? Compare your file with the same file in `solutions/`.
