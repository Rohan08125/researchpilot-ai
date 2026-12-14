from typing import Literal

from pydantic import BaseModel

from src.state import State

Status = Literal["queued", "running", "completed", "limited", "failed"]


class SessionSummary(BaseModel):
    id: str
    created: str
    objective: str
    mode: str
    status: Status


class SessionDetail(SessionSummary):
    snapshot: State | None
    error: str | None


class JobAccepted(BaseModel):
    id: str
    status: Literal["queued"] = "queued"
