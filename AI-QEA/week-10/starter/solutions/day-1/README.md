# Week 10 · Monday: solution

The finished `day-1` folder: every file from [Monday's lesson](../../../day-1-llm-and-chatbot-testing-fundamentals.md) is pasted in. Compare your files with these when you're stuck.

**What each file does, and how they call each other:** see the file guide in [`../../day-1/README.md`](../../day-1/README.md#how-it-fits-together) and [`../../shared/README.md`](../../shared/README.md).

Run it the same way as your own folder (from inside this folder):

```text
python day1.py ask "Where is order 67890?" --fake
python -m pytest tests
python -m pytest tests --live
```

For instructors: `week-10/starter/day-1` is generated from this folder with
`python scripts/make_starter.py week-10/starter/solutions/day-1 week-10/starter/day-1`
(run from the course root), and checked with `scripts/check_starter.py`.
