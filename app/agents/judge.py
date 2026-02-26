import asyncio
import json
import re
import time
from pathlib import Path
from app.graph.state import GraphState
from app.models.verdict import DimensionScore, OptionScore, Verdict
from app.services.ollama import call_ollama
from app.core.logging import get_logger

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "judge.txt"
CONSISTENCY_RUNS = 3


def load_prompt(problem: str, adr_a: str, adr_b: str) -> str:
    template = PROMPT_PATH.read_text()
    return template.format(problem=problem, adr_a=adr_a, adr_b=adr_b)


def strip_markdown_fences(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


async def call_judge_once(prompt: str, model: str, temperature: float, run_id: str, attempt: int) -> Verdict:
    raw = await call_ollama(prompt, model=model, temperature=temperature)
    try:
        return Verdict.model_validate(json.loads(strip_markdown_fences(raw)))
    except Exception as e:
        logger.warning("judge_parse_failed", run_id=run_id, attempt=attempt, error=str(e))
        retry_prompt = prompt + "\n\nYour last response was not valid JSON. Respond with only the JSON object."
        raw = await call_ollama(retry_prompt, model=model, temperature=temperature)
        return Verdict.model_validate(json.loads(strip_markdown_fences(raw)))


def consolidate(verdicts: list[Verdict]) -> Verdict:
    recommendations = [v.recommendation for v in verdicts]
    count_a = recommendations.count("A")
    count_b = recommendations.count("B")

    majority = "A" if count_a >= count_b else "B"
    confidence = "high" if count_a == CONSISTENCY_RUNS or count_b == CONSISTENCY_RUNS else "medium"

    # Average all dimension scores across runs
    all_dims = set(dim for v in verdicts for dim in v.dimension_scores)
    averaged_dims: dict[str, DimensionScore] = {}
    for dim in all_dims:
        scores_a = [v.dimension_scores[dim].option_a for v in verdicts if dim in v.dimension_scores]
        scores_b = [v.dimension_scores[dim].option_b for v in verdicts if dim in v.dimension_scores]
        averaged_dims[dim] = DimensionScore(
            option_a=round(sum(scores_a) / len(scores_a), 2),
            option_b=round(sum(scores_b) / len(scores_b), 2),
        )

    # Average overall option scores
    avg_score_a = round(sum(v.option_a.score for v in verdicts) / len(verdicts), 2)
    avg_score_b = round(sum(v.option_b.score for v in verdicts) / len(verdicts), 2)

    # Use pros/cons and summary from the first run that matched the majority
    representative = next(v for v in verdicts if v.recommendation == majority)

    return Verdict(
        option_a=OptionScore(score=avg_score_a, pros=representative.option_a.pros, cons=representative.option_a.cons),
        option_b=OptionScore(score=avg_score_b, pros=representative.option_b.pros, cons=representative.option_b.cons),
        dimension_scores=averaged_dims,
        recommendation=majority,
        summary=representative.summary,
        confidence=confidence,
    )


async def judge_node(state: GraphState) -> dict:
    run_id = state["run_id"]
    problem = state["problem"]
    adr_a = state["adr_a"]
    adr_b = state["adr_b"]
    model = state["metadata"].get("model", "llama3")
    temperature = state["metadata"].get("judge_temperature", 0.2)

    logger.info("agent_started", run_id=run_id, agent="judge", consistency_runs=CONSISTENCY_RUNS)
    start = time.monotonic()

    prompt = load_prompt(problem, adr_a, adr_b)

    # Run all three judge calls concurrently
    verdicts = await asyncio.gather(*[
        call_judge_once(prompt, model, temperature, run_id, i)
        for i in range(CONSISTENCY_RUNS)
    ])

    verdict = consolidate(list(verdicts))

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info(
        "agent_completed",
        run_id=run_id,
        agent="judge",
        duration_ms=duration_ms,
        recommendation=verdict.recommendation,
        confidence=verdict.confidence,
    )

    return {"verdict": verdict}
