"""Bariatric surgery criteria against real sample notes from mtsamples.com.

The notes are not stored in the repo. Get them with `python fetch_notes.py`.
"""

from pathlib import Path

from usecases.bariatric.variants import VARIANTS, apply
from usecases.criteria_common import build

HERE = Path(__file__).parent
NOTES = HERE.parents[1] / "data" / "mtsamples"


def read_note(inputs):
    path = NOTES / f"{int(inputs['note_id'])}.txt"
    if not path.exists():
        raise FileNotFoundError("note missing: run usecases/bariatric/fetch_notes.py")
    text = path.read_text(encoding="utf-8")
    variant = inputs.get("variant")
    if not variant:
        return text
    if VARIANTS[variant]["base"] != str(inputs["note_id"]):
        raise ValueError(f"{variant} does not belong to note {inputs['note_id']}")
    return apply(text, variant)


TOOLS, CHECKS = build(lambda: (HERE / "policy.txt").read_text(encoding="utf-8"), read_note)
