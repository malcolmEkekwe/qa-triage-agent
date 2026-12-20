"""Read local artifacts through bounded, non-extracting adapters."""

import hashlib
import json
import struct
import zipfile
from pathlib import Path
from typing import Any

from .models import Case, Evidence, Kind
from .policy import redact

MAX_JSON = 5_000_000
MAX_TRACE = 8_000_000


def read_json(path: Path) -> Any:
    with path.open("rb") as f:
        raw = f.read(MAX_JSON + 1)
    if len(raw) > MAX_JSON:
        raise ValueError("JSON artifact exceeded size limit")
    return json.loads(raw)


def sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def item(eid: str, kind: Kind, source: str, text: str) -> Evidence:
    return Evidence(id=eid, kind=kind, source=redact(source), text=redact(text)[:4000])


def trace_errors(path: Path) -> list[Evidence]:
    """Only read trace event streams. Never extract files, headers, bodies or sources."""
    errors: list[Evidence] = []
    with zipfile.ZipFile(path) as archive:
        entries = [e for e in archive.infolist() if e.filename.endswith(".trace")]
        if len(entries) > 16 or sum(e.file_size for e in entries) > MAX_TRACE:
            raise ValueError("trace size limit exceeded")
        for entry in entries:
            if "/" in entry.filename or "\\" in entry.filename:
                raise ValueError("non-root trace stream")
            with archive.open(entry) as stream:
                for line in stream:
                    if len(line) > 1_000_000:
                        raise ValueError("trace record size limit exceeded")
                    record = json.loads(line)
                    error = record.get("error")
                    if record.get("type") == "after" and isinstance(error, dict):
                        message = error.get("message")
                        if isinstance(message, str) and message.strip():
                            errors.append(
                                item(
                                    f"trace-{len(errors) + 1}",
                                    "trace",
                                    f"{path.name}:{entry.filename}",
                                    message,
                                )
                            )
                            if len(errors) >= 4:
                                return errors
    return errors


def image_metadata(path: Path, eid: str) -> Evidence:
    """PNG header and digest, not inferred visual contents."""
    with path.open("rb") as f:
        header = f.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError("expected PNG header")
    width, height = struct.unpack(">II", header[16:24])
    return item(eid, "image", path.name, f"PNG {width}x{height}; SHA256 {sha256_file(path)}")


def playwright_cases(path: Path, trace: Path | None = None) -> list[Case]:
    """Convert Playwright JSON reporter records into individual investigation cases."""
    report = read_json(path)
    if not isinstance(report, dict) or not isinstance(report.get("suites"), list):
        raise ValueError("invalid Playwright JSON report")
    cases: list[Case] = []
    counts = {"passed": 0, "unexpected": 0, "flaky": 0, "skipped": 0, "other": 0}

    def walk(suite: dict[str, Any]) -> None:
        for spec in suite.get("specs", []):
            for test in spec.get("tests", []):
                results = test["results"]
                if not results:
                    counts["other"] += 1
                    continue
                statuses = [r["status"] for r in results]
                if test.get("expectedStatus") != "passed":
                    counts["other"] += 1
                    continue
                if statuses == ["passed"]:
                    counts["passed"] += 1
                    continue
                if statuses[-1] == "skipped":
                    counts["skipped"] += 1
                    continue
                flaky = statuses[-1] == "passed" and any(s != "passed" for s in statuses[:-1])
                counts["flaky" if flaky else "unexpected"] += 1
                cid = f"pw-{len(cases) + 1}"
                ev = [
                    item(
                        "attempts",
                        "retry",
                        path.name,
                        "; ".join(f"Attempt {n}: {status}" for n, status in enumerate(statuses, 1)),
                    )
                ]
                for result in results:
                    error = result.get("error", {})
                    message = error.get("message")
                    if isinstance(message, str):
                        ev.append(item(f"err-{len(ev)}", "assertion", path.name, message))
                    for log in result.get("stderr", [])[:2]:
                        line = log.get("text")
                        if isinstance(line, str) and line:
                            ev.append(item(f"log-{len(ev)}", "log", path.name, line))
                cases.append(
                    Case(
                        id=cid,
                        title=redact(f"{spec['title']} [{test.get('projectName', '')}]")[:200],
                        origin="imported",
                        evidence=ev[:8],
                    )
                )
        for child in suite.get("suites", []):
            walk(child)

    for suite in report["suites"]:
        walk(suite)
    if report.get("errors"):
        for i, error in enumerate(report["errors"][:4]):
            cases.append(
                Case(
                    id=f"pw-global-{i + 1}",
                    title="Playwright global error",
                    origin="imported",
                    evidence=[item("log", "log", path.name, str(error.get("message", error)))],
                )
            )
    if trace is not None:
        if len(cases) != 1:
            raise ValueError("trace requires exactly one investigation case")
        cases[0] = Case.model_validate(
            {
                **cases[0].model_dump(),
                "evidence": [
                    *[e.model_dump() for e in cases[0].evidence],
                    *[e.model_dump() for e in trace_errors(trace)],
                ],
            }
        )
    if not cases:
        stats = report.get("stats", {})
        clean = (
            counts["passed"] > 0
            and not any(
                counts[k]
                for k in (
                    "unexpected",
                    "flaky",
                    "skipped",
                    "other",
                )
            )
            and stats.get("expected") == counts["passed"]
            and all(stats.get(k) == 0 for k in ("unexpected", "flaky", "skipped"))
        )
        summary = (
            f"Unexpected: 0; Flaky: 0; Skipped: 0; Passed: {counts['passed']}"
            if clean
            else f"Incomplete or nonpassing run: {counts}"
        )
        cases.append(
            Case(
                id="pw-summary",
                title="Playwright run summary",
                origin="imported",
                evidence=[item("run", "run", path.name, summary)],
            )
        )
    return cases
