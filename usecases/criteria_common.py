"""Tools and checks shared by use cases that judge a note against criteria.

A policy is a text file with one criterion per line, written "C1: ...".
"""

import re

from sop_harness import Tool

STATUSES = ("Met", "Not Met", "Uncertain")


def _squash(text):
    return " ".join(text.split())


def criteria_ids(policy_text):
    return re.findall(r"^(C\d+):", policy_text, re.M)


def build(read_policy, read_note):
    """Return (TOOLS, CHECKS). `read_note(inputs)` returns the note text."""

    def all_criteria_listed(outputs, context):
        if sorted(outputs["criteria_ids"]) != sorted(criteria_ids(read_policy())):
            return ["criteria_ids must list each criterion in the policy exactly once"]
        return []

    def assessments_complete(outputs, context):
        items = outputs["assessments"]
        errors = []
        if sorted(a["id"] for a in items) != sorted(criteria_ids(read_policy())):
            errors.append("give exactly one assessment for each criterion")
        errors += [f"{a['id']}: status must be one of {STATUSES}"
                   for a in items if a["status"] not in STATUSES]
        return errors

    def quotes_in_note(outputs, context):
        note = _squash(read_note(context["inputs"]))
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

    tools = [
        Tool("read_policy", "Read the coverage policy.", lambda inputs: read_policy()),
        Tool("read_note", "Read the clinical note.", read_note),
    ]
    checks = {
        f.__name__: f
        for f in (all_criteria_listed, assessments_complete, quotes_in_note,
                  recommendation_follows_assessments)
    }
    return tools, checks
