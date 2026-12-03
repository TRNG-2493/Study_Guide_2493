# Executing Agents against QA Requirements

> **Goes with:** Lecture 10, *Run and Improve the Agent*, Topic 3 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Run** the agent end to end on a new story, from story file to decision.
- **Explain** why a new story needs no new code.
- **Tell apart** reasonable test data from an invented rule or value.
- **Decide** the action and owner for each result, and record it.
- **Explain** what "accept" does and doesn't mean for the tester who receives it.

## Why This Matters

So far the agent has only seen the three stories it was built around. Every rule and example was written with US-205, US-311 and US-312 in mind. The real question for any tool is how it does on work it **hasn't** seen: the next story in the backlog.

Running the agent isn't the end of the job, either. A results table with nobody acting on it changes nothing. **Executing** the agent means the whole journey: story in, reply checked by both layers, and a decision with a name next to it.

## The Concept

### 1. The end-to-end run

| Step | Where | What |
|---|---|---|
| 1 | 📝 Editor | Add `stories/US-313.json` |
| 2 | 💻 Terminal | `python run_agent.py v1`: US-313 shows WAITING |
| 3 | 🤖 AI tool | Paste `prompts/v1/US-313.txt` into a **new chat**; save the whole reply as `replies/v1/US-313.txt` |
| 4 | 💻 Terminal | `python run_agent.py v1` again: US-313 shows PASS or FAIL |
| 5 | ✍️ Paper | H1–H4, then triage; add a row to `review_v1.md` |

**Analogy: a new patient at a clinic.** Registration (the story file), the nurse's standard checks (the script), the doctor's examination (the human review), and a decision with a name on it: go home, see a specialist, or come back. Nobody leaves without that decision.

### 2. The new story

```json
{
  "story_id": "US-313",
  "title": "Track an order",
  "acceptance_criteria": [
    {"id": "AC1", "text": "Guests can track an order by entering its order number."},
    {"id": "AC2", "text": "An unknown order number shows \"Order not found\"."}
  ],
  "max_cases": 3
}
```

It's different from the first three: no numeric limit, but a message to copy exactly. A good test of whether the agent follows the rules, or just remembers the examples.

### 3. New stories need no new code

Adding a JSON file to `stories/` is all it takes. `glob` finds it, `build_prompts` builds its prompt, the runner marks it WAITING:

```text
| US-313 | WAITING | paste prompts/v1/US-313.txt into your AI tool, save the reply as replies/v1/US-313.txt |
```

After you save the reply:

```text
| US-313 | PASS | - |
```

This is the payoff of Lecture 09. The agent is a set of files and three short scripts; growing the backlog means adding data, not changing code.

### 4. Always a new chat

The prompt holds the whole agent: instructions, examples and story. An old chat also holds every previous story and reply. Paste US-313 into the chat where you ran US-205, and the AI may mix them up: borrow a maximum, reuse a test case, or answer US-205 again. A new chat per story makes every run independent, the same way each automated test should start from a clean state.

### 5. Reviewing the US-313 reply

The handout's sample reply passes the script. The human checklist:

| Check | Result | Why |
|---|---|---|
| H1 | ✓ | Nothing invented |
| H2 | ✓ | No numeric limit in this story |
| H3 | ✓ | `"Order not found"` copied exactly |
| H4 | ✓ | Nothing unmeasurable; `ok` is right |

Decision: **✅ Accept: send to the tester.**

### 6. Test data versus invented rules

TC-313-01 says "Enter a valid order number"; TC-313-02 enters `00000000`. Is that H1 ✗? No, and the difference matters:

- **Test data** is a value chosen to **exercise** a rule. `00000000` is just an example of "an unknown order number". Any unknown number would do; the story's rule is unchanged.
- **An invented rule or value** changes **what the system must do**. "Order numbers are 8 digits", "tracking appears within 2 seconds" or "lowercase codes are accepted" add requirements nobody agreed.

Ask: *if the developer read this test, would they have to build something the story doesn't ask for?* If yes, it's invented. Watch your own AI's reply for invented order-number formats, time limits, or a sign-in step the story doesn't mention ("Guests can track…").

### 7. Every result gets an action and an owner

The triage table from Topic 1 applies to every new story:

