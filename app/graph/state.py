from typing import TypedDict
from app.models.verdict import Verdict


class GraphState(TypedDict):
    run_id: str
    problem: str
    adr_a: str | None
    adr_b: str | None
    verdict: Verdict | None
    metadata: dict
