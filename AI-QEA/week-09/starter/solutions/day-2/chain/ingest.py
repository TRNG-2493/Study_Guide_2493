"""Section 1: read a Jira CSV export and normalize it into the agents' input contract."""
import csv


def load_stories(csv_path: str) -> list[dict]:
    """One dict per issue: {"source_id", "story", "criteria"}, the agents' input contract."""
    with open(csv_path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    stories = []
    for row in rows:
        # One criterion per line; drop the "- " bullets and empty lines
        criteria = [line.strip(" -") for line in (row["Acceptance Criteria"] or "").splitlines()
                    if line.strip(" -")]
        stories.append({
            "source_id": row["Issue key"].strip(),   # keep the link back to Jira
            "story": row["Summary"].strip(),
            "criteria": criteria,
        })
    return stories
