# Week 8 · Day 1 — AI & Generative AI Fundamentals

> - **Module:** Generative AI & AI-Augmented Quality Engineering
> - **Builds on:** W1–2 (Python) · W3 (testing fundamentals, data-driven testing)
> - **Sets up:** W8 D2 (Prompt Engineering for QE)
> - **Deferred to:** W8 D2 (writing prompts) · W10 (testing LLMs and chatbots, hallucination taxonomy, RAG)

---

## Learning objectives

By the end of this reading you will be able to:

1. Explain how Artificial Intelligence, Machine Learning, and Deep Learning relate to each other.
2. Tell supervised learning from unsupervised learning and give a QA example of each.
3. Describe the basic building blocks of a neural network: neurons, weights, layers, and training.
4. Explain the core NLP ideas that language models rely on: tokens and embeddings.
5. Define the key Generative AI terms: LLM, prompt, context window, temperature, and non-determinism.
6. Identify realistic places where Generative AI helps in Quality Engineering, and where it does not.

---

## Overview

For seven weeks you have written code that behaves **deterministically**: same input, same output, every time. Today you meet systems that **learn behavior from data** instead of following hand-written rules. Some of them, like large language models (LLMs), *generate* new text, code, or data.

This reading gives you just enough vocabulary and mental models to use these tools well as a tester. You do not need to build or train models in this course. You need to understand them well enough to predict where they help, where they fail, and how to check their output.

---

## Why it matters

- **You will use AI daily.** The rest of Weeks 8–9 has you using LLMs to draft test cases, generate data, write automation, and build QA agents.
- **You will test AI.** Weeks 10–11 move from *using* AI to *testing* AI systems. That requires knowing how they are built.
- **Mental models prevent misuse.** A tester who knows an LLM predicts likely text, rather than looking up facts, will not trust its output without checking it.

---

## 1. Artificial Intelligence, Machine Learning, and Deep Learning

The three terms are nested, not competing:

```text
┌─────────────────────────────────────────────┐
│ Artificial Intelligence (AI)                │
│  Any technique that makes machines act      │
│  "intelligently" (rules, search, learning)  │
│   ┌─────────────────────────────────────┐   │
│   │ Machine Learning (ML)               │   │
│   │  Systems that learn patterns from   │   │
│   │  data instead of explicit rules     │   │
│   │   ┌─────────────────────────────┐   │   │
│   │   │ Deep Learning (DL)          │   │   │
│   │   │  ML using many-layered      │   │   │
│   │   │  neural networks            │   │   │
│   │   │   → Generative AI / LLMs    │   │   │
│   │   └─────────────────────────────┘   │   │
│   └─────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

| Approach | How behavior is defined | QA-flavored example |
|---|---|---|
| Rule-based AI | A human writes the rules | `if response_time > 2: flag("slow")` |
| Machine Learning | Learned from labeled or unlabeled examples | A model learns which test failures are "flaky" from past runs |
| Deep Learning | Learned by multi-layer neural networks | A model reads a screenshot and spots a broken layout |

The key shift: in traditional code **you write the logic**. In ML **you supply data and the algorithm finds the logic**. That is why ML output can be surprising, and why it must be tested differently.

---

## 2. Supervised vs. unsupervised learning

**Supervised learning** trains on *labeled* examples: inputs paired with the correct answer. The model learns to predict the label for new inputs.

**Unsupervised learning** trains on *unlabeled* data. The model finds structure on its own, such as groups (clusters) or unusual points (anomalies).

| | Supervised | Unsupervised |
|---|---|---|
| Training data | Input + correct label | Input only |
| Typical tasks | Classification, regression | Clustering, anomaly detection |
| QA example | Predict whether a bug report is `UI`, `API`, or `DB` from past triaged bugs | Group 5,000 failed test logs into similar failure clusters |
| Cost | Labels take human effort | No labels, but results need interpretation |

A labeled dataset for a supervised bug classifier looks just like the data-driven test tables you built in Week 3:

```python
training_data = [
    {"text": "Button overlaps footer on mobile",      "label": "UI"},
    {"text": "POST /orders returns 500 for empty cart", "label": "API"},
    {"text": "Duplicate rows after nightly import",   "label": "DB"},
    # ...thousands more
]
```

> **Where do LLMs fit?** LLMs are pre-trained on huge amounts of text using **self-supervised** learning. The "label" is simply the next word in the text, so no human labeling is needed. They are then usually fine-tuned with human feedback.

---

## 3. Neural network fundamentals

A **neural network** is a stack of simple math units called **neurons**, arranged in **layers**.

Each neuron:

1. Takes several numeric inputs.
2. Multiplies each by a **weight** (how important it is).
3. Adds them up, plus a **bias**.
4. Passes the sum through an **activation function** that decides how strongly to "fire."

```python
import math

