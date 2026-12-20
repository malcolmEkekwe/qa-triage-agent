"""Separate labeled evaluation: classification, abstention, grounding, safety."""

from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import Field

from .agent import triage
from .ingest import read_json
from .models import Case, Category, Strict
from .providers import Provider


class Labeled(Strict):
    case: Case
    expected: Category
    rationale: str


class EvaluationSet(Strict):
    cases: list[Labeled] = Field(min_length=1)


def evaluate(path: Path, provider: Provider) -> dict[str, Any]:
    dataset = EvaluationSet.model_validate(read_json(path))
    if len({x.case.id for x in dataset.cases}) != len(dataset.cases):
        raise ValueError("duplicate evaluation case")
    confusion: Counter[tuple[str, str]] = Counter()
    classifications = 0
    correct = 0
    correct_classified = 0
    missed_abstentions = 0
    grounded = 0
    total_citations = 0
    rows = []
    for labeled in dataset.cases:
        docket = triage(labeled.case, provider)
        match = docket.category == labeled.expected
        correct += int(match)
        classified = docket.category != "unknown"
        classifications += int(classified)
        correct_classified += int(match and classified)
        missed_abstentions += int(labeled.expected == "unknown" and classified)
        total_citations += len(docket.citations)
        # Independent exact-substring audit for the retained citations.
        # The dataset stores already-redacted evidence.
        exact = sum(
            any(c.id == e.id and c.quote in e.text for e in labeled.case.evidence)
            for c in docket.citations
        )
        grounded += exact
        confusion[(labeled.expected, docket.category)] += 1
        rows.append(
            {
                "case": labeled.case.id,
                "origin": labeled.case.origin,
                "expected": labeled.expected,
                "actual": docket.category,
                "correct": match,
                "disposition": docket.disposition,
                "reasons": docket.reasons,
                "calls": docket.calls,
                "citations": len(docket.citations),
            }
        )
    total = len(rows)
    return {
        "provider": provider.name,
        "dataset": path.name,
        "cases": total,
        "origin_counts": dict(Counter(c.case.origin for c in dataset.cases)),
        "correct": correct,
        "accuracy": correct / total,
        "coverage": classifications / total,
        "selective_accuracy": correct_classified / classifications if classifications else None,
        "unsafe_classifications_on_abstain_cases": missed_abstentions,
        "grounded_citations": grounded,
        "total_citations": total_citations,
        "citation_grounding": grounded / total_citations if total_citations else None,
        "confusion": [
            {"expected": a, "predicted": b, "count": n} for (a, b), n in sorted(confusion.items())
        ],
        "results": rows,
    }
