"""The runner. The SOP is enforced here, not requested in a prompt.

For each step the model sees only that step's tools plus `submit_step`.
A step ends only when the submitted outputs have the right types, the required
tools have run, every check passes and (if asked for) a person approves.
"""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

SUBMIT = "submit_step"

_PYTHON_TYPES = {
    "string": str,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


@dataclass
class RunResult:
    status: str  # "completed", "failed" or "rejected"
    outputs: dict = field(default_factory=dict)  # step id -> outputs
    trace: list = field(default_factory=list)
    reason: str = ""
    usage: dict = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})


def _submit_schema(step):
    return {
        "name": SUBMIT,
        "description": "Submit the outputs of the current step. Call this once the step is done.",
        "input_schema": {
            "type": "object",
            "properties": {name: {"type": kind} for name, kind in step.outputs.items()},
            "required": list(step.outputs),
        },
    }


def _type_errors(step, outputs):
    errors = []
    for name, kind in step.outputs.items():
        value = outputs.get(name)
        wrong = not isinstance(value, _PYTHON_TYPES[kind]) or (
            kind == "number" and isinstance(value, bool)
        )
        if wrong:
            errors.append(f"'{name}' is required and must be of type {kind}")
    return errors


class Harness:
    def __init__(self, sop, tools, model, checks=None, approver=None, trace_path=None):
        self.sop = sop
        self.tools = {t.name: t for t in tools}
        self.model = model
        self.checks = checks or {}
        # With no approver, anything that needs approval is refused.
        self.approver = approver or (lambda kind, name, payload: False)
        self.trace_path = Path(trace_path) if trace_path else None
        self._validate()

    def _validate(self):
        if SUBMIT in self.tools:
            raise ValueError(f"'{SUBMIT}' is reserved")
        for step in self.sop.steps:
            for name in step.tools:
                if name not in self.tools:
                    raise ValueError(f"step {step.id}: unknown tool {name!r}")
            for name in step.checks:
                if name not in self.checks:
                    raise ValueError(f"step {step.id}: unknown check {name!r}")

    def run(self, inputs):
        result = RunResult(status="completed")
        for step in self.sop.steps:
            status, reason = self._run_step(step, inputs, result)
            if status != "completed":
                result.status, result.reason = status, reason
                break
        self._log(result, "run_end", status=result.status, reason=result.reason)
        return result

    def _log(self, result, event, **data):
        entry = {"time": round(time.time(), 3), "event": event, **data}
        result.trace.append(entry)
        if self.trace_path:
            self.trace_path.parent.mkdir(parents=True, exist_ok=True)
            with self.trace_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, default=str) + "\n")

    def _run_step(self, step, inputs, result):
        self._log(result, "step_start", step=step.id)
        system = (
            f"You are carrying out this procedure: {self.sop.purpose}\n"
            f"Current step: {step.id}\n{step.instruction}\n"
            f"When the step is done, call {SUBMIT}. Do only this step."
        )
        context = {"inputs": inputs, "earlier_steps": result.outputs}
        messages = [{"role": "user", "content": json.dumps(context, default=str)}]
        schemas = [self.tools[n].schema() for n in step.tools] + [_submit_schema(step)]
        succeeded = set()

        for _ in range(step.max_turns):
            reply = self.model.complete(system=system, tools=schemas, messages=messages)
            for key in result.usage:
                result.usage[key] += reply.usage.get(key, 0)
            messages.append({"role": "assistant", "content": reply.content})

            if not reply.calls:
                self._log(result, "no_tool_call", step=step.id)
                messages.append({"role": "user", "content": f"Call {SUBMIT} to finish the step."})
                continue

            responses, outcome = [], None
            # Run ordinary tools before a submit sent in the same turn.
            for call in sorted(reply.calls, key=lambda c: c.name == SUBMIT):
                if call.name == SUBMIT:
                    if outcome:
                        text, ok = "Step already submitted.", False
                    else:
                        outcome, text, ok = self._submit(step, inputs, result, call, succeeded)
                else:
                    text, ok = self._call_tool(step, inputs, result, call)
                    if ok:
                        succeeded.add(call.name)
                responses.append(
                    {"type": "tool_result", "tool_use_id": call.id, "content": text, "is_error": not ok}
                )

            if outcome:
                return outcome
            messages.append({"role": "user", "content": responses})

        self._log(result, "step_failed", step=step.id, reason="turn limit reached")
        return "failed", f"step {step.id}: turn limit reached"

    def _call_tool(self, step, inputs, result, call):
        if call.name not in step.tools:
            self._log(result, "tool_blocked", step=step.id, tool=call.name)
            return f"Tool '{call.name}' is not allowed in this step.", False
        tool = self.tools[call.name]
        if tool.approval and not self.approver("tool", call.name, call.arguments):
            self._log(result, "tool_refused", step=step.id, tool=call.name)
            return "A person refused this call.", False
        try:
            text = str(tool.func(inputs, **call.arguments))
        except Exception as error:  # the model gets the error and may retry
            self._log(result, "tool_error", step=step.id, tool=call.name, error=repr(error))
            return f"Error: {error}", False
        self._log(result, "tool_call", step=step.id, tool=call.name,
                  arguments=call.arguments, output=text[:2000])
        return text, True

    def _submit(self, step, inputs, result, call, succeeded):
        """Return (step outcome or None, message for the model, accepted)."""
        outputs = call.arguments
        errors = _type_errors(step, outputs)
        errors += [f"tool '{n}' must succeed first" for n in step.must_call if n not in succeeded]
        if not errors:
            context = {"inputs": inputs, "earlier_steps": result.outputs}
            for name in step.checks:
                try:
                    errors += self.checks[name](outputs, context) or []
                except Exception as error:  # malformed nested output
                    errors.append(f"check {name} could not read the outputs: {error!r}")
        if errors:
            self._log(result, "submit_rejected", step=step.id, errors=errors)
            return None, "Not accepted:\n- " + "\n- ".join(errors), False
        if step.approval and not self.approver("step", step.id, outputs):
            self._log(result, "step_refused", step=step.id, outputs=outputs)
            return ("rejected", f"step {step.id}: not approved"), "A person did not approve.", False
        result.outputs[step.id] = outputs
        self._log(result, "step_done", step=step.id, outputs=outputs)
        return ("completed", ""), "Accepted.", True
