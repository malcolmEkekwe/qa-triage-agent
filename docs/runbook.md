# Runbook

From the repository root:

```bash
uv sync --locked
uv run --locked ruff check src tests
uv run --locked ruff format --check src tests
uv run --locked mypy --strict src
uv run --locked coverage run --branch --source=qa_triage -m pytest --junitxml=out/junit.xml
uv run --locked coverage report --fail-under=85
uv run --locked coverage xml -o out/coverage.xml
uv run --locked qa-triage evaluate data/eval/benchmark.json --gate --out out/baseline.json
```

## Review a case

```bash
uv run --locked qa-triage triage data/real/obs-shipping.json --out out/shipping.json
```

Read the dossier and copy its recorded digest after inspecting the supporting evidence. Then record your actual review decision:

```bash
uv run --locked qa-triage review out/shipping.json \
  --digest DIGEST_FROM_DOCKET --reviewer YOUR_IDENTIFIER \
  --decision approve_draft --note "Reviewed requirement and trace evidence" \
  --out out/shipping-review.json
```

Choose `reject_draft` instead if the evidence does not support the recommendation. An existing path is never overwritten. Use a new filename for each run.

## Evaluate model behavior

Set the API key locally using your environment or secret manager. On reviewed synthetic artifacts, run an explicit model experiment:

```bash
uv run --locked qa-triage evaluate data/eval/benchmark.json \
  --provider openai --model YOUR_MODEL --allow-remote --out out/model-evaluation.json
```

This executes bounded model calls for the benchmark; the default offline commands require no API credentials. Compare the report using the metrics described in [evaluation](evaluation.md). The same invocation supports `--gate` for the declared acceptance thresholds.
