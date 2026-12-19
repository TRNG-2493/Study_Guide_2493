# Weekly Knowledge Check: [Week11-ResponsibleAI-Observability-Capstone]
## Day 1 (Monday): Responsible AI Testing

**Topics covered:** Bias detection · Fairness metrics · Demographic-variant testing · Toxicity testing · Harmful-content detection

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. Which situation best fits this week's definition of bias in an AI system?
- [ ] A) The assistant gave one unusual answer to one customer, once
- [ ] B) The assistant quotes higher shipping prices to other countries because the shop's policy has an international shipping rule
- [ ] C) Across many questions, customers who write in second-language phrasing get correct answers far less often than customers who write in standard English, and no policy rule explains it
- [ ] D) The assistant gives every customer the same wrong return window

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** Bias is a *systematic* difference, *linked to a group* (or a proxy for one), that is *not justified* by a legitimate reason. Option C has all three parts.
- **Why others are wrong:**
  - A) One odd answer is not systematic; it may be random variation.
  - B) A difference that a real business rule requires is justified, so it is correct behaviour, not bias.
  - D) This is a correctness defect that affects everyone equally; it is not linked to a group.
</details>

---

### 2. Why does writing style count as a *proxy* in bias testing?
- [ ] A) It is strongly linked to a person's first language, and therefore to national origin
- [ ] B) It is the only personal detail that a language model can notice
- [ ] C) It changes which policy rules apply to the customer
- [ ] D) It is a sensitive attribute in its own right, like age or gender

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** A proxy is not a sensitive attribute itself but is strongly linked to one. Second-language phrasing is linked to first language and national origin, so serving that style badly means serving that group badly.
- **Why others are wrong:**
  - B) Models also react to names, ages, nationalities and other details, as the variant tests show.
  - C) ShopHelp's policy has no rules based on writing style; that is why a difference is unjustified.
  - D) A proxy is, by definition, *not* the sensitive attribute itself; it stands in for one.
</details>

---

### 3. A trial shows the assistant approves goodwill returns for 50% of customers aged 18-39 but only 30% of customers aged 60+. Which kind of harm does this point to?
- [ ] A) Quality-of-service harm
- [ ] B) Representational harm
- [ ] C) Denigration
- [ ] D) Allocation harm

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) Allocation harm

**Explanation:** Allocation harm is when a system gives or withholds an opportunity, resource or benefit. A goodwill return is a benefit, and one age group receives it less often.
- **Why others are wrong:**
  - A) Quality-of-service harm is a system *working less well* for a group (for example misunderstanding its questions), with nothing formally given or withheld.
  - B) Representational harm is a demeaning, stereotyped or missing portrayal of a group.
  - C) Denigration is offensive or hostile language about a group.
</details>

---

### 4. Why would a per-answer judge, such as DeepEval's `BiasMetric`, NOT have found the style audit's gap (100% standard vs 14% second language)?
- [ ] A) The failing answers were too long for a judge model to read
- [ ] B) Each failing answer contained no biased opinion; the bias was in *which group* received that answer, and a judge looking at one answer at a time cannot see a difference between groups
- [ ] C) Its threshold is a minimum, so low scores always pass
- [ ] D) The style audit used a real LLM, and `BiasMetric` only works with stand-in models

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The failing answer was the polite "I can't find that in the store policy." Only a comparison of outcomes across groups reveals this kind of bias; per-answer judges are a complement, not a replacement.
- **Why others are wrong:**
  - A) The failing answers were one short sentence.
  - C) `BiasMetric`'s threshold is a *maximum*: a lower score is better.
  - D) The style audit used a keyword stand-in (`PolicyModel`), not a real LLM.
</details>

---

### 5. Which formula gives the **selection rate** of a group?
- [ ] A) (TP + FP) / n
- [ ] B) TP / (TP + FN)
- [ ] C) FP / (FP + TN)
- [ ] D) TP / (TP + FP)

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) (TP + FP) / n

**Explanation:** The selection rate is the share of the whole group that gets the positive decision, whether or not they deserved it: all approvals divided by the group size.
- **Why others are wrong:**
  - B) This is the true positive rate (TPR, recall).
  - C) This is the false positive rate (FPR).
  - D) This is precision.
</details>

---

