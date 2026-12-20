"""CLI integration checks without network or external identity claims."""

import json
import sys
from pathlib import Path

import pytest

from qa_triage.cli import main

REAL = "data/real/obs-shipping.json"


def invoke(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["qa-triage", *map(str, args)])
    return main()


def test_cli_triage_and_review_roundtrip(monkeypatch, tmp_path):
    docket = tmp_path / "docket.json"
    receipt = tmp_path / "review.json"
    assert invoke(monkeypatch, "triage", REAL, "--out", docket) == 0
    output = json.loads(docket.read_text())
    assert output["docket"]["category"] == "product"
    assert (
        invoke(
            monkeypatch,
            "review",
            docket,
            "--digest",
            output["digest"],
            "--reviewer",
            "fixture-reviewer",
            "--decision",
            "approve_draft",
            "--note",
            "Verified in test",
            "--out",
            receipt,
        )
        == 0
    )
    assert json.loads(receipt.read_text())["decision"] == "approve_draft"


def test_cli_immutable_artifacts(monkeypatch, tmp_path):
    docket = tmp_path / "docket.json"
    docket.write_text("existing")
    assert invoke(monkeypatch, "triage", REAL, "--out", docket) == 2
    assert docket.read_text() == "existing"


@pytest.mark.parametrize(
    "args",
    [
        ("--provider", "openai"),
        ("--provider", "openai", "--model", "model"),
        ("--provider", "openai", "--model", "model", "--allow-remote"),
    ],
)
def test_cli_remote_requires_consent_and_key(monkeypatch, args):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert invoke(monkeypatch, "triage", REAL, *args) == 2


def test_cli_eval_gate(monkeypatch, tmp_path):
    out = tmp_path / "report.json"
    assert invoke(monkeypatch, "evaluate", "data/eval/benchmark.json", "--gate", "--out", out) == 0
    assert json.loads(out.read_text())["correct"] == 33


def test_cli_eval_gate_rejects_mislabeled_dataset(monkeypatch, tmp_path):
    case = json.loads(Path(REAL).read_text())
    data = tmp_path / "bad-benchmark.json"
    data.write_text(json.dumps({"cases": [{"case": case, "expected": "pass", "rationale": "bad"}]}))
    assert invoke(monkeypatch, "evaluate", data, "--gate") == 1


def test_cli_import_report(monkeypatch, tmp_path):
    p = tmp_path / "report.json"
    p.write_text(
        json.dumps(
            {
                "suites": [
                    {
                        "specs": [
                            {
                                "title": "smoke",
                                "tests": [
                                    {"expectedStatus": "passed", "results": [{"status": "passed"}]}
                                ],
                            }
                        ]
                    }
                ],
                "stats": {"expected": 1, "unexpected": 0, "skipped": 0, "flaky": 0},
            }
        )
    )
    out = tmp_path / "case.json"
    assert invoke(monkeypatch, "import-playwright", p, "--out", out) == 0
    assert json.loads(out.read_text())[0]["id"] == "pw-summary"


def test_cli_invalid_case_rejected(monkeypatch, tmp_path):
    p = tmp_path / "invalid.json"
    p.write_text("{}")
    assert invoke(monkeypatch, "triage", p) == 2
