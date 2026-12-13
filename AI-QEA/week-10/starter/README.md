# Week 10 starter: testing ShopBot, day by day

You meet **ShopBot**, the QA Shop's support chatbot, on Monday, and test it in a new way each day: golden datasets, RAG metrics, conversations and load, security. Each day has its own folder. You write only that day's code, copied from the lesson.

```text
week-10/starter/
├── shared/              used by every day: you never edit it
│   ├── README.md        what each shared file does, and how ShopBot picks its model
│   ├── llm.py           call_llm(): the model call (Claude Code; Gemini with LLM_PROVIDER=gemini)
│   └── fake_llm.py      ShopBot's fake model: runs everything offline
├── shopbot/             ShopBot itself, used by every day: you never edit it
├── day-1/               Monday: LLM & Chatbot Testing Fundamentals
├── day-2/               Tuesday: Golden Datasets & LLM Evaluation
├── day-3/               Wednesday: RAG & Evaluation Frameworks
├── day-4/               Thursday: Multi-Turn & Performance Testing
├── day-5/               Friday: LLM Security
└── solutions/
    ├── day-1/           Monday, finished: compare your files with it
    ├── day-2/           Tuesday, finished
    ├── day-3/           Wednesday, finished
    ├── day-4/           Thursday, finished
    └── day-5/           Friday, finished
```

Each day, update your course folder (`git pull`) and copy that day's folder. Each lesson's "Get ready" shows the commands.

## The big picture

ShopBot is provided, in its own folder ([`shopbot/`](shopbot/README.md)), and every day tests it from a new angle. **Each day's folder holds only that day's work** (plus finished copies of the few earlier files it reuses), and every test calls the same function: `ask()` in `shopbot/bot.py`.

| Day | What the day folder adds | The question it answers |
|---|---|---|
| Monday | Tests for intents, slots, phrasing, and the fallback | Does the bot understand the customer? |
| Tuesday | `evals/` golden set, exact checks, semantic similarity, LLM judge | Are the answers right, and can we trust the checks? |
| Wednesday | Retrieval metrics, faithfulness, a RAG report | Is a bad answer the retriever's fault or the model's? |
| Thursday | Conversation harness, cost, load test | Does it hold up over many turns and many customers, and what does it cost? |
| Friday | Attacker fakes, guardrail measurement, a red team | What gets past its defences? |

What stays the same all week lives in **[`shopbot/`](shopbot/README.md)** (the bot) and **[`shared/`](shared/README.md)** (the model call and the fake models). Each day's own `README.md` explains that day's files.

## Get started (once)

Do [the Week 10 setup](../../00-setup/week-10.md) first. Then, in PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force                    # a folder for your work (fine if it exists)
cp -r week-10\starter $HOME\qa-course\week-10   # copy the starter there: once only
cd $HOME\qa-course\week-10\day-1                # go to Monday's folder
```

macOS / Linux / Git Bash: `mkdir -p ~/qa-course && cp -r week-10/starter ~/qa-course/week-10 && cd ~/qa-course/week-10/day-1`

Keep the day folders **inside** the copied `week-10` folder: they find `shopbot/` and `shared/` by looking upwards.

## Every day

1. Open the file the step names and replace its TODO line with the code from the lesson.
2. Run the command the lesson shows after the step, and compare with "You should see".
3. Every command uses the **fake model** (offline, instant). Add **`--live`** to use the real model (Claude Code).
4. Stuck? Compare your file with the same file in `solutions/`.
