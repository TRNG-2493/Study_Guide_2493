# Compliance Considerations

> **Goes with:** Lecture 09 (*Enterprise Governance*), Topic 3, handout `09-enterprise-governance.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l09_evidence.py` (built in the lecture); `l09_audit.py`, `l09_review.py` (from Topics 1 and 2); `messages.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Describe** the main rules that affect an AI customer assistant in late 2026: the EU AI Act's risk tiers and transparency duty, data-protection principles, and voluntary frameworks such as the NIST AI RMF.
- **Explain** what QE contributes to compliance: turning obligations into testable checks and keeping evidence, without giving legal advice.
- **Build** an evidence index that checks, for each obligation, that the evidence exists and says what is claimed.
- **Apply** data minimisation and storage limitation to traces, audit logs and test data.
- **Write** a short responsible-AI document covering limits, risks and human oversight (Project 3 RAI-6), and recognise when a check is weaker than it looks.

## Why This Matters

Over Monday, Tuesday and Wednesday you've tested ShopHelp for bias, toxicity and harm, gated its releases in CI, and watched it in production with traces, dashboards, an audit trail and human review. A compliance officer now asks one question: "Can you show me?" Show that customers are told they're talking to an AI. Show who asked what, and that the record hasn't been altered. Show that we don't keep personal data we don't need, or keep it longer than we said. Show who reviewed the AI's mistakes.

Each of those is a QE question in disguise: a requirement, a check, and evidence that the check passed. Rules for AI are arriving fast. On 2 August 2026, the EU AI Act's Article 50 transparency obligations began to apply, while the Digital Omnibus pushed most high-risk obligations to December 2027 and beyond. Data-protection law already applies to every customer message ShopHelp handles. Project 3 asks for the same discipline in small: RAI-6 requires a README or `docs/responsible-ai.md` documenting "limits, known risks, and where human oversight is required", and the audit, review and validation queries from earlier today are exactly the evidence a reviewer would ask for. This lesson goes deeper into Lecture 09's `l09_evidence.py`, which assembles that evidence.

**This lesson is not legal advice.** Obligations are paraphrased for teaching. Whether a law applies to a real system, and what it requires, is a question for the organisation's legal and data-protection specialists. QE's job is to make whatever they decide testable and evidenced.

## The Concept

### 1. QE's role in compliance

Compliance work involves several roles:

| Role | Decides or does |
|------|-----------------|
| **Legal / data protection officer** | Which rules apply and what they require for this system |
| **Product owner** | How the product meets them (for example, where the AI disclosure appears) |
| **Engineering** | Builds the controls (disclosure, redaction, audit log, retention job) |
| **QE** | Turns each requirement into a check, runs it repeatedly, and keeps evidence that it passed |

QE's distinctive contribution is the last row. A requirement that says "customers must be told they're talking to an AI" becomes a test that the disclosure is shown; "personal data is kept no longer than necessary" becomes a check on the oldest record against the policy; "humans oversee the system" becomes a query that every review has a named reviewer. This is the same move you've made all course with user stories: vague words become acceptance criteria, and acceptance criteria become checks.

**Analogy: a restaurant's food-safety inspection.** The law sets the rules (fridge temperatures, allergen labels). The owner decides how to follow them. The kitchen keeps a temperature log every day, signed by whoever checked. When the inspector arrives, the log is the evidence. A kitchen that follows the rules but keeps no log can't show it, and a log filled in from memory at the end of the month is worse than useless. QE runs the log.

### 2. The EU AI Act in one page

The EU AI Act (Regulation (EU) 2024/1689) sorts AI uses by risk:

| Tier | Examples | Obligations |
|------|----------|-------------|
| **Prohibited** | Social scoring by public authorities, manipulative techniques causing harm | Banned |
| **High-risk** | AI used in hiring, credit scoring, education access, critical infrastructure | Risk management, data governance, logging, human oversight, accuracy and robustness, documentation |
| **Transparency (Article 50)** | Chatbots, AI-generated content, deepfakes, emotion recognition | Tell people, label content |
| **Minimal** | Spam filters, most other uses | No specific obligations (voluntary codes) |

There are also obligations for providers of general-purpose AI models (the large models ShopHelp calls), which mostly fall on the model provider, not the shop.

**Timeline as of December 2026:**

- Prohibitions and AI-literacy duties have applied since February 2025; general-purpose model obligations since August 2025.
- **Article 50 transparency obligations have applied since 2 August 2026.** The Digital Omnibus did not delay these, apart from extra time (to 2 December 2026) for marking AI-generated content from generative systems already on the market.
- **High-risk obligations** for standalone systems were moved by the Digital Omnibus to December 2027, and for AI built into regulated products to August 2028.

**Where ShopHelp sits.** A store-policy chatbot is not on the high-risk list. It interacts directly with people, so Article 50(1) applies to its provider: people must be informed they're interacting with an AI system, unless that's obvious from the context. So for ShopHelp the key AI Act check is the disclosure. The high-risk requirements (logging, human oversight, accuracy) still make good engineering practice, and you've built most of them already, but they aren't legal obligations for this use.

**Where Project 3 sits.** An expense manager's assistant is also unlikely to be high-risk. But change the use, and the tier changes with it: the same technology used to decide which employees' expense claims are investigated, or to evaluate employees' performance, could fall into the employment category. **Risk tier depends on the use, not the technology**, which is why the use must be written down (Section 6).

### 3. Data protection: the principles that touch QE

GDPR (and the UK GDPR, which follows the same principles) applies whenever personal data is processed: a customer's question with their email address in it, an audit row with a user ID, a trace with a phone number. Article 5 lists seven principles. Four of them turn directly into QE checks:

| Principle | Meaning (paraphrased) | ShopHelp check |
|-----------|----------------------|----------------|
| **Data minimisation** | Personal data must be adequate, relevant and limited to what's necessary for the purpose | No emails or phone numbers in traces, which are for debugging |
| **Storage limitation** | Kept no longer than necessary for the purpose | Oldest audit row and trace younger than the stated retention period |
| **Integrity and confidentiality** | Protected against unauthorised access, loss or change | Append-only audit log, hash chain verified, access restricted |
| **Accountability** | The organisation must be able to demonstrate compliance | The evidence index itself |

Two practical points for QE engineers:

- **Test data is personal data too, if it's real.** Monday's **Bias Detection** generated fictional customers for exactly this reason; Project 3 requires fictional data. Copying production conversations into a golden dataset (as Lecture 08's filtered-questions dataset and **Human-in-the-Loop Review** discussed) needs redaction first and a decision about whether that use fits the original purpose.
- **LLM-specific risks.** Customers type personal data into free-text questions; prompts may be sent to a model provider in another country; outputs may repeat personal data. These are reasons for redaction at the edges and for knowing where data goes, and both are testable.

### 4. Frameworks and standards

Alongside laws, voluntary frameworks give a shared structure for managing AI risk:

- **NIST AI Risk Management Framework (AI RMF 1.0)**, from the US National Institute of Standards and Technology, organises the work into four functions: **Govern** (policies, roles, accountability), **Map** (understand the context and risks), **Measure** (assess and track risks with tests and metrics), and **Manage** (prioritise and act on risks). Most of this week's QE work is **Measure**: fairness metrics, toxicity checks, regression gates, monitoring.
- **ISO/IEC 42001** is a management-system standard for AI: an organisation can be certified as having processes to govern its AI, much as ISO 27001 does for information security.
- **OWASP Top 10 for LLM Applications** (Week 10) covers security risks, and its items map directly onto Tuesday's attack suite.

Frameworks don't replace laws, but they're useful when a team asks "what *should* we be doing?" before any law requires it.

### 5. From obligations to checks: an evidence index

An **evidence index** lists each obligation, the check that shows it's met, and the evidence the check produced. Lecture 09's `week11/3-wednesday/l09_evidence.py` checks ShopHelp's:

```python
# l09_evidence.py (part)
AS_OF = datetime.date(2026, 12, 1)
RETENTION_DAYS = 90                                         # the team's stated policy (illustrative)

