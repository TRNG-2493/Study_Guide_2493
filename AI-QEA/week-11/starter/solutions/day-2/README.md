# Week 11 · Tuesday: solution

The finished `day-2` folder: every file from [Tuesday's lesson](../../../day-2-ai-ci-cd-and-quality-gates.md) is pasted in. Compare your files with these when you're stuck.

**What each file does:** see [`../../day-2/README.md`](../../day-2/README.md).

```text
python run_pipeline.py              # Pipeline passed.
python run_pipeline.py --model v2   # Pipeline FAILED (exit 4): G-001 regressed
python -m pytest tests              # 6 passed
```

For instructors: keep `week-11/starter/day-2` in step with this folder by hand (provided files identical,
student files as one-line TODO files), then check it from the course root with
`python scripts/check_starter.py week-11/starter/day-2 week-11/starter/solutions/day-2`.
