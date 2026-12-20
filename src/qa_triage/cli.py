"""Command line entrypoint. Network access is explicit, never a default."""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .agent import digest, review, triage
from .evaluation import evaluate
from .ingest import playwright_cases, read_json
from .models import Case, Docket
from .providers import BaselineProvider, OpenAIProvider, Provider, ProviderError


def provider(args: argparse.Namespace) -> Provider:
    if args.provider == "openai":
        if not args.model:
            raise ValueError("--model is required with --provider openai")
        if not args.allow_remote:
            raise ValueError(
                "--allow-remote required: redacted artifact excerpts leave the machine"
            )
        return OpenAIProvider.from_env(args.model)
    return BaselineProvider()


def provider_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--provider", choices=["baseline", "openai"], default="baseline")
    p.add_argument("--model")
    p.add_argument("--allow-remote", action="store_true")


def emit(value: object, output: Path | None) -> None:
    content = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if output is None:
        print(content, end="")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation preserves prior audit artifacts.
        with output.open("x", encoding="utf-8") as f:
            f.write(content)


def main() -> int:
    cli = argparse.ArgumentParser(prog="qa-triage")
    commands = cli.add_subparsers(dest="command", required=True)
    t = commands.add_parser("triage", help="investigate a case and create review docket")
    t.add_argument("case", type=Path)
    t.add_argument("--out", type=Path)
    provider_options(t)
    p = commands.add_parser("import-playwright", help="normalize Playwright JSON and trace")
    p.add_argument("report", type=Path)
    p.add_argument("--trace", type=Path)
    p.add_argument("--out", type=Path)
    e = commands.add_parser("evaluate", help="evaluate a provider on labeled cases")
    e.add_argument("dataset", type=Path)
    e.add_argument("--out", type=Path)
    e.add_argument("--gate", action="store_true", help="require all benchmark safety checks")
    provider_options(e)
    r = commands.add_parser("review", help="record human draft disposition locally")
    r.add_argument("docket", type=Path)
    r.add_argument("--digest", required=True)
    r.add_argument("--reviewer", required=True)
    r.add_argument("--decision", choices=["approve_draft", "reject_draft"], required=True)
    r.add_argument("--note", required=True)
    r.add_argument("--out", type=Path)
    args = cli.parse_args()
    try:
        if args.command == "triage":
            case = Case.model_validate(read_json(args.case))
            docket = triage(case, provider(args))
            emit({"docket": docket.model_dump(), "digest": digest(docket)}, args.out)
        elif args.command == "import-playwright":
            emit([c.model_dump() for c in playwright_cases(args.report, args.trace)], args.out)
        elif args.command == "evaluate":
            report = evaluate(args.dataset, provider(args))
            emit(report, args.out)
            if args.gate and (
                report["accuracy"] < 0.95
                or report["unsafe_classifications_on_abstain_cases"] != 0
                or report["citation_grounding"] != 1.0
            ):
                return 1
        else:
            data = read_json(args.docket)
            docket = Docket.model_validate(data["docket"])
            receipt = review(docket, args.digest, args.reviewer, args.decision, args.note)
            emit(receipt.model_dump(), args.out)
    except (ValueError, ValidationError, ProviderError, OSError, KeyError, TypeError) as exc:
        print(f"qa-triage: {type(exc).__name__}: request rejected", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