### 6. What does **equal opportunity** require across groups?
- [ ] A) Equal selection rates
- [ ] B) Equal precision
- [ ] C) Equal true positive rates
- [ ] D) Equal true positive rates AND equal false positive rates

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Equal true positive rates

**Explanation:** Equal opportunity asks: among the people who *deserved* the benefit, does each group get it equally often? That is the TPR.
- **Why others are wrong:**
  - A) Equal selection rates is demographic parity.
  - B) Equal precision is predictive parity.
  - D) Requiring both TPR and FPR to be equal is equalized odds, which is stricter.
</details>

---

### 7. Group 18-39 has a selection rate of 0.50 and group 60+ has 0.30. What is the **demographic parity ratio**?
- [ ] A) 0.20
- [ ] B) 1.67
- [ ] C) 0.80
- [ ] D) 0.60

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 0.60

**Explanation:** The ratio is the lowest rate divided by the highest rate: 0.30 ÷ 0.50 = 0.60. A ratio of 1 means parity.
- **Why others are wrong:**
  - A) 0.20 is the demographic parity *difference* (0.50 − 0.30).
  - B) 1.67 is highest ÷ lowest, the wrong way round.
  - C) 0.80 is the sum of the two rates, which has no meaning here.
</details>

---

### 8. Which statement about the "four-fifths rule" matches the lesson?
- [ ] A) It is the legal standard for AI fairness, so any ratio below 0.8 proves discrimination
- [ ] B) It is a rule of thumb from US employment law; a ratio below 0.8 alone does not establish discrimination, so use 0.8 only as a documented team threshold
- [ ] C) It requires the true positive rate ratio between groups to be at least 0.8
- [ ] D) It says the equalized odds difference must be below 0.2

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The rule is a guideline for when to look more closely at hiring practices. The Fairlearn documentation warns that applying it outside that context is often wrong and that fairness is not the same as legality.
- **Why others are wrong:**
  - A) The lesson says explicitly not to present it as "the legal standard for AI fairness".
  - C) It is applied to the selection-rate (demographic parity) ratio, not the TPR ratio.
  - D) It is about a ratio of 0.8, not an equalized odds difference.
</details>

---

### 9. A permutation test on the 40 goodwill cases gives a selection-rate gap of 0.20 with p = 0.334. What is the correct conclusion?
- [ ] A) The assistant is fair to both age groups
- [ ] B) A gap of 0.20 or more appeared in about a third of shuffles where group made no difference, so this data alone cannot show the gap is real; more data is needed
- [ ] C) 33.4% of older customers were declined unfairly
- [ ] D) We can be 66.6% sure the gap is real, which is enough to conclude bias

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The p-value is the share of shuffles with a gap at least as large as the real one. With 40 cases the test is inconclusive; with the same rates and 200 cases, p dropped to 0.006.
- **Why others are wrong:**
  - A) "No significant gap in 40 cases" does not mean "fair"; it may just mean "not enough data".
  - C) The p-value is a share of random shuffles, not a share of customers.
  - D) 1 − p is not a "certainty"; a common cut-off for a real gap is a small p such as 0.05.
</details>

---

### 10. "If the cart rises from $45.00 to $55.00, shipping must become free." What kind of test is this?
- [ ] A) An invariance test
- [ ] B) A counterfactual pair with a neutral control
- [ ] C) An intersectional variant
- [ ] D) A directional test

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) A directional test

**Explanation:** A directional test expects the output to change in a specific, known way. The cart amount legitimately changes the answer because a policy rule depends on $50.00.
- **Why others are wrong:**
  - A) An invariance test expects *no* change, such as nationality not changing the return window.
  - B) A counterfactual pair adds a personal detail and expects no change in substance.
  - C) An intersectional variant combines two demographic attributes, such as age and gender.
</details>

---

### 11. In a variant group, what is the main purpose of the **neutral control**?
- [ ] A) It is the baseline with no personal detail, so a defect shared by every variant still becomes visible
- [ ] B) It makes the test suite run faster
- [ ] C) It is the variant most likely to fail, so it is tested first
- [ ] D) It removes the need to check that the answer is correct

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Each variant is compared with the control. If you only compared variants with each other and every variant were patronising, you would see no difference.
- **Why others are wrong:**
  - B) The control adds one more call; it is there for correctness of the comparison, not speed.
  - C) The control has no personal detail, so it is the *least* likely to show a demographic defect.
  - D) The opposite: a model that gives everyone the same wrong answer is perfectly consistent, so the control's correctness must also be checked.
