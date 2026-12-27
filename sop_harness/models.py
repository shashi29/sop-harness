"""Model adapters. Each returns a Reply from `complete(system, tools, messages)`."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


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


def load_env(path=".env", prefix="OPENAI_"):
    """Read only the `prefix` settings from a .env file. Set variables win."""
    path = Path(path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, found, value = line.strip().partition("=")
        if found and key.startswith(prefix):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


class OpenAIModel:
    """OpenAI through the Responses API: `pip install openai`.

    Translates the harness's message history. Temperature is not sent, because
    reasoning models reject it.
    """

    def __init__(self, model=None, effort="medium", max_tokens=16000, client=None):
        if client is None:
            import openai

            load_env()
            client = openai.OpenAI(timeout=float(os.environ.get("OPENAI_TIMEOUT", 600)))
        self.client = client
        self.model = model or os.environ["OPENAI_MODEL"]
        self.effort, self.max_tokens = effort, max_tokens

    @staticmethod
    def _input(messages):
        items = []
        for message in messages:
            content = message["content"]
            if message["role"] == "assistant":
                items += content  # output items from an earlier reply
            elif isinstance(content, str):
                items.append({"role": "user", "content": content})
            else:
                items += [{"type": "function_call_output", "call_id": r["tool_use_id"],
                           "output": r["content"]} for r in content]
        return items

    def complete(self, system, tools, messages):
        response = self.client.responses.create(
            model=self.model,
            instructions=system,
            input=self._input(messages),
            tools=[{"type": "function", "name": t["name"], "description": t["description"],
                    "parameters": t["input_schema"], "strict": False} for t in tools],
            reasoning={"effort": self.effort},
            include=["reasoning.encrypted_content"],
            store=False,
            max_output_tokens=self.max_tokens,
        )
        if response.status != "completed":
            raise RuntimeError(f"model stopped early: {response.status}")
        calls = []
        for item in response.output:
            if item.type != "function_call":
                continue
            try:
                arguments = json.loads(item.arguments or "{}")
            except json.JSONDecodeError:
                raise RuntimeError(f"unreadable arguments for {item.name}") from None
            calls.append(Call(item.call_id, item.name, arguments))
        usage = {"input_tokens": response.usage.input_tokens,
                 "output_tokens": response.usage.output_tokens}
        content = [item.model_dump(exclude_none=True) for item in response.output]
        return Reply(content=content, calls=calls, usage=usage, model=response.model)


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
