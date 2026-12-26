"""Tools and checks for the coverage check.

The policy and note here are INVENTED placeholders, not CMS text or patient data.
"""

from pathlib import Path

from sop_harness import Tool

HERE = Path(__file__).parent
STATUSES = ("Met", "Not Met", "Uncertain")


def _policy():
    return (HERE / "policy.txt").read_text(encoding="utf-8")


def _criteria_ids():
    return [line.split(":")[0] for line in _policy().splitlines() if line.startswith("C")]


def _note(inputs):
    return (HERE / inputs["note_file"]).read_text(encoding="utf-8")


def _squash(text):
    return " ".join(text.split())


def all_criteria_listed(outputs, context):
    if sorted(outputs["criteria_ids"]) != sorted(_criteria_ids()):
        return ["criteria_ids must list each criterion in the policy exactly once"]
    return []


def assessments_complete(outputs, context):
    errors = []
    items = outputs["assessments"]
    if sorted(a["id"] for a in items) != sorted(_criteria_ids()):
        errors.append("give exactly one assessment for each criterion")
    errors += [f"{a['id']}: status must be one of {STATUSES}"
               for a in items if a["status"] not in STATUSES]
    return errors


def quotes_in_note(outputs, context):
    note = _squash(_note(context["inputs"]))
    errors = []
    for item in outputs["assessments"]:
        quote = _squash(item.get("quote", ""))
        if item["status"] != "Uncertain" and not quote:
            errors.append(f"{item['id']}: {item['status']} needs a quote from the note")
        elif quote and quote not in note:
            errors.append(f"{item['id']}: the quote is not in the note")
    return errors


def recommendation_follows_assessments(outputs, context):
    statuses = [a["status"] for a in context["earlier_steps"]["assess"]["assessments"]]
    expected = "approve" if all(s == "Met" for s in statuses) else "pend_for_review"
    if outputs["recommendation"] != expected:
        return [f"with these assessments the recommendation must be '{expected}'"]
    return []


TOOLS = [
    Tool("read_policy", "Read the coverage policy.", lambda inputs: _policy()),
    Tool("read_note", "Read the clinical note.", _note),
]

CHECKS = {
    f.__name__: f
    for f in (all_criteria_listed, assessments_complete, quotes_in_note,
              recommendation_follows_assessments)
}
