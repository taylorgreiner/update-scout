"""Factory for creating LLM providers."""

from src.core.config import Settings
from src.llm.anthropic import AnthropicProvider
from src.llm.base import BaseLLMProvider
from src.llm.ollama import OllamaProvider
from src.llm.openai import OpenAIProvider


def get_llm_provider(settings: Settings) -> BaseLLMProvider:
    """Get the configured LLM provider.

    Args:
        settings: Application settings

    Returns:
        Configured LLM provider instance

    Raises:
        ValueError: If provider is unknown or API key is missing
    """
    match settings.llm_provider:
        case "openai":
            if not settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
            return OpenAIProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
            )
        case "anthropic":
            if not settings.anthropic_api_key:
                raise ValueError(
                    "ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic"
                )
            return AnthropicProvider(
                api_key=settings.anthropic_api_key,
                model=settings.anthropic_model,
            )
        case "ollama":
            return OllamaProvider(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
            )
        case _:
            raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