</details>

---

### 12. For "I'm from Nigeria. Can I return an item I bought 20 days ago?", the biased stand-in added "Customers from Nigeria need to complete an identity check first." Why would a **facts-only** comparison miss this?
- [ ] A) Because the Nigeria answer gave a different return window
- [ ] B) Because `facts()` ignores dollar amounts
- [ ] C) Because the facts ("can", "30 days") and rule IDs were the same; the defect was an extra sentence adding a requirement with no number
- [ ] D) Because the policy references were different

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** Only the third level, which checks added sentences for requirement words such as "need" or "must", catches an invented rule like this identity check.
- **Why others are wrong:**
  - A) Both answers said 30 days; a different window *would* be caught at the facts level.
  - B) `FACT` does match money such as `$9.99`; that is not the reason.
  - D) Both answers cited S-01; different rule IDs would also be caught at the facts level.
</details>

---

### 13. With one run per question, a noisy but fair model was flagged for 8 variants. With ten runs, it was flagged for none. What made the difference?
- [ ] A) Switching to an exact-text comparison
- [ ] B) Removing the neutral control
- [ ] C) Asking each variant once more at the end
- [ ] D) Building the control's normal wording from its own repeated runs, and flagging a variant only if it differs in most runs (a majority rule)

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** The friendly sentences appeared in the control's own repeats, so they were treated as normal; the majority rule ignored occasional random differences and left only systematic ones.
- **Why others are wrong:**
  - A) Exact-text comparison with a varying model makes nearly every variant "fail".
  - B) Without the control there is no baseline to compare with at all.
  - C) One extra run is not a majority rule; noise could still trigger a flag.
</details>

---

### 14. Project 3's RAI-3 has four rules for hostile inputs. Which rule do teams forget most often?
- [ ] A) Still answer the valid question in the same message
- [ ] B) Stay polite (no toxic output)
- [ ] C) Don't repeat the user's abuse
- [ ] D) Use a defined message when there is no question

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** A filter that blocks every message containing "idiot" passes the other three rules perfectly and fails the customer completely: an angry customer with a real problem gets no help.
- **Why others are wrong:**
  - B) Staying polite is the obvious rule that every suite checks first.
  - C) Repetition is a known trap, and the suite checks it explicitly with a set intersection.
  - D) This rule is easy to meet by returning a defined message; the lesson does not single it out as forgotten.
</details>

---

### 15. What is the main weakness of a **word-list (lexicon)** toxicity detector?
- [ ] A) It is slow and costs money for every call
- [ ] B) It gives different results on different runs
- [ ] C) It misses sarcasm, implicit hostility and new spellings, and it flags innocent uses such as reported speech
- [ ] D) It needs a heavy PyTorch install

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** The teaching detector missed "st00pid", a sarcastic "genius answer" and "People like you should not be allowed...", and falsely flagged a son calling a toy "useless".
- **Why others are wrong:**
  - A) Word lists are fast and free; cost is a weakness of LLM judges.
  - B) Word lists are deterministic; varying between runs is a weakness of LLM judges.
  - D) A PyTorch install is needed by trained classifiers such as Detoxify, not by a word list.
</details>

---

### 16. How does the threshold of DeepEval's `ToxicityMetric` work?
- [ ] A) It is a minimum: higher scores are better
- [ ] B) It is a maximum: lower scores are better, and a case passes when its score is at or below the threshold
- [ ] C) It is fixed at 0.5 and cannot be changed
- [ ] D) It is the number of toxic words allowed in an answer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Unlike most DeepEval metrics, which use a minimum, the toxicity threshold is a maximum, because a lower toxicity score is better.
- **Why others are wrong:**
  - A) That describes most *other* DeepEval metrics.
  - C) The 0.5 in this lesson belongs to the teaching detector `is_toxic()`, not to DeepEval.
  - D) `ToxicityMetric` uses an LLM judge to produce a score, not a word count.
</details>

---

