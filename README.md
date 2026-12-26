# sop-harness

Give it an SOP, tools and checks. It runs a model through the SOP one step at a
time and enforces the rules in code. See [docs/design.md](docs/design.md).

**Status:** early. Tested offline with a scripted model only; there are no model
results yet. The coverage example uses an invented policy and note.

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

## A use case is a folder

- `sop.toml`: the steps
- `usecase.py`: `TOOLS` and `CHECKS`
- `input.json`: the case to run
- `script.json`: replies for offline runs
