# Week 10 · Monday: solution

The finished `day-1` folder: the five test files from [Monday's lesson](../../../day-1-llm-and-chatbot-testing-fundamentals.md) are filled in. Everything else is the same as your own folder. Compare your files with these when you're stuck.

**What each file does:** see [`../../day-1/README.md`](../../day-1/README.md) and [`../../shared/README.md`](../../shared/README.md).

Run it the same way as your own folder, from inside this folder:

```powershell
python -m pytest tests
```

Add `--live` to use the real model (Claude Code). You should see `17 passed`.

For instructors: keep `week-10/starter/day-1` in step with this folder by hand (provided files identical,
student files as one-line TODO files), then check it from the course root with
`python scripts/check_starter.py week-10/starter/day-1 week-10/starter/solutions/day-1` and
`python scripts/check_lesson_code.py week-10/day-1-llm-and-chatbot-testing-fundamentals.md week-10/starter/solutions/day-1`.
