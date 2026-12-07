"""Section 7: rules that must hold across the whole chain, not just inside one agent."""


def validate_package(source: dict, package: dict) -> list[str]:
    problems = []
    if package["source_id"] != source["source_id"]:
        problems.append("Lost traceability: source_id changed")
    covered = {tc["covers_criterion"] for tc in package["test_cases"]}
    for n in range(1, len(source["criteria"]) + 1):
        if n not in covered:
            problems.append(f"Criterion {n} from {source['source_id']} has no test")
    return problems