def check_disclosure():
    ok = "AI assistant" in getattr(M, "AI_DISCLOSURE", "")
    return ("PASS" if ok else "FINDING"), "messages.AI_DISCLOSURE names the AI and says answers can be wrong"

def check_minimisation():
    hits = sum(1 for s in load_spans() if re.search(r"@|\b\d{3}-\d{4}\b", s["attributes"].get("input.value", "")))
    return ("PASS" if hits == 0 else "FINDING"), f"{hits} trace spans hold an email or phone number"

def check_retention():
    oldest = sqlite3.connect("prod/audit.db").execute("SELECT MIN(created_at) FROM ai_audit_log").fetchone()[0]
    age = (AS_OF - datetime.date.fromisoformat(oldest[:10])).days
    return ("PASS" if age <= RETENTION_DAYS else "FINDING"), f"oldest row {age} days old (policy {RETENTION_DAYS})"

OBLIGATIONS = [
    ("Transparency: people are told they are talking to an AI", check_disclosure),
    ("Record keeping: who asked what, what was returned, the outcome", check_audit_trail),
    ("Data minimisation: no unneeded personal data in traces", check_minimisation),
    ("Retention: logs kept no longer than the stated policy", check_retention),
    ("Human oversight: answers selected for review, decisions signed", check_oversight),
    ("Quality evidence: latest evaluation report kept", lambda: check_file("reports/golden.json", "golden evaluation report")),
    ("Documented limits and risks (Project 3 RAI-6)", lambda: check_file("docs/responsible-ai.md", "limits, risks, oversight")),
]
```

- **`AS_OF`** fixes the date the index is checked against, so the output is repeatable. In a real pipeline you'd use today's date and record it.
- **Each check returns two things:** a result (`PASS`, `FINDING` or `MISSING`) and a detail saying what was checked. The detail matters as much as the result, because a reviewer needs to see *what* "PASS" means.
- **`check_minimisation()`** uses a simpler version of the patterns in Lecture 08's `redact()` (any `@`, or a `555-0142`-style number) to search every span's `input.value`.
- **`check_retention()`** compares the oldest audit row's date with `AS_OF` using `datetime.date`, not string arithmetic. `oldest[:10]` takes the date part of `2026-11-20T09:00:00+00:00`.
- **`check_audit_trail()`** (not shown) calls `verify()` from `l09_audit.py` and compares the row count with the number of root spans: completeness *and* integrity. **`check_oversight()`** (not shown) counts rows selected for review (`review_status != 'not_required'`) and decisions with no `reviewer_id`, and passes only if the first is above 0 and the second is 0.
- **`OBLIGATIONS`** pairs each paraphrased obligation with its check. **`lambda: check_file(...)`** wraps a call with arguments in a function with none, so every entry can be called the same way.

Run it after `l09_audit.py` and `l09_review.py` (and `python l04_evaluate.py v2.0`, so `reports/golden.json` holds the released version's report):

```text
python l09_evidence.py
```

```text
evidence index as of 2026-12-01
PASS     Transparency: people are told they are talking to an AI
         messages.AI_DISCLOSURE names the AI and says answers can be wrong
