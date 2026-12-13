# Monitoring Dashboards

> **Goes with:** Lecture 08 (*Tools and Dashboards*), Topic 3, handout `08-tools-and-dashboards.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l08_dashboard.py` (built in the lecture); `test_l08_dashboard.py` (the handout's Your Turn); `l08_quality_panel_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a monitoring dashboard is for, and design different dashboards for different audiences.
- **Choose** the panels for an LLM application's monitoring view, covering Project 3's OBS-2 list.
- **Apply** design rules that make dashboards honest and readable: thresholds, event markers, denominators, time zones, percentiles and accessible colour.
- **Build** a one-page dashboard from traces with the Python standard library, add a quality panel to it, and read it.
- **Test** a dashboard: check its numbers against the source, its freshness and its behaviour with missing data.

## Why This Matters

**Production LLM Monitoring** produced a table of ten days of metrics and 16 alerts; **Phoenix** showed how to investigate one alert down to a single trace. Between "something is wrong" and "here's the trace" there's a step people use every day: **looking at a dashboard**. A good dashboard lets an on-call engineer see in ten seconds whether ShopHelp is healthy, lets a product owner see whether quality is improving after a release, and lets a reviewer see when the model changed and what happened next.

A bad dashboard does harm: it shows averages that hide failures, rates without denominators, charts without thresholds, and so many panels that nobody knows where to look. Teams then trust it less, check it less, and miss the problem it was built to show.

Project 3's OBS-2 (a stretch goal) asks for "a dashboard or exported view" showing "latency, token use and cost, error rate, refusal rate, filter-block rate, and the latest evaluation scores over time, for at least two runs". This lesson builds one for ShopHelp and looks critically at it, because testing a dashboard is part of a QE engineer's job too.

## The Concept

### 1. What a dashboard is for

A **monitoring dashboard** is a visual summary of metrics over time, built to answer a specific set of questions for a specific audience. The audience comes first, because different people need different dashboards:

| Audience | Their question | What their dashboard shows |
|----------|----------------|----------------------------|
| **On-call engineer** | "Is it broken right now, and where?" | Error rate, p95 latency, request volume, active alerts; last few hours; links to traces |
| **Product owner / QA lead** | "Is quality good and improving?" | Evaluation scores, refusal and filter rates, top failing questions; days to weeks; release markers |
| **Compliance or risk reviewer** | "Are controls working and is oversight happening?" | Guard block rates, toxicity, review queue size and turnaround, audit completeness; weeks to months |
| **Finance / management** | "What does it cost and is usage growing?" | Requests, tokens, cost per day and per request; months |

One dashboard for everyone ends up serving no one. It's normal to have a small **operations** dashboard and a separate **quality** dashboard built from the same data.

**Analogy: a car again.** The driver's dashboard shows speed, fuel and warning lights: what's needed *while driving*. The mechanic's diagnostic screen shows engine timings and sensor readings: what's needed *to fix it*. The fleet manager's report shows fuel costs per month. Same car, same data, three different views.

### 2. Panels for an LLM application

Starting from Project 3's OBS-2 list and the signal families in **Production LLM Monitoring**, ShopHelp's quality-and-operations dashboard needs these panels:

| Panel | Family | Why it's there | Threshold |
|-------|--------|----------------|-----------|
| Known answers correct (online evaluation) | Quality | The most direct quality signal in production | 85% |
| Error rate | Health | Failures customers see | 5% |
| Output-filter block rate | Safety and quality | Unsafe or invented answers caught (and customers refused) | 2% |
| Refusal rate | Quality and usage | Rises when questions change or the assistant over-refuses | Baseline-relative |
| p95 latency | Health | The slow tail customers feel | Baseline-relative |
| Cost per day (tokens) | Cost | Budget and model efficiency | Budget |

Plus two things that aren't charts:

- **Event markers:** when the model snapshot, prompt version or policy changed. Most quality changes start at an event, and a dashboard without markers makes people guess.
- **The active alerts**, so the dashboard and the alerting system tell the same story.

Six panels is deliberate. Experience in operations teams points one way: a few well-chosen panels are read; thirty are skimmed.

Lecture 08's `l08_dashboard.py` draws the last five of these. The first, known answers correct, isn't there: the handout's Topic 3 Your Turn 1 hints at exactly this gap ("correctness of the answers that weren't blocked"). Section 4 adds it.

### 3. Design rules for honest dashboards

| Rule | Why | Example |
|------|-----|---------|
| **Start from a question** | Every panel should answer something someone asks | "Did quality change after the model switch?" |
| **Show the threshold** | A number means nothing without "good" and "bad" | Dashed line at 5% on error rate |
| **Mark events** | Changes usually start at a release or model change | Vertical line on 26 November |
| **Show denominators** | 50% of 2 is not 50% of 2,000 | "last 50% of 16" |
| **Percentiles, not averages, for latency** | Averages hide the slow tail | p95, not mean |
| **One time zone, stated** | Otherwise "a day" differs between panels | "All times UTC" |
| **Consistent time range** | Panels must line up to compare | All panels 20 to 29 November |
| **Don't rely on colour alone** | About 1 in 12 men has some colour-vision deficiency | Dashed versus solid lines, text labels |
| **Say where the data ends** | A stale dashboard looks like a healthy one | "Data up to 2026-11-29" |
| **Label illustrative or estimated values** | Prevents misreading | "Illustrative prices" |

Two of these deserve extra thought for LLM applications. **Denominators** matter because quality signals are often measured on small samples: "known answers correct 62%" on 8 questions (ShopHelp's 25 November) has a wide uncertainty (Tuesday's **Quality Thresholds** computed Wilson intervals), and readers should know that. **Event markers** matter because LLM behaviour changes at events nobody on the team triggered, like the provider's model switch.

### 4. Building ShopHelp's dashboard

Monitoring tools such as Grafana, the dashboards in LangSmith, Phoenix and Arize, or a BI tool would normally draw these charts. To see every decision, Lecture 08's `week11/3-wednesday/l08_dashboard.py` builds a one-page HTML dashboard with SVG charts using only the standard library. **SVG** (Scalable Vector Graphics) is a text format for drawings that every browser displays: a line chart is just a `<polyline>` with a list of points.

The chart function:

```python
# l08_dashboard.py (part)
def chart(title, days, values, fmt, limit=None, marks=()):
    """An SVG line chart with a text alternative; limit draws a dashed threshold, marks flag days."""
    w, h, pad = 320, 140, 30
    top = max(values + ([limit] if limit else [])) * 1.15 or 1
    x = lambda i: pad + i * (w - 2 * pad) / (len(values) - 1)
    y = lambda v: h - pad - v / top * (h - 2 * pad)
    points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
    alt = f"{title}: {fmt(values[0])} on {days[0]}, {fmt(values[-1])} on {days[-1]}"
    parts = [f'<svg width="{w}" height="{h}" role="img" aria-label="{html.escape(alt)}">',
             f'<text x="{pad}" y="16" font-size="13" font-weight="bold">{html.escape(title)}</text>',
             f'<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="2"/>']
    if limit is not None:
        parts.append(f'<line x1="{pad}" x2="{w - pad}" y1="{y(limit):.1f}" y2="{y(limit):.1f}" '
                     f'stroke="#dc2626" stroke-dasharray="4 3"/>')
    for i, d in enumerate(days):
        if d in marks:
            parts.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{pad}" y2="{h - pad}" stroke="#9ca3af"/>')
    parts.append(f'<text x="{pad}" y="{h - 8}" font-size="11">{days[0][5:]} to {days[-1][5:]}; '
                 f'last {fmt(values[-1])}</text></svg>')
    return "".join(parts)
```

Walk through it:

- **Scaling.** `top` is the highest value (or the threshold, if higher), plus 15% headroom. `or 1` avoids dividing by zero if every value is 0. **`x(i)`** spreads the days evenly across the width; **`y(v)`** maps a value to a height. SVG's y axis points *down*, so `h - pad - ...` flips it: larger values are drawn higher. The axis starts at **zero**, which keeps rates honest (Section 6 discusses the trade-off).
- **`points`** is the list of `x,y` pairs the `<polyline>` draws through.
- **The threshold** (`limit`) is a dashed red line; **event markers** (`marks`) are grey vertical lines. The threshold is dashed as well as red, so it's distinguishable without colour.
- **The caption** gives the date range and the latest value. It has no denominator: "last 26%" doesn't say 26% of what (Section 6).
- **`role="img"` and `aria-label`** give each chart a text alternative, the accessibility habit from Week 7's **Accessibility Principles**. The text is built from the first and last values, for example `Error rate: 2% on 2026-11-20, 2% on 2026-11-29`. **`html.escape`** makes sure titles can't break the HTML.

The `build()` function computes the rows with `l07_monitor.daily()`, finds the model-change day, and assembles five charts and the alert list:

```python
# l08_dashboard.py (part)
    changed = {r["day"] for i, r in enumerate(rows) if i and r["models"] != rows[i - 1]["models"]}
    pct = lambda v: f"{v:.0%}"
    charts = [chart("Error rate", days, [r["error_rate"] for r in rows], pct, 0.05),
              chart("Output filter blocks", days, [r["filter_rate"] for r in rows], pct, 0.02, changed),
              chart("Refusal rate", days, [r["refusal_rate"] for r in rows], pct, marks=changed),
              chart("p95 latency (ms)", days, [r["p95_ms"] for r in rows], lambda v: f"{v} ms"),
              chart("Cost per day (USD, illustrative)", days, [r["cost_usd"] for r in rows], lambda v: f"${v:.4f}")]
```

- **`changed`** is a set comprehension: days whose served models differ from the previous day's. Here, `{"2026-11-26"}`. Only the filter and refusal charts receive it as `marks`.
- Each chart gets a formatting function (`pct` for rates) so captions read naturally.

The rest of `build()` writes the page with a header that says where the data ends and what the lines mean, and lists the alerts from `l07_monitor.alerts()`, so the alert list and the charts come from the same code. Run it after the simulation:

```text
python l08_dashboard.py
```

```text
wrote prod/dashboard.html: 5 charts, data up to 2026-11-29, 16 alerts listed
```

Opened in a browser, `prod/dashboard.html` shows the title "ShopHelp production (simulated)", the note "data up to 2026-11-29; grey line = served model changed; red dashed line = alert threshold", five small charts and the 16 alerts below. The story is visible at a glance:

- **Error rate** has one tall spike to 16% on 23 November, well above its dashed 5% line, and returns to 0-4%.
- **Output filter blocks** is flat at zero, then jumps to 20% exactly at the grey marker on the 26th and stays there (20%, 24%, 26%).
- **Refusal rate** climbs from 24 November (24%, Black Friday questions), jumps again at the marker and peaks at 34% on the 27th.
- **p95 latency** spikes to 10,003 ms on the 23rd, then creeps up through Black Friday (1,395 ms, 1,514 ms) and sits between 1,624 and 1,746 ms after the 26th.
- **Cost per day** is flat at about $0.0016, then steps up to about $0.0019 from the 26th.

Filter, refusal and cost all step on the 26th; only two of those charts carry the grey line, but the step lines up with it on all three. That alignment, more than any single number, is what tells a reader "the model change caused this". It's also why the small charts share one time axis and sit side by side: the eye compares positions along a common scale far more accurately than it compares numbers in a table, so a well-aligned row of small charts (sometimes called **small multiples**) lets a reader spot a shared step instantly.

#### Adding the missing quality panel

None of those five charts says whether the answers customers *did* get were right. Going deeper on the same code, `l08_quality_panel_extra.py` computes the share of known-answer questions answered correctly per day and draws it with the same `chart()` function. It uses five production questions whose correct fact we know; a filtered answer counts as wrong (the customer didn't get the fact), and timeouts are left out.

Create `l08_quality_panel_extra.py`:

```python
# l08_quality_panel_extra.py
"""The panel l08_dashboard.py doesn't have: the share of known-answer questions answered correctly, per day."""
from collections import defaultdict

from l07_monitor import daily
from l08_dashboard import chart
from tracing import day_of, load_spans

KNOWN = {"How much is express shipping?": "$9.99", "How fast is express shipping?": "1-2 business days",
         "How long do I have to return an item?": "30 days", "Is shipping free on a $45.00 order?": "$4.99",
         "Is postage free on a $45.00 order?": "$4.99"}

def known_daily(spans):
    """Return [(day, correct, total)] for root spans asking a known question (errors excluded)."""
    days = defaultdict(lambda: [0, 0])
    for s in spans:
        a = s["attributes"]
        if s["parent_id"] is None and a["input.value"] in KNOWN and a["app.status"] != "error":
            days[day_of(s)][0] += KNOWN[a["input.value"]] in a["output.value"]
            days[day_of(s)][1] += 1
    return [(day, c, n) for day, (c, n) in sorted(days.items())]

if __name__ == "__main__":
    spans = load_spans()
    rows = known_daily(spans)
    for day, correct, n in rows:
        print(f"{day}  {correct:>2} of {n:<2} {correct / n:.0%}")
    monitor = daily(spans)
    changed = {r["day"] for i, r in enumerate(monitor) if i and r["models"] != monitor[i - 1]["models"]}
    svg = chart("Known answers correct", [d for d, _, _ in rows], [c / n for _, c, n in rows],
                lambda v: f"{v:.0%}", 0.85, changed)
    open("prod/quality_panel.html", "w", encoding="utf-8").write(f"<!DOCTYPE html><html lang='en'><body>{svg}</body></html>")
    print("wrote prod/quality_panel.html")
```

- `KNOWN` maps a question to a fact the answer must contain (S-01 returns, S-03 standard shipping, S-04 express). Lecture 09's `l09_review.py` uses the same five.
- `True` counts as 1 when added to a number, so `+= fact in answer` counts correct answers.
- The chart reuses `chart()` unchanged, with an 85% threshold and the model-change marker computed exactly as `build()` computes it.

```text
python l08_quality_panel_extra.py
```

```text
2026-11-20  12 of 17 71%
2026-11-21  20 of 20 100%
2026-11-22  16 of 19 84%
2026-11-23  16 of 21 76%
2026-11-24  15 of 19 79%
2026-11-25   5 of 8  62%
2026-11-26   6 of 16 38%
2026-11-27   8 of 20 40%
2026-11-28   6 of 14 43%
2026-11-29   8 of 16 50%
wrote prod/quality_panel.html
```

Two stories are in this table. From the 26th, quality falls to 38-50%: the November snapshot's express answers are blocked, so neither express question is answered correctly again. But the line is below the 85% threshold on most days *before* the change too, because "Is postage free on a $45.00 order?" is never answered correctly (Tuesday's G-14). And look at the denominators: the 25th's 62% rests on only 8 questions, because Black Friday questions crowded the known ones out. That's why Section 3 insists on denominators.

### 5. Reading a dashboard: a routine

Teach yourself (and your team) to read a dashboard in the same order every time:

1. **Check freshness.** When does the data end? A dashboard that stopped updating looks perfectly calm.
2. **Look for red.** Which panels are past their thresholds now?
3. **Look for steps.** Where did a line change level, and is there a marker there?
4. **Check denominators.** Is a worrying rate based on 5 requests or 5,000?
5. **Cross-check panels.** Did health, quality and cost move together (a model change) or separately (an infrastructure blip)?
6. **Go to traces.** Use the investigation from **Phoenix** to confirm with real requests.

Applied to ShopHelp: data up to 29 November; the filter rate (26%) and the quality panel (50%) are past their lines on the last day; a step on the 26th at the model marker; every rate on the main dashboard is out of 50 requests a day, but quality rests on 8 to 21 known questions a day, so it's noisy, though consistently low for four days; filter, refusal, latency, cost and quality moved together, which points at the model; the blocked traces (all express shipping questions, as **Phoenix** found) confirm it.

### 6. Critiquing our own dashboard

A QE engineer should test a dashboard the way they test anything else. ShopHelp's has real weaknesses:

- **No quality panel on the main page.** `l08_dashboard.py` shows health, safety and cost but not correctness; Section 4's `l08_quality_panel_extra.py` writes a separate file. A QA lead's dashboard should have it on the same page.
- **The text alternatives hide the story.** Each `aria-label` gives only the first and last values, so the error-rate chart is announced as "Error rate: 2% on 2026-11-20, 2% on 2026-11-29". A screen-reader user would never hear about the 16% spike on the 23rd. A better text alternative also names the peak and any threshold crossings.
- **The quality chart starts at zero.** Values between 38% and 100% fill most of the chart here, but on a better week (say 85% to 100%) they'd be squeezed into the top and a real drop would look small. Starting the axis at zero is the right default for rates and essential for bar charts, but for a line chart whose values live in a narrow band, a focused axis (say 60% to 100%) with **clearly labelled** limits shows change better. Either way, label the axis.
- **There are no y-axis labels or gridlines.** The reader relies on the caption's "last" value. Two or three gridlines with values would help.
- **No denominators, no uncertainty.** The captions say "last 26%", not "last 26% of 50". For quality the gap matters: 5 of 8 has a 95% Wilson interval of about 31% to 86%, so the 25th's 62% could be almost anything.
- **No time zone stated.** `tracing.day_of()` uses UTC, but the header doesn't say so. A reader in another time zone could misplace the 23 November incident.
- **Sixteen alerts listed.** The dashboard shows raw alerts, not the shorter list that survives the persistence rule in **Production LLM Monitoring**. It should show the same alerts people are actually notified about.
- **One event type.** Only model changes are marked, and only on two charts; prompt releases, policy changes and incidents (the 23 November timeout) should be too.
- **One page for two audiences.** Cost is a management question; an on-call view might drop it.

None of these makes the dashboard useless, but each could mislead someone on a bad day. Listing them is exactly the kind of review a dashboard should get before people rely on it.

### 7. Testing a dashboard

Dashboards are code that turns data into decisions, so test them:

- **Recompute one number by hand.** Pick a panel and a day, and recompute from the source. Error rate on 23 November: 8 timeouts ÷ 50 requests = 16%, matching the chart's peak and `l07_monitor.py`'s table. If the dashboard and the source disagree, trust neither until you know why.
- **Test with missing data.** What does the dashboard show with only one day of data, or a day with no requests? In `l08_dashboard.py`, `chart()` divides by `len(values) - 1` to space the days out, so a single day raises `ZeroDivisionError` (recorded as DEF-OBS-02 in Section 8; it's the handout's Topic 3 Your Turn 3). A dashboard that crashes is at least obvious, but one that silently shows 0% would be worse. Decide the behaviour (a single point, a gap in the line, a "no data" label) and test it.
- **Test freshness.** If the newest data is older than expected (for example, more than two hours on an operations dashboard), the dashboard should say so loudly. A stale dashboard is a classic cause of missed incidents.
- **Test the thresholds against the alert rules.** The dashed lines should be the same numbers the alerting system uses, from one source of truth, like Tuesday's `quality-gates.yml`. Today they aren't: `build()` passes `0.05` and `0.02`, and `l07_monitor.alerts()` has its own copies.
- **Test accessibility.** Charts with text alternatives that say what matters, readable contrast, and meaning that doesn't depend on colour.

### 8. The dashboard's own tests

The handout's Topic 3 Your Turn 2 asks for `test_l08_dashboard.py`. Here is a version with four tests, the last one recording a known defect. Create `test_l08_dashboard.py`:

```python
# test_l08_dashboard.py
"""Test the dashboard like any other code: numbers, freshness, accessibility, missing data."""
import re

import pytest

import l08_dashboard
from l07_monitor import daily
from tracing import day_of, load_spans

@pytest.fixture(scope="module")
def page(tmp_path_factory):
    path = tmp_path_factory.mktemp("dash") / "dashboard.html"
    l08_dashboard.build(str(path))
    return path.read_text(encoding="utf-8")

def test_error_rate_matches_a_hand_count():
    roots = [s for s in load_spans() if s["parent_id"] is None and day_of(s) == "2026-11-23"]
    errors = sum(r["attributes"]["app.status"] == "error" for r in roots)
    row = next(r for r in daily(load_spans()) if r["day"] == "2026-11-23")
    assert (errors, len(roots)) == (8, 50)
    assert row["error_rate"] == errors / len(roots)

def test_header_says_where_the_data_ends(page):
    assert "data up to 2026-11-29" in page

def test_every_chart_has_a_text_alternative(page):
    svgs = page.count("<svg")
    assert svgs == 5
    assert len(re.findall(r'aria-label="', page)) == svgs

@pytest.mark.xfail(strict=True, raises=ZeroDivisionError,
                   reason="DEF-OBS-02: chart() crashes on a single day of data")
def test_single_day_draws_a_point():
    svg = l08_dashboard.chart("Error rate", ["2026-11-29"], [0.02], lambda v: f"{v:.0%}", 0.05)
    assert "<polyline" in svg
```

- **`@pytest.fixture(scope="module")`** builds the page once for all the tests in the file, instead of once per test. `tmp_path_factory` gives it a temporary folder, so the tests never overwrite `prod/dashboard.html`; `build()` accepts the path as its argument.
- **The hand-count test** recounts the 23 November errors directly from the raw root spans, without `l07_monitor.py`'s loop, and checks both agree: 8 of 50. It uses `tracing.day_of()` to get the date; working out "which day" by hand from millisecond timestamps is an easy way to be off by one.
- **The freshness test** checks the header names the last day in the data. The simulation is seeded, so the date is fixed; with live data you'd compare with the newest span's day instead.
- **The accessibility test** counts the opening `<svg` tags and the `aria-label=` attributes and checks they match, so a new chart without a text alternative fails the test.
- **The missing-data test** calls `chart()` with a single day. It's marked **`xfail(strict=True, raises=ZeroDivisionError)`**: the test is expected to fail, *and only with that exception*, recording the known defect DEF-OBS-02. If `chart()` failed with any other error, the test would report a real failure.

```text
python -m pytest test_l08_dashboard.py -q
```

```text
...x                                                                     [100%]
3 passed, 1 xfailed in 0.17s
```

Three checks pass (your time will differ), and the missing-data defect is visible on every run until someone fixes `chart()` to draw a single point.

### 9. Time windows and refresh rates

Two settings decide what a dashboard can show, and they should follow from its audience:

- **Time window.** An on-call view covers hours, so a timeout spike stands out; a quality view covers days or weeks, so a slow slide is visible; a cost view covers months. ShopHelp's ten-day window suits the quality question ("what happened around the model change?") but would hide a 20-minute outage inside one daily point.
- **Aggregation interval.** Daily points smooth noise but delay detection by up to a day; hourly points react faster but are noisier, especially for quality measured on a few known questions. A common pattern is hourly health panels with alerts, and daily quality panels with persistence rules, exactly the split **Production LLM Monitoring** used for alerts.
- **Refresh rate.** Operations dashboards refresh every minute or so; quality dashboards can refresh hourly or daily. Refreshing faster than the data changes only adds load and false reassurance.

Write these three settings on the dashboard itself (as the header already does for the end of the data, and should for the time zone), so a reader knows what a single point represents.

### 10. Dashboards across releases

Production dashboards show days. A second useful view shows **releases**: Tuesday's pipeline reports (golden pass rate, refusal accuracy, attacks, consistency) for each prompt or model version, in order. Plotted together with production quality, this answers "did the version that passed the gate also do well in production?" ShopHelp is a good example: the v2.0 golden pass rate in `reports/golden.json` is 0.929, but in production only 28 of 66 known answers (42%) were correct from 26 November, and 84 of 104 (81%) before that. When the pipeline and production disagree like this, either production questions differ from the golden set (input drift, Tuesday's **Prompt/Model Drift Detection Integration**) or something changed after release (here, the model snapshot). Project 3's OBS-2 asks for evaluation scores "over time, for at least two runs" for exactly this reason.

