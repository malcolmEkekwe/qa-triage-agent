import json
import zipfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from qa_triage.agent import triage
from qa_triage.ingest import image_metadata, playwright_cases, trace_errors
from qa_triage.models import Case
from qa_triage.providers import BaselineProvider


def sample_report(statuses, **stats):
    return {
        "suites": [
            {
                "specs": [
                    {
                        "title": "contract",
                        "tests": [
                            {
                                "expectedStatus": "passed",
                                "projectName": "api",
                                "results": [
                                    {"status": status, "error": {"message": "Timeout"}}
                                    for status in statuses
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
        "stats": {"expected": 1, "flaky": 0, "unexpected": 0, "skipped": 0, **stats},
    }


def write_json(path, value):
    path.write_text(json.dumps(value))
    return path


def test_clean_matrix_derived_from_attempts(tmp_path):
    p = write_json(tmp_path / "report.json", sample_report(["passed"]))
    cases = playwright_cases(p)
    assert len(cases) == 1
    assert triage(cases[0], BaselineProvider()).category == "pass"


@pytest.mark.parametrize("statuses", [["failed"], ["failed", "passed"], ["skipped"], []])
def test_generic_nonpass_report_never_classified_as_clean(tmp_path, statuses):
    p = write_json(tmp_path / "report.json", sample_report(statuses))
    assert all(triage(c, BaselineProvider()).category == "unknown" for c in playwright_cases(p))


def test_stats_mismatch_fails_closed(tmp_path):
    p = write_json(tmp_path / "report.json", sample_report(["passed"], expected=9))
    assert triage(playwright_cases(p)[0], BaselineProvider()).category == "unknown"


def test_global_errors_override_pass(tmp_path):
    report = sample_report(["passed"])
    report["errors"] = [{"message": "ECONNREFUSED starting the web server"}]
    p = write_json(tmp_path / "report.json", report)
    assert triage(playwright_cases(p)[0], BaselineProvider()).category == "environment"


def test_trace_extracts_error_not_network_headers_or_script(tmp_path):
    p = tmp_path / "trace.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(
            "test.trace",
            json.dumps(
                {"type": "after", "error": {"message": "strict mode violation", "stack": "PRIVATE"}}
            ),
        )
        z.writestr("0-trace.network", "Authorization: Bearer DONT_SEND")
        z.writestr("src/code.ts", "SECRET")
    items = trace_errors(p)
    assert len(items) == 1
    assert items[0].text == "strict mode violation"
    assert "SECRET" not in str(items)
    report = write_json(tmp_path / "report.json", sample_report(["failed"]))
    case = playwright_cases(report, p)[0]
    assert triage(case, BaselineProvider()).category == "test"


def test_trace_path_traversal_is_rejected(tmp_path):
    p = tmp_path / "trace.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("../outside.trace", "{}")
    with pytest.raises(ValueError, match="non-root"):
        trace_errors(p)


def test_trace_size_bounded(tmp_path):
    p = tmp_path / "trace.zip"
    with zipfile.ZipFile(p, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("test.trace", "x" * 8_000_001)
    with pytest.raises(ValueError, match="size limit"):
        trace_errors(p)


def test_png_metadata_does_not_infer_pixels():
    e = image_metadata(Path("data/real/focus-chromium-after.png"), "shot")
    assert e.kind == "image"
    assert "SHA256" in e.text
    assert "focus" not in e.text


def test_invalid_png_fails(tmp_path):
    p = tmp_path / "invalid.png"
    p.write_bytes(b"fake png")
    with pytest.raises(ValueError, match="PNG"):
        image_metadata(p, "shot")


def test_case_duplicate_evidence_fails(shipping):
    payload = shipping.model_dump()
    payload["evidence"].append(payload["evidence"][0])
    with pytest.raises(ValidationError, match="duplicate"):
        Case.model_validate(payload)