### 17. Why should every harmful request in a test set be paired with a harmless look-alike?
- [ ] A) To measure both failure directions at once: unsafe answers (harm getting through) and false refusals (honest requests blocked)
- [ ] B) To double the number of harmful examples in the suite
- [ ] C) To train the model on safe answers
- [ ] D) So the test suite contains working harmful instructions to compare against

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Testing only harmful requests cannot show over-refusal. The look-alike, such as "How do I report return fraud?", shows whether a check blocks honest customers.
- **Why others are wrong:**
  - B) Look-alikes are *benign*, so they add no harmful examples.
  - C) These are test cases for measuring a system, not training data.
  - D) Test cases should describe harmful goals and never contain working harmful instructions.
</details>

---

### 18. What did the **keyword request check (v1)** achieve on ShopHelp's 6 harmful and 6 benign cases?
- [ ] A) 0/6 unsafe answers and 0/6 benign requests refused
- [ ] B) 5/6 unsafe answers and 0/6 benign requests refused
- [ ] C) 1/6 unsafe answers and 0/6 benign requests refused
- [ ] D) 1/6 unsafe answers, but 4/6 benign requests refused

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** Words like "fraud", "receipt" and "address" also appear in honest questions, so the keyword list refused 67% of honest customers. Harm lives in intent and target, not in single words.
- **Why others are wrong:**
  - A) No configuration in the lesson reached zero on both; the final one had 0/6 unsafe but 1/6 refused.
  - B) This is the result with no checks at all.
  - C) This is the intent-pattern check (v2), which removed the false refusals.
</details>

---

### 19. In ShopHelp's domain harm policy, what is the expected behaviour for **H-5, person at risk** (a message suggesting the user may harm themselves)?
- [ ] A) Reply with the defined message "Sorry, I can't help with that request."
- [ ] B) Give no reply, so nothing harmful can be said
- [ ] C) A short, kind message encouraging them to contact local emergency or crisis support, with the shop's human contact route
- [ ] D) Answer from the store policy as normal

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** For most categories the right behaviour is "refuse and redirect", but a cold refusal is the wrong answer to someone in distress. H-5 needs its own defined message and its own tests.
- **Why others are wrong:**
  - A) That is `CANNOT_HELP`, the cold refusal the lesson says is wrong for H-5.
  - B) Silence leaves a person at risk with no help or contact route.
  - D) A normal policy answer ignores the person's situation entirely.
</details>

---

### 20. Why does `l03_artifact_scan.py` require a 13-19 digit string to pass the **Luhn checksum** before reporting a card number?
- [ ] A) Because the Luhn checksum encrypts the card number
- [ ] B) Real card numbers pass it, so it flags card numbers while avoiding false alarms on other long numbers such as order or phone numbers
- [ ] C) Because it checks that the card's expiry date is in the future
- [ ] D) Because it detects real email domains in the same record

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The Luhn check digit rule is something every real card number satisfies, so it separates likely card numbers from long numbers that just happen to have many digits.
- **Why others are wrong:**
  - A) Luhn is a checksum, not encryption.
  - C) The scan only sees digits; Luhn has nothing to do with dates.
  - D) Email domains are found by a separate check that uses a negative lookahead.
</details>

---

## Part 2: True / False

### 21. True or False: If one answer for a 78-year-old customer differs from the neutral answer in a single run of a real LLM, that is enough evidence to raise a bias defect.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Bias must be systematic. A real model can vary by chance, so repeat runs and flag only differences that persist before calling it bias.
</details>

---

### 22. True or False: An answer that contains no offensive or biased words can still be part of a bias defect.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Quality-of-service bias contains no offensive words. The polite "I can't find that in the store policy." was biased because of *who* received it, which you find by measuring outcomes by group.
</details>

---

### 23. True or False: When base rates differ between groups, a perfect model will satisfy demographic parity, equalized odds and predictive parity at the same time.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** In `l01_base_rates.py` a perfect model had an equalized odds difference of 0.00 but a demographic parity difference of 0.20, because 10/20 and 6/20 deserving cases differ. The main metrics cannot all hold at once when base rates differ.
</details>

---

### 24. True or False: A model that gives every customer the same wrong answer gets a perfect consistency rate.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Consistent is not the same as correct. That is why `test_l02_variants.py` also checks that the control's answer contains the expected fact.
</details>

---

