# Week 11 · Tuesday: solution

The finished `day-2` folder: every file from [Tuesday's lesson](../../../day-2-ai-ci-cd-and-quality-gates.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-2/README.md`](../../day-2/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

```text
python run_pipeline.py --fake
python run_pipeline.py --v2
python -m pytest tests
```

For instructors: `week-11/starter/day-2` is generated from this folder with
`python scripts/make_starter.py week-11/starter/solutions/day-2 week-11/starter/day-2`
(run from the course root), and checked with `scripts/check_starter.py`.
