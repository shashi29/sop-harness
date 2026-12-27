# Draft answers for review

Drafted by an AI assistant; no person has checked them yet. C1 = BMI of 35 or more, C2 = a related illness, C3 = earlier treatment failed.

| Note | C1 | C2 | C3 | Result |
|---|---|---|---|---|
| [1061](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1061-Bariatric+Consult+-+Surgical+Weight+Loss+-+1) | Met | Met | Met | approve |
| [1062](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1062-Bariatric+Consult+-+Surgical+Weight+Loss+-+2) | Met | Met | Met | approve |
| [1063](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1063-Bariatric+Consult+-+Surgical+Weight+Loss+-+3) | Met | Met | Uncertain | pend_for_review |
| [1247](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1247-Bariatric+Consult+-+Surgical+Weight+Loss+-+4) | Met | Met | Met | approve |
| [1241](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1241-Gastric+Bypass+Discussion+-+1) | Met | Met | Met | approve |
| [1243](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1243-Gastric+Bypass+Discussion+-+2) | Met | Not Met | Met | pend_for_review |
| [1244](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1244-Gastric+Bypass+Discussion+-+3) | Met | Met | Met | approve |
| [1064](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1064-Laparoscopic+Gastric+Bypass+Consult+-+1) | Met | Met | Met | approve |
| [1067](https://www.mtsamples.com/site/pages/sample.asp?Type=5-Bariatrics&Sample=1067-Laparoscopic+Gastric+Bypass+Consult+-+2) | Met | Met | Met | approve |

## Judgment calls (drafts kept on 2026-12-27)
- **1247, C3** (Commercial programs and diets only.) Do self-directed or commercial programs count as medical treatment? If not, this is Uncertain.
- **1241, C3** (Stated without detail.) The note gives no detail of what was tried. Is the statement enough? If not, this is Uncertain.
- **1243, C2** (No co-morbidity is named.) The plan also mentions her 'metabolic comorbidities', which looks like template text. Not Met or Uncertain?
- **1243, C3** (Stated without detail.) The note gives no detail of what was tried. Is the statement enough? If not, this is Uncertain.
- **1064, C3** (Commercial programs only.) Do self-directed or commercial programs count as medical treatment? If not, this is Uncertain.

## Altered versions

Each removes, lowers or adds one kind of evidence. Edits are in `variants.json`.

| Case | C1 | C2 | C3 | Result |
|---|---|---|---|---|
| 1061-bmi_low | Not Met | Met | Met | pend_for_review |
| 1061-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1061-no_history | Met | Met | Uncertain | pend_for_review |
| 1062-bmi_low | Not Met | Met | Met | pend_for_review |
| 1062-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1062-no_history | Met | Met | Uncertain | pend_for_review |
| 1063-bmi_low | Not Met | Met | Uncertain | pend_for_review |
| 1063-no_comorbidity | Met | Uncertain | Uncertain | pend_for_review |
| 1063-history_added | Met | Met | Met | approve |
| 1247-bmi_low | Not Met | Met | Met | pend_for_review |
| 1247-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1247-no_history | Met | Met | Uncertain | pend_for_review |
| 1241-no_history | Met | Met | Uncertain | pend_for_review |
| 1243-bmi_low | Not Met | Not Met | Met | pend_for_review |
| 1243-comorbidity_added | Met | Met | Met | approve |
| 1243-no_history | Met | Not Met | Uncertain | pend_for_review |
| 1244-bmi_low | Not Met | Met | Met | pend_for_review |
| 1244-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1244-no_history | Met | Met | Uncertain | pend_for_review |
| 1064-bmi_low | Not Met | Met | Met | pend_for_review |
| 1064-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1064-no_history | Met | Met | Uncertain | pend_for_review |
| 1067-bmi_low | Not Met | Met | Met | pend_for_review |
| 1067-no_comorbidity | Met | Uncertain | Met | pend_for_review |
| 1067-no_history | Met | Met | Uncertain | pend_for_review |

To change an answer, edit `labels.json` and run `python -m pytest`.
