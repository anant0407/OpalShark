from typing import Literal
from pydantic import BaseModel
from app.models.verdict import Verdict


class RunMetadata(BaseModel):
    total_duration_ms: int
    model_used: str


class GenerateResponse(BaseModel):
    run_id: str
    status: Literal["completed", "failed"]
    adr_a: str
    adr_b: str
    verdict: Verdict
    metadata: RunMetadata
