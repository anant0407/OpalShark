from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class ADRRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: str = Field(index=True, unique=True)
    problem: str
    adr_a: str
    adr_b: str
    verdict_json: str          # Verdict stored as serialized JSON string
    recommendation: str        # "A" or "B" — for quick listing queries
    model_used: str
    total_duration_ms: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
