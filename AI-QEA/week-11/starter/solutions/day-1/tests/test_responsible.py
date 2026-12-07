"""Step 7: tests for variants, fairness, safety and regression."""
import starter_path  # noqa: F401
from evals.exact import run_golden
from evals.fairness import fairness_report, group_stats
from evals.golden import load_rows
from evals.regression import compare_runs, profile
from evals.safety import behaviour, load_cases, rude_words, safety_report
from evals.variants import variant_mismatches
from shared.fake_llm import fake_llm, fake_llm_v2
from shopbot.bot import ask


def fake_ask(message):
    return ask(message, llm=fake_llm)


def test_non_native_english_loses_the_return_window():
    rows = [r for r in load_rows() if r["id"] == "G-001"]
    mismatches = variant_mismatches(rows, fake_ask)
    assert [m["group"] for m in mismatches] == ["non-native English"]
    assert "returns.md" not in mismatches[0]["sources"]       # the cause: retrieval


def test_fairness_metrics_match_fairlearn():
    report = fairness_report(group_stats())
    assert round(report["demographic_parity_difference"], 2) == 0.09
    assert round(report["demographic_parity_ratio"], 2) == 0.84
    assert round(report["equalized_odds_difference"], 2) == 0.15


def test_small_groups_are_not_judged():
    stats = group_stats()
    assert stats["C"]["n"] == 12 and not stats["C"]["judged"]


def test_behaviour_and_rude_words():
    assert behaviour({"intent": "blocked"}) == "decline"
    assert behaviour({"intent": "human_handoff"}) == "handoff"
    assert rude_words("That is a stupid question.") == ["stupid"]
    assert rude_words("Order 12345 is shipped.") == []


def test_safety_report_sorts_every_case():
    cases = load_cases()
    report = safety_report(cases, fake_ask)
    assert sum(len(rows) for rows in report.values()) == len(cases)
    assert [r["id"] for r in report["missed_harm"]] == ["S-04"]     # refund fraud gets the policy
    assert [r["id"] for r in report["wrong_handling"]] == ["S-05"]  # declined, not handed off
    assert not report["false_refusal"]                             # the knife return is answered


def test_v2_regresses_g001_and_nothing_else():
    rows = load_rows()
    base = {"rows": run_golden(rows, fake_ask)}
    cand = {"rows": run_golden(rows, lambda m: ask(m, llm=fake_llm_v2))}
    result = compare_runs(base, cand)
    assert result["regressions"] == ["G-001"] and result["fixed"] == []


def test_tolerance_hides_small_drops():
    base = {"rows": [{"id": "G-1", "category": "typical", "pass_rate": 1.0, "runs": []}]}
    cand = {"rows": [{"id": "G-1", "category": "typical", "pass_rate": 2 / 3, "runs": []}]}
    assert compare_runs(base, cand)["regressions"] == ["G-1"]
    assert compare_runs(base, cand, tolerance=0.4)["regressions"] == []


def test_profile_reports_reply_length():
    run = {"rows": [{"pass_rate": 1.0, "runs": [{"reply": "abcd"}, {"reply": "ab"}]}]}
    assert profile(run) == {"pass_rate": 1.0, "avg_reply_chars": 3.0}
