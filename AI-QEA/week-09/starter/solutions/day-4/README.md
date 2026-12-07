# Week 9 · Thursday: solution

The finished `day-4` folder: every file from [Thursday's lesson](../../../day-4-multi-agent-ci-cd.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-4/README.md`](../../day-4/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

You can run it the same way as your own folder (from inside this folder):

```text
python run_pipeline.py --fake
python run_pipeline.py --fake --no-bugs --skip-generate
python -m pytest tests/unit
```

`run_pipeline.py` writes `reports/`, `generated/` and `tests/generated/`. They are outputs, not part of the solution.

For instructors: `week-09/starter/day-4` is generated from this folder with
`python scripts/make_starter.py week-09/starter/solutions/day-4 week-09/starter/day-4`
(run from the course root), and checked with `scripts/check_starter.py`.
