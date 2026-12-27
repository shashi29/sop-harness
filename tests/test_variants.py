import re
from pathlib import Path

import pytest

from usecases.bariatric.variants import VARIANTS, apply, expected

NOTES = Path(__file__).parents[1] / "data" / "mtsamples"

# Words that would still give a criterion away after its evidence was removed.
LEFTOVERS = {
    "C2": r"hypertens|diabet|cholesterol|apnea|reflux|arthritis|joint pain|knee pain|back pain|"
          r"heartburn|gout|comorbid|crestor|actos|amaryl|colestid|lovastatin|norvasc|diovan|tricor|"
          r"hydrochlorothiazide|insulin|sleep study|short(ness)? of breath|snoring|varicose|climbing stairs",
    "C3": r"weight watch|atkin|slim.?fast|redux|nutri-?s|nonsurgical|supervis|modalit|"
          r"weight loss programs?|support groups?",
}


def squash(text):
    return " ".join(text.split())


def patient_facts(note):
    """Drop family history and denials, which mention illnesses the patient lacks."""
    note = re.sub(r"(?is)family history:.*?(?=\n|current medications|medications|allergies)", "", note)
    sentences = re.split(r"(?<=\.)\s+|\n", note)
    return " ".join(s for s in sentences
                    if not re.search(r"\b(denies|negative for|family history)\b", s, re.I))


@pytest.mark.parametrize("variant_id", sorted(VARIANTS))
def test_variant(variant_id):
    variant = VARIANTS[variant_id]
    path = NOTES / f"{variant['base']}.txt"
    if not path.exists():
        pytest.skip("notes not downloaded")
    original = path.read_text(encoding="utf-8")
    note = apply(original, variant_id)
    assert note != original
    for item in expected(variant_id)["assessments"]:
        assert squash(item["quote"]) in squash(note), item["id"]
    for criterion, change in variant["changes"].items():
        if change["status"] == "Uncertain" and criterion in LEFTOVERS:
            found = re.search(LEFTOVERS[criterion], patient_facts(note), re.I)
            assert not found, f"{criterion} still hinted: {found[0]!r}"
