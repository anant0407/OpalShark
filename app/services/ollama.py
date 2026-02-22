import httpx
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


async def call_ollama(
    prompt: str,
    model: str | None = None,
    temperature: float = 0.7,
) -> str:
    settings = get_settings()
    model = model or settings.ollama_default_model
    url = f"{settings.ollama_base_url}/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }

    logger.debug("ollama_request", model=model, temperature=temperature)

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()

    result = response.json()
    text = result.get("response", "")

    logger.debug("ollama_response", model=model, response_length=len(text))
    return text
