import logging
from collections.abc import AsyncGenerator

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

# Initialize clients
groq_client = None
if settings.GROQ_API_KEY:
    groq_client = AsyncOpenAI(
        base_url="https://api.groq.com/openai/v1", api_key=settings.GROQ_API_KEY
    )

openrouter_client = None
if settings.OPENROUTER_API_KEY:
    openrouter_client = AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY
    )


async def stream_reasoning(
    prompt: str,
    model_provider: str = "groq",
    system_prompt: str = "You are an expert academic advisor.",
) -> AsyncGenerator[str, None]:
    """Stream reasoning tokens from Groq (Llama 4) or OpenRouter (DeepSeek-R1)."""
    client = groq_client if model_provider == "groq" else openrouter_client
    model = (
        "llama-3.1-70b-versatile" if model_provider == "groq" else "deepseek/deepseek-r1"
    )  # Fallback/Default models

    if not client:
        # Mock response if no API key
        yield "Configuring local reasoning engine...\n"
        yield "API Key missing. Running in simulation mode.\n"
        import asyncio

        await asyncio.sleep(1)
        yield "Analyzing academic constraints...\n"
        yield "Graph traversal complete.\n"
        return

    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            stream=True,
            temperature=0.6,
            max_tokens=1024,
        )

        async for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content

    except Exception as e:
        logger.error(f"Reasoning stream error: {e}")
        yield f"Error: {str(e)}"
