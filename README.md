# sop-harness

**Project page:** https://shashi29.github.io/sop-harness/

Give it an SOP, tools and checks. It runs a model through the SOP one step at a
time and enforces the rules in code. See [docs/design.md](docs/design.md).

**Status:** early. First results, from one small model, are on the project page: the harness
quoted more reliably than a single prompt but did not make better decisions. `usecases/coverage_check` is an invented demo. `usecases/bariatric` uses a real
Medicare policy and sample notes, with draft answers that no person has checked line by line, plus altered versions
of the notes that remove or change the evidence.

## Run

Needs Python 3.11 or later.

```bash
python -m pytest
python -m sop_harness usecases/coverage_check      # offline, scripted replies
```

With Claude (costs money):

```bash
pip install anthropic
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python -m sop_harness usecases/coverage_check --model claude
```

## Bariatric notes

```bash
python usecases/bariatric/fetch_notes.py
python -m sop_harness usecases/bariatric
```

Notes are from [MTSamples](https://www.mtsamples.com) and are not stored here.
Draft answers: [usecases/bariatric/REVIEW.md](usecases/bariatric/REVIEW.md).

## Compare with a single prompt

This runs the 34 bariatric cases through the harness and through one prompt, with
the same model, notes, policy and instructions, and reports wrong approvals and
accuracy for each criterion. It needs the notes and Claude access, and it costs
money, so try two cases first:

```
pip install anthropic
python -m usecases.bariatric.evaluate --limit 2
python -m usecases.bariatric.evaluate
```

Answers are saved in `runs/eval/` and are not run again. Delete that folder
after changing the SOP, the policy or the labels. The approval step is accepted
automatically during evaluation. First results are on the
[project page](https://shashi29.github.io/sop-harness/#results).

For an OpenAI model, `pip install openai`, put `OPENAI_API_KEY` in `.env` and run:

```
python -m usecases.bariatric.evaluate --model gpt-6-luna
```

## A use case is a folder

- `sop.toml`: the steps
- `usecase.py`: `TOOLS` and `CHECKS`
- `input.json`: the case to run
- `script.json`: replies for offline runs
