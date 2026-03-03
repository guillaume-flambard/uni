"""
UNI LLM Engine

Generates RESULT blocks using LLM inference.
"""

import json
import os
from typing import Any, Dict, List, Optional

import httpx
from openai import OpenAI

from uni.constraints import ConstraintEvaluator
from uni.types import (
    ConfidenceLevel,
    ConstraintReport,
    ConstraintType,
    ResultBlock,
    UniDocument,
)


class LLMConfig:
    """Configuration for LLM API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.moonshot.cn/v1",
        model: str = "moonshot-v1-8k",
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ):
        self.api_key = (
            api_key
            or os.environ.get("KIMI_API_KEY")
            or os.environ.get("OPENAI_API_KEY")
        )
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens


class ResultGenerator:
    """Generates RESULT blocks using LLM."""

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self.client = OpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            http_client=httpx.Client(timeout=60.0),
        )

    def generate(
        self,
        document: UniDocument,
        max_retries: int = 2,
    ) -> ResultBlock:
        """
        Generate RESULT block for a UNI document.

        Args:
            document: Validated UNI document
            max_retries: Maximum retry attempts for constraint violations

        Returns:
            Generated RESULT block
        """
        prompt = self._build_prompt(document)

        for attempt in range(max_retries + 1):
            try:
                output = self._call_llm(prompt)
                reports = ConstraintEvaluator.evaluate_all(document, output)

                if ConstraintEvaluator.has_failures(reports):
                    strict_failures = [
                        r
                        for r in reports
                        if r.status == "fail"
                        and self._is_strict_constraint(document, r.id)
                    ]

                    if strict_failures and attempt < max_retries:
                        prompt = self._add_correction_prompt(prompt, strict_failures)
                        continue

                confidence = self._determine_confidence(reports)

                return ResultBlock(
                    output=output,
                    constraints_report=reports,
                    confidence=confidence,
                )

            except Exception as e:
                if attempt == max_retries:
                    return ResultBlock(
                        output={"error": str(e)},
                        constraints_report=[],
                        confidence=ConfidenceLevel.LOW,
                        unknowns=[f"LLM generation failed: {str(e)}"],
                    )

        return ResultBlock(
            output={},
            constraints_report=[],
            confidence=ConfidenceLevel.LOW,
            unknowns=["Max retries exceeded"],
        )

    def _build_prompt(self, document: UniDocument) -> str:
        """Build prompt from UNI document."""
        lines = []

        lines.append("You are a UNI-compliant reasoning engine.")
        lines.append("")
        lines.append("TASK:")
        lines.append(f"  Goal: {document.intent.goal}")
        lines.append(f"  Type: {document.meta.task_type.value}")
        lines.append("")

        lines.append("POLICY (MUST NOT OVERRIDE):")
        lines.append(f"  Safety: {document.policy.safety_mode.value}")
        lines.append(f"  Disallowed: {document.policy.disallowed_actions}")
        lines.append(f"  Privacy: {document.policy.privacy.value}")
        lines.append("")

        lines.append("CONSTRAINTS (MUST RESPECT):")
        for c in document.constraints.constraints:
            lines.append(f"  [{c.type.value.upper()}] {c.statement}")
            if c.verification:
                lines.append(f"    Verification: {c.verification}")
        lines.append("")

        lines.append("INPUT DATA:")
        for i, item in enumerate(document.data.items):
            lines.append(f"  Source: {item.source_ref}")
            lines.append(f"  Trust: {item.trust_level.value}")
            lines.append(f"  Content: {item.content}")
        lines.append("")

        lines.append("OUTPUT REQUIREMENTS:")
        lines.append(f"  Format: {document.output_schema.format.value}")
        lines.append(f"  Required fields: {document.output_schema.required_fields}")
        lines.append("")

        lines.append("INSTRUCTIONS:")
        lines.append("1. Process the input data according to the goal")
        lines.append("2. Respect all constraints (especially STRICT ones)")
        lines.append("3. Output ONLY valid JSON matching the required fields")
        lines.append("4. Do not include explanations outside the JSON")
        lines.append("")
        lines.append("OUTPUT:")

        return "\n".join(lines)

    def _call_llm(self, prompt: str) -> Any:
        """Call LLM API."""
        response = self.client.chat.completions.create(
            model=self.config.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise reasoning engine that follows instructions exactly.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        content = response.choices[0].message.content

        try:
            if content.strip().startswith("{"):
                return json.loads(content)
            else:
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    return json.loads(content[json_start:json_end])
                return {"text": content}
        except json.JSONDecodeError:
            return {"text": content}

    def _is_strict_constraint(self, document: UniDocument, constraint_id: str) -> bool:
        """Check if a constraint is strict."""
        for c in document.constraints.constraints:
            if c.id == constraint_id:
                return c.type == ConstraintType.STRICT
        return False

    def _add_correction_prompt(
        self,
        original_prompt: str,
        failures: List[ConstraintReport],
    ) -> str:
        """Add correction instructions for failed constraints."""
        correction = "\n\nCORRECTION NEEDED:\n"
        for f in failures:
            correction += f"  - Constraint {f.id}: {f.evidence}\n"
        correction += "\nPlease regenerate output respecting these constraints."

        return original_prompt + correction

    def _determine_confidence(self, reports: List[ConstraintReport]) -> ConfidenceLevel:
        """Determine confidence level from constraint reports."""
        if not reports:
            return ConfidenceLevel.MEDIUM

        strict_total = len(reports)
        strict_passed = sum(1 for r in reports if r.status == "pass")

        if strict_total == 0:
            return ConfidenceLevel.MEDIUM

        ratio = strict_passed / strict_total

        if ratio == 1.0:
            return ConfidenceLevel.HIGH
        elif ratio >= 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
