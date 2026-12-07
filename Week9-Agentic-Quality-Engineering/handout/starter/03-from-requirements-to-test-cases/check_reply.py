import json

REQUIRED = ["story_id", "status", "test_cases", "open_questions"]
VAGUE_WORDS = ["works", "correctly", "properly", "as expected", "successfully"]

def check_reply(story, reply_text):
    # Step 1: find the JSON object in the reply and read it
    start, end = reply_text.find("{"), reply_text.rfind("}")
    if start == -1 or end == -1:
        return ["Not JSON: no { ... } found in the reply"]
    try:
        reply = json.loads(reply_text[start:end + 1])
    except json.JSONDecodeError as err:
        return [f"Not valid JSON: {err.msg}"]

    # Step 2: required fields
    missing = [field for field in REQUIRED if field not in reply]
    if missing:
        return [f"Missing field: {field}" for field in missing]

    # Step 3: rules that compare the reply with the story
    problems = []
    if reply["story_id"] != story["story_id"]:
        problems.append("R1: story_id does not match the story")

    story_acs = [ac["id"] for ac in story["acceptance_criteria"]]   # e.g. AC1, AC2, AC3, AC4
    covered = []                                                     # AC ids used by the test cases
    for tc in reply["test_cases"]:
        for ac in tc.get("ac_ids", []):
            if ac not in covered:
                covered.append(ac)
    asked = []                                                       # AC ids the questions start with
    for question in reply["open_questions"]:
        asked.append(question.split(":")[0].strip())

    for ac in covered:
        if ac not in story_acs:
            problems.append(f"R2: {ac} is not in the story (invented)")
    if len(reply["test_cases"]) > story["max_cases"]:
        problems.append(f"R3: {len(reply['test_cases'])} test cases, maximum is {story['max_cases']}")
    for ac in story_acs:
        if ac not in covered and ac not in asked:
            problems.append(f"R4: {ac} has no test case and no open question")

    # Step 4: R5 - expected results must be exact
    for tc in reply["test_cases"]:
        result = tc.get("expected_result", "").lower()
        for word in VAGUE_WORDS:
            if word in result:
                problems.append(f"R5: {tc.get('id', '?')} has a vague expected result")
                break
    return problems

if __name__ == "__main__":
    with open("stories/US-205.json", encoding="utf-8") as f:
        story = json.load(f)
    with open("replies/v1/US-205.txt", encoding="utf-8") as f:
        reply_text = f.read()
    problems = check_reply(story, reply_text)
    print("PASS" if not problems else "FAIL")
    for problem in problems:
        print(" -", problem)