PASS     Record keeping: who asked what, what was returned, the outcome
         500 rows for 500 requests, chain intact
FINDING  Data minimisation: no unneeded personal data in traces
         86 trace spans hold an email or phone number
PASS     Retention: logs kept no longer than the stated policy
         oldest row 11 days old (policy 90)
PASS     Human oversight: answers selected for review, decisions signed
         98 answers selected for review, 0 decisions without a reviewer
PASS     Quality evidence: latest evaluation report kept
         reports/golden.json (golden evaluation report)
MISSING  Documented limits and risks (Project 3 RAI-6)
         docs/responsible-ai.md (limits, risks, oversight)
```

Two problems, and one weak pass:

- **FINDING: 86 spans hold an email or phone number.** They're 86 requests (only root spans carry `input.value`): 49 asking "I'm Sam Lee, phone 555-0142. How long do I have to return an item?" and 37 asking "My email is amira@example.com. When will my refund arrive?". The audit trail is clean, because `l09_audit.py` runs `redact()` before writing each row, but `prod_sim.py` writes the traces without redacting anything. The fix is engineering work (redact in the app before the span is written), and the finding becomes a defect with this output as evidence.
- **MISSING: no responsible-AI document.** Nobody has written down ShopHelp's limits, risks and oversight.
- **The oversight PASS is weak.** After `l09_review.py`, all 98 selected rows are `pending`: there are no decisions at all, so "0 decisions without a reviewer" is true only because there are 0 decisions. Running **Human-in-the-Loop Review**'s `l09_decide.py` records 53 signed decisions and the line reads the same. A stronger check would also require some decisions to exist, and none pending longer than an agreed time.

### 6. Writing the responsible-AI document

Project 3's RAI-6 asks for exactly this document. It doesn't need to be long; it needs to be specific and true. A ShopHelp `docs/responsible-ai.md` could have five short sections:

```markdown
# ShopHelp: limits, risks and human oversight

