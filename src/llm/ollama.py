"""Ollama LLM provider for local/self-hosted models."""

import httpx

from src.llm.base import AnalysisResult, BaseLLMProvider


class OllamaProvider(BaseLLMProvider):
    """LLM provider using local Ollama server."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def analyze_changes(
        self,
        old_content: str,
        new_content: str,
        interest_description: str,
        company_name: str,
        product_name: str,
    ) -> AnalysisResult:
        """Analyze changes using Ollama."""
        prompt = self._build_prompt(
            old_content,
            new_content,
            interest_description,
            company_name,
            product_name,
        )

        # Add JSON instruction for Ollama
        full_prompt = f"""You are a helpful assistant that analyzes release notes and changelogs.
Always respond with valid JSON only, no other text or explanation.

{prompt}"""

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "format": "json",
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                    },
                },
                timeout=120.0,  # Ollama can be slow
            )
            response.raise_for_status()
            data = response.json()

        response_text = data.get("response", "")
        return self._parse_response(response_text)
