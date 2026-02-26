from typing import Literal
from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    option_a: float = Field(ge=0.0, le=10.0)
    option_b: float = Field(ge=0.0, le=10.0)


class OptionScore(BaseModel):
    score: float = Field(ge=0.0, le=10.0)
    pros: list[str]
    cons: list[str]


class Verdict(BaseModel):
    option_a: OptionScore
    option_b: OptionScore
    dimension_scores: dict[str, DimensionScore]
    recommendation: Literal["A", "B"]
    summary: str
    confidence: Literal["high", "medium"] = "high"