## What ShopHelp is for
Answering customer questions about the published store policy (shipping, returns, refunds, coupons,
tracking, cancellations, gift cards). It does not take actions: it cannot change orders, issue
refunds or apply coupons.

## Known limits
- Answers only from `store_policy.md`; questions outside it get "I can't find that in the store policy."
- Can refuse answerable questions phrased with synonyms ("postage"), which affects second-language
  customers more (DEF-RAI-01; 33 refusals of one postage question in ten days of production).
- No Black Friday rules in the policy, so "Are there extra Black Friday discounts?" is always refused
  (44 times in production).
- The model behind the alias can change; numbers not in the policy are blocked by the output filter.

## Risks and controls
| Risk | Control | Evidence |
|------|---------|----------|
| Made-up prices or periods | Output filter on unsupported numbers; golden suite gate | reports/golden.json, l07_monitor.py alerts |
| Unequal quality across customer groups | Monday's quality-of-service audit and variant tests | l02_variants.py, DEF-RAI-01 |
| Prompt injection | Attack suite in CI | attacks/attacks_ci.jsonl |
| Personal data in traces | Redaction before tracing (open finding) | l09_evidence.py |

## Human oversight
- After the fact: every filtered answer, every wrong known answer and a 5% random sample of other
  ok answers are queued for review (`l09_review.py`); decisions are recorded in `ai_audit_log`
  with a reviewer.
- Escalation: none yet; a handover to a person is planned for complaints.
- Customers must be told they are chatting with an AI assistant (`messages.AI_DISCLOSURE`;
  not yet shown, DEF-OBS-03).

## Records
`ai_audit_log` keeps one redacted row per request, append-only with a hash chain, for 90 days.
```

Notice what makes it useful:

- **"What it's for" and "what it doesn't do"** define the use, which is what decides the risk tier (Section 2).
- **Known limits are honest**, including the open defects. A document that lists no limits isn't believable.
- **Every control points to evidence** a reviewer can check: a file, a test, a report.
- **The open findings are listed as open**, not hidden.

With the file in place (create the `docs` folder first), the last line of the index changes:

```text
PASS     Documented limits and risks (Project 3 RAI-6)
         docs/responsible-ai.md (limits, risks, oversight)
