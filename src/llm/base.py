"""Abstract base class for LLM providers."""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AnalysisResult:
    """Result of LLM change analysis."""

    has_relevant_changes: bool
    summary: str
    relevance_score: float  # 0.0 to 1.0
    key_points: list[str]


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def analyze_changes(
        self,
        old_content: str,
        new_content: str,
        interest_description: str,
        company_name: str,
        product_name: str,
    ) -> AnalysisResult:
        """Analyze changes between old and new content."""
        pass

    def _build_prompt(
        self,
        old_content: str,
        new_content: str,
        interest: str,
        company: str,
        product: str,
    ) -> str:
        """Build the analysis prompt."""
        # Truncate content to avoid token limits
        max_content_length = 5000
        old_content = old_content[:max_content_length]
        new_content = new_content[:max_content_length]

        return f"""You are analyzing release notes for {company} {product}.

The user is specifically interested in: {interest}

PREVIOUS CONTENT:
{old_content}

---

NEW CONTENT:
{new_content}

---

Analyze any changes between the previous and new content. Focus only on changes that are relevant to the user's stated interests.

Respond with valid JSON in this exact format:
{{
    "has_relevant_changes": true or false,
    "summary": "Brief 1-2 sentence summary of relevant changes, or 'No relevant changes detected' if none",
    "relevance_score": 0.0 to 1.0 (how relevant are the changes to the user's interests),
    "key_points": ["bullet point 1", "bullet point 2"] or empty array if no relevant changes
}}

Important:
- Only report changes that match the user's stated interests
- If no relevant changes are found, set has_relevant_changes to false
- Be concise but informative in the summary
- relevance_score of 0.0 means not relevant at all, 1.0 means extremely relevant"""

    def _parse_response(self, response_text: str) -> AnalysisResult:
        """Parse LLM response into AnalysisResult."""
        try:
            # Try to extract JSON from response
            response_text = response_text.strip()

            # Handle markdown code blocks
            if response_text.startswith("```"):
                lines = response_text.split("\n")
                # Remove first and last lines (code block markers)
                lines = [l for l in lines if not l.startswith("```")]
                response_text = "\n".join(lines)

            data = json.loads(response_text)

            return AnalysisResult(
                has_relevant_changes=bool(data.get("has_relevant_changes", False)),
                summary=str(data.get("summary", "Unable to analyze changes")),
                relevance_score=float(data.get("relevance_score", 0.0)),
                key_points=list(data.get("key_points", [])),
            )
        except (json.JSONDecodeError, KeyError, TypeError):
            # Return default result if parsing fails
            return AnalysisResult(
                has_relevant_changes=False,
                summary="Error parsing LLM response",
                relevance_score=0.0,
                key_points=[],
            )
