"""Tools are plain functions with a description and a JSON schema."""

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    func: Callable  # func(inputs: dict, **arguments) -> str
    parameters: dict = field(default_factory=dict)  # name -> JSON schema
    approval: bool = False  # ask a person before every call

    def schema(self):
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": self.parameters,
                "required": list(self.parameters),
                "additionalProperties": False,
            },
        }
