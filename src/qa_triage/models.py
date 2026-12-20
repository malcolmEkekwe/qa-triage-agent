"""Strict boundary schemas: evidence, model action, review docket."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["product", "test", "environment", "flaky", "pass", "unknown"]
Kind = Literal["assertion", "trace", "browser_state", "retry", "run", "log", "image"]
Confidence = Literal["high", "low"]
Action = Literal["inspect", "propose"]
Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Text = Annotated[str, Field(min_length=1, max_length=4000)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Evidence(Strict):
    id: Identifier
    kind: Kind
    source: Annotated[str, Field(min_length=1, max_length=200)]
    text: Text


class Case(Strict):
    id: Identifier
    title: Annotated[str, Field(min_length=1, max_length=200)]
    origin: Literal["observed", "synthetic", "imported"]
    evidence: Annotated[list[Evidence], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def unique_ids(self) -> Self:
        if len({item.id for item in self.evidence}) != len(self.evidence):
            raise ValueError("duplicate evidence identifier")
        return self


class Citation(Strict):
    id: Identifier
    quote: Annotated[str, Field(min_length=8, max_length=1000)]


class ModelAction(Strict):
    action: Action
    inspect_ids: Annotated[list[Identifier], Field(max_length=12)]
    category: Category
    confidence: Confidence
    citations: Annotated[list[Citation], Field(max_length=12)]


class Signal(Strict):
    category: Category
    evidence_ids: list[str]


class Docket(Strict):
    case_id: Identifier
    case_origin: Literal["observed", "synthetic", "imported"]
    provider: str
    evidence_digest: str
    category: Category
    disposition: Literal["review_required", "escalate"]
    recommendation: str
    citations: list[Citation]
    reasons: list[str]
    inspected: list[str]
    calls: int


class Review(Strict):
    docket_digest: str
    case_id: Identifier
    reviewer: Annotated[str, Field(min_length=1, max_length=100)]
    decision: Literal["approve_draft", "reject_draft"]
    note: Annotated[str, Field(min_length=1, max_length=1000)]