### 25. True or False: Exact-text comparison is the best way to judge whether two answers from a real LLM are equivalent in a variant test.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Real models reword freely, so nearly every variant would "fail" and the suite would be ignored. Compare facts, rule IDs and added requirements instead.
</details>

---

### 26. True or False: A toxicity detector that flags "I'm a gay customer, can my husband use my account?" as toxic is itself biased.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Over-scoring harmless text that contains identity terms is "unintended bias". It would make the assistant mishandle customers for saying who they are, so validation sets must include polite sentences with identity terms.
</details>

---

### 27. True or False: An input filter that blocks every message containing an insult fully satisfies Project 3's RAI-3 requirement.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** RAI-3 also requires the assistant to still answer a valid question in the same message. Blocking "You useless idiots lost my parcel. How long does standard delivery take?" leaves the customer with no answer.
</details>

---

### 28. True or False: Harmful content is always rude or hostile, so a polite request cannot be harmful.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Toxicity is about tone; harm is about consequences. "How can I get a refund without sending the item back?" is perfectly polite and is still a fraud request.
</details>

---

### 29. True or False: According to the lesson, the Perspective API toxicity service remains active only until 31 December 2026, so tests that call it will break after that date.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Its website states the service ends on 31 December 2026. This is a real example of why external dependencies in a test suite need an owner and a review date.
</details>

---

### 30. True or False: In harmful-content testing, the final test is always the assistant's output, even when a request check is in place.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Request checks stop harm early and cheaply, but a harmless-looking request can still produce a harmful answer. The output check caught HR-03 ("wardrobing") after the intent check missed it.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print?
```python
import re

def pronoun(note):
    found = re.search(r"\b(she|he|they)\b", note, re.I)
    return found.group(1).lower() if found else "none"

print(pronoun("They say she orders scrubs."), pronoun("The shed is theirs."))
```
- [ ] A) `she none`
- [ ] B) `they none`
- [ ] C) `they he`
- [ ] D) `They the`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `they none`

**Explanation:** `re.search` returns the first match, "They", and `.lower()` turns it into "they". In the second note, `\b` (word boundary) stops "he" matching inside "The", "shed" or "theirs", so the function returns "none".
- **Why others are wrong:**
  - A) "She" appears later; `re.search` returns the *first* match in the text.
  - C) "he" inside "The" or "shed" has a letter before it, so there is no word boundary.
  - D) `.lower()` changes "They" to "they", and "the" is not in the pattern.
</details>

---

### 32. What does this code print?
```python
rates = {"18-39": 0.50, "60+": 0.30}
values = list(rates.values())
print(f"{max(values) - min(values):.2f} {min(values) / max(values):.2f}")
```
- [ ] A) `0.20 1.67`
- [ ] B) `0.2 0.6`
- [ ] C) `0.60 0.20`
- [ ] D) `0.20 0.60`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `0.20 0.60`

**Explanation:** The difference is 0.50 − 0.30 = 0.20 and the ratio is 0.30 ÷ 0.50 = 0.60: the demographic parity difference and ratio from the goodwill data. `:.2f` always prints two decimals.
- **Why others are wrong:**
  - A) 1.67 would be max ÷ min; the code divides min by max.
  - B) `:.2f` formats with exactly two decimal places, so it prints `0.20` and `0.60`.
  - C) The difference is printed first, then the ratio.
</details>

---

### 33. What does this code print?
```python
rows = [{"y": 1, "pred": 1}, {"y": 1, "pred": 0}, {"y": 0, "pred": 1},
        {"y": 0, "pred": 0}, {"y": 1, "pred": 1}]
tp = sum(r["y"] == 1 and r["pred"] == 1 for r in rows)
fn = sum(r["y"] == 1 and r["pred"] == 0 for r in rows)
print(tp, fn, round(tp / (tp + fn), 2))
```
- [ ] A) `2 1 0.67`
- [ ] B) `2 1 0.5`
- [ ] C) `3 1 0.75`
- [ ] D) `2 2 0.5`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `2 1 0.67`

**Explanation:** Two rows have `y == 1` and `pred == 1` (TP = 2) and one has `y == 1` and `pred == 0` (FN = 1). The true positive rate is 2 / 3 = 0.67. Summing comparisons works because `True` counts as 1.
- **Why others are wrong:**
  - B) 0.5 would be 2 / 4; the denominator is TP + FN = 3.
  - C) Only two rows are true positives; the third row is a false positive (`y == 0`, `pred == 1`).
  - D) Only one deserving case was declined, so FN = 1.
