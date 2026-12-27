import json
from pathlib import Path

import pytest

from sop_harness import Harness, load_sop
from sop_harness.__main__ import load_usecase
from sop_harness.models import ScriptedModel

USECASE = Path(__file__).parents[1] / "usecases" / "bariatric"
LABELS = json.loads((USECASE / "labels.json").read_text(encoding="utf-8"))["cases"]
NOTES = Path(__file__).parents[1] / "data" / "mtsamples"


@pytest.mark.parametrize("note_id", sorted(LABELS))
def test_labelled_answer_passes_every_check(note_id):
    if not (NOTES / f"{note_id}.txt").exists():
        pytest.skip("notes not downloaded")
    case = LABELS[note_id]
    usecase = load_usecase(USECASE)
    turns = [
        [["read_policy", {}]],
        [["submit_step", {"criteria_ids": ["C1", "C2", "C3"]}]],
        [["read_note", {}]],
        [["submit_step", {"assessments": case["assessments"]}]],
        [["submit_step", {"recommendation": case["recommendation"], "reason": "label"}]],
    ]
    harness = Harness(load_sop(USECASE / "sop.toml"), usecase.TOOLS, ScriptedModel(turns),
                      checks=usecase.CHECKS, approver=lambda *a: True)
    result = harness.run({"note_id": note_id})
    assert result.status == "completed"
    assert "submit_rejected" not in [e["event"] for e in result.trace]
