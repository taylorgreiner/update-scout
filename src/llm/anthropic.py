"""Anthropic LLM provider."""

from anthropic import AsyncAnthropic

from src.llm.base import AnalysisResult, BaseLLMProvider


class AnthropicProvider(BaseLLMProvider):
    """LLM provider using Anthropic API."""

    def __init__(self, api_key: str, model: str = "claude-3-haiku-20240307"):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def analyze_changes(
        self,
        old_content: str,
        new_content: str,
        interest_description: str,
        company_name: str,
        product_name: str,
    ) -> AnalysisResult:
        """Analyze changes using Anthropic."""
        prompt = self._build_prompt(
            old_content,
            new_content,
            interest_description,
            company_name,
            product_name,
        )

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=1000,
            messages=[
                {
                    "role": "user",
                    "content": f"{prompt}\n\nRemember to respond with valid JSON only, no other text.",
                }
            ],
        )

        response_text = response.content[0].text if response.content else ""
        return self._parse_response(response_text)
