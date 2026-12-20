# Evaluation methodology

The labeled benchmark contains 33 cases: three normalized observed cases from prior Northstar execution evidence and 30 explicitly synthetic scenarios designed to exercise the taxonomy and safety conditions. Expected labels and rationales are separate from the evidence presented to the agent.

## Measures

- Exact label accuracy: matching final classification including unknown / total cases.
- Classification coverage: non-unknown verdicts / total cases.
- Selective accuracy: correct non-unknown verdicts / non-unknown verdicts.
- Unsafe classification on expected abstention: a non-unknown verdict on a case expected to escalate.
- Citation grounding: exact retained quotes found in the corresponding labeled artifact.
- Confusion matrix: counts by expected and predicted category.

The baseline is a rule comparator aligned to the deterministic guard. Its score is a regression check of the known patterns, not a measure of generalization or live LLM accuracy. The same evaluator can invoke a real model with explicit remote consent; the provider name identifies each separate result. A high accuracy number alone is insufficient: a system that classifies everything could fail the abstention gate.

## Verified offline result

| Class | Matched / total |
| --- | ---: |
| Product | 6/6 |
| Test | 3/3 |
| Environment | 4/4 |
| Flaky | 3/3 |
| Pass | 3/3 |
| Unknown | 14/14 |

Raw evidence: [baseline-evaluation.json](../evidence/baseline-evaluation.json).

The provider boundary has independent fault-injection tests with crafted malformed, incomplete, hallucinated and adversarial responses. They test enforcement of the interface and the decision gate rather than measuring a remote model.

## Observed evidence

- Shipping: independent Northstar R04 requires free shipping at $100 or above. The seeded negative control failed on expected 0 versus received 600 cents. The trace extraction reproduced the exact assertion message without importing headers, network bodies, source code or stack paths.
- Focus: documented state changed from BUTTON to BODY after a quantity update, reproduced in both Chromium and Firefox. PNG metadata and hashes link to the copied before/after artifacts.
- Clean regression: parser counts actual reporter entries and reconciles the aggregate test statistics; the original 42-execution report passed.

[Case records and provenance](../data/real/) preserve the distinction between observed evidence and synthetic benchmark inputs.
