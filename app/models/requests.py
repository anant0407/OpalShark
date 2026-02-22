from pydantic import BaseModel, Field


class RunConfig(BaseModel):
    model: str = "llama3"
    drafter_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    challenger_temperature: float = Field(default=0.9, ge=0.0, le=2.0)
    judge_temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class GenerateRequest(BaseModel):
    problem: str = Field(min_length=20, max_length=2000)
    config: RunConfig = Field(default_factory=RunConfig)
