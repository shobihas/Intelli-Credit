"""The one place that creates the LLM client, so the model is set once (GROQ_MODEL)."""

from langchain_groq import ChatGroq

from app.core.config import get_settings


def get_llm(temperature: float = 0) -> ChatGroq:
    settings = get_settings()
    return ChatGroq(
        model=settings.groq_model,
        temperature=temperature,
        api_key=settings.groq_api_key,
        max_retries=5,  # the free tier has a low per-minute limit; wait and retry
    )