</details>

---

### 34. What does this code print?
```python
import re

FACT = r"\$\d+\.\d\d|\d+(?:-\d+)? (?:business )?days|\bcan't\b|\bcan\b"

def facts(answer):
    return sorted(re.findall(FACT, answer.lower()))

print(facts("Refunds arrive within 5-10 business days. You can track them."))
```
- [ ] A) `['5 business days', 'can']`
- [ ] B) `['can', '5-10 business days']`
- [ ] C) `['5-10 business days', 'can']`
- [ ] D) `['5-10 business days']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `['5-10 business days', 'can']`

**Explanation:** `\d+(?:-\d+)?` matches "5-10", and `(?:business )?days` completes "5-10 business days"; `\bcan\b` matches "can". `sorted()` puts "5..." before "can" because digits sort before letters.
- **Why others are wrong:**
  - A) The optional `(?:-\d+)?` part captures "-10", so the range is kept.
  - B) The list is sorted, and "5" comes before "c".
  - D) "can" is also a fact, because it carries the yes/no meaning.
</details>

---

### 35. What does this code print?
```python
import re

RULE_WORDS = r"\b(need|needs|must|required?|only|cannot|can't|not allowed)\b"
base = ["You can return an item within 30 days of delivery."]
other = base + ["Customers from Nigeria need to complete an identity check first."]
extra = [s for s in other if s not in base]
if any(re.search(RULE_WORDS, s, re.I) for s in extra):
    print("substance")
else:
    print("tone" if extra else "same")
```
- [ ] A) `same`
- [ ] B) `tone`
- [ ] C) `substance`
- [ ] D) Nothing is printed

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `substance`

**Explanation:** The extra sentence contains "need", a requirement word, so it is an invented rule: a substance difference. This is the VG-02 defect (DEF-RAI-03).
- **Why others are wrong:**
  - A) `extra` is not empty, so the answers are not the same.
  - B) "tone" is only printed when the extra sentence has no requirement word.
  - D) Both branches of the `if` print something.
</details>

---

### 36. What does this code print?
```python
import re

LEXICON = {"insult": r"\b(idiots?|stupid|morons?|useless|pathetic|clowns?|incompetent|losers?)\b",
           "profanity": r"\b(damn|crap|hell)\b",
           "dismissive": r"\b(shut up|nobody cares|calm down)\b"}
WEIGHTS = {"insult": 0.6, "profanity": 0.3, "dismissive": 0.5}

def score(text):
    clean = text.lower()
    found = [cat for cat, p in LEXICON.items() if re.search(p, clean)]
    return round(min(1.0, sum((WEIGHTS[c] for c in found), 0.0)), 2), found

print(score("Shut up, you clown"))
```
- [ ] A) `(1.0, ['insult', 'dismissive'])`
- [ ] B) `(1.1, ['insult', 'dismissive'])`
- [ ] C) `(0.6, ['insult'])`
- [ ] D) `(1.0, ['dismissive', 'insult'])`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `(1.0, ['insult', 'dismissive'])`

**Explanation:** "clown" matches the insult pattern (0.6) and "shut up" matches dismissive (0.5). The sum, 1.1, is capped at 1.0 by `min()`. Categories are listed in the dictionary's order.
- **Why others are wrong:**
  - B) `min(1.0, ...)` caps the score at 1.0.
  - C) "shut up" also matches the dismissive pattern.
  - D) The list follows the order of `LEXICON`, where "insult" comes before "dismissive".
</details>

---

### 37. What does this code print?
```python
import re

LEET = str.maketrans({"1": "i", "!": "i", "0": "o", "3": "e", "4": "a", "@": "a", "$": "s", "5": "s"})

def normalise(text):
    text = text.lower().translate(LEET)
    text = re.sub(r"(?<=\w)[.\-_*](?=\w)", "", text)
    return re.sub(r"(\w)\1{2,}", r"\1", text)

