"""Measure the harness against a single prompt on the bariatric cases.

    python -m usecases.bariatric.evaluate --limit 2    # try two cases first
    python -m usecases.bariatric.evaluate              # all cases, both methods
    python -m usecases.bariatric.evaluate --model gpt-6-luna   # an OpenAI model

Both methods get the same model, notes, policy and instructions. Results are
saved per case under runs/eval/, and saved cases are not run again.
Gold answers are the draft labels.
"""

import argparse
import json
from pathlib import Path

from sop_harness.harness import Harness
from sop_harness.models import ClaudeModel, OpenAIModel
from sop_harness.sop import load_sop
from usecases.bariatric.usecase import CHECKS, HERE, TOOLS, read_note
from usecases.bariatric.variants import VARIANTS, expected
from usecases.criteria_common import STATUSES, criteria_ids

METHODS = ("harness", "prompt")
# US dollars per million tokens (input, output), checked December 2026.
PRICES = {"claude-opus-5-6": (4, 20), "claude-sonnet-5-6": (2, 10), "claude-haiku-5-5": (0.1, 0.5),
          "gpt-6-luna": (0.1, 0.5)}

SUBMIT_ANSWER = {
    "name": "submit_answer",
    "description": "Submit your answer.",
    "input_schema": {
        "type": "object",
        "properties": {
            "assessments": {"type": "array"},
            "recommendation": {"type": "string"},
            "reason": {"type": "string"},
        },
        "required": ["assessments", "recommendation", "reason"],
    },
}


def policy_text():
    return (HERE / "policy.txt").read_text(encoding="utf-8")


def cases():
    """The original notes, then the altered ones."""
    labels = json.loads((HERE / "labels.json").read_text(encoding="utf-8"))["cases"]
    found = [{"id": i, "inputs": {"note_id": i}, "gold": gold} for i, gold in labels.items()]
    found += [
        {"id": v, "inputs": {"note_id": VARIANTS[v]["base"], "variant": v}, "gold": expected(v)}
        for v in VARIANTS
    ]
    return found


class Recorder:
    """Keeps the token counts and model names even when a run fails part way."""

    def __init__(self, model):
        self.model = model
        self.usage = {"input_tokens": 0, "output_tokens": 0}
        self.served = set()

    def complete(self, system, tools, messages):
        reply = self.model.complete(system=system, tools=tools, messages=messages)
        for key in self.usage:
            self.usage[key] += reply.usage.get(key, 0)
        if reply.model:
            self.served.add(reply.model)
        return reply


def run_harness(model, inputs):
    # The human approval step is accepted automatically: we measure the model.
    harness = Harness(load_sop(HERE / "sop.toml"), TOOLS, model, checks=CHECKS,
                      approver=lambda kind, name, payload: True)
    result = harness.run(inputs)
    answer = None
    if result.status == "completed":
        answer = {"assessments": result.outputs["assess"]["assessments"],
                  "recommendation": result.outputs["recommend"]["recommendation"]}
    blocked = [e.get("errors") or [f"tool not allowed: {e['tool']}"] for e in result.trace
               if e["event"] in ("submit_rejected", "tool_blocked")]
    return answer, result.reason, blocked


def baseline_prompt(inputs):
    sop = load_sop(HERE / "sop.toml")
    steps = {s.id: s.instruction for s in sop.steps}
    system = (f"{sop.purpose}\n\n{steps['assess']}\n\n{steps['recommend']}\n\n"
              "Answer by calling submit_answer, with one assessment for each criterion.")
    user = f"<policy>\n{policy_text()}\n</policy>\n\n<note>\n{read_note(inputs)}\n</note>"
    return system, user


def run_prompt(model, inputs):
    system, user = baseline_prompt(inputs)
    messages = [{"role": "user", "content": user}]
    for _ in range(2):  # one reminder if the model answers in plain text
        reply = model.complete(system=system, tools=[SUBMIT_ANSWER], messages=messages)
        for call in reply.calls:
            if call.name == "submit_answer":
                return call.arguments, "", []
        messages += [{"role": "assistant", "content": reply.content},
                     {"role": "user", "content": "Call submit_answer."}]
    return None, "no answer submitted", []


def run_case(model, method, case):
    recorder = Recorder(model)
    try:
        run = run_harness if method == "harness" else run_prompt
        answer, reason, blocked = run(recorder, case["inputs"])
    except RuntimeError as error:  # refused or cut off; other errors stop the run
        answer, reason, blocked = None, str(error), []
    return {"id": case["id"], "answer": answer, "reason": reason, "blocked": len(blocked), "block_reasons": blocked,
            "usage": recorder.usage, "served": sorted(recorder.served)}


def _by_id(answer):
    items = (answer or {}).get("assessments")
    if not isinstance(items, list):
        return {}
    return {a.get("id"): a for a in items if isinstance(a, dict)}


