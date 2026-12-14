"""Validated inputs and recorded artifacts shared by the workflow."""
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator
from typing_extensions import TypedDict

Agent = Literal["planner", "researcher", "analyst", "critic", "writer"]


class Request(BaseModel):
    objective: str = Field(min_length=5, max_length=2000)
    depth: Literal["quick", "standard", "deep"] = "standard"
    max_sources: int = Field(default=12, ge=1, le=30)
    max_iterations: int = Field(default=2, ge=1, le=5)
    max_queries: int = Field(default=6, ge=1, le=15)
    timeout_seconds: int = Field(default=90, ge=5, le=240)

    @field_validator("objective", mode="before")
    @classmethod
    def clean_objective(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class Task(BaseModel):
    question: str
    query: str


class Plan(BaseModel):
    tasks: list[Task]


class Source(BaseModel):
    id: str
    url: str
    title: str
    content: str
    published: str | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return str(HttpUrl(value))


class Claim(BaseModel):
    text: str
    source_id: str
    quote: str
    section: Literal["findings", "comparison", "opportunities", "risks"] = "findings"


class Findings(BaseModel):
    claims: list[Claim]
    contradictions: list[str]


class Assessment(BaseModel):
    claim_index: int
    supported: bool
    quality: Literal["high", "medium", "low", "unknown"]
    reason: str
    traceable: bool | None = None
    evidence_support: bool | None = None
    relevant: bool | None = None
    contradictory: bool = False


class Review(BaseModel):
    assessments: list[Assessment]
    followups: list[str]
    limitations: list[str]


class Event(BaseModel):
    agent: Agent
    status: Literal["running", "complete", "limited"]
    detail: str
    elapsed_ms: float


class State(TypedDict):
    request: Request
    tasks: list[Task]
    task_status: dict[str, Literal["pending", "searched", "no_evidence", "failed"]]
    queries: list[str]
    searched: list[str]
    sources: list[Source]
    findings: Findings
    review: Review
    events: list[Event]
    errors: list[str]
    iterations: int
    calls: int
    tokens: int | None
    report: str
