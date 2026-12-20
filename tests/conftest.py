from pathlib import Path

import pytest

from qa_triage.models import Case


@pytest.fixture
def shipping() -> Case:
    return Case.model_validate_json(Path("data/real/obs-shipping.json").read_text())