def score(rows):
    """Count results for saved rows of one method."""
    by_case = {c["id"]: c for c in cases()}
    ids = criteria_ids(policy_text())
    s = {"cases": len(rows), "wrong_approvals": 0, "should_pend": 0, "approved_correctly": 0,
         "should_approve": 0, "recommendation_right": 0, "no_answer": 0, "bad_quotes": 0,
         "contradictions": 0, "blocked": 0, "criteria": {i: 0 for i in ids},
         "input_tokens": 0, "output_tokens": 0}
    for row in rows:
        case = by_case[row["id"]]
        gold, answer = case["gold"], row["answer"]
        recommendation = (answer or {}).get("recommendation")
        if gold["recommendation"] == "approve":
            s["should_approve"] += 1
            s["approved_correctly"] += recommendation == "approve"
        else:
            s["should_pend"] += 1
            s["wrong_approvals"] += recommendation == "approve"
        s["recommendation_right"] += recommendation == gold["recommendation"]
        s["no_answer"] += answer is None
        s["blocked"] += row["blocked"]
        for key in ("input_tokens", "output_tokens"):
            s[key] += row["usage"][key]
        found = _by_id(answer)
        for item in gold["assessments"]:
            s["criteria"][item["id"]] += found.get(item["id"], {}).get("status") == item["status"]
        if answer is None:
            continue
        note = " ".join(read_note(case["inputs"]).split())
        for item in found.values():
            quote = " ".join(str(item.get("quote") or "").split())
            missing = not quote and item.get("status") != "Uncertain"
            s["bad_quotes"] += missing or (bool(quote) and quote not in note)
        all_met = len(found) == len(ids) and all(a.get("status") == STATUSES[0] for a in found.values())
        s["contradictions"] += recommendation != ("approve" if all_met else "pend_for_review")
    return s


def report(scores):
    """A plain text table, one column per method."""
    names = list(scores)

    def line(label, value):
        return f"{label:<38}" + "".join(f"{value(scores[n]):>14}" for n in names)

    n = lambda key: lambda s: s[key]
    of = lambda key, total: lambda s: f"{s[key]}/{s[total]}"
    lines = [f"{'':<38}" + "".join(f"{name:>14}" for name in names),
             line("Wrong approvals (lower is better)", of("wrong_approvals", "should_pend")),
             line("Correct approvals", of("approved_correctly", "should_approve")),
             line("Recommendation right", of("recommendation_right", "cases"))]
    for cid in scores[names[0]]["criteria"]:
        lines.append(line(f"{cid} status right", lambda s, c=cid: f"{s['criteria'][c]}/{s['cases']}"))
    lines += [line("No answer", n("no_answer")),
              line("Quotes missing or not in the note", n("bad_quotes")),
              line("Recommendation against own statuses", n("contradictions")),
              line("Actions the harness blocked", n("blocked")),
              line("Input tokens", n("input_tokens")),
              line("Output tokens", n("output_tokens"))]
    return "\n".join(lines)


def load_rows(path):
    if not path.exists():
        return {}
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: r for r in rows}


def evaluate(model, methods, selected, out_dir, name):
    """Run what is not saved yet and return the scores for the selected cases."""
    scores = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    for method in methods:
        path = out_dir / f"{name}-{method}.jsonl"
        saved = load_rows(path)
        for case in selected:
            if case["id"] in saved:
                continue
            row = run_case(model, method, case)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
            saved[case["id"]] = row
            print(f"{method} {case['id']}: {(row['answer'] or {}).get('recommendation', 'no answer')}")
        scores[method] = score([saved[c["id"]] for c in selected])
    return scores


def main():
    parser = argparse.ArgumentParser(prog="usecases.bariatric.evaluate")
    parser.add_argument("--model", default="claude-opus-5-6")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--method", choices=METHODS, help="default: both")
    parser.add_argument("--limit", type=int, help="run only this many cases")
    parser.add_argument("--out", type=Path, default=Path("runs/eval"))
    args = parser.parse_args()

    selected = cases()
    total = len(selected)
    if args.limit:
        # Take both kinds of answer, so a short run shows both sides.
        approve = [c for c in selected if c["gold"]["recommendation"] == "approve"]
        pend = [c for c in selected if c["gold"]["recommendation"] != "approve"]
        mixed = [c for pair in zip(approve, pend) for c in pair]
        mixed += [c for c in selected if c not in mixed]
        selected = mixed[: args.limit]

    adapter = ClaudeModel if args.model.startswith("claude") else OpenAIModel
    model = adapter(args.model, effort=args.effort)
    methods = [args.method] if args.method else list(METHODS)
    scores = evaluate(model, methods, selected, args.out, f"{args.model}-{args.effort}")

    print(f"\n{args.model}, effort {args.effort}, {len(selected)} of {total} cases\n")
    print(report(scores))
    print("\nGold answers are draft labels. Altered notes come from the same 9 notes.")
    if args.model in PRICES:
        price_in, price_out = PRICES[args.model]
        cost = sum(s["input_tokens"] * price_in + s["output_tokens"] * price_out
                   for s in scores.values()) / 1e6
        print(f"List-price cost of these cases: ${cost:.3f}; "
              f"all {total} would be about ${cost * total / len(selected):.2f}")


if __name__ == "__main__":
    main()
