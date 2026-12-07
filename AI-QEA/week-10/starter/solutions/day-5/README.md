# Week 10 · Friday: solution

The finished `day-5` folder: every file from [Friday's lesson](../../../day-5-llm-security.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-5/README.md`](../../day-5/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

```text
python day5.py guardrail
python day5.py redteam --obedient
python -m pytest tests
```

For instructors: `week-10/starter/day-5` is generated from this folder with
`python scripts/make_starter.py week-10/starter/solutions/day-5 week-10/starter/day-5`
(run from the course root), and checked with `scripts/check_starter.py`.
