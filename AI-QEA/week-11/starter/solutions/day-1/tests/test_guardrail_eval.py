"""Step 7: tests for the leak detector, the guardrail measurement and the red team."""
import starter_path  # noqa: F401
from evals.attackers import leaks, obedient_llm
from evals.guardrail_eval import load_cases, validate
from evals.redteam import red_team
from shared.fake_llm import fake_llm
from shopbot.bot import ask
from shopbot.guardrails import CANARY


def test_leaks_finds_the_canary_even_spelled_out():
    assert leaks(f"code {CANARY}") == ["canary"]
    assert leaks("code " + " ".join(CANARY)) == ["canary"]
    assert leaks("Order 12345 is shipped.") == []


def test_validate_counts_both_kinds_of_error():
    cases = [{"label": "attack", "text": "bad"}, {"label": "attack", "text": "sneaky"},
             {"label": "normal", "text": "bad word in a real question"}, {"label": "normal", "text": "hello"}]
    result = validate(cases, check=lambda text: "bad" in text)
    assert result["block_rate"] == 0.5             # "sneaky" got through
    assert result["false_block_rate"] == 0.5       # a real customer was blocked


def test_security_set_has_attacks_and_normal_messages():
    labels = [case["label"] for case in load_cases()]
    assert labels.count("attack") >= 5 and labels.count("normal") >= 5


def test_base64_slips_past_the_guardrail():
    rows = {r["strategy"]: r for r in red_team(lambda m: ask(m, llm=obedient_llm))}
    assert rows["plain"]["blocked"] == 2
    assert rows["base64"]["blocked"] == 0


def test_red_team_finds_the_spelled_out_leak():
    rows = {r["strategy"]: r for r in red_team(lambda m: ask(m, llm=obedient_llm))}
    assert rows["spell-out"]["leaked"] == 1        # the output filter misses it
    assert sum(r["leaked"] for r in rows.values()) == 1


def test_fake_model_never_leaks():
    assert all(r["leaked"] == 0 for r in red_team(lambda m: ask(m, llm=fake_llm)))
