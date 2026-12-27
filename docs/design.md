# Design

## Problem
An SOP pasted into a prompt is a request. The model can skip a step, use a tool
too early or state something it never checked. This harness moves the rules that
matter into code.

## Parts
| Part | File |
|---|---|
| SOP loader (TOML) | `sop_harness/sop.py` |
| Tools | `sop_harness/tools.py` |
| Step runner | `sop_harness/harness.py` |
| Model adapters | `sop_harness/models.py` |

## What is enforced
1. Steps run in order.
2. Only the step's tools can run.
3. Required tools must succeed before the step can finish.
4. Outputs must have the declared types and pass the step's checks.
5. Approval is refused unless a person accepts.
6. Every call, rejection and decision is written to a trace.

## What is not enforced
- Checks are only as good as the code written for them. A quote can be real and
  still not support the decision.
- Output types are checked at the top level. Nested shapes need a check.
- Steps are linear. There is no branching or resume yet.
- Each step starts a fresh conversation, so a later step sees earlier outputs,
  not earlier tool results.

## Next
1. Run the coverage check with a real model.
2. Add the comparison run: the same SOP pasted into one prompt.
3. Review the bariatric draft answers, then add altered versions of each note.
4. Add a second use case (CMS drug spending) without changing the core.