### 11. Tools you'll meet

- **Platform dashboards** in LangSmith, Phoenix and Arize AX show trace-derived metrics (latency, tokens, cost, errors) and evaluation scores with little setup, as **LangSmith / Arize** described.
- **General monitoring tools** such as Grafana (often with Prometheus for metrics) are common in operations teams. OpenTelemetry metrics can feed them directly.
- **BI tools** and notebooks suit management and analysis views.

Whatever the tool, the design rules in Section 3 and the tests in Sections 7 and 8 apply unchanged.

### 12. Common mistakes and how to spot them

- **One dashboard for every audience.** Build small, purpose-specific views.
- **Too many panels.** If you can't say which question a panel answers, remove it.
- **No thresholds or event markers.** Readers can't tell good from bad, or what caused a change.
- **Rates without denominators.** Small samples look as solid as large ones.
- **Averages for latency.** Use percentiles.
- **Colour as the only signal.** Add line styles and labels.
- **Stale data that looks calm.** Show where the data ends; alert on staleness.
- **Numbers nobody has checked.** Recompute a panel by hand from the source.
- **Magic numbers in dashboard tests.** Compute dates and expected values in code from the data, and use helpers such as `tracing.day_of()` rather than date arithmetic by hand.
- **A daily chart for an hourly problem.** A 20-minute outage disappears into one daily point; match the interval to the question.