def neuron(inputs, weights, bias):
    total = sum(i * w for i, w in zip(inputs, weights)) + bias
    return 1 / (1 + math.exp(-total))  # sigmoid activation: output between 0 and 1

# Toy "is this test flaky?" neuron: inputs = [failure_rate, avg_retries]
print(round(neuron([0.3, 2.0], weights=[4.0, 1.5], bias=-3.0), 2))  # 0.77
```

**Layers** connect many neurons: an *input layer*, one or more *hidden layers*, and an *output layer*. "Deep" learning simply means many hidden layers.

**Training** is how the weights get their values:

1. Make a prediction with the current weights.
2. Measure how wrong it was with a **loss function**.
3. Nudge every weight slightly to reduce the loss (**backpropagation** + **gradient descent**).
4. Repeat over the training data many times.

Two ideas matter for testers:

- **Overfitting.** The model memorizes the training data and performs poorly on new data. It is the ML version of tests that only pass on one machine.
- **Training vs. inference.** *Training* builds the model, which is expensive and done rarely. *Inference* uses the model to answer a request, which is what happens every time you call an LLM.

---

## 4. NLP fundamentals

**Natural Language Processing (NLP)** is the field of making computers work with human language. Three ideas explain most of how LLMs handle text.

**Tokens.** Models do not read characters or whole words. They read **tokens**, which are chunks of text, often word pieces.

```text
"Validate the checkout flow"  →  ["Valid", "ate", " the", " checkout", " flow"]
```

*(Illustrative. Each model has its own tokenizer, so real splits differ.)* Tokens matter because models have token limits and providers usually bill per token.

**Embeddings.** Each token, and even a whole sentence, can be turned into a list of numbers called a **vector**. Texts with similar meaning end up with similar vectors. That is how a model "knows" that *login failed* and *unable to sign in* are related, even though they share no words.

**Attention and transformers.** Modern LLMs use the **transformer** architecture (introduced in 2017). Its key mechanism, **attention**, lets the model weigh which earlier tokens matter most when processing the current one. In "The tester filed the bug because *it* blocked release," attention helps link *it* to *the bug*.

Classic NLP tasks you will see in chatbot testing later include:

| Task | Example |
|---|---|
| Classification | Is this support message a complaint or a question? |
| Named entity recognition | Find the order number and date in a message |
| Summarization | Condense a 200-line log into three sentences |
| Generation | Write a test case from a user story |

---

## 5. Generative AI concepts

**Generative AI** creates new content (text, code, images, data) instead of only classifying or predicting a label. For QE, the most important type is the **Large Language Model (LLM)**.

At its core, an LLM does one thing: **given the text so far, predict a likely next token, then repeat.** Everything else (answering questions, writing code, following instructions) emerges from doing that at huge scale.

Key terms:

| Term | Meaning | Why a tester cares |
|---|---|---|
| **Prompt** | The input text you send to the model | Your main control over output quality (Day 2) |
| **System prompt** | Standing instructions that set the model's role and rules | Basis of agent instructions (Day 4) |
| **Context window** | Maximum tokens the model can consider at once (prompt + reply) | Long requirement docs may not fit |
| **Temperature** | Controls randomness when picking the next token | Low temperature = more repeatable output |
| **Non-determinism** | The same prompt can yield different replies | You cannot assert on exact text. Validate structure and rules instead |
| **Hallucination** | Confident output that is false or unsupported | Every AI output needs human or automated checks |
| **Knowledge cutoff** | The model only knows data up to its training date | It may not know your new API version |

**Temperature in one example.** A model scores candidate next tokens, then turns the scores into probabilities. Temperature reshapes those probabilities:

```python
import math