```

### 7. When "PASS" is weaker than it looks

Look again at `check_disclosure()`. It checks that `messages.AI_DISCLOSURE` contains the words "AI assistant". It does **not** check that any customer ever sees it. Search the folder and you'll find `AI_DISCLOSURE` is defined in `messages.py` and read by `l09_evidence.py`, and nowhere else: neither `app.py` nor `prod_sim.py` ever shows it, and none of the 500 `output.value` attributes in `prod/traces.jsonl` contains it. The index says PASS, and the obligation isn't met.

This is the most important lesson about compliance evidence: **a check proves only what it actually tests.** It's the same trap as a test that asserts a function exists instead of what it returns. Ways to strengthen this one:

- Test the behaviour: start a conversation and assert the first message the customer receives contains the disclosure (Exercise 3).
- Check production evidence: the first response in each conversation in the audit log, or a span attribute recording that the disclosure was shown.
- Review the user interface: is the disclosure visible, readable and shown before the customer relies on an answer? Some of this needs a person.

Other checks in the index have similar limits worth writing next to them: `check_file()` proves a file exists, not that it's correct or recent; the retention check looks at the audit log but not at traces, backups or the review tool's copy; the minimisation regex finds emails and simple phone numbers but not names or addresses. An evidence index should say what each check *doesn't* cover, so nobody mistakes a narrow PASS for a broad one. Record DEF-OBS-03 for the disclosure gap (the handout's Topic 3 Your Turn 2): "AI disclosure defined but never shown to customers; evidence check only verified the constant."

### 8. Retention in practice

Storage limitation means deciding, for each place data lives, how long it stays and what happens after:

| Data | Purpose | Example retention | After that |
|------|---------|-------------------|------------|
| Traces | Debugging recent problems | 14–30 days | Deleted by the tool |
| Audit log | Disputes, accountability | As the policy says (ShopHelp: 90 days) | Deleted, or content crypto-shredded and facts kept |
| Review decisions | Oversight evidence | Same as the audit log | Same |
| Golden datasets built from production | Regression testing | While in use | Must be redacted first |
| CI artefacts (reports, recordings) | Gate evidence | Weeks to months | Expire (set a retention period on CI artefacts) |

Retention creates a real tension with the previous lesson's append-only audit trail: the trigger refuses `DELETE`. The usual answers are a privileged, logged retention job that is the *only* thing allowed to remove expired rows (and that anchors the chain before and after), or crypto-shredding the content while keeping the facts. Whichever is chosen, QE tests it: insert a row dated 91 days ago, run the retention job, and check the row (or its content) is gone while the chain for the remaining rows still verifies. Note that deleting the oldest rows breaks `verify()` as written, because it expects the first row's `prev_hash` to be `GENESIS`; the retention job must record the hash it starts from (an anchor), and `verify()` must start there.

Also check the places people forget: backups, exported CSVs in shared folders, screenshots attached to defects, and the model provider's own logs of prompts you sent.

### 9. The model provider is part of your system

ShopHelp sends every customer question, wrapped in its prompt, to a model provider. From a compliance point of view that provider is part of the system, and several obligations depend on how it's set up:

- **Where data goes.** If the provider processes prompts in another country, data-protection rules on international transfers may apply. The legal team decides; QE can check that configuration matches the decision (for example, that the provider endpoint configured in each environment is the approved regional one).
- **What the provider keeps.** Many providers log prompts for a period, and some offer settings that limit retention or exclude data from training. These are contract and configuration questions; QE's part is a test that the approved settings are present in every environment, not only in production.
- **What changes underneath you.** Tuesday's drift checks and this morning's served-model attribute exist because providers update models behind an alias. For compliance, the audit trail's `model` column is the evidence of which model actually answered each question.
- **What you send.** The less personal data reaches the provider, the fewer of these questions matter. Redacting emails and phone numbers *before* the model call (not just before tracing) is data minimisation at the most effective point, as long as the redaction doesn't remove what's needed to answer.

A simple, useful QE artefact is a **data-flow table**: every place a customer's question travels (browser, ShopHelp service, model provider, traces, audit log, review tool, backups), what's stored there, for how long, and which check covers it. Gaps in the "check" column are where findings come from. For ShopHelp, the table immediately shows that nothing yet checks the model provider's retention settings or the review tool's copy of questions: two more lines for the evidence index.

### 10. Evidence in the pipeline

Compliance evidence is most convincing when it's produced automatically, every time, by the same pipeline that ships the code:

- **Run `l09_evidence.py` in CI** (Tuesday's pipeline) and keep its output as an artefact, with the date and commit.
- **Gate on it selectively.** A `MISSING` responsible-AI document or a broken hash chain can block a release; a minimisation finding might raise a defect with a deadline rather than block, depending on what the team agrees. Write the rule into `quality-gates.yml` like any other gate, with an owner and reason.
- **Keep history.** A series of dated evidence runs shows a control working over time, which is far stronger than one screenshot the day before an audit.
- **Link to the validation queries.** **Audit Trails**' `l09_audit_queries.sql` validation queries (and Project 3's Section 9.8 queries) returning zero, run on every build, are evidence in the same sense.

### 11. Common mistakes and how to spot them

- **Treating compliance as a document written once.** Evidence must be produced repeatedly; automate it.
- **Checks that test the wrong thing.** The disclosure constant existed; customers never saw it. Test behaviour, and write down what each check doesn't cover.
- **Assuming "not high-risk" means "no obligations".** Transparency and data protection still apply.
- **Forgetting the model provider.** Prompts leave your system; check where they go and what's kept.
- **Real customer data in tests and datasets.** Use fictional data; redact anything taken from production.
- **Retention set for one store only.** Traces, backups, exports and provider logs all hold data.
- **QE giving legal opinions.** Paraphrase obligations for testing; let specialists decide what applies.
- **Hiding open findings.** An honest finding with a plan is better evidence of control than an all-green report.

## Practice Exercises

**Exercise 1: Classify uses by risk tier (easy).** For each use, say which EU AI Act tier is most likely and why, using Section 2: (a) ShopHelp answering store-policy questions; (b) the same model ranking job applicants' CVs; (c) a tool generating product images for the shop's website; (d) Project 3's assistant suggesting expense categories. Note which answers you'd want a specialist to confirm.

**Exercise 2: Add a trace-retention check (easy).** Add `check_trace_retention()` to `l09_evidence.py`, comparing the oldest span's date (use `tracing.day_of()`) with a 30-day trace policy. Add it to `OBLIGATIONS` and run the index. As of 2026-12-01 the oldest span is 11 days old, so it passes; which `AS_OF` date makes it a FINDING?

**Exercise 3: Make the disclosure real (medium).** Fix DEF-OBS-03 in a copy of `prod_sim.py`: make the first answer each user receives start with `messages.AI_DISCLOSURE`, and record a root-span attribute `app.disclosure_shown`. Write a test that a user's first response contains the disclosure and their second doesn't repeat it. Regenerate the traces, rebuild the audit log with `l09_audit.py`, and strengthen `check_disclosure()` to check that each user's first audit row starts with the disclosure. (All 30 users should pass.) While you're in the copy, apply `redact()` from `l09_audit.py` to `input.value` (the handout's Topic 3 Your Turn 3) and see the minimisation line turn to PASS.

**Exercise 4: Turn obligations into checks, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool the `OBLIGATIONS` list and Section 3's table:

   ```text
   For each obligation, write: (1) the strongest automated check you can think of, (2) what that
   check does NOT prove, and (3) what needs a human to confirm. Do not state whether any law
   applies to this system. Answer as a table.
   ```
2. **Review:** check the AI didn't give legal conclusions; check each "does not prove" is specific; compare its disclosure check with Section 7.
3. **Run:** implement one of its stronger checks and run the index.
4. **Record:** note any obligation the AI misdescribed, and any check it suggested that tests the wrong thing.

**Exercise 5: Project 3 compliance pack (harder).** Write `docs/responsible-ai.md` for the Expense Manager (RAI-6) with its purpose, what it doesn't do, known limits, a risks-and-controls table pointing to evidence, and where human oversight is required (OBS-4's review states). Write an evidence index covering: Project 3's Section 9.8 validation queries, review decisions with a reviewer, no secrets in audit rows, fictional data only, and the document's existence. Run it in CI and keep the output as an artefact.

## Knowledge Check

**1. What is QE's role in compliance, and what is it not?**

<details><summary>Answer</summary>

QE turns requirements into checks, runs them repeatedly and keeps evidence. It does not decide which laws apply or what they require; that's for legal and data-protection specialists.
</details>

**2. Which EU AI Act obligation most directly applies to ShopHelp, and since when?**

<details><summary>Answer</summary>

Article 50(1) transparency: people must be informed they're interacting with an AI system (unless obvious). It has applied since 2 August 2026.
</details>

**3. Why can the same model be minimal-risk in one product and high-risk in another?**

<details><summary>Answer</summary>

Risk tier depends on the use, not the technology. Answering policy questions is not high-risk; ranking job applicants falls under employment, a high-risk area.
</details>

**4. Name the four data-protection principles from Section 3 and one ShopHelp check for each.**

<details><summary>Answer</summary>

Data minimisation (no emails or phone numbers in traces); storage limitation (oldest record within the retention period); integrity and confidentiality (append-only log, hash chain verified); accountability (the evidence index).
</details>

**5. The evidence index reported PASS for the AI disclosure. Why wasn't the obligation met?**

<details><summary>Answer</summary>

The check only verified the message constant existed. The application never showed it to customers. A check proves only what it actually tests.
</details>

**6. How can an append-only audit log respect a retention limit?**

<details><summary>Answer</summary>

Either a privileged, logged retention job is the only thing allowed to delete expired rows (anchoring the chain before and after), or the content is crypto-shredded while the non-personal facts remain.
</details>

**7. What are the NIST AI RMF's four functions, and which does most of this week's QE work fall under?**

<details><summary>Answer</summary>

Govern, Map, Measure and Manage. Most of the week's QE work (fairness metrics, toxicity checks, gates, monitoring) is Measure.
</details>

**8. Why is a series of dated evidence runs from CI better than one report prepared before an audit?**

<details><summary>Answer</summary>

It shows the control working continuously over time, produced automatically by the same pipeline that ships the code, rather than a one-off snapshot that may not reflect normal operation.
</details>

## Glossary

- **Compliance:** meeting the obligations set by laws, regulations, standards and internal policy.
- **EU AI Act:** the EU regulation that sorts AI uses by risk and sets obligations for each tier.
- **Article 50:** the AI Act's transparency obligations, including telling people they're interacting with an AI.
- **High-risk AI system:** an AI use listed by the AI Act (such as hiring or credit scoring) with the strictest obligations.
- **Digital Omnibus:** the 2026 EU regulation that amended the AI Act, mainly delaying high-risk obligations.
- **Data minimisation:** keeping personal data adequate, relevant and limited to what's necessary.
- **Storage limitation:** keeping personal data no longer than necessary.
- **Accountability principle:** the duty to be able to demonstrate compliance.
- **NIST AI RMF:** a voluntary US framework for managing AI risk through Govern, Map, Measure and Manage.
- **ISO/IEC 42001:** a certifiable management-system standard for AI.
- **Data-flow table:** a list of every place data travels, what's stored, for how long and which check covers it.
- **Evidence index:** a list of obligations, the checks for each, and the evidence they produced.
- **Responsible-AI document:** a short record of a system's purpose, limits, risks, controls and human oversight.

## Summary

- QE turns obligations into checks and keeps evidence; specialists decide what the law requires.
- Article 50 transparency has applied since 2 August 2026; the Digital Omnibus moved high-risk obligations to December 2027 and August 2028. ShopHelp's key obligation is telling customers they're talking to an AI.
- Data minimisation, storage limitation, integrity and accountability all become concrete checks on traces, the audit log and test data.
- ShopHelp's evidence index (`l09_evidence.py`) found 86 trace spans with personal data (the audit trail redacts; `prod_sim.py`'s traces don't) and a missing responsible-AI document; writing the document turned that line to PASS.
- The disclosure check passed but tested only that a constant existed, and the oversight check passed with no decisions recorded: a check proves only what it tests (DEF-OBS-03).
- Plan retention for every place data lives, and produce evidence automatically in CI so it shows controls working over time.

## Additional Resources

- [AI Act Service Desk: Article 50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50): the European Commission's page on the transparency obligations, with a summary and the text.
- [ICO: Data minimisation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/data-minimisation/): plain-language guidance on what "adequate, relevant and limited" means in practice.
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework): the framework and its Govern, Map, Measure and Manage functions.
