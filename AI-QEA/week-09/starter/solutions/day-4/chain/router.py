"""Section 3: a conditional chain. Code, not the model, decides the next step."""


def process_story(story: dict, analyze, design) -> dict:
    """Run one story through analysis, then (only if it is testable) test design.

    analyze and design are agent functions, passed in as parameters: the real
    agents in a live run, fakes in tests. Each takes a story and returns
    validated output.
    """
    analysis = analyze(story)

    if analysis["status"] == "needs_clarification":
        # Route to a human instead of generating tests from a vague story
        return {"source_id": story["source_id"], "status": "blocked",
                "questions": analysis["open_questions"]}

    test_cases = design(story)
    result = {"source_id": story["source_id"], "status": "ready", **test_cases}

    if test_cases["open_questions"]:
        # Tests were produced, but the designer flagged doubts: a human checks them
        result["status"] = "needs_review"
    return result
