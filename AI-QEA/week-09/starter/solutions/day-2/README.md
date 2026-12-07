# Week 9 · Tuesday: solution

The finished `day-2` folder: every file from [Tuesday's lesson](../../../day-2-test-design-and-automation-agents.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-2/README.md`](../../day-2/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

You can run it the same way as your own folder (from inside this folder):

```text
python day2.py build --fake
python day2.py test-shop --no-bugs
python day2.py test-shop
python -m pytest tests/unit
```

`build` writes `generated/` and `tests/generated/`; `enhance ... --yes` writes `data/approved/`. These are outputs, not part of the solution: delete them to start again.

For instructors: `week-09/starter/day-2` is generated from this folder with
`python scripts/make_starter.py week-09/starter/solutions/day-2 week-09/starter/day-2`
(run from the course root), and checked with `scripts/check_starter.py`.
