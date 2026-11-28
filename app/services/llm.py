from functools import lru_cache

from google import genai
from google.genai import types

from app.core import config
from app.core.logger import get_logger

logger = get_logger(__name__)


class LLMError(Exception):
    pass


@lru_cache
def get_client() -> genai.Client:
    return genai.Client(api_key=config.GEMINI_API_KEY)


def generate(prompt: str, **options):
    try:
        return get_client().models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(**options),
        )
    except Exception as error:
        logger.exception("Gemini request failed")
        raise LLMError("AI provider request failed") from error