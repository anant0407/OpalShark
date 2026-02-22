import json
import time
import uuid
from fastapi import APIRouter, Depends, HTTPException
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.graph.pipeline import pipeline
from app.graph.state import GraphState
from app.models.requests import GenerateRequest
from app.models.responses import GenerateResponse, RunMetadata
from app.models.verdict import Verdict
from app.services import persistence

logger = get_logger(__name__)
router = APIRouter()


@router.post("/generate", response_model=GenerateResponse)
async def generate_adr(
    request: GenerateRequest,
    settings: Settings = Depends(get_settings),
):
    run_id = str(uuid.uuid4())
    start = time.monotonic()

    logger.info(
        "pipeline_started",
        run_id=run_id,
        problem_excerpt=request.problem[:80],
        model=request.config.model,
    )

    initial_state: GraphState = {
        "run_id": run_id,
        "problem": request.problem,
        "adr_a": None,
        "adr_b": None,
        "verdict": None,
        "metadata": {
            "model": request.config.model,
            "drafter_temperature": request.config.drafter_temperature,
            "challenger_temperature": request.config.challenger_temperature,
            "judge_temperature": request.config.judge_temperature,
        },
    }

    try:
        final_state = await pipeline.ainvoke(initial_state)
    except Exception as e:
        logger.error("pipeline_failed", run_id=run_id, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

    total_duration_ms = int((time.monotonic() - start) * 1000)

    response = GenerateResponse(
        run_id=run_id,
        status="completed",
        adr_a=final_state["adr_a"],
        adr_b=final_state["adr_b"],
        verdict=final_state["verdict"],
        metadata=RunMetadata(
            total_duration_ms=total_duration_ms,
            model_used=request.config.model,
        ),
    )

    persistence.save_run_from_parts(run_id, request.problem, response)

    logger.info(
        "pipeline_completed",
        run_id=run_id,
        recommendation=response.verdict.recommendation,
        total_duration_ms=total_duration_ms,
    )

    return response


@router.get("/{run_id}", response_model=GenerateResponse)
def get_adr(run_id: str):
    run = persistence.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    return GenerateResponse(
        run_id=run.run_id,
        status="completed",
        adr_a=run.adr_a,
        adr_b=run.adr_b,
        verdict=Verdict.model_validate(json.loads(run.verdict_json)),
        metadata=RunMetadata(
            total_duration_ms=run.total_duration_ms,
            model_used=run.model_used,
        ),
    )


@router.get("/")
def list_adrs():
    runs = persistence.list_runs()
    return [
        {
            "run_id": r.run_id,
            "problem_excerpt": r.problem[:100],
            "recommendation": r.recommendation,
            "model_used": r.model_used,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]
