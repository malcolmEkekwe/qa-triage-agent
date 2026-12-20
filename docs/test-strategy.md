# Risk-based test strategy

Objective: verify that agent-generated recommendations are supported by the inspected test evidence, reversible and suitable for a human review decision.

| ID | Risk | Priority | Test design and evidence |
| --- | --- | --- | --- |
| R01 | Unsupported diagnosis or fabricated citation | P0 | Negative and boundary tests: wrong/missing/duplicate IDs, exact substring, irrelevant quote, conflicting label. [Agent tests](../tests/test_agent.py) |
| R02 | Prompt or tool injection | P0 | Malicious artifact, extra command fields, traversal, unknown or repeated handles. [Agent tests](../tests/test_agent.py) |
| R03 | Autonomous write or approval | P0 | No external mutation tool; review receipt, stale digest, escalation refusal. [Agent tests](../tests/test_agent.py) |
| R04 | Leaking artifact credentials | P0 | Redaction on ingress; no network headers or trace source ingestion; explicit remote opt-in. [Ingestion tests](../tests/test_ingest.py) · [CLI tests](../tests/test_cli.py) |
| R05 | Model/transport failures treated as success | P0 | Malformed/oversized payloads, incomplete output, refusal, duplicate text, timeout. [Provider tests](../tests/test_provider_eval.py) |
| R06 | Partial or flaky run misrepresented as clean | P1 | Empty, skipped, failed, retried, aggregate mismatch and global failures. [Ingestion tests](../tests/test_ingest.py) |
| R07 | Benchmark score obscures abstention | P1 | Labeled outcome and coverage, exact citation audit, confusion matrix, uncertainty gate. [Benchmark](../data/eval/benchmark.json) |
| R08 | Review artifact overwrite | P1 | Integration negative case: exclusive creation preserves existing content. [CLI tests](../tests/test_cli.py) |

## Techniques

- Equivalence partitioning: diagnosis classes, model failure envelopes, provider modes.
- Boundary analysis: four model calls, response size, trace stream and case limits.
- Decision tables: evidence completeness, label agreement, citation support and confidence.
- State transitions: inspect, propose, escalate or review; stale digest rejection.
- Negative control: known shipping defect and deliberately incorrect provider responses.
- Regression: reproducible dependency lock and offline CI with artifacts.

## Quality gates

Run strict static type checks, Ruff lint/format, full Pytest execution, coverage threshold of 85% (combined lines/branches), and benchmark thresholds: at least 95% exact label match, zero classified outcomes on expected-abstain cases, and 100% retained citation grounding. Each gate fails the job on a non-zero exit. The live adapter is verified through an injected transport; model-driven evaluation is separately selectable.

[JUnit evidence](../evidence/junit.xml) · [Coverage](../evidence/coverage.xml) · [Benchmark results](../evidence/baseline-evaluation.json)
