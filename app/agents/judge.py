import json
import re
import time
from pathlib import Path
from app.graph.state import GraphState
from app.models.verdict import Verdict
from app.services.ollama import call_ollama
from app.core.logging import get_logger

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "judge.txt"


def load_prompt(problem: str, adr_a: str, adr_b: str) -> str:
    template = PROMPT_PATH.read_text()
    return template.format(problem=problem, adr_a=adr_a, adr_b=adr_b)


def strip_markdown_fences(text: str) -> str:
    # Remove ```json ... ``` or ``` ... ``` wrappers if present
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


def parse_verdict(raw: str) -> Verdict:
    cleaned = strip_markdown_fences(raw)
    data = json.loads(cleaned)
    return Verdict.model_validate(data)


async def judge_node(state: GraphState) -> dict:
    run_id = state["run_id"]
    problem = state["problem"]
    adr_a = state["adr_a"]
    adr_b = state["adr_b"]
    model = state["metadata"].get("model", "llama3")
    temperature = state["metadata"].get("judge_temperature", 0.2)

    logger.info("agent_started", run_id=run_id, agent="judge")
    start = time.monotonic()

    prompt = load_prompt(problem, adr_a, adr_b)
    raw = await call_ollama(prompt, model=model, temperature=temperature)

    verdict = None
    try:
        verdict = parse_verdict(raw)
    except Exception as e:
        logger.warning("judge_parse_failed", run_id=run_id, error=str(e), retry_count=0)
        # Retry once with an explicit correction instruction
        retry_prompt = prompt + "\n\nYour last response was not valid JSON. Respond with only the JSON object."
        raw = await call_ollama(retry_prompt, model=model, temperature=temperature)
        verdict = parse_verdict(raw)

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info("agent_completed", run_id=run_id, agent="judge", duration_ms=duration_ms)

    return {"verdict": verdict}
