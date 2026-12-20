# QA Triage Agent | Agentic AI Quality Engineering

**Malcolm Ekekwe · AI-assisted quality engineering portfolio**

A Python triage agent that investigates test failures, proposes evidence-backed classifications and places every recommendation behind a human review boundary. It connects automated test artifacts to practical debugging and evaluates the reliability of the agent itself.

**Python · Pydantic · OpenAI Responses API · Pytest · GitHub Actions**

| Local engineering verification | Offline baseline benchmark |
| --- | --- |
| **60/60** automated checks passed | **33/33** labeled cases matched |
| **95.1%** line coverage · **87.5%** branch coverage | **19/19** retained citations verified |
| Strict typing, lint and formatting passed | **14/14** uncertainty cases escalated |

The benchmark measures the deterministic baseline and evidence gate on three observed cases and 30 synthetic scenarios. The model-provider contract is exercised with simulated Responses API envelopes, including refusals and malformed outputs. Baseline and live-model metrics are kept separate.

## The engineering problem

CI failures are not all product defects. A broken test, unavailable dependency, intermittent failure or uncertain result has a different investigation path. This agent makes that distinction explicit, preserves provenance and gives a reviewer an actionable draft instead of automatically closing tickets or changing code.

## How it works

```mermaid
flowchart LR
    A["Playwright JSON / trace / browser observations"] --> B["Normalize + redact"]
    B --> C["Tool-limited agent"]
    C --> D["Inspect evidence"]
    D --> C
    C --> E["Structured diagnosis"]
    E --> F{"Independent evidence gate"}
    F -->|Corroborated| G["Reviewable draft"]
    F -->|Uncertain / invalid| H["Escalate"]
    G --> I["Human review receipt"]
    F --> J["Evaluation metrics"]
```

- **Bounded investigation:** the agent can request named evidence; it has no shell, file-write, ticket or merge tools.
- **Grounded classification:** strict schemas, verbatim citations, coverage of inspected evidence, deterministic agreement and confidence checks.
- **Fail-closed controls:** invalid tool calls, forged citations, incomplete inspection, known instruction-injection patterns and provider errors trigger escalation.
- **Auditability:** redacted evidence digests, review-docket hashes, separate human review receipts and non-overwriting output paths.
- **Provider isolation:** offline comparator for reproducible CI and an explicit opt-in model adapter for structured live inference.

## Observed cases

| Case | Evidence | Baseline verdict |
| --- | --- | --- |
| [Shipping threshold](data/real/obs-shipping.json) | Actual Playwright assertion and trace excerpt; deliberate negative control in a controlled app | Product |
| [Keyboard focus loss](data/real/obs-focus.json) | Recorded Chromium and Firefox browser state, linked PNG metadata and screenshots | Product |
| [Clean regression run](data/real/obs-clean.json) | 42 successful executions from actual Playwright JSON | Pass |

The keyboard-focus case uses recorded DOM focus state; screenshots support the human reviewer.

![Cart focus after a quantity update in Firefox](data/real/focus-firefox-after.png)

Source provenance: [hash manifest](data/real/provenance.json) · [Playwright framework](https://github.com/malcolmEkekwe/playwright-typescript-framework) · [Manual QA case study](https://github.com/malcolmEkekwe/manual-qa-testing-portfolio).

## Reproduce the project

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked
uv run --locked qa-triage triage data/real/obs-shipping.json
uv run --locked qa-triage evaluate data/eval/benchmark.json --gate
uv run --locked pytest -q
```

Save a review docket and inspect its digest:

```bash
uv run --locked qa-triage triage data/real/obs-focus.json --out out/focus.json
```

The output includes the classification, exact evidence quote, recommendation, review disposition, evidence digest and docket digest. An authorized human can record a local review decision with the `review` command; this does not mutate a ticket or repository.

Import a Playwright JSON report and its associated single-case trace:

```bash
uv run --locked qa-triage import-playwright path/to/results.json \
  --trace path/to/trace.zip --out out/imported.json
```

## Model-backed mode

The OpenAI Responses API adapter uses a strict JSON schema. The default mode runs entirely offline. To run a selected, schema-compatible model, set `OPENAI_API_KEY` in the local environment, then explicitly allow transmission of reviewed, redacted artifact excerpts:

```bash
uv run --locked qa-triage triage data/real/obs-shipping.json \
  --provider openai --model YOUR_MODEL --allow-remote
```

The same benchmark accepts the model provider so its metrics can be compared independently. Use controlled, non-sensitive test artifacts. Model requests can incur API charges.

## Evaluation & verification

| Metric | Offline baseline result |
| --- | ---: |
| Benchmark cases | 33 |
| Observed / synthetic | 3 / 30 |
| Exact label match | 33/33 |
| Classified cases | 19/33 (57.6%) |
| Correct classifications among classified cases | 19/19 |
| Correct escalations on uncertainty cases | 14/14 |
| Exact retained citation grounding | 19/19 |
| Accepted automatic external mutations | 0 (no mutation capability) |

Coverage is classification coverage, not code coverage, in the benchmark. The 30 synthetic cases form an explicit regression dataset for known rules and guardrails; the baseline score is not a live-model accuracy estimate.

**[Evaluation report](evidence/baseline-evaluation.json)** · [Test results](evidence/junit.xml) · [Code coverage](evidence/coverage.xml) · [Shipping review docket](evidence/shipping-docket.json) · [Keyboard review docket](evidence/focus-docket.json) · [Forged-citation rejection](evidence/adversarial-docket.json)

## Technical documentation

- [Architecture and decision policy](docs/architecture.md)
- [Test strategy and risk-based traceability](docs/test-strategy.md)
- [Evaluation methodology](docs/evaluation.md)
- [Security and human review](docs/security-review.md)
- [Runbook](docs/runbook.md)

```text
src/qa_triage/       Typed agent, providers, ingestion, policy, evaluation, CLI
tests/               Unit, integration, adversarial and provider-contract tests
data/real/           Observed cases, screenshots and provenance hashes
data/eval/           Labeled benchmark with separate oracle labels
evidence/            Actual local test, coverage and benchmark artifacts
.github/workflows/   Reproducible offline CI quality gate
```