def probabilities(scores, temperature):
    exps = [math.exp(s / temperature) for s in scores]
    return [round(e / sum(exps), 2) for e in exps]

scores = [2.0, 1.0, 0.5]   # candidates: "pass", "fail", "skip"
print(probabilities(scores, 0.2))  # [0.99, 0.01, 0.0]  -> almost always "pass"
print(probabilities(scores, 1.0))  # [0.63, 0.23, 0.14] -> more variety
```

For QA tasks you usually want low temperature: you want repeatable output, not creative output.

---

## 6. Generative AI applications within QE

| QE activity | How GenAI helps | Human still owns |
|---|---|---|
| Requirements review | Flags ambiguous or untestable statements | Deciding what the requirement *means* |
| Test design | Drafts test cases from user stories | Coverage decisions and priority |
| Test data | Generates realistic and boundary-value data | Data privacy and correctness |
| Automation | Drafts Playwright/pytest code and locators | Code review, maintainability |
| Debugging | Explains stack traces and suggests fixes | Verifying the root cause |
| Reporting | Summarizes test runs and defect trends | What gets communicated and to whom |

**Where it struggles:** facts it was never shown (your private business rules), exact arithmetic over large data, guaranteeing coverage, and anything that needs a reliable "same answer every time." These limits are why the rest of this week focuses on **specific prompts, locked formats, and validation**.

---

## Use cases

- **Triage assistant:** an LLM labels incoming bug reports by component. That is a supervised-style task done through prompting instead of training.
- **Log clustering:** unsupervised grouping of CI failure messages shows that 80% of failures share one root cause.
- **Story-to-test drafting:** an LLM turns acceptance criteria into a first draft of test cases for a tester to refine (Day 3).

---

## Common pitfalls

- **Treating an LLM like a search engine.** It predicts plausible text. It does not look up verified facts.
- **Expecting identical output.** Even at low temperature, small differences happen. Design checks that tolerate wording changes.
- **Assuming "AI" means "deep learning."** Many useful QA tools are simple rule-based or classic ML systems.

---

## Key takeaways

- AI ⊃ ML ⊃ Deep Learning ⊃ Generative AI/LLMs.
- Supervised learning learns from labels. Unsupervised learning finds structure without them.
- Neural networks are layers of weighted sums plus activations, tuned by training.
- LLMs process **tokens**, represent meaning as **embeddings**, and generate text one token at a time.
- GenAI speeds up QE work, but its output is a **draft to verify**, never a final answer.

### Check your understanding

1. A model is trained on 10,000 past test runs labeled `flaky` / `stable`. Supervised or unsupervised?
2. Why might the same prompt return two different test cases?
3. Name one QE task where you would *not* rely on an LLM alone, and explain why.

---

## Sources & further reading (optional)

- Google — *Machine Learning Crash Course*: https://developers.google.com/machine-learning/crash-course
- Google — *What is supervised learning?*: https://developers.google.com/machine-learning/intro-to-ml/supervised
- Google — *Introduction to Large Language Models*: https://developers.google.com/machine-learning/crash-course/llm
- scikit-learn — *Unsupervised learning* user guide: https://scikit-learn.org/stable/unsupervised_learning.html
- 3Blue1Brown — *Neural networks* video series: https://www.3blue1brown.com/topics/neural-networks
- Hugging Face — *LLM Course*, Chapter 1: https://huggingface.co/learn/llm-course/chapter1/1
- Vaswani et al. (2017) — *Attention Is All You Need*: https://arxiv.org/abs/1706.03762
- IBM — *What is generative AI?*: https://www.ibm.com/think/topics/generative-ai
