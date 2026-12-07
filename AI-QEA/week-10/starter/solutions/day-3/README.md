# Week 10 · Wednesday: solution

The finished `day-3` folder: every file from [Wednesday's lesson](../../../day-3-rag-and-evaluation-frameworks.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-3/README.md`](../../day-3/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

```text
python day3.py retrieval
python day3.py report --fake
python -m pytest tests
```

`report` writes `reports/`: an output, not part of the solution.

For instructors: `week-10/starter/day-3` is generated from this folder with
`python scripts/make_starter.py week-10/starter/solutions/day-3 week-10/starter/day-3`
(run from the course root), and checked with `scripts/check_starter.py`.