## Practice Exercises

**Exercise 1: Recompute a panel (easy).** Using `l07_monitor.py`'s table, recompute by hand the number of filtered answers on 26 November and the cost difference between 25 and 29 November. Then count the filtered root spans for the 26th directly from `prod/traces.jsonl` and check they agree.

*Hint:* 20% of 50 requests is how many filtered answers? The cost goes from $0.0016 to $0.0019 a day: what is that as a percentage?

**Exercise 2: Label the axis (easy).** Add two gridlines with value labels (for example at 0 and at the threshold) to `chart()`. Regenerate the dashboard and `l08_quality_panel_extra.py`'s panel. Is the known-answers drop easier to see?

**Exercise 3: Fix DEF-OBS-02 (medium).** Make `chart()` in `l08_dashboard.py` handle a single day by drawing one point in the middle of the chart instead of crashing (a `<polyline>` with one point draws nothing, so use a `<circle>`). Run `test_l08_dashboard.py`: the strict `xfail` test now passes unexpectedly and is reported as a failure. Remove the marker and change the assertion to look for `<circle`. Then improve the text alternatives: make `aria-label` also name the highest value and its day, and add a test that the error-rate label mentions 16%.

**Exercise 4: An uncertainty band, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `chart()` and Tuesday's `wilson()` function from `l04_thresholds.py`:

   ```text
   Extend chart() with an optional list of (low, high) pairs and draw them as a light shaded
   band behind the line, using an SVG polygon. Use it for "Known answers correct" with Wilson
   95% intervals from each day's passed and total counts. Keep the rest of the chart unchanged.
   ```
