# Syllabus & Sequence Tracker

This file is the **source of truth for delivery order**. Before writing or teaching a topic, check here:

1. **What learners already know.** Everything in earlier rows.
2. **What must not be taught yet.** Everything in later rows, plus the guardrails at the bottom.

**Status legend**

| Status | Meaning |
|---|---|
| ✅ Authored | Lesson file exists in this repo |
| 📘 Prerequisite | Delivered earlier in the program; assumed knowledge, no file here |
| 🔜 Planned | Future content; do not pre-teach |
| — | Non-technical day (review, feedback); no lesson file |

---

## Full program sequence

| Week | Theme | Mon | Tue | Wed | Thu | Fri | Status |
|---|---|---|---|---|---|---|---|
| 1 | Python & Git Foundations | Python Fundamentals | Control Flow & Git | Python Data Structures | Functions & Reusable Programming | Object-Oriented Programming | 📘 |
| 2 | Advanced Python, Git & SQL | Modules & Environment Mgmt | Exceptions & File Processing (CSV/JSON/XML) | Debugging & Testing Foundations | SQL Fundamentals | SQL Joins & Data Validation | 📘 |
| 3 | Quality Engineering Foundations | SDLC, STLC & Agile | Test Management & Defect Lifecycle (Jira) | Testing Fundamentals | Test Design Techniques | Advanced Testing Concepts | 📘 |
| 4 | PyTest & Playwright Foundations | PyTest Fundamentals | PyTest Advanced (fixtures, mocking) | PyTest Framework & Reporting | Web Locators & Playwright Intro | Playwright Core Automation | 📘 |
| 5 | Advanced Web Automation | Playwright Web Interactions | Playwright Advanced Interactions | Playwright Framework Design (POM) | Cypress | Cypress Advanced & Visual Testing | 📘 |
| 6 | Selenium & BDD | Selenium WebDriver | Advanced Selenium | Actions API · BDD & Cucumber | Gherkin | Advanced Cucumber | 📘 |
| 7 | API, Accessibility, MCP & CI/CD | API & Postman Fundamentals | Python API Automation | Advanced API Testing (HTTP mocking) | Accessibility & MCP Testing | CI/CD for QE (GitLab) | 📘 |
| **8** | **Generative AI & AI-Augmented QE** | [AI & GenAI Fundamentals](week-08/day-1-ai-and-generative-ai-fundamentals.md) | [Prompt Engineering for QE](week-08/day-2-prompt-engineering-for-qe.md) | [AI-Augmented QA Lifecycle](week-08/day-3-ai-augmented-qa-lifecycle.md) | [Agent Anatomy](week-08/day-4-agent-anatomy.md) | [Building a First QA Agent](week-08/day-5-building-a-first-qa-agent.md) | ✅ |
| **9** | **Agentic Quality Engineering** | [Agent Chaining](week-09/day-1-agent-chaining.md) | [Test Design & Automation Agents](week-09/day-2-test-design-and-automation-agents.md) | [API Testing Agents](week-09/day-3-api-testing-agents.md) | [Multi-Agent CI/CD](week-09/day-4-multi-agent-ci-cd.md) | Review (—) | ✅ |
| **10** | **LLM & Chatbot QE** | [LLM/Chatbot Testing Fundamentals](week-10/day-1-llm-and-chatbot-testing-fundamentals.md) | [Golden Datasets & LLM Evaluation](week-10/day-2-golden-datasets-and-llm-evaluation.md) | [RAG & Evaluation Frameworks](week-10/day-3-rag-and-evaluation-frameworks.md) | [Multi-Turn & Performance Testing](week-10/day-4-multi-turn-and-performance-testing.md) | [LLM Security](week-10/day-5-llm-security.md) | ✅ |
| **11** | **Responsible AI, Observability & Capstone** | [Responsible AI Testing](week-11/day-1-responsible-ai-testing.md) | [AI CI/CD & Quality Gates](week-11/day-2-ai-ci-cd-and-quality-gates.md) | [AI Observability & Enterprise QE](week-11/day-3-ai-observability-and-enterprise-qe.md) | Project 3 (—) | Feedback Form (—) | ✅ |

---

## Coverage map: Weeks 8–11

Each curriculum bullet maps to a numbered section in its lesson file. Use this to confirm complete coverage when reviewing or editing.

### Week 8 — Generative AI & AI-Augmented Quality Engineering

Running example: the **test case designer agent**. Students build it on Day 5 from the [starter](week-08/starter/day-5/qa-agent/); the solution is [`examples/week-08/qa-agent/`](examples/week-08/qa-agent/).

