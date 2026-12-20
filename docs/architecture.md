# Architecture & decision policy

## Separation of concerns

| Module | Responsibility |
| --- | --- |
| `ingest.py` | Bounded Playwright reporter and trace ingestion, safe PNG metadata, provenance |
| `models.py` | Frozen strict schemas, enumeration and ID validation |
| `providers.py` | Offline comparator and model gateway behind a protocol |
| `agent.py` | Four-call maximum, allowlisted inspection, verification and disposition |
| `policy.py` | Redaction, known instruction-pattern detection, deterministic corroboration |
| `evaluation.py` | Labeled cases, independent output audit, classification and abstention metrics |
| `cli.py` | Explicit remote consent and exclusive audit artifact creation |

## State machine

| Current state | Event | Transition |
| --- | --- | --- |
| Ingested | Known instruction risk | Escalate before provider call |
| Ingested / inspecting | Valid new evidence IDs | Inspect; return only case-scoped evidence |
| Inspecting | Invalid or repeated request | Escalate |
| Inspecting | Properly structured proposal | Validate citations, confidence, completeness and policy |
| Validated | All checks pass | Review required |
| Validated | Any check fails | Escalate; discard unsupported proposal |
| Inspecting | Call budget exhausted / provider failure | Escalate |
| Review required | Explicit reviewer decision with matching digest | Local review receipt |

The provider sees case metadata and a list of evidence handles first. The tool handler exposes only the requested case-scoped snippets. Oracle labels are held by the evaluator; they are not passed to the provider.

## Taxonomy

| Category | Corroborating evidence | Review route |
| --- | --- | --- |
| Product | Documented business requirement and mismatched assertion; corroborated focus loss | Defect investigation |
| Test | Explicit locator strict-mode or fixture setup error | Test maintainers |
| Environment | Specific dependency connectivity or browser provisioning failure | Runner/dependency support |
| Flaky | Failed and passed attempts under documented same-build conditions | Controlled repetition |
| Pass | Completed, positive test count; no unexpected, skipped or flaky executions | Record result |
| Unknown | Ambiguous, contradictory, partial or insufficient information | Human investigation |

A generic timeout or bare assertion mismatch does not establish its cause. The classification is a triage route, not an automated root-cause determination. The rule gate deliberately abstains outside its corroborating patterns.

The live adapter sends structured actions through the OpenAI [Responses API structured-output contract](https://developers.openai.com/api/docs/guides/structured-outputs). Schema validity is necessary, but evidence validation independently checks semantic support through deterministic signals.
