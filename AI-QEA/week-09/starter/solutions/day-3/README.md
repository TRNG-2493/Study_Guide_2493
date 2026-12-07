# Week 9 · Wednesday: solution

The finished `day-3` folder: every file from [Wednesday's lesson](../../../day-3-api-testing-agents.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-3/README.md`](../../day-3/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

You can run it the same way as your own folder (from inside this folder):

```text
python day3.py plan --fake
python day3.py test-api --no-bugs
python day3.py test-api
python day3.py contract
python -m pytest tests/unit
```

`plan` writes `generated/SHOP-30.api_plan.json`. It's an output, not part of the solution: delete it to start again.

For instructors: `week-09/starter/day-3` is generated from this folder with
`python scripts/make_starter.py week-09/starter/solutions/day-3 week-09/starter/day-3`
(run from the course root), and checked with `scripts/check_starter.py`.
