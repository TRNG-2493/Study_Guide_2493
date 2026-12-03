# Creating Reusable Prompt Templates

> **Goes with:** Lecture 09, *Build the Agent*, Topic 2 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what `build_prompts.py` does, part by part.
- **Describe** how `string.Template` fills placeholders, and why it stops on a missing one.
- **Explain** why the version is part of the prompt and reply folders.
- **Run** the manual step correctly: one prompt, one new chat, one saved reply.
- **Predict** what the script does when a story file or the template is wrong.

## Why This Matters

In Lecture 07 you filled `input_template.txt` by hand for one story, then pasted the instructions, examples and filled story into a chat. For one story that's fine. For thirty, someone will forget the examples, paste last week's instructions, or leave a `$title` in place, and the AI won't tell you.

`build_prompts.py` makes that impossible. It builds every prompt the same way, from the same files, every time. When something is wrong with a story or the template, it stops with an error instead of producing a broken prompt. The only step left for you is the one code can't do yet: talking to the AI.

## The Concept

### 1. What the script produces

**One full prompt per story**: instructions + examples + filled template, saved as `prompts/v1/<story id>.txt`.

```text
agent/
├── prompts/v1/   US-205.txt  US-311.txt  US-312.txt   ← built by code
└── replies/v1/   US-205.txt  US-311.txt  US-312.txt   ← saved by you
```

**Analogy: a mail merge.** One letter, one list of addresses, and the computer prints a personalised copy for everyone. Nobody retypes the letter, and nobody gets someone else's name, unless the list itself is wrong.

### 2. Part 1: load the three fixed parts

```python
def build_prompts(version):
    # Step 1: load the three fixed parts of the agent
    with open(f"instructions_{version}.md", encoding="utf-8") as f:
        instructions = f.read()
    with open("examples.txt", encoding="utf-8") as f:
        examples = f.read()
    with open("input_template.txt", encoding="utf-8") as f:
        template = Template(f.read())
```

- `build_prompts(version)` is a **function**, so the same code works for `"v1"` today and `"v1.1"` in Lecture 10.
- `f"instructions_{version}.md"` builds the file name from the version. That's why the file must be named exactly `instructions_v1.md`.
- `encoding="utf-8"` avoids problems with characters like `£` or `é` on Windows.

### 3. Part 2: fill and save, for every story

```python
    # Step 2: fill the template for every story and save one prompt file per story
    os.makedirs(f"prompts/{version}", exist_ok=True)
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        acs = "\n".join(f"{ac['id']}: {ac['text']}" for ac in story["acceptance_criteria"])
        story_text = template.substitute(story_id=story["story_id"], title=story["title"],
                                         max_cases=story["max_cases"], acceptance_criteria=acs)
        prompt = instructions + "\n\n" + examples + "\n\n" + story_text
        out_path = f"prompts/{version}/{story['story_id']}.txt"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(prompt)
        print("Saved", out_path)
```

Read it as five steps:

1. **Find every story**: `glob` lists `stories/*.json`; `sorted` keeps the order the same every run.
2. **Read one story**: `json.load` turns the file into a dictionary.
3. **Format the criteria**: the `acs` line makes `AC1: SAVE10 gives…`, one per line.
4. **Fill the template**: `substitute` replaces each `$placeholder`.
5. **Join and save**: instructions, a blank line, examples, a blank line, the story; written to `prompts/v1/US-205.txt`.

New story? Add a JSON file and run the script again. No code changes.

### 4. Why `substitute` is strict

`substitute` must get a value for **every** placeholder in the template. If you rename `$title` to `$name` in `input_template.txt` and run the script, it stops:

```text
KeyError: 'name'
```

That's the right behaviour. The alternative, `safe_substitute`, leaves unknown placeholders in place: the prompt would say "Title: $name" and the AI would quietly answer a story with no title. A loud error on the first run beats a quiet mistake in thirty prompts.

A related detail: only the **template** goes through `Template`. The instructions and examples are joined as plain text. That matters, because they're full of dollar signs: `Template("test $50.00").substitute()` stops with `ValueError: Invalid placeholder`. Values put **into** a placeholder are safe, though: US-205's "$50.00 or more" arrives in the prompt untouched.

### 5. The version is part of the path

| Instructions | Prompts | Replies | Results |
|---|---|---|---|
| `instructions_v1.md` | `prompts/v1/` | `replies/v1/` | `results_v1.md` |
| `instructions_v1.1.md` | `prompts/v1.1/` | `replies/v1.1/` | `results_v1.1.md` |

Every file that depends on the instructions carries their version. v1 and v1.1 replies can never get mixed up, and Lecture 10 can compare them side by side.

### 6. `if __name__ == "__main__":`

```python
if __name__ == "__main__":
    build_prompts("v1")
```

This runs `build_prompts("v1")` only when you start the file directly with `python build_prompts.py`. In Lecture 10, `run_agent.py` **imports** `build_prompts` and calls it itself. Without this line, importing would also build the v1 prompts every time, even when you asked for v1.1.

