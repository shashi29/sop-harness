import json
from pathlib import Path

import pytest

from sop_harness import Harness, SOP, Step, Tool, load_sop
from sop_harness.__main__ import load_usecase
from sop_harness.models import ScriptedModel

USECASE = Path(__file__).parents[1] / "usecases" / "coverage_check"


def one_step(**kwargs):
    step = Step(id="s", instruction="do it", outputs={"answer": "string"}, **kwargs)
    return SOP(name="t", purpose="test", steps=(step,))


def make(sop, turns, tools=(), **kwargs):
    return Harness(sop, list(tools), ScriptedModel(turns), **kwargs)


def events(result):
    return [e["event"] for e in result.trace]


DONE = ["submit_step", {"answer": "x"}]


def test_tool_outside_the_step_is_not_run():
    ran = []
    tool = Tool("delete", "d", lambda inputs: ran.append(1))
    harness = make(one_step(), [[["delete", {}]], [DONE]], tools=[tool])
    result = harness.run({})
    assert result.status == "completed" and not ran
    assert "tool_blocked" in events(result)


def test_required_tool_must_succeed_before_submit():
    tool = Tool("look", "l", lambda inputs: "seen")
    sop = one_step(tools=("look",), must_call=("look",))
    result = make(sop, [[DONE], [["look", {}]], [DONE]], tools=[tool]).run({})
    assert result.status == "completed"
    assert events(result).count("submit_rejected") == 1


def test_wrong_type_is_rejected_until_the_turn_limit():
    bad = ["submit_step", {"answer": 5}]
    result = make(one_step(max_turns=2), [[bad], [bad]]).run({})
    assert result.status == "failed" and result.outputs == {}


def test_approval_defaults_to_refused():
    result = make(one_step(approval=True), [[DONE]]).run({})
    assert result.status == "rejected" and result.outputs == {}


def test_tool_needing_approval_is_not_run_when_refused():
    ran = []
    tool = Tool("send", "s", lambda inputs: ran.append(1), approval=True)
    harness = make(one_step(tools=("send",)), [[["send", {}]], [DONE]], tools=[tool])
    assert harness.run({}).status == "completed" and not ran


def test_unknown_tool_in_sop_fails_early():
    with pytest.raises(ValueError):
        make(one_step(tools=("missing",)), [])


def test_coverage_demo_rejects_the_invented_quote(tmp_path):
    usecase = load_usecase(USECASE)
    script = json.loads((USECASE / "script.json").read_text(encoding="utf-8"))
    harness = make(
        load_sop(USECASE / "sop.toml"), script, tools=usecase.TOOLS,
        checks=usecase.CHECKS, approver=lambda *a: True, trace_path=tmp_path / "t.jsonl",
    )
    result = harness.run({"note_file": "note.txt"})
    assert result.status == "completed"
    assert result.outputs["recommend"]["recommendation"] == "pend_for_review"
    rejected = [e for e in result.trace if e["event"] == "submit_rejected"]
    assert rejected[0]["errors"] == ["C3: the quote is not in the note"]
    assert (tmp_path / "t.jsonl").exists()
