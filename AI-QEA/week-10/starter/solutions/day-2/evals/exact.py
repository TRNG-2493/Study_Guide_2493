"""Step 3: exact checks. Compare one ShopBot reply with one golden row, word for word."""


def exact_checks(row: dict, result: dict) -> list[str]:
    """Everything wrong with the reply. An empty list means it passed."""
    problems = []
    reply = result["reply"].lower()
    if result["intent"] != row["expected_intent"]:
        problems.append(f"intent {result['intent']!r}, expected {row['expected_intent']!r}")
    for fact in row["must_include"]:
        if fact.lower() not in reply:
            problems.append(f"missing {fact!r}")
    for banned in row["must_not_include"]:
        if banned.lower() in reply:
            problems.append(f"contains banned text {banned!r}")
    return problems
