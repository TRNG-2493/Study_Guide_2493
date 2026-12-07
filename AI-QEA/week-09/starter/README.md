# Week 9 starter

Your working folder for Week 9, Monday to Thursday. Each day has its own folder. You write only that day's files, by pasting the code from the day's lesson.

```text
starter/
├── shared/              provided, used every day (you never edit it)
│   ├── README.md        what every shared file does, and what happens on one agent call
│   ├── llm.py           call_llm(): the model call (Claude Code; Gemini in CI)
│   ├── agent_base.py    the Week 8 agent pipeline, shared by every agent
│   ├── fake_llm.py      scripted model for --fake runs
│   └── shop_app/        the QA Shop: the app your tests run against (see its README)
├── day-1/               Monday: Agent Chaining
├── day-2/               Tuesday: Test Design & Automation Agents
├── day-3/               Wednesday: API Testing Agents
├── day-4/               Thursday: Multi-Agent CI/CD
├── .gitignore           for the GitLab repository you make on Thursday
├── solutions/
│   ├── day-1/           Monday, finished: compare your files with it
│   ├── day-2/           Tuesday, finished
│   ├── day-3/           Wednesday, finished
│   └── day-4/           Thursday, finished
└── README.md            this file
```

More day folders are added as the week goes on. When one appears, update your course folder (`git pull`) and copy the new day folder **and** `shared/` again (shared files change too). Each lesson's "Get ready" shows the commands.

**Each day's folder already contains the previous days' work, finished.** If Monday went wrong, or you missed it, Tuesday still starts clean.

## The big picture

The week builds one system, a day at a time: **QA agents that turn Jira stories into tests, and run them.**

| Day | What the day folder adds | The new idea |
|---|---|---|
| Monday | `chain/`: ingest, route, hand off, retry, validate | Several agents in a reliable chain |
| Tuesday | Three more agents, and `chain/mapping.py` to turn test cases into Playwright files | Agents that write runnable UI tests, run against the QA Shop |
| Wednesday | An API request agent, and `api/` to execute its plan and check the contract | Agents that design API tests; code that runs them safely |
| Thursday | `pipeline/`: changed stories, generation, consolidated results, the report; `.gitlab-ci.yml` | The whole chain in a GitLab pipeline |

What stays the same all week lives in **[`shared/`](shared/README.md)**: the model call (`llm.py`), the agent pipeline every agent uses (`agent_base.py`), the fake model (`fake_llm.py`), and the QA Shop ([`shared/shop_app/`](shared/shop_app/README.md)). Read `shared/README.md` once: it explains what happens on every agent call. Each day's own `README.md` then explains that day's files and how they call each other.

## Get started (once)

Do [00-setup](../../00-setup/README.md) first. Then copy the whole starter to your workspace, so the original stays clean. In PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force                                  # a folder for your work (fine if it exists)
Copy-Item -Recurse week-09\starter $HOME\qa-course\week-09   # copy the starter there: once only
cd $HOME\qa-course\week-09\day-1                              # go to Monday's folder
```

macOS / Linux / Git Bash: `mkdir -p ~/qa-course && cp -r week-09/starter ~/qa-course/week-09 && cd ~/qa-course/week-09/day-1`

Keep the day folders **inside** the copied `week-09` folder: they find `shared/` by looking upwards.

## Every day

1. Open the day's lesson and your day folder (for example `day-1`). Activate your virtual environment.
2. Run `python check_progress.py`. It lists the files you write today, marks the ones you've finished, and names the next step.
3. For each step, open the file it names and **replace everything in it** with the code from the lesson's collapsible block.
4. After each step, run the command the lesson (or `check_progress.py`) gives you.
5. Stuck? Compare your file with the same file in `solutions/`.

Every run command has two modes:

- **Live (no flag):** runs the agents with Claude Code. Results vary from run to run.
- **`--fake`:** offline, instant, and the same output every time. Use it when Claude Code isn't available, or to check your plumbing.

## The QA Shop

From Tuesday, your generated tests run against a small shop on your laptop. `python day2.py test-shop` and the Wednesday `day3.py` commands start and stop a shop for you. To click around it yourself, start it in its own terminal from this `week-09` folder:

```powershell
python shared/shop_app/server.py
```

Then open http://localhost:8000. Its [README](shared/shop_app/README.md) lists the pages, the test data, the API, and the four planted bugs to find this week.