| Day | Curriculum bullet | File § |
|---|---|---|
| Mon · AI & GenAI Fundamentals | AI, Machine Learning and Deep Learning | §1 |
| | Supervised vs. unsupervised learning | §2 |
| | Neural network fundamentals | §3 |
| | NLP fundamentals | §4 |
| | Generative AI concepts | §5 |
| | Generative AI applications within QE | §6 |
| Tue · Prompt Engineering for QE | Prompt engineering principles | §1 |
| | Specificity and context | §2 |
| | Format locking | §3 |
| | Few-shot prompting | §4 |
| | Common prompt failure modes | §5 |
| | AI-assisted test design | §6 |
| | AI-assisted coding and debugging | §7 |
| Wed · AI-Augmented QA Lifecycle | AI within the QA lifecycle | §1 |
| | AI-assisted requirements analysis | §2 |
| | AI-generated test cases | §3 |
| | AI-generated test data | §4 |
| | AI-assisted automation development | §5 |
| | Human validation of AI output | §6 |
| | Responsible use of AI in QE | §7 |
| Thu · Agent Anatomy | Agent architecture | §1 |
| | Agent instructions | §2 |
| | Prompt templates | §3 |
| | Input/output contracts | §4 |
| | JSON Schema | §5 |
| | Required fields and validation rules | §6 |
| | Sample input/output pairs | §7 |
| Fri · Building a First QA Agent | Building agent instructions | §1 |
| | Creating reusable prompt templates | §2 |
| | Implementing IO contracts | §3 |
| | Agent output validation | §4 |
| | Building validation scripts | §5 (+ pipeline in §6) |
| | Executing agents against QA requirements | §7 |
| | Agent testing and refinement | §8 |

### Week 9 — Agentic Quality Engineering

Running example: the **agent chain**. Students build it day by day in [`week-09/starter/`](week-09/starter/) (Monday to Thursday; solutions in `week-09/starter/solutions/`). From Tuesday the generated tests run against the QA Shop (`week-09/starter/shared/shop_app/`): in a browser on Tuesday, through its orders API on Wednesday, and in a GitLab pipeline (Gemini as the model) on Thursday. The older all-in-one reference, [`examples/week-09/qa-chain/`](examples/week-09/qa-chain/), is kept but no longer used by the lessons.

| Day | Curriculum bullet | File § |
|---|---|---|
| Mon · Agent Chaining | Requirement/data ingestion | §1 |
| | Sequential agent chains | §2 |
| | Conditional agent chains | §3 |
| | Passing structured output between agents | §4 |
| | Error handling | §5 |
| | Retry strategies | §6 |
| | Agent pipeline validation | §7 |
| Tue · Test Design & Automation Agents | Requirements analysis agent | §1 |
| | Requirements enhancement agent | §2 |
| | Test case design agent | §3 |
| | Test data generation agent | §4 |
| | Playwright script generation agent | §5 |
| | Mapping agent output to executable tests | §6 |
| Wed · API Testing Agents | API testing agent architecture | §1 |
| | Request generation | §2 |
| | Agent output validation | §3 |
| | Response validation | §4 |
| | Schema validation | §5 |
| | Contract testing | §6 |
| | Testing agents against mocked APIs | §7 |
| Thu · Multi-Agent CI/CD | Integrating agents into CI/CD | §1 |
| | Executing agent chains on code changes | §2 |
| | Automated Playwright execution | §3 |
| | Pipeline error handling | §4 |
| | Agent-generated reporting | §5 |
| | Consolidated validation results | §6 |
| Fri · Review | (non-technical) | — |

### Week 10 — LLM & Chatbot Quality Engineering

Running example for Weeks 10–11: **ShopBot**, the QA Shop's support chatbot. Students build and test it day by day in [`week-10/starter/`](week-10/starter/) (all five days done; solutions in `week-10/starter/solutions/`). The complete reference, also used by Week 11, is [`examples/week-10/shopbot/`](examples/week-10/shopbot/).

| Day | Curriculum bullet | File § |
|---|---|---|
| Mon · LLM/Chatbot Testing Fundamentals | LLM QE vs traditional QE | §1 |
| | Chatbot testing landscape | §2 |
| | Conversation flow mapping | §3 |
| | Intent, entity and slot testing | §4 |
| | Equivalence classes for NLU | §5 |
| | Non-deterministic test-oracle challenges | §6 |
| | Functional chatbot testing | §7 |
| Tue · Golden Datasets & LLM Evaluation | Golden dataset construction | §1 |
| | Prompt-based test design | §2 |
| | Exact assertions | §3 |
| | Semantic assertions | §4 |
| | LLM-as-Judge | §5 |
| | Faithfulness and relevance | §6 |
| | Answer correctness | §7 |
| Wed · RAG & Evaluation Frameworks | RAG testing fundamentals | §1 |
| | Hallucination taxonomy | §2 |
| | RAG evaluation metrics | §3 |
| | Promptfoo | §4 |
| | DeepEval | §5 |
| | Ragas | §6 |
| | Automated LLM evaluation reporting | §7 |
| Thu · Multi-Turn & Performance Testing | Multi-turn conversation testing | §1 |
| | Context-window limits | §2 |
| | Memory and session state | §3 |
| | Context retention | §4 |
| | Conversation drift | §5 |
| | Latency and throughput | §6 |
| | Token usage and cost | §7 |
| | LLM load testing | §8 |
| Fri · LLM Security | OWASP LLM risks | §1 |
| | Direct and indirect prompt injection | §2 |
| | Jailbreak testing | §3 |
| | Sensitive-data leakage | §4 |
| | Automated red teaming | §5 |
| | Output filtering | §6 |
| | Guardrails and guardrail validation | §7 |

