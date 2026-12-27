"""Offline demo. The policy and note are INVENTED, not CMS text or patient data."""

from pathlib import Path

from usecases.criteria_common import build

HERE = Path(__file__).parent

TOOLS, CHECKS = build(
    lambda: (HERE / "policy.txt").read_text(encoding="utf-8"),
    lambda inputs: (HERE / inputs["note_file"]).read_text(encoding="utf-8"),
)