2. **Review:** check the polygon's points go along the top of the band and back along the bottom, that the band uses the same `y()` scale as the line, and that the colour isn't the only way to tell band from line.
3. **Run:** regenerate the panel with `l08_quality_panel_extra.py` (`known_daily()` already returns each day's correct and total counts) and look at how wide the band is on 25 November (5 of 8).
4. **Record:** note any scaling mistake the AI made.

**Exercise 5: Project 3 monitoring view (harder).** Build the Expense Policy Assistant's OBS-2 view (in Phoenix, another platform, or a generated page like `l08_dashboard.py`) with latency, tokens and cost, error rate, refusal rate, filter-block rate and the latest evaluation scores for at least two runs, with thresholds, event markers, denominators and a freshness note. Recompute one number by hand and record it as evidence.

## Knowledge Check

**1. Why should different audiences get different dashboards?**

<details><summary>Answer</summary>

They ask different questions over different time spans: an on-call engineer needs "is it broken right now?", a product owner "is quality improving?", a reviewer "are controls working?", finance "what does it cost?". One dashboard for all serves none well.
</details>

**2. Name six panels for an LLM application's monitoring view.**

<details><summary>Answer</summary>

Online evaluation score (known answers correct), error rate, output-filter block rate, refusal rate, p95 latency and cost per day (with tokens); plus event markers and active alerts.
</details>

**3. Why do event markers matter more for LLM applications than for many other services?**

<details><summary>Answer</summary>

Behaviour often changes at events, including ones nobody on the team triggered, such as a provider's model switch. Markers let readers connect a change in several panels to its cause.
</details>

**4. What does "last 62% of 8" tell a reader that "62%" doesn't?**

<details><summary>Answer</summary>

That the rate is based on only 8 measurements, so it's very uncertain; one answer changes it by more than 12 points (the 95% Wilson interval runs from about 31% to 86%).
</details>

**5. In ShopHelp's dashboard, what pattern pointed at the model change as the cause?**

<details><summary>Answer</summary>

Filter rate, refusal rate, cost (and, on the added panel, known-answer quality) all stepped on 26 November, at the grey model-change marker, while the error spike on the 23rd stood alone.
</details>

**6. What's wrong with starting the known-answers axis at zero, and what's the alternative?**

<details><summary>Answer</summary>

When the values live in a narrow band (say 85% to 100%), they're squeezed into the top of the chart, so a real drop looks small. For a line chart in a narrow band, a focused, clearly labelled axis (such as 60% to 100%) shows change better; bar charts should keep a zero baseline.
</details>

**7. Name four ways to test a dashboard.**

<details><summary>Answer</summary>

Any four of: recompute a number by hand from the source, test missing data, test freshness and staleness warnings, check thresholds match the alert rules, check accessibility.
</details>

**8. Why is the missing-data test marked `xfail(strict=True, raises=ZeroDivisionError)` rather than just `xfail`?**

<details><summary>Answer</summary>

It records a known defect (DEF-OBS-02) precisely: the test is expected to fail only with that exception. A different error would be reported as a real failure, and a fix would make the strict marker fail the run so someone removes it.
</details>

## Glossary

- **Monitoring dashboard:** a visual summary of metrics over time for a specific audience.
- **Panel:** one chart or figure on a dashboard.
- **Threshold line:** a line marking the alert threshold on a chart.
- **Event marker (annotation):** a mark on the time axis for a release, model change or incident.
- **Denominator:** the number of measurements a rate is based on.
- **Freshness / staleness:** how recent the newest data on a dashboard is.
- **SVG:** a text format for vector drawings displayed by browsers.
- **`aria-label`:** an attribute giving a text alternative for screen readers.
- **Focused axis:** an axis that doesn't start at zero, to show changes in a narrow band; must be labelled.
- **Aggregation interval:** the period each point on a chart summarises (an hour, a day).
- **Small multiples:** a grid of small charts sharing the same axes, for comparing many metrics at once.
- **Release view:** a dashboard of evaluation scores by version rather than by day.

## Summary

- Design dashboards for an audience and its questions; keep panels few and purposeful.
- ShopHelp's view covers most of OBS-2: error rate, filter rate, refusal rate, p95 latency and cost, with thresholds, a model-change marker and a freshness note; `l08_quality_panel_extra.py` adds known answers correct (down to 38-50% from 26 November).
- `l08_dashboard.py` built it with the standard library; filter, refusal and cost stepping at the 26 November marker pointed straight at the model change.
- Read dashboards in a fixed routine: freshness, red, steps, denominators, cross-checks, traces.
- Critique and test dashboards like code: recompute a number by hand, handle missing and stale data, match thresholds to alerts, keep them accessible (and make text alternatives tell the real story). `test_l08_dashboard.py` passed three checks and recorded the single-day crash in `chart()` as DEF-OBS-02.
- State the time window, aggregation interval and refresh rate, and match them to the audience.

## Additional Resources

- [Google SRE Book: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/): what to put on dashboards and why simpler is better.
- [Grafana: Dashboard best practices](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/): audience, layout and maintenance advice for monitoring dashboards.
- [W3C WAI: Complex images (charts and graphs)](https://www.w3.org/WAI/tutorials/images/complex/): text alternatives for charts.
