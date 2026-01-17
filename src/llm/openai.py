"""OpenAI LLM provider."""

from openai import AsyncOpenAI

from src.llm.base import AnalysisResult, BaseLLMProvider


class OpenAIProvider(BaseLLMProvider):
    """LLM provider using OpenAI API."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def analyze_changes(
        self,
        old_content: str,
        new_content: str,
        interest_description: str,
        company_name: str,
        product_name: str,
    ) -> AnalysisResult:
        """Analyze changes using OpenAI."""
        prompt = self._build_prompt(
            old_content,
            new_content,
            interest_description,
            company_name,
            product_name,
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that analyzes release notes and changelogs. Always respond with valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=1000,
        )

        response_text = response.choices[0].message.content or ""
        return self._parse_response(response_text)
