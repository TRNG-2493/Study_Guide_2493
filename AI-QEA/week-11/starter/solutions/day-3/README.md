# Week 11 · Wednesday: solution

The finished `day-3` folder: every file from [Wednesday's lesson](../../../day-3-ai-observability-and-enterprise-qe.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-3/README.md`](../../day-3/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

```text
python day3.py traffic --fake
python day3.py dashboard
python -m pytest tests
```

For instructors: `week-11/starter/day-3` is generated from this folder with
`python scripts/make_starter.py week-11/starter/solutions/day-3 week-11/starter/day-3`
(run from the course root), and checked with `scripts/check_starter.py`.
