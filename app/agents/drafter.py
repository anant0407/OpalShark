import time
from pathlib import Path
from app.graph.state import GraphState
from app.services.ollama import call_ollama
from app.core.logging import get_logger

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "drafter.txt"


def load_prompt(problem: str) -> str:
    template = PROMPT_PATH.read_text()
    return template.format(problem=problem)


async def drafter_node(state: GraphState) -> dict:
    run_id = state["run_id"]
    problem = state["problem"]
    model = state["metadata"].get("model", "llama3")
    temperature = state["metadata"].get("drafter_temperature", 0.7)

    logger.info("agent_started", run_id=run_id, agent="drafter")
    start = time.monotonic()

    prompt = load_prompt(problem)
    adr_a = await call_ollama(prompt, model=model, temperature=temperature)

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info("agent_completed", run_id=run_id, agent="drafter", duration_ms=duration_ms)

    return {"adr_a": adr_a}
