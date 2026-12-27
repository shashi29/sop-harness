"""python -m sop_harness usecases/coverage_check [--model claude]

A use case is a folder with sop.toml, usecase.py (TOOLS, CHECKS), input.json
and, for offline runs, script.json.
"""

import argparse
import importlib.util
import json
from pathlib import Path

from .harness import Harness
from .models import ClaudeModel, OpenAIModel, ScriptedModel
from .sop import load_sop


def load_usecase(folder):
    spec = importlib.util.spec_from_file_location("usecase", folder / "usecase.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ask(kind, name, payload):
    print(f"\nApproval needed for {kind} '{name}':\n{json.dumps(payload, indent=2)}")
    return input("Approve? [y/N] ").strip().lower() == "y"


def main():
    parser = argparse.ArgumentParser(prog="sop_harness")
    parser.add_argument("usecase", type=Path)
    parser.add_argument("--model", default="scripted", choices=["scripted", "claude", "openai"])
    parser.add_argument("--trace", type=Path, default=Path("runs/trace.jsonl"))
    args = parser.parse_args()

    def read(name):
        return json.loads((args.usecase / name).read_text(encoding="utf-8"))

    usecase = load_usecase(args.usecase)
    if args.model == "scripted":
        model = ScriptedModel(read("script.json"))
    else:
        model = ClaudeModel() if args.model == "claude" else OpenAIModel()
    harness = Harness(
        load_sop(args.usecase / "sop.toml"), usecase.TOOLS, model,
        checks=usecase.CHECKS, approver=ask, trace_path=args.trace,
    )
    result = harness.run(read("input.json"))
    print(json.dumps({"status": result.status, "reason": result.reason,
                      "outputs": result.outputs, "usage": result.usage}, indent=2))


if __name__ == "__main__":
    main()