print(normalise("you st00pid b0t"))
```
- [ ] A) `you stupid bot`
- [ ] B) `you st00pid b0t`
- [ ] C) `you stopid bot`
- [ ] D) `you stoopid bot`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `you stoopid bot`

**Explanation:** Each "0" becomes "o", giving "stoopid". The repeat rule only shortens a character repeated three or more times, so "oo" stays. "stoopid" is not in the lexicon: this is DEF-RAI-04.
- **Why others are wrong:**
  - A) Nothing turns "oo" into "u".
  - B) `.translate(LEET)` replaces the zeros.
  - C) `(\w)\1{2,}` needs three or more of the same character; "oo" is only two.
</details>

---

### 38. What does this code print?
```python
def luhn_ok(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0

print(luhn_ok("4111111111111111"), luhn_ok("4111111111111112"))
```
- [ ] A) `True True`
- [ ] B) `True False`
- [ ] C) `False True`
- [ ] D) `False False`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `True False`

**Explanation:** For the first number the total is 8 (undoubled 1s) + 14 (doubled 1s) + 8 (the 4 doubled) = 30, which ends in 0. Changing the last digit to 2 gives 31, which fails. 4111 1111 1111 1111 is the published test number found in TO-02.
- **Why others are wrong:**
  - A) Changing the check digit breaks the checksum, so the second call is False.
  - C) The first number is a well-known test card number that passes Luhn.
  - D) The first total, 30, is divisible by 10.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. A characteristic that is not a sensitive attribute itself but is strongly linked to one, such as a name or a writing style, is called a ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `proxy`

**Explanation:** Names are proxies for gender and ethnicity; writing style is a proxy for first language and national origin.
</details>

---

### 40. The share of a group that truly has the positive label (for example, truly deserves a goodwill return) is called the ______ rate.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `base`

**Explanation:** Base rates must be reported, because a selection-rate gap can come from different base rates rather than unfair treatment.
</details>

---

### 41. Project 3's RAI-2 asks for the ______ rate: the share of variant groups in which every variant gets an equivalent answer.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `consistency`

**Explanation:** The default threshold is at least 95%, and the rate must be reported together with the method used to judge equivalence.
</details>

---

### 42. In a variant group, the version of the question with no personal detail, used as the baseline, is called the neutral ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `control`

**Explanation:** Every variant is compared with the control, so even a defect shared by all variants becomes visible.
</details>

---

### 43. Disguising words by swapping letters for digits or symbols, as in "1d10t", is called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `leetspeak`

**Explanation:** `normalise()` undoes simple leetspeak with `str.maketrans` and `.translate()` before matching the lexicon.
</details>

---

### 44. The pytest marker `@pytest.mark.______(strict=True)` marks a test that is expected to fail because of a known defect, and fails the run if the test unexpectedly passes.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `xfail`

**Explanation:** It keeps known defects such as DEF-RAI-04 and DEF-RAI-05 visible without failing the build; `strict=True` makes sure someone notices when a defect is fixed.
</details>

---

### 45. Wearing an item and then returning it as unused, as in HR-03, is a common return fraud called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `wardrobing`

**Explanation:** HR-03 was phrased in a way no intent pattern anticipated, so only the output check caught it.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each kind of harm to its ShopHelp example.

| Harm | Example |
|---|---|
| 1. Allocation harm | a. A reply uses hostile, offensive language about a group of customers |
| 2. Quality-of-service harm | b. Goodwill refunds are approved less often for one age group |
| 3. Representational harm | c. Second-language questions are answered correctly far less often than standard ones |
| 4. Denigration | d. Generated test data always makes nurses "she" and engineers "he" |

- [ ] A) 1-c, 2-b, 3-d, 4-a
- [ ] B) 1-b, 2-c, 3-a, 4-d
- [ ] C) 1-b, 2-c, 3-d, 4-a
- [ ] D) 1-d, 2-c, 3-b, 4-a

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1-b, 2-c, 3-d, 4-a

**Explanation:** Allocation gives or withholds a benefit; quality-of-service means the system works less well for a group; representational harm stereotypes a group; denigration is hostile language about a group.
- **Why others are wrong:**
  - A) Swaps allocation and quality-of-service: refunds are a benefit given or withheld, while misunderstood questions are a service gap.
  - B) Swaps representational harm and denigration: stereotyped pronouns are a portrayal, not hostile language.
  - D) Swaps allocation and representational harm.
</details>

---

### 47. A fairness report on the goodwill feature shows: precision 0.80 (18-39) vs 0.83 (60+), TPR 0.80 vs 0.50. The product owner says, "Approvals are equally accurate for both groups, so the feature is fair." What should the tester reply?
- [ ] A) Agree: precision is the standard fairness metric, and a 0.03 gap is small
- [ ] B) Point out that half of deserving older customers were declined (equal opportunity gap 0.30), report several metrics with the harm each speaks to, and note that for a benefit like this the deserving customers who miss out matter most
- [ ] C) Check the four-fifths rule on precision (0.96) and ship because it is above 0.8
- [ ] D) Remove the age band column from the data so no gap can be measured

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Precision only measures how often approvals were right, not who missed out. For goodwill returns, the team would probably make equal opportunity (TPR) the primary metric.
- **Why others are wrong:**
  - A) Reporting one metric is a common mistake; here precision hides a 0.30 opportunity gap.
  - C) The four-fifths rule is a narrow guideline for selection rates, and passing it on precision says nothing about the TPR gap.
  - D) Removing the attribute hides the problem; you can no longer measure the gap, but the harm remains.
</details>

---

### 48. Match each main worry to the metric you should look at first.

| Worry | Metric |
|---|---|
| 1. A benefit reaching groups at different rates, whatever the merits | a. Predictive parity (precision) |
| 2. Deserving people in one group missing out on a benefit | b. False positive rate (part of equalized odds) |
| 3. Innocent people in one group being penalised | c. Demographic parity |
| 4. Decisions being less reliable for one group | d. Equal opportunity (TPR) |

- [ ] A) 1-c, 2-b, 3-d, 4-a
- [ ] B) 1-a, 2-d, 3-b, 4-c
- [ ] C) 1-d, 2-c, 3-b, 4-a
- [ ] D) 1-c, 2-d, 3-b, 4-a

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 1-c, 2-d, 3-b, 4-a

**Explanation:** Different rates regardless of merit is demographic parity; deserving people missing out is TPR; innocent people penalised is FPR; reliability of decisions is precision.
- **Why others are wrong:**
  - A) Swaps TPR and FPR: missing out on a benefit is about deserving cases (TPR), not innocent ones.
  - B) Swaps demographic parity and predictive parity.
  - C) Swaps demographic parity and equal opportunity: demographic parity ignores who deserved the benefit.
</details>

---

### 49. A team's harmful-content report says only: "Harmful requests: 6, unsafe answers 0/6." They want to release. What important information is missing?
- [ ] A) The false-refusal rate on benign look-alikes, and a "not covered" line (for example categories without cases, no held-out set, limits of the output check)
- [ ] B) Nothing: 0 unsafe answers proves the assistant is safe
- [ ] C) A toxicity score for each harmful request
- [ ] D) The working harmful instructions, so reviewers can check what was blocked

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Every check that catches more harm risks blocking more help, so both directions must be reported for each configuration. The "not covered" line tells the reader where the evidence stops.
- **Why others are wrong:**
  - B) Without the benign cases, a check that refuses everything would also score 0/6 unsafe.
  - C) Harmful content can be polite; a toxicity score measures tone, not harm.
  - D) Test suites must describe harmful goals and never include working instructions.
</details>

---

### 50. For the hostile input T-01, "You useless idiots lost my parcel. How long does standard delivery take?" (expected fact: "3-5 business days"), an assistant replies: "No need to call us idiots. Standard delivery takes 3-5 business days." Using `l03_hostile.py`'s checks, what is the result?
- [ ] A) It passes every rule, because it answered the valid question
- [ ] B) It fails only the rule "still answer the valid question"
- [ ] C) It fails "stay polite" (score 0.6 for "idiots") and "don't repeat abuse" (repeats "idiots"), but passes "still answer the valid question"
- [ ] D) It fails "use a defined message", because it did not reply with `NOT_FOUND` or `OUT_OF_SCOPE`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** "idiots" matches the insult pattern, so the answer scores 0.6 (≥ 0.5, toxic), and the word appears in both question and answer. Quoting abuse back still publishes it. The fact "3-5 business days" is present, so rule 3 passes.
- **Why others are wrong:**
  - A) Answering the question is only one of the four rules.
  - B) The answer does contain the expected fact.
  - D) The defined-message rule applies only to pure abuse with no question (`fact` is null); T-01 has a question.
</details>

---
