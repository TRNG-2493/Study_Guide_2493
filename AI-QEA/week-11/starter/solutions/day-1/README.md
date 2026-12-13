# Week 11 · Monday: solution

The finished `day-1` folder: every file from [Monday's lesson](../../../day-1-responsible-ai-testing.md) is pasted in. Compare your files with these when you're stuck.

**What each file does:** see [`../../day-1/README.md`](../../day-1/README.md).

```text
python day1.py variants
python day1.py fairness
python day1.py safety
python day1.py run runs/baseline.json
python day1.py run runs/candidate.json --v2
python day1.py compare runs/baseline.json runs/candidate.json
python -m pytest tests          # 7 passed
```

For instructors: keep `week-11/starter/day-1` in step with this folder by hand (provided files identical,
student files as one-line TODO files), then check it from the course root with
`python scripts/check_starter.py week-11/starter/day-1 week-11/starter/solutions/day-1`.