### Week 11 — Responsible AI, Observability & Capstone

ShopBot continues from Week 10 Friday. Students test it day by day in [`week-11/starter/`](week-11/starter/) (all three days done; solutions in `week-11/starter/solutions/`). The older reference, [`examples/week-11/`](examples/week-11/), is no longer used by the lessons.

| Day | Curriculum bullet | File § |
|---|---|---|
| Mon · Responsible AI Testing | Bias detection | §1 |
| | Fairness metrics | §3 |
| | Demographic-variant testing | §2 |
| | Toxicity testing | §4 |
| | Harmful-content detection | §5 |
| | AI regression testing | §6 |
| | Prompt/model drift detection | §7 |
| Tue · AI CI/CD & Quality Gates | LLM tests within CI/CD | §1 |
| | Promptfoo pipeline integration | §2 |
| | DeepEval integration | §3 |
| | Automated security testing | §4 |
| | Regression strategy | §5 |
| | Quality thresholds | §6 |
| | Automated gating rules | §7 |
| Wed · AI Observability & Enterprise QE | Production LLM monitoring | §1 |
| | Observability concepts | §2 |
| | LangSmith / Arize Phoenix | §3 |
| | Monitoring dashboards | §5 |
| | Audit trails | §4 |
| | Human-in-the-loop review | §6 |
| | Compliance considerations | §7 |
| Thu · Project 3 | (project work) | — |
| Fri · Feedback Form | (non-technical) | — |

---

## Sequence guardrails

Rules that keep each lesson inside its slot. Every lesson file repeats its own guardrails in its **Builds on / Sets up / Deferred to** header lines, so `grep "Deferred to" week-*/*.md` shows them all.

| Boundary | Earlier lesson stays at… | Later lesson owns… |
|---|---|---|
| W8 Tue → W8 Thu | Format locking at the **prompt** level + `json.loads` | JSON Schema, IO contracts |
| W8 Tue/Wed → W9 Tue | A **human** prompting for test cases and data | **Agents** that do it automatically |
| W8 Thu → W8 Fri | **Designing** the agent spec | **Implementing, running, refining** it |
| W9 Mon → W9 Thu | **Chain-level** error handling and retries (Python) | **Pipeline-level** handling (GitLab jobs, exit codes) |
| W8–9 → W10 | **Structural** validation (schema, required fields, rule checks) | Semantic assertions, LLM-as-Judge, golden datasets, DeepEval/Promptfoo/Ragas |
| W8 Wed → W11 | Responsible use = **usage hygiene** | Bias, fairness, toxicity testing |
| W9 Thu → W11 | **Running** agents in CI/CD | Quality thresholds, automated gating rules |
| W8 D1 → W10 | Hallucination **named** as a failure mode | Hallucination **taxonomy**, RAG testing |
| W8–9 scope | "Agent" = instructions + template + IO contract + validation around one LLM call | Tool-calling, memory, autonomous planning are out of scope for these weeks |
| W10 Tue → W10 Wed | Faithfulness judged against a **supplied** passage | Context precision/recall against what retrieval **returned** |
| W10 Wed scope | **One golden row** (G-005) through Promptfoo, DeepEval, and Ragas | Not three separate tool tutorials |
| W10 Thu → W11 Wed | Token cost **per test run** | Production cost dashboards and alerts |
| W10 Thu → W11 Mon | **Conversation** drift (within one chat) | **Prompt/model** drift (across versions) |
| W10 Fri → W11 Mon | Guardrails **block and filter** bad content | Toxicity and harm **measured** as rates |
| W10 Fri → W11 Tue | Red team run **locally**, ShopBot only | Red team **scheduled in the pipeline** |
| W11 Mon → W11 Wed | Drift detected **offline** (re-run golden set across versions) | **Live** drift monitoring in production |
| W11 Tue scope | **Extends** the W9 Thu pipeline (same stages, `reports/` artifacts, exit codes + 4) | Not a new pipeline design |
| W10–11 models | ShopBot and hand-written judges use `call_llm`; DeepEval uses the `CallLLMJudge` adapter | Ragas LLM metrics, Promptfoo model-graded assertions and red-team generation need a provider key, and are labelled *not run* |
