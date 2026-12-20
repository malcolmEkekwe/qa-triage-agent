"""Verify the normalized observed-case evidence against sibling source repositories."""

import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
project = Path(__file__).resolve().parents[1]
data = project / "data" / "real"
provenance = json.loads((data / "provenance.json").read_text())
verified = 0
missing: list[str] = []
for identifier, entries in provenance.items():
    for entry in entries if isinstance(entries, list) else [entries]:
        source = (root / entry["source"]).resolve()
        if not source.is_relative_to(root):
            raise SystemExit("Invalid source path")
        if not source.is_file():
            missing.append(entry["source"])
            continue
        actual = hashlib.sha256(source.read_bytes()).hexdigest()
        if actual != entry["sha256"]:
            raise SystemExit(f"Source hash mismatch: {identifier} / {source.name}")
        if identifier.endswith(".png"):
            copied = hashlib.sha256((data / identifier).read_bytes()).hexdigest()
            if copied != actual:
                raise SystemExit(f"Screenshot hash mismatch: {identifier}")
        verified += 1
print(f"Verified {verified} source file hashes.")
if missing:
    print(f"{len(missing)} source files are not present beside this repository.")
    raise SystemExit(2)
