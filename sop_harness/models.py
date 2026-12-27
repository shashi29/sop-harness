"""Model adapters. Each returns a Reply from `complete(system, tools, messages)`."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Call:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    content: object  # appended to the history unchanged
    calls: list = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    model: str = ""  # the model that answered, which a fallback can change


class ScriptedModel:
    """Replays fixed turns. For tests and offline demos; it calls no API.

    `turns` is a list of turns, each a list of [tool name, arguments].
    """

    def __init__(self, turns):
        self.turns = list(turns)
        self.requests = []
        self._count = 0

    def complete(self, system, tools, messages):
        self.requests.append(
            {"system": system, "tools": [t["name"] for t in tools], "messages": list(messages)}
        )
        if not self.turns:
            raise RuntimeError("the script has no more turns")
        calls = []
        for name, arguments in self.turns.pop(0):
            self._count += 1
            calls.append(Call(f"call_{self._count}", name, arguments))
        return Reply(content=[{"type": "text", "text": "(scripted)"}], calls=calls)


class ClaudeModel:
    """Claude through the official SDK: `pip install anthropic`."""

    def __init__(self, model="claude-opus-5-6", effort="medium", max_tokens=16000):
        import anthropic

        self.client = anthropic.Anthropic()
        self.model, self.effort, self.max_tokens = model, effort, max_tokens

    def complete(self, system, tools, messages):
        extra = {}
        if not self.model.startswith("claude-haiku"):  # Haiku has no server-side fallback
            extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            tools=tools,
            messages=messages,
            output_config={"effort": self.effort},
            **extra,
        )
        if response.stop_reason not in ("tool_use", "end_turn"):
            # A cut-off or refused turn may hold calls that must not run.
            raise RuntimeError(f"model stopped early: {response.stop_reason}")
        calls = [
            Call(b.id, b.name, b.input)
            for b in response.content
            if b.type == "tool_use" and response.stop_reason == "tool_use"
        ]
        usage = {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }
        return Reply(content=response.content, calls=calls, usage=usage, model=response.model)
