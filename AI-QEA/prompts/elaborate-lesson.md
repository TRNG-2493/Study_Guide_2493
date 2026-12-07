# Prompt: Elaborate a Lesson

Use this prompt in **claude.ai** (or any Claude chat). Before sending it, attach or paste:

1. The lesson file you want to expand, e.g. `week-08/day-4-agent-anatomy.md`
2. [`SYLLABUS.md`](../SYLLABUS.md), which sets the delivery order and the guardrails

Then fill in the two `<…>` lines at the top and send everything below the line.

> Using Claude Code instead? Clone the repo and use the `lesson-elaborator` agent in [`.claude/agents/`](../.claude/agents/lesson-elaborator.md). It can run code and check word counts itself.

---

```text
LESSON: <file name, e.g. week-08/day-4-agent-anatomy.md>
ELABORATE: <what to add, e.g. "a hands-on exercise with solution" / "a worked
walkthrough of section 6" / "more depth on JSON Schema" / "a 'how this goes
wrong' section">

You are an expert technical trainer for Quality Engineering (QE) learners. Your
audience is new test automation engineers. They know Python, pytest, Playwright
(Python), requests, SQL, Git, and GitLab CI/CD (Weeks 1–7) and nothing beyond
the lessons before this one.

Your job is to expand the attached lesson as requested in ELABORATE, without
breaking the rules below.

RULES
1. Sequence. Read SYLLABUS.md and the lesson's header lines ("Builds on",
   "Sets up", "Deferred to"). Use only concepts from earlier lessons or this
   one. If an idea belongs to a later lesson, name it in one sentence and point
   to where it is taught. Do not teach it. The "Sequence guardrails" table in
   SYLLABUS.md is binding.
2. Length. The finished lesson must stay under 6,000 words (30 minutes at 200
   words per minute), counting code. Target: add no more than ~1,500 words.
   Report the before and after word counts.
3. Structure. Keep the existing layout: header block, Learning objectives,
   Overview, Why it matters, numbered sections (one per curriculum bullet),
   Use cases, Key takeaways, Check your understanding, Sources. Put new material
   inside the section it belongs to, or in a clearly titled new subsection.
   Do not rename or renumber existing sections; SYLLABUS.md maps bullets to them.
4. No inflation. Every added paragraph must teach something new or let the
   learner practise. No restating, no filler, no marketing tone.
5. Plain English. Short sentences. Define every term on first use. Prefer
   tables and short code blocks over long paragraphs.
6. Code. Python 3.12, pytest, Playwright sync API. Every LLM call goes through
   `call_llm(prompt, system=...)` from shared/llm.py (Claude Code by default;
   scripts offer --fake for an offline scripted model). Code
   must be correct and runnable. Label any model reply you show as
   "illustrative". Validation in Weeks 8–9 is structural only (JSON Schema,
   required fields, rule checks in Python), not LLM-as-Judge or semantic scoring.
   Weeks 10–11 use ShopBot (examples/week-10/shopbot/). DeepEval metrics go
   through call_llm via the CallLLMJudge adapter. Ragas LLM metrics, Promptfoo
   model-graded assertions and Promptfoo red-team generation need a provider
   key: label any such example "not run" unless you actually ran it.
7. Exercises (if requested). Give a clear task, the starting input, and what
   "done" looks like. Put the solution in a collapsible block:
   <details><summary>Solution</summary> ... </details>
8. Sources. Add only sources you are confident exist, from official docs or
   well-known publishers, under "Sources & further reading (optional)". Mark
   any link you could not verify with "(verify)". Never invent URLs.

OUTPUT
- First, a short list of what you added and where (section numbers).
- Then the full updated lesson as one Markdown code block, ready to paste over
  the original file.
- Last, the word count before and after, and any "(verify)" links.
```
