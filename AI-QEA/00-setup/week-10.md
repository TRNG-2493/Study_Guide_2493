# Setup · Week 10 (LLM & Chatbot QE)

Do this **before Week 10 Monday**. It takes 5 minutes; the optional tools take longer, mostly downloads.

This week you test **ShopBot**, a support chatbot. Every lesson step runs on a **fake model**: offline, instant, free. So this week needs **nothing new**: only the machine from [Week 9's setup](week-09.md). Some lessons end with an optional, well-known tool that does the same job as your code; install those only if you want to try them.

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
| ShopBot runs | `python week-10/starter/shopbot/chat.py "Do you ship to Canada?"` | `ShopBot: We ship to the United States and Canada. ...` | The table at the end |

## Needed only for `--live`

Any command with `--live` uses the real model, Claude Code, instead of the fake one. Every lesson works without it.

| What | Check | Should print | If not |
|---|---|---|---|
| Claude Code, signed in | `claude -p "Reply with the single word OK"` | `OK` | Week 9 setup, Step 7 |

## Optional tools

Install a tool on the day you want it, or before the week. The versions are the ones the lessons were checked with.

| Day | Tool | Install | Check | Should print |
|---|---|---|---|---|
| Tuesday, Wednesday | DeepEval: an evaluation library (judged metrics) | `pip install deepeval==4.3.6` | `pip show deepeval` | `Version: 4.3.6` |
| Wednesday | Ragas: RAG metrics | `pip install ragas==0.4.4` | `pip show ragas` | `Version: 0.4.4` |
| Wednesday | Node.js, for Promptfoo | `winget install OpenJS.NodeJS.LTS`, then open a new terminal | `node --version` | `v22.22.0` or later |
| Wednesday | Promptfoo: an evaluation tool you configure in YAML | Nothing: `npx` downloads it the first time | `npx promptfoo@0.126.0 --version` | `0.126.0` |
| Thursday | Locust: a load-testing tool | `pip install locust==2.47.0` | `pip show locust` | `Version: 2.47.0` |

- **DeepEval and Ragas are large downloads** (a few minutes each). They also call a model to grade, so with the real model they use your Claude plan.
- **The first `npx promptfoo@0.126.0`** asks `Ok to proceed? (y)`: press Enter.
- macOS: Node.js with `brew install node@22`.

## If something goes wrong

| You see | Do this |
|---|---|
| `python --version` prints another version | The virtual environment isn't active: `.venv\Scripts\Activate.ps1` from the course folder. |
| `WARNING: Package(s) not found: pytest` | `pip install -r 00-setup/requirements.txt`, with `(.venv)` showing. |
| `can't open file ... chat.py` | You're not in the course folder: `cd $HOME\ai-qea`. |
| `No module named 'jsonschema'` | The virtual environment isn't active, or Week 9's Step 5 wasn't done. |
| `MODEL ERROR` with `--live` | Claude Code isn't installed or signed in. Run `claude` once, or leave out `--live`. |
| `node` or `npx` "is not recognized" | Open a new terminal after installing Node.js. Promptfoo is optional: you can skip it. |
| `pip install deepeval` (or `ragas`) fails | It's optional: skip it. On a company network, ask your instructor for the proxy (`pip install --proxy http://host:port ...`). |