| Result | Action | Owner |
|---|---|---|
| PASS + human OK | Accept: test cases go to the tester | Tester |
| FAIL, or PASS + human problem | Fix the instructions, or rerun | You (agent maintainer) |
| PASS + `needs_clarification` | Send the questions to the BA | Tester → BA |

Add US-313 as a row in `review_v1.md`. The story now leaves a full trail: a story file, a prompt, a reply, a row in `results_v1.md` and a row in `review_v1.md`. Anyone can see what the agent produced, what the checks said, and who decided what.

### 8. What "accept" means

"Accept" means the test cases are good enough to **hand to a tester**, not that they're finished or complete. The tester still reviews them, may add cases the agent didn't think of (an order number with spaces? a guest who mistypes one digit?), and runs them. The agent is a fast first draft with honest questions; the tester is still responsible for the testing.

Would you trust the agent's test cases without reading them? After this week, the honest answer is no, and the evidence is in your own `review_v1.md`.

**An illustrative scenario** (invented for this course): a team ran their test-design agent over sixty stories on a Friday afternoon and forwarded every PASS straight to the test team. On Monday, a tester found test cases expecting a "Track order" button the design didn't have: the agent had invented it from the story's title. The runner had done its job. Nobody had done triage.

### 9. Common mistakes and how to spot them

- **US-313 not in the results.** The file isn't in `stories/` or doesn't end in `.json`.
- **An answer about US-205.** You pasted into an old chat. Use a new chat per story.
- **`KeyError: 'max_cases'`.** The story file has no `max_cases`.
- **Flagging test data as invented.** Ask whether the developer would have to build something new.
- **No row in `review_v1.md`.** The run happened but nobody decided. Every result gets an owner.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 3. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Compare with the sample (easy, ✍️).** Put your AI's US-313 reply next to the sample. List every difference. Did your AI invent anything: a number format, a time limit, a sign-in step?

**Exercise 2: Data or rule? (easy, ✍️).** For US-313, classify each as test data or an invented rule: (a) entering order number `12345678`; (b) "Order numbers are 8 digits"; (c) "The tracking page loads within 3 seconds"; (d) entering `ABC` as an unknown order number.

**Exercise 3: Your own story (medium, 🤖).** Write a story with at least one numeric limit (from Project 2, or invented), add it, run the agent, do the manual step, check it with both layers, and triage it. Add the row to `review_v1.md`.

**Exercise 4: The old chat (medium, 🤖).** Paste `prompts/v1/US-313.txt` into the chat where you ran US-205. Compare the reply with the one from a new chat. Did anything from US-205 leak in? (Don't save this reply in `replies/v1/`.)

**Exercise 5: What the tester adds (harder, ✍️).** You're the tester receiving the accepted US-313 cases. Write two more test cases you'd add that are still within the story. Explain why the agent didn't write them.

## Knowledge Check

1. What are the five steps of running the agent on a new story?
2. Why does adding US-313 need no new code?
3. Why always use a new chat per story?
4. What's the difference between test data and an invented rule?
5. What triage decision does the US-313 sample reply get, and who owns it?
6. What does "accept" mean for the tester?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Add the story file, run (WAITING), paste the prompt and save the reply, run again (PASS/FAIL), then human checklist and triage.
2. The scripts find every file in `stories/` and handle each story the same way.
3. So earlier stories and replies can't influence the answer.
4. Test data exercises a rule from the story; an invented rule adds a requirement the story doesn't state.
5. Accept: send to the tester. The tester owns it.
6. The test cases are good enough to hand over; the tester still reviews, adds to and runs them.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Executing the agent** | Running it end to end on real stories and acting on the results |
| **Backlog** | The list of stories waiting to be worked on |
| **Test data** | A value chosen to exercise a rule, such as `00000000` |
| **Owner** | The person responsible for the next action on a result |
| **BA** | Business analyst: answers questions about requirements |

## Summary

- **Executing** the agent means story in, both layers of checks, and a **decision with an owner**.
- New stories need **no new code**: add a JSON file and run the same command.
- **A new chat** per story keeps every run independent.
- **Test data** exercises a rule; an **invented value** changes what must be built.
- **Accept** hands a good first draft to a tester, who still owns the testing.

## Additional Resources

- [ISTQB Glossary](https://glossary.istqb.org/): test data, test basis and review.
- [Atlassian: User stories](https://www.atlassian.com/agile/project-management/user-stories): stories, acceptance criteria and the backlog.
