"""SOP files: a TOML list of steps, run in order."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

FIELD_TYPES = ("string", "number", "boolean", "array", "object")


@dataclass(frozen=True)
class Step:
    id: str
    instruction: str
    outputs: dict          # field name -> one of FIELD_TYPES
    tools: tuple = ()      # tools the model may use in this step
    must_call: tuple = ()  # tools that must succeed before the step can finish
    checks: tuple = ()     # names of check functions run on the outputs
    approval: bool = False  # a person must accept the outputs
    max_turns: int = 6


@dataclass(frozen=True)
class SOP:
    name: str
    purpose: str
    steps: tuple = field(default_factory=tuple)


def load_sop(path):
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    steps = []
    for raw in data.get("steps", []):
        step = Step(
            id=raw["id"],
            instruction=raw["instruction"].strip(),
            outputs=dict(raw["outputs"]),
            tools=tuple(raw.get("tools", [])),
            must_call=tuple(raw.get("must_call", [])),
            checks=tuple(raw.get("checks", [])),
            approval=raw.get("approval", False),
            max_turns=raw.get("max_turns", 6),
        )
        bad = [t for t in step.outputs.values() if t not in FIELD_TYPES]
        if bad:
            raise ValueError(f"step {step.id}: unknown output type {bad[0]!r}")
        missing = set(step.must_call) - set(step.tools)
        if missing:
            raise ValueError(f"step {step.id}: must_call not in tools: {sorted(missing)}")
        steps.append(step)
    if not steps:
        raise ValueError("an SOP needs at least one step")
    if len({s.id for s in steps}) != len(steps):
        raise ValueError("step ids must be unique")
    return SOP(name=data["name"], purpose=data["purpose"].strip(), steps=tuple(steps))
