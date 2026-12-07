# AI-Enabled Test Automation Engineering: Reading Content

Learner reading material for the **AI** portion of an AI-enabled Test Automation Engineer program. Each lesson is one Markdown file per day, readable in **under 30 minutes** (200 words/minute), with learning objectives, an overview, why it matters, use cases, short examples, and optional sources.

**Current coverage:** Week 8 (Generative AI & AI-Augmented QE), Week 9 (Agentic QE), Week 10 (LLM & Chatbot QE), and Week 11 (Responsible AI, CI/CD gates, Observability). The AI portion is complete.

---

## Start here

| If you are… | Read |
|---|---|
| A **learner** | [00-setup](00-setup/README.md) first (once, about 30–45 minutes), then the lessons in order, starting from [Week 8 · Day 1](week-08/day-1-ai-and-generative-ai-fundamentals.md) |
| An **instructor / colleague** taking over | This README, then [SYLLABUS.md](SYLLABUS.md) (delivery order, coverage map, guardrails) |
| **Adding new content** | [Adding a new lesson](#adding-a-new-lesson) below and [templates/topic-template.md](templates/topic-template.md) |
| **Expanding a lesson with Claude** | claude.ai: [prompts/elaborate-lesson.md](prompts/elaborate-lesson.md) · Claude Code: the [`lesson-elaborator`](.claude/agents/lesson-elaborator.md) agent |
| **Running the examples** (class or live demo) | [Fake or live with Claude Code](#running-the-examples-fake-or-live-with-claude-code) below, then [INSTRUCTOR-GUIDE.md](INSTRUCTOR-GUIDE.md) (checklists, demo scripts per week, troubleshooting) |
| **Catching up on recent changes** | [CHANGELOG.md](CHANGELOG.md) (what changed, what was verified, what is still open) |

---

## Running the examples: fake or live with Claude Code

Every script that calls a model runs in two modes. Use both in class: the fake to see the whole pipeline in seconds, then Claude Code to see what a real model does to it.

| | `--fake` | Live (no flag) |
|---|---|---|
| Model | A scripted `fake_llm.py` in each example folder | Claude Code, called as `claude -p` by [`shared/llm.py`](shared/llm.py) |
| Needs | Python and the example's `requirements.txt` | Claude Code installed and signed in |
| Speed | Instant | A few seconds per model call |
| Output | The same every run; matches the lessons | Varies between runs: real non-determinism |
| Proves | The pipeline: prompts, parsing, validation, routing, reports | How a real model behaves inside that pipeline |

**Before class** (each student, once): follow [00-setup](00-setup/README.md). It installs Python, Git, the packages, the Playwright browser, Claude Code (signed in) and a Gemini API key, and ends with `python 00-setup/check_setup.py`, which checks all of it.

**A live demo, step by step (Week 8 Day 5 example):**

```bash
cd examples/week-08/qa-agent
python run_agent.py --fake               # 1. offline: 3 passed, 2 failed, 1 rejected
LLM_VERBOSE=1 python run_agent.py        # 2. live: one claude -p call per story, shown as it happens
                                         # 3. compare runs/<fake run>/ with runs/<live run>/
```

On Windows PowerShell, set the variable first: `$env:LLM_VERBOSE = "1"`, then `python run_agent.py`.

The same pattern works in every week: `python day1.py run --fake` (Week 9), `python run_golden.py --fake` (Weeks 10–11), and the same commands without `--fake`.

**How the live call works.** `call_llm()` runs `claude -p --output-format json --tools "" --max-turns 1` in an empty temporary folder. The prompt goes in on stdin, the agent's instructions go in as the system prompt, and the reply comes back from the JSON `result` field. With no tools, Claude Code acts as a plain model: it cannot read or change files. Failures (not installed, not signed in, timeout, usage limit) raise `LLMError`, which the Week 9 chain retries with backoff.

| Setting | Effect |
|---|---|
| `CLAUDE_MODEL=sonnet` | Pick the model for live runs: an alias such as `sonnet` or `opus`, or a full model name (default: your account's default) |
| `LLM_VERBOSE=1` | Print one line per model call (seconds, prompt and reply size) |
| `CLAUDE_TIMEOUT=180` | Seconds to wait for one reply |
| `CLAUDE_BARE=1` | For CI: sign in with `ANTHROPIC_API_KEY` instead of a personal login (the pipelines set this) |

Things to tell the class:

- **Live runs use the student's Claude Code plan.** A golden-set run with `--repeat 3` is 39 calls. Start with one story or one row.
- **Claude Code has no temperature setting**, so `temperature=0.0` is ignored in live mode. Expect different results between runs, and use that to discuss non-determinism (W8 D1, W10 D1).
- **Claude Code has no embeddings.** Semantic similarity (W10 D2) runs offline with `bag_of_words_embed`; a real embedding model needs its own provider.
- **Ragas LLM metrics and Promptfoo model-graded or red-team runs** call a provider directly with its own API key. They do not go through Claude Code.

---

## Lessons

| Week | Day | Lesson | Read time |
|---|---|---|---|
| 8 | Mon | [AI & Generative AI Fundamentals](week-08/day-1-ai-and-generative-ai-fundamentals.md) | ~11 min |
| 8 | Tue | [Prompt Engineering for QE](week-08/day-2-prompt-engineering-for-qe.md) | ~10 min |
| 8 | Wed | [AI-Augmented QA Lifecycle](week-08/day-3-ai-augmented-qa-lifecycle.md) | ~10 min |
| 8 | Thu | [Agent Anatomy](week-08/day-4-agent-anatomy.md) | ~13 min |
| 8 | Fri | [Building a First QA Agent](week-08/day-5-building-a-first-qa-agent.md) | ~16 min + build, from the [starter](week-08/starter/day-5/qa-agent/) |
| 9 | Mon | [Agent Chaining](week-09/day-1-agent-chaining.md) | ~22 min + build, from the [starter](week-09/starter/day-1/) |
| 9 | Tue | [Test Design & Automation Agents](week-09/day-2-test-design-and-automation-agents.md) | ~25 min + build, from the [starter](week-09/starter/day-2/) |
| 9 | Wed | [API Testing Agents](week-09/day-3-api-testing-agents.md) | ~21 min + build, from the [starter](week-09/starter/day-3/) |
| 9 | Thu | [Multi-Agent CI/CD](week-09/day-4-multi-agent-ci-cd.md) | ~23 min + build, from the [starter](week-09/starter/day-4/) |
| 9 | Fri | Review (non-technical, no lesson file) | — |
| 10 | Mon | [LLM & Chatbot Testing Fundamentals](week-10/day-1-llm-and-chatbot-testing-fundamentals.md) | ~20 min + build, from the [starter](week-10/starter/day-1/) |
| 10 | Tue | [Golden Datasets & LLM Evaluation](week-10/day-2-golden-datasets-and-llm-evaluation.md) | ~19 min + build, from the [starter](week-10/starter/day-2/) |
| 10 | Wed | [RAG & Evaluation Frameworks](week-10/day-3-rag-and-evaluation-frameworks.md) | ~17 min + build, from the [starter](week-10/starter/day-3/) |
| 10 | Thu | [Multi-Turn & Performance Testing](week-10/day-4-multi-turn-and-performance-testing.md) | ~17 min + build, from the [starter](week-10/starter/day-4/) |
| 10 | Fri | [LLM Security](week-10/day-5-llm-security.md) | ~19 min + build, from the [starter](week-10/starter/day-5/) |
| 11 | Mon | [Responsible AI Testing](week-11/day-1-responsible-ai-testing.md) | ~19 min + build, from the [starter](week-11/starter/day-1/) |
| 11 | Tue | [AI CI/CD & Quality Gates](week-11/day-2-ai-ci-cd-and-quality-gates.md) | ~19 min + build, from the [starter](week-11/starter/day-2/) |
| 11 | Wed | [AI Observability & Enterprise QE](week-11/day-3-ai-observability-and-enterprise-qe.md) | ~18 min + build, from the [starter](week-11/starter/day-3/) |
| 11 | Thu | Project 3 (no lesson file) | — |
| 11 | Fri | Feedback Form (non-technical, no lesson file) | — |

Read times come from `python scripts/read_time.py` (all words at 200 wpm, including visible code). Code inside collapsible blocks is what students paste into starter files, so it is reported separately and does not count towards read time.

---

## How the content flows

```mermaid
flowchart LR
    subgraph W8[Week 8: use AI as a tester]
        D1[AI & GenAI<br/>Fundamentals] --> D2[Prompt<br/>Engineering] --> D3[AI-Augmented<br/>QA Lifecycle] --> D4[Agent<br/>Anatomy] --> D5[First<br/>QA Agent]
    end
    subgraph W9[Week 9: automate with agents]
        E1[Agent<br/>Chaining] --> E2[Test Design &<br/>Automation Agents] --> E3[API Testing<br/>Agents] --> E4[Multi-Agent<br/>CI/CD]
    end
    subgraph W10[Week 10: test LLM apps]
        F1[LLM & Chatbot<br/>Fundamentals] --> F2[Golden Datasets<br/>& Evaluation] --> F3[RAG &<br/>Frameworks] --> F4[Multi-Turn &<br/>Performance] --> F5[LLM<br/>Security]
    end
    subgraph W11[Week 11: ship and run responsibly]
        G1[Responsible AI<br/>Testing] --> G2[AI CI/CD &<br/>Quality Gates] --> G3[Observability &<br/>Enterprise QE]
    end
    D5 --> E1
    E4 --> F1
    F5 --> G1
```

- **Week 8** goes from concepts → prompting by hand → using AI across the STLC → designing an agent → building one.
- **Week 9** connects agents into chains, builds a family of QA agents (UI + API), and runs them in GitLab CI/CD.
- **Week 10** switches from *using* LLMs to *testing* an LLM application: functional chatbot tests, golden datasets and judges, RAG metrics with Promptfoo/DeepEval/Ragas, multi-turn and load tests, then security.
- **Week 11** covers fairness, toxicity, regression and drift, then gates the evaluations in the Week 9 pipeline and monitors the bot in production.
- Two running examples keep each lesson extending code the learner has already seen: a **test case designer agent** (W8 D4 → W9 D4) in [`examples/week-08/qa-agent/`](examples/week-08/qa-agent/), grown into a chain of agents in [`examples/week-09/qa-chain/`](examples/week-09/qa-chain/), and **ShopBot**, a small RAG customer-support bot (W10 D1 → W11 D3) in [`examples/week-10/shopbot/`](examples/week-10/shopbot/).

---

## Repository map

```text
.
├── README.md                 ← you are here
├── 00-setup/                 ← one-time machine setup (Windows first) + check_setup.py
├── INSTRUCTOR-GUIDE.md       ← running the examples in class: fake vs live, demo scripts, troubleshooting
├── CHANGELOG.md              ← what changed, what was verified, what is still open
├── SYLLABUS.md               ← delivery order, coverage map, sequence guardrails
├── week-08/                  ← one file per technical day: day-<n>-<slug>.md
│   └── starter/day-5/qa-agent/  ← W8 D5 starting point: provided files + TODO files students write
├── week-09/
│   └── starter/              ← Week 9 working folder (see its README)
│       ├── shared/           ← provided every day: llm.py, agent_base.py, fake_llm.py, shop_app/ (QA Shop, 4 planted bugs)
│       ├── day-1/            ← Monday: provided files + TODO files students write
│       └── solutions/day-1/  ← Monday, finished (the starter is generated from it)
├── week-10/
├── week-11/
├── examples/
│   ├── week-08/qa-agent/     ← the W8 D4–D5 test case designer agent: the finished solution of the starter
│   ├── week-09/qa-chain/     ← the W9 agent chain: five agents, API executor, run_chain.py,
│   │                            consolidate.py, the D4 GitLab pipeline, offline fake_llm
│   ├── week-10/shopbot/      ← ShopBot: the chatbot under test in W10–11, its tests,
│   │                            golden set, Promptfoo/DeepEval/Ragas/Locust files
│   └── week-11/              ← the older all-in-one W11 reference (no longer used by the lessons)
├── shared/
│   ├── llm.py                ← call_llm() (Claude Code by default) and embed(), used by all examples
│   └── test_llm.py           ← offline tests for the Claude Code wiring (python -m pytest shared)
├── templates/
│   └── topic-template.md     ← skeleton for new lessons
├── prompts/
│   └── elaborate-lesson.md   ← paste-in prompt to expand a lesson in claude.ai
├── .claude/agents/
│   └── lesson-elaborator.md  ← same job as a Claude Code agent (runs code + checks)
└── scripts/
    ├── check_llm.py          ← one live call: is Claude Code installed and signed in?
    ├── check_lesson_code.py  ← a build-along lesson's code blocks == its solution folder
    ├── check_starter.py      ← a starter's provided files == the solution; its TODO files exist there
    ├── make_starter.py       ← builds a starter from its solution (TODO files from check_progress.py's STEPS)
    └── read_time.py          ← word count / read-time check (30-min cap)
```

**Naming:** `week-NN/day-N-<topic-slug>.md`. Zero-padded weeks keep folders in delivery order (`week-08` … `week-11`).

---

## Anatomy of a lesson file

Every lesson uses the same structure (see [the template](templates/topic-template.md)):

1. **Header block**: module, plus **Builds on**, **Sets up**, and **Deferred to** lines that pin the lesson in the sequence.
2. **Learning objectives**: measurable, one per curriculum bullet.
3. **Overview** and **Why it matters**.
4. **Numbered sections, one per curriculum bullet**, each with a concept, a short example, and tips. [SYLLABUS.md](SYLLABUS.md) maps every bullet to its section number.
5. **Use cases**, **Key takeaways**, and **Check your understanding** questions.
6. **Sources & further reading (optional)**: every link was opened and checked when added.

---

## Conventions

- **Stack:** Python 3.12, pytest, Playwright for Python, `requests`, GitLab CI/CD. These are the tools learners used in Weeks 1–7. Packages introduced in Weeks 8–9: `jsonschema`, `responses` (pinned in each example's `requirements.txt`). Weeks 10–11 add DeepEval, Ragas, Promptfoo (Node.js CLI), Locust, LangSmith, and Arize Phoenix, with exact versions pinned in [`examples/week-10/shopbot/requirements.txt`](examples/week-10/shopbot/requirements.txt).
- **LLM calls are provider-neutral.** Every example calls `call_llm(prompt, system=...)` (and `embed(text)` for semantic checks) from [`shared/llm.py`](shared/llm.py). By default it runs Claude Code (see [above](#running-the-examples-fake-or-live-with-claude-code)); to use another provider (Anthropic API, OpenAI, Azure, Gemini, local), replace the body of `call_llm`. Agents and ShopBot take the LLM function as a parameter so tests can pass a fake. DeepEval metrics use the same `call_llm` through a small adapter (`CallLLMJudge`). **Exceptions:** Ragas LLM-based metrics, Promptfoo model-graded assertions, and Promptfoo red-team generation call a provider directly and need that provider's key.
- **What "verified" means.** Deterministic code (validators, parsers, chains, mocked API tests, ShopBot and its tests with a fake model, evaluation scripts, metrics) was executed, and CI YAML was parsed, before publishing. Each example folder has a README that lists what was run and what was not. Anything that needs a real model, a provider key, an account, or a GitLab runner is labelled **not run** in the lesson. Model replies shown in lessons are marked *illustrative*. A fake model proves the test plumbing, not model quality.
- **Plain English.** Short sentences, terms defined on first use, tables over long paragraphs.
- **No over-inflation.** If a concept belongs to a later week, the lesson names it and points forward; it does not teach it early.

---

## Adding a new lesson

1. Find the day in [SYLLABUS.md](SYLLABUS.md). Read the rows before it (what learners know) and the **Sequence guardrails** (what not to teach yet).
2. Copy [templates/topic-template.md](templates/topic-template.md) to `week-NN/day-N-<slug>.md`.
3. Write one numbered section per curriculum bullet. Add the bullet → section rows to the coverage map in `SYLLABUS.md`.
4. Run and check every code block. Open every source link before adding it.
5. Run `python scripts/read_time.py --check` (fails if any lesson is over 30 minutes).
6. Update the status column in `SYLLABUS.md` and the lessons table above.

---

## Status

| Week | Status |
|---|---|
| 1–7 | Prerequisite (delivered elsewhere) |
| 8–9 | ✅ Authored |
| 10–11 | ✅ Authored |
