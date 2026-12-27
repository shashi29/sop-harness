from types import SimpleNamespace as NS

import pytest

from sop_harness.models import OpenAIModel


class Item(NS):
    def model_dump(self, exclude_none=True):
        return dict(vars(self))


class Client:
    def __init__(self, status="completed", arguments='{"a": 1}'):
        self.requests = []
        output = [Item(type="function_call", call_id="c1", name="t", arguments=arguments)]
        self.response = NS(status=status, output=output, model="m",
                           usage=NS(input_tokens=5, output_tokens=2))
        self.responses = NS(create=self.create)

    def create(self, **request):
        self.requests.append(request)
        return self.response


TOOL = {"name": "t", "description": "d", "input_schema": {"type": "object", "properties": {}}}


def test_history_is_translated():
    client = Client()
    model = OpenAIModel("m", client=client)
    history = [{"role": "user", "content": "go"}]
    reply = model.complete("sys", [TOOL], history)
    assert (reply.calls[0].id, reply.calls[0].arguments) == ("c1", {"a": 1})
    history += [{"role": "assistant", "content": reply.content},
                {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "c1",
                                              "content": "out", "is_error": False}]}]
    model.complete("sys", [TOOL], history)
    sent = client.requests[-1]["input"]
    assert [i.get("type", i.get("role")) for i in sent] == ["user", "function_call", "function_call_output"]
    assert sent[2] == {"type": "function_call_output", "call_id": "c1", "output": "out"}
    assert "temperature" not in client.requests[-1]


@pytest.mark.parametrize("client", [Client(status="incomplete"), Client(arguments="{")])
def test_cut_off_or_unreadable_replies_do_not_run(client):
    with pytest.raises(RuntimeError):
        OpenAIModel("m", client=client).complete("sys", [TOOL], [{"role": "user", "content": "go"}])
