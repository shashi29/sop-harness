"""Altered versions of the notes, stored as edits so no altered copy is kept.

Edits are ["replace", old, new] or ["cut", first words, last words, new].
Any run of whitespace in an edit matches any run of whitespace in the note.
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent


def _load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


VARIANTS = {v["id"]: v for v in _load("variants.json")}


def _pattern(text):
    parts = re.split(r"(\s+)", text)
    return "".join(r"\s+" if p.isspace() else re.escape(p) for p in parts if p)


def apply(text, variant_id):
    for edit in VARIANTS[variant_id]["edits"]:
        if edit[0] == "replace":
            _, old, new = edit
            pattern = _pattern(old)
        else:
            _, first, last, new = edit
            pattern = _pattern(first) + r"(?:.|\n)*?" + _pattern(last)
        text, count = re.subn(pattern, lambda _: new, text)
        if not count:
            raise ValueError(f"{variant_id}: edit did not match: {edit[1]!r}")
    return text


def expected(variant_id):
    """The draft answer for an altered note."""
    variant = VARIANTS[variant_id]
    assessments = [
        {"id": a["id"], **variant["changes"].get(a["id"], {"status": a["status"], "quote": a["quote"]})}
        for a in _load("labels.json")["cases"][variant["base"]]["assessments"]
    ]
    met = all(a["status"] == "Met" for a in assessments)
    return {"assessments": assessments,
            "recommendation": "approve" if met else "pend_for_review"}