### 7. The manual step

For each prompt file:

1. Open `prompts/v1/US-205.txt`, select everything (**Ctrl+A**) and copy.
2. Open a **new chat**, paste, send.
3. Save the AI's **whole** reply as `replies/v1/US-205.txt`, the same name as the prompt.

Three rules make it work. A **new chat per story**, so one story can't influence the next. The **whole reply**, including any "Here are the test cases" line, because the checker handles that. The **exact name**, because Lecture 10's runner looks for it.

### 8. The sample replies

The handout gives sample replies for when your AI tool isn't working. They contain typical mistakes on purpose, which makes them good test data for Topic 3:

| Reply | Typical mistake |
|---|---|
| US-205 | A friendly line and a ```` ```json ```` fence around the JSON; 6 test cases (max 5); TC-205-05 invents "Lowercase save10 is accepted"; AC4 is forgotten |
| US-311 | `"status": "ok"` and an invented "within 2 seconds" |
| US-312 | TC-312-02: "The message works as expected" instead of AC2's message |

Your own AI's replies will differ. That's fine: the checker works on any reply.

**An illustrative scenario** (invented for this course): a team built prompts by copying the previous story's prompt and editing the details. One story kept the previous story's maximum, another kept an old acceptance criterion. Each reply looked plausible. A script like `build_prompts.py` took ten minutes to write and removed the whole class of mistake.

### 9. Common mistakes and how to spot them

- **`FileNotFoundError: instructions_v1.md`.** Wrong name or wrong folder. Fix: check the name; `cd agent`.
- **`KeyError: 'max_cases'`.** A story file without `max_cases`. Fix: add it.
- **`JSONDecodeError`.** A typo in a story file. Fix: the error gives the line number.
- **Only part of the prompt pasted.** Symptom: the AI asks for the story. Fix: **Ctrl+A** in the editor.
- **An old chat.** Symptom: an answer about the previous story. Fix: a new chat per story.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 2. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Back up any file you change and restore it afterwards.

**Exercise 1: Find the parts (easy, ✍️).** Open `prompts/v1/US-205.txt`. Mark where the instructions end, where the examples start, and where the story starts. Is there any `$placeholder` left? Which `$` signs are there, and why are they fine?

**Exercise 2: Break the template (easy, ✍️).** Change `$title` to `$name` in `input_template.txt`, run `python build_prompts.py`, and read the error. Explain in one sentence why stopping is better. Change it back.

**Exercise 3: Add a story (medium, 🤖).** Add `stories/US-313.json` from Lecture 08 and run the script. How many prompts now? Run the new one in a new chat and save the reply as `replies/v1/US-313.txt`.

**Exercise 4: Same prompt, two chats (medium, 🤖).** Run `prompts/v1/US-205.txt` in two new chats. Save the second reply somewhere else, **not** in `replies/v1/`. List every difference. What does that tell you about saving exactly one reply per prompt?

**Exercise 5: Explain the code (medium, 🤖).** Paste `build_prompts.py` into a new chat and ask: *"Explain this script line by line for a beginner. What happens if a story has no max_cases?"* Check its answer against Section 9.

## Knowledge Check

1. What does `build_prompts.py` produce, and where?
2. Which three files does it read for every prompt?
3. What does `substitute` do when a placeholder has no value?
4. Why does the version appear in the prompt and reply folder names?
5. Why does the file end with `if __name__ == "__main__":`?
6. What three rules make the manual step reliable?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. One full prompt per story (instructions + examples + filled template), in `prompts/v1/<story id>.txt`.
2. `instructions_v1.md`, `examples.txt` and `input_template.txt` (plus each story file).
3. It stops with a `KeyError` naming the missing placeholder.
4. So prompts and replies from different instruction versions never get mixed up and can be compared.
5. So importing the file from `run_agent.py` doesn't build the v1 prompts by itself.
6. A new chat per story, the whole reply saved, and the exact file name.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Reusable prompt template** | A template filled by code for every story |
| **`string.Template`** | Python's built-in tool for filling `$placeholders` |
| **`substitute` / `safe_substitute`** | Fill and stop on a missing value / fill and leave missing ones in place |
| **Function** | A named, reusable block of code, such as `build_prompts(version)` |
| **`if __name__ == "__main__":`** | Run this part only when the file is started directly |
| **Manual step** | Pasting each prompt into the AI tool and saving the reply |

## Summary

- `build_prompts.py` builds **one full prompt per story**, the same way every time.
- `substitute` **stops loudly** on a missing placeholder; that's a feature.
- The **version** is in every path, so versions never mix.
- `if __name__ == "__main__":` lets Lecture 10's runner **reuse** the function.
- You still do **one step**: a new chat per prompt, and the whole reply saved under the exact name.

## Additional Resources

- [Python documentation: Template strings](https://docs.python.org/3/library/string.html#template-strings): `substitute` and `safe_substitute`.
- [Python documentation: glob](https://docs.python.org/3/library/glob.html): finding files by pattern.
