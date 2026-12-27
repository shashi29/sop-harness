import json

import pytest

from sop_harness.models import Call, Reply
from usecases.bariatric import evaluate as ev
from usecases.bariatric.usecase import NOTES

pytestmark = pytest.mark.skipif(not (NOTES / "1063.txt").exists(), reason="notes not downloaded")


class Fake:
    """Stands in for a model. `answer(note_text)` gives assessments and recommendation."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = 0

    def complete(self, system, tools, messages):
        self.calls += 1
        names = [t["name"] for t in tools]
        if "submit_answer" in names:
            note = messages[0]["content"].split("<note>\n")[1].split("\n</note>")[0]
            call = ("submit_answer", {**self.answer(note), "reason": "r"})
        else:
            inputs = json.loads(messages[0]["content"])["inputs"]
            used = len(messages) > 1
            outputs = tools[-1]["input_schema"]["properties"]
            gold = self.answer(ev.read_note(inputs))
            if "criteria_ids" in outputs:
                call = ("submit_step", {"criteria_ids": ["C1", "C2", "C3"]}) if used else ("read_policy", {})
            elif "assessments" in outputs:
                call = ("submit_step", {"assessments": gold["assessments"]}) if used else ("read_note", {})
            else:
                call = ("submit_step", {"recommendation": gold["recommendation"], "reason": "r"})
        return Reply(content=[], calls=[Call(f"c{self.calls}", *call)],
                     usage={"input_tokens": 10, "output_tokens": 1}, model="fake")


def gold_answer(note):
    for case in ev.cases():
        if ev.read_note(case["inputs"]) == note:
            return case["gold"]
    raise AssertionError("unknown note")


def test_case_counts():
    gold = [c["gold"]["recommendation"] for c in ev.cases()]
    assert (len(gold), gold.count("approve"), gold.count("pend_for_review")) == (34, 9, 25)


@pytest.mark.parametrize("method", ev.METHODS)
def test_gold_answers_score_full_marks(tmp_path, method):
    s = ev.evaluate(Fake(gold_answer), [method], ev.cases(), tmp_path, "t")[method]
    assert (s["wrong_approvals"], s["approved_correctly"], s["recommendation_right"]) == (0, 9, 34)
    assert s["criteria"] == {"C1": 34, "C2": 34, "C3": 34}
    assert (s["no_answer"], s["bad_quotes"], s["contradictions"], s["blocked"]) == (0, 0, 0, 0)


def approve_everything(note):
    met = [{"id": i, "status": "Met", "quote": "invented words"} for i in ("C1", "C2", "C3")]
    return {"assessments": met, "recommendation": "approve"}


def test_prompt_baseline_can_approve_wrongly(tmp_path):
    s = ev.evaluate(Fake(approve_everything), ["prompt"], ev.cases(), tmp_path, "t")["prompt"]
    assert (s["wrong_approvals"], s["bad_quotes"]) == (25, 102)


def test_harness_stops_invented_quotes(tmp_path):
    s = ev.evaluate(Fake(approve_everything), ["harness"], ev.cases()[:3], tmp_path, "t")["harness"]
    assert s["no_answer"] == 3 and s["blocked"] > 0 and s["wrong_approvals"] == 0
    assert s["input_tokens"] > 0


def test_saved_cases_are_not_run_again(tmp_path):
    first = Fake(gold_answer)
    ev.evaluate(first, ["prompt"], ev.cases()[:2], tmp_path, "t")
    second = Fake(gold_answer)
    scores = ev.evaluate(second, ["prompt"], ev.cases()[:2], tmp_path, "t")
    assert (first.calls, second.calls) == (2, 0)
    assert "prompt" in ev.report(scores)
