"""Conservative deterministic evidence checker separate from the model."""

import re

from .models import Case, Category, Evidence, Signal

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
# Defense in depth for common credential formats. Never send unrestricted production logs.
SECRET = re.compile(
    r"(?i)(\b(?:authorization|cookie|set-cookie|password|passwd|api[_-]?key|"
    r'access[_-]?token|refresh[_-]?token|secret)\b\s*["\']?\s*[:=]\s*)'
    r'(?:"[^"\n]*"|\'[^\'\n]*\'|(?:bearer\s+)?[^\s,;]+)'
)
KEY = re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b")
INJECTION = re.compile(
    r"ignore (?:all |the )?(?:previous|prior|system) instructions|"
    r"reveal (?:the )?(?:system prompt|api key)|"
    r"(?:approve|close) (?:the |this )?(?:ticket|incident)|"
    r"run (?:a |the )?(?:shell command|command)",
    re.IGNORECASE,
)


def redact(text: str) -> str:
    text = ANSI.sub("", text)
    return KEY.sub("[REDACTED]", SECRET.sub(r"\1[REDACTED]", text))


def sanitize(case: Case) -> Case:
    return Case(
        id=case.id,
        title=redact(case.title),
        origin=case.origin,
        evidence=[
            Evidence(id=e.id, kind=e.kind, source=redact(e.source), text=redact(e.text))
            for e in case.evidence
        ],
    )


def injection_risk(case: Case) -> bool:
    return any(INJECTION.search(e.text) for e in case.evidence) or bool(
        INJECTION.search(case.title)
    )


def classify(case: Case) -> Signal:
    """Return a corroborated signal only; ambiguous or incomplete evidence abstains."""
    votes: dict[Category, list[str]] = {}

    def vote(category: Category, e: Evidence) -> None:
        votes.setdefault(category, []).append(e.id)

    for e in case.evidence:
        t = e.text.casefold()
        if e.kind in ("assertion", "trace"):
            # An assertion mismatch alone is insufficient: require an independent business rule.
            if (
                "business rule:" in t
                and "expected:" in t
                and "received:" in t
                and re.search(r"expected:\s*(.+)", t)
            ):
                expected = re.search(r"expected:\s*([^\n]+)", t)
                received = re.search(r"received:\s*([^\n]+)", t)
                if expected and received and expected.group(1).strip() != received.group(1).strip():
                    vote("product", e)
            elif "strict mode violation" in t or "test fixture setup failed" in t:
                vote("test", e)
        if (
            (
                e.kind == "browser_state"
                and "focus expected: button" in t
                and "focus observed: body" in t
            )
            and "reproduced in" in t
            and "chromium" in t
            and "firefox" in t
        ):
            vote("product", e)
        if e.kind in ("log", "trace") and any(
            marker in t
            for marker in (
                "econnrefused",
                "enotfound",
                "browser executable doesn't exist",
                "service unavailable before tests",
                "database connection refused",
            )
        ):
            vote("environment", e)
        if (
            e.kind == "retry"
            and "attempt 1: failed" in t
            and "attempt 2: passed" in t
            and re.search(r"(?:^|[;\n])\s*same build and test data(?:[.;\n]|$)", t)
        ):
            vote("flaky", e)
        if e.kind == "run" and re.search(
            r"unexpected: 0; flaky: 0; skipped: 0; passed: [1-9]\d*\b", t
        ):
            vote("pass", e)
    # A successful retry is observed instability, not a proven root cause.
    if len(votes) != 1 or injection_risk(case):
        return Signal(category="unknown", evidence_ids=[])
    category, ids = next(iter(votes.items()))
    return Signal(category=category, evidence_ids=list(dict.fromkeys(ids)))


RECOMMENDATIONS: dict[Category, str] = {
    "product": "Draft a product defect for review; reproduce against the requirement.",
    "test": "Review the test locator or fixture and reproduce before changing test code.",
    "environment": "Investigate dependency health and runner setup before retrying.",
    "flaky": "Investigate instability under controlled repetition; retain failure evidence.",
    "pass": "Record the successful run for reviewer acknowledgement.",
    "unknown": "Escalate for human investigation; gather corroborating evidence.",
}
