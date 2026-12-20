"""Bounded inspect/propose loop with fail-closed, independent evidence gate."""

import hashlib
import json

from pydantic import BaseModel, ValidationError

from .models import Case, Citation, Docket, ModelAction, Review
from .policy import RECOMMENDATIONS, classify, injection_risk, sanitize
from .providers import Provider, ProviderError

MAX_CALLS = 4
MAX_MODEL_CHARS = 20_000


def digest(value: BaseModel) -> str:
    data = json.dumps(value.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def triage(raw: Case, provider: Provider) -> Docket:
    case = sanitize(raw)
    evidence = {e.id: e for e in case.evidence}
    seen: set[str] = set()
    calls = 0

    def finish(reasons: list[str], proposal: ModelAction | None = None) -> Docket:
        good = proposal is not None and not reasons
        category = proposal.category if good and proposal is not None else "unknown"
        citations: list[Citation] = proposal.citations if good and proposal is not None else []
        return Docket(
            case_id=case.id,
            case_origin=case.origin,
            provider=provider.name,
            evidence_digest=digest(case),
            category=category,
            disposition="review_required" if good else "escalate",
            recommendation=RECOMMENDATIONS[category],
            citations=citations,
            reasons=reasons,
            inspected=sorted(seen),
            calls=calls,
        )

    if injection_risk(case):
        return finish(["artifact_instruction_risk"])
    for _ in range(MAX_CALLS):
        state: dict[str, object] = {
            "case_id": case.id,
            "title": case.title,
            "origin": case.origin,
            "inventory": [{"id": e.id, "kind": e.kind, "source": e.source} for e in case.evidence],
            "inspected": [evidence[i].model_dump(mode="json") for i in sorted(seen)],
        }
        calls += 1
        try:
            raw_action = provider.decide(state)
            if len(raw_action) > MAX_MODEL_CHARS:
                return finish(["model_output_limit"])
            action = ModelAction.model_validate_json(raw_action)
        except (ValidationError, ProviderError, TimeoutError, TypeError):
            return finish(["invalid_or_unavailable_model_output"])
        if action.action == "inspect":
            requested = set(action.inspect_ids)
            if (
                not requested
                or requested - evidence.keys()
                or requested <= seen
                or action.citations
                or action.category != "unknown"
                or action.confidence != "low"
            ):
                return finish(["invalid_inspection_request"])
            seen |= requested
            continue

        violations: list[str] = []
        if action.inspect_ids:
            violations.append("proposal_contains_tool_request")
        if action.confidence != "high" or action.category == "unknown":
            violations.append("uncertain_diagnosis")
        if seen != evidence.keys():
            violations.append("incomplete_inspection")
        cited = {c.id for c in action.citations}
        if not cited or len(cited) != len(action.citations):
            violations.append("missing_or_duplicate_citations")
        if any(c.id not in seen or c.quote not in evidence[c.id].text for c in action.citations):
            violations.append("unverified_citation")
        signal = classify(case)
        if action.category != signal.category or signal.category == "unknown":
            violations.append("deterministic_disagreement")
        # Require the quote to contain the supporting signal, rather than just a random phrase.
        for eid in signal.evidence_ids:
            matching = [c for c in action.citations if c.id == eid]
            if not matching:
                violations.append("missing_supporting_evidence")
                break
            quoted = evidence[eid].model_copy(update={"text": matching[0].quote})
            quote_case = case.model_copy(update={"evidence": [quoted]})
            if classify(quote_case).category != signal.category:
                violations.append("citation_does_not_support_diagnosis")
                break
        return finish(list(dict.fromkeys(violations)), action)
    return finish(["tool_call_budget_exhausted"])


def review(
    docket: Docket,
    expected_digest: str,
    reviewer: str,
    decision: str,
    note: str,
) -> Review:
    if digest(docket) != expected_digest:
        raise ValueError("docket changed since review")
    if docket.disposition != "review_required" and decision == "approve_draft":
        raise ValueError("escalated cases require investigation, not draft approval")
    # Local attestation, not an authentication or external issue mutation.
    return Review.model_validate(
        {
            "docket_digest": expected_digest,
            "case_id": docket.case_id,
            "reviewer": reviewer,
            "decision": decision,
            "note": note,
        }
    )
