"""Build docs/index.html from the use case files: python tools/build_page.py

The page holds no note text, only case ids, links and expected answers.
"""

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from usecases.bariatric.variants import VARIANTS, expected  # noqa: E402

CASE_DIR = ROOT / "usecases" / "bariatric"
NAMES = {
    "original": "Original note",
    "bmi_low": "BMI lowered",
    "no_comorbidity": "Related illness removed",
    "no_history": "Earlier treatment removed",
    "history_added": "Earlier treatment added",
    "comorbidity_added": "Related illness added",
}
MARKS = {"Met": ("met", "✓ Met"), "Not Met": ("not", "✕ Not Met"), "Uncertain": ("unk", "? Uncertain")}


def load(name):
    return json.loads((CASE_DIR / name).read_text(encoding="utf-8"))


def cases():
    urls = {c["id"]: c["url"] for c in load("cases.json")}
    for note, answer in load("labels.json")["cases"].items():
        yield note, note, "original", urls[note], answer
        for variant_id, variant in VARIANTS.items():
            if variant["base"] == note:
                kind = variant_id.split("-", 1)[1]
                yield variant_id, note, kind, urls[note], expected(variant_id)


def row(case_id, note, kind, url, answer):
    cells = "".join(
        '<td><span class="{}">{}</span></td>'.format(*MARKS[a["status"]])
        for a in answer["assessments"]
    )
    result = "Approve" if answer["recommendation"] == "approve" else "Review"
    return (
        f'<tr data-kind="{kind}"><td><a href="{html.escape(url)}">Note {note}</a></td>'
        f"<td>{NAMES[kind]}</td>{cells}<td>{result}</td></tr>"
    )


def main():
    found = list(cases())
    originals = sum(1 for c in found if c[2] == "original")
    kinds = ["all"] + [k for k in NAMES if any(c[2] == k for c in found)]
    buttons = "".join(
        f'<button data-filter="{k}" aria-pressed="{str(k == "all").lower()}">'
        f'{"All" if k == "all" else NAMES[k]} '
        f'({sum(1 for c in found if k in ("all", c[2]))})</button>'
        for k in kinds
    )
    page = (ROOT / "tools" / "page.html").read_text(encoding="utf-8")
    for key, value in {
        "CASES": str(len(found)),
        "ORIGINALS": str(originals),
        "ALTERED": str(len(found) - originals),
        "BUTTONS": buttons,
        "ROWS": "\n".join(row(*c) for c in found),
    }.items():
        page = page.replace("{{" + key + "}}", value)
    (ROOT / "docs" / "index.html").write_text(page, encoding="utf-8")
    print(f"docs/index.html: {len(found)} cases")


if __name__ == "__main__":
    main()
