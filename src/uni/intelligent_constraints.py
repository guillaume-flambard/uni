"""
Intelligent Constraint Engine

Advanced constraint evaluation with LLM support for soft constraints.
"""

import json
import re
from typing import Any, Dict, List, Optional

from uni.llm import LLMConfig
from uni.multi_llm import MultiLLMEngine
from uni.types import (
    ConfidenceLevel,
    Constraint,
    ConstraintReport,
    ConstraintType,
    UniDocument,
)


class IntelligentConstraintEvaluator:
    """Evaluates constraints with LLM support for complex checks."""

    def __init__(self, llm_config: Optional[LLMConfig] = None):
        self.llm_config = llm_config
        self.llm_engine = None
        if llm_config and llm_config.api_key:
            self.llm_engine = MultiLLMEngine(
                primary_key=llm_config.api_key,
                temperature=llm_config.temperature,
                max_tokens=llm_config.max_tokens,
            )

    def evaluate_all(
        self,
        document: UniDocument,
        output: Any,
        chain_of_thought: Optional[str] = None,
    ) -> List[ConstraintReport]:
        """
        Evaluate all constraints with intelligent checking.

        Args:
            document: UNI document
            output: Generated output
            chain_of_thought: Optional reasoning chain from LLM

        Returns:
            List of constraint reports
        """
        reports = []

        for constraint in document.constraints.constraints:
            if constraint.type == ConstraintType.SOFT and self.llm_engine:
                # Use LLM for soft constraints
                report = self._evaluate_with_llm(constraint, output, document)
            else:
                # Use deterministic evaluation for strict constraints
                report = self._evaluate_deterministic(
                    constraint, output, document, chain_of_thought
                )
            reports.append(report)

        return reports

    def _evaluate_deterministic(
        self,
        constraint: Constraint,
        output: Any,
        document: UniDocument,
        chain_of_thought: Optional[str],
    ) -> ConstraintReport:
        """Deterministic constraint evaluation."""
        verification = constraint.verification.lower()

        # Length checks
        if any(kw in verification for kw in ["word", "length", "char", "count"]):
            return self._check_length_constraint(constraint, output)

        # Format checks
        if any(kw in verification for kw in ["json", "format", "valid", "syntax"]):
            return self._check_format_constraint(constraint, output)

        # Field checks
        if any(kw in verification for kw in ["field", "key", "present", "exists"]):
            return self._check_fields_constraint(constraint, output, document)

        # Code/syntax checks
        if any(kw in verification for kw in ["code", "syntax", "parse", "ast"]):
            return self._check_code_constraint(constraint, output)

        # Content checks
        if any(kw in verification for kw in ["contains", "include", "has"]):
            return self._check_content_constraint(constraint, output)

        # Range checks
        if any(kw in verification for kw in ["range", "min", "max", "between"]):
            return self._check_range_constraint(constraint, output)

        # Default fallback
        return self._create_fallback_report(constraint)

    def _evaluate_with_llm(
        self,
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """Use LLM to evaluate soft constraint."""
        if not self.llm_engine:
            return self._create_fallback_report(constraint)

        prompt = f"""Evaluate if the following constraint is satisfied.

CONSTRAINT: {constraint.statement}
VERIFICATION RULE: {constraint.verification}

OUTPUT TO EVALUATE:
```
{json.dumps(output, indent=2) if isinstance(output, (dict, list)) else str(output)}
```

TASK CONTEXT:
Goal: {document.intent.goal}
Success criteria: {document.intent.success_criteria}

Respond with ONLY a JSON object in this exact format:
{{
  "satisfied": true/false,
  "confidence": "high/medium/low",
  "reasoning": "brief explanation of why",
  "evidence": "specific evidence from output"
}}
"""

        try:
            response = self.llm_engine.evaluate(prompt)
            result = json.loads(response)

            return ConstraintReport(
                id=constraint.id,
                status="pass" if result.get("satisfied", False) else "fail",
                evidence=f"{result.get('evidence', '')} (confidence: {result.get('confidence', 'medium')})",
            )
        except Exception as e:
            return ConstraintReport(
                id=constraint.id,
                status="fail" if constraint.type == ConstraintType.STRICT else "pass",
                evidence=f"LLM evaluation failed: {str(e)}",
            )

    def _check_length_constraint(
        self, constraint: Constraint, output: Any
    ) -> ConstraintReport:
        """Check length-related constraints."""
        verification = constraint.verification.lower()

        text = ""
        if isinstance(output, str):
            text = output
        elif isinstance(output, dict):
            # Try to find text fields
            for key in ["text", "content", "summary", "output", "result", "code"]:
                if key in output and isinstance(output[key], str):
                    text = output[key]
                    break
            if not text:
                text = json.dumps(output)

        word_count = len(text.split())
        char_count = len(text)

        # Extract numbers from verification
        numbers = re.findall(r"\d+", verification)

        if numbers:
            limit = int(numbers[0])

            if "word" in verification:
                passed = (
                    word_count <= limit
                    if "<=" in verification or "max" in verification
                    else word_count == limit
                )
                return ConstraintReport(
                    id=constraint.id,
                    status="pass" if passed else "fail",
                    evidence=f"Word count: {word_count} (limit: {limit})",
                )

            if "char" in verification or "character" in verification:
                passed = (
                    char_count <= limit
                    if "<=" in verification or "max" in verification
                    else char_count == limit
                )
                return ConstraintReport(
                    id=constraint.id,
                    status="pass" if passed else "fail",
                    evidence=f"Character count: {char_count} (limit: {limit})",
                )

        return self._create_fallback_report(constraint)

    def _check_format_constraint(
        self, constraint: Constraint, output: Any
    ) -> ConstraintReport:
        """Check format constraints."""
        verification = constraint.verification.lower()

        if "json" in verification:
            if isinstance(output, dict):
                return ConstraintReport(
                    id=constraint.id,
                    status="pass",
                    evidence="Output is valid JSON object",
                )
            try:
                json.loads(output if isinstance(output, str) else str(output))
                return ConstraintReport(
                    id=constraint.id,
                    status="pass",
                    evidence="Output is valid JSON",
                )
            except (json.JSONDecodeError, TypeError):
                return ConstraintReport(
                    id=constraint.id,
                    status="fail",
                    evidence="Output is not valid JSON",
                )

        if "yaml" in verification:
            try:
                import yaml

                yaml.safe_load(output if isinstance(output, str) else str(output))
                return ConstraintReport(
                    id=constraint.id,
                    status="pass",
                    evidence="Output is valid YAML",
                )
            except Exception:
                return ConstraintReport(
                    id=constraint.id,
                    status="fail",
                    evidence="Output is not valid YAML",
                )

        return self._create_fallback_report(constraint)

    def _check_fields_constraint(
        self, constraint: Constraint, output: Any, document: UniDocument
    ) -> ConstraintReport:
        """Check required fields."""
        if not isinstance(output, dict):
            return ConstraintReport(
                id=constraint.id,
                status="fail",
                evidence="Output is not a dictionary, cannot check fields",
            )

        required_fields = document.output_schema.required_fields
        missing = [f for f in required_fields if f not in output]

        if missing:
            return ConstraintReport(
                id=constraint.id,
                status="fail",
                evidence=f"Missing required fields: {missing}",
            )

        return ConstraintReport(
            id=constraint.id,
            status="pass",
            evidence=f"All required fields present: {required_fields}",
        )

    def _check_code_constraint(
        self, constraint: Constraint, output: Any
    ) -> ConstraintReport:
        """Check code syntax constraints."""
        verification = constraint.verification.lower()

        code = ""
        if isinstance(output, str):
            code = output
        elif isinstance(output, dict):
            code = output.get("code", output.get("output", ""))

        if "python" in verification or "ast" in verification:
            try:
                import ast

                ast.parse(code)
                return ConstraintReport(
                    id=constraint.id,
                    status="pass",
                    evidence="Python code is syntactically valid",
                )
            except SyntaxError as e:
                return ConstraintReport(
                    id=constraint.id,
                    status="fail",
                    evidence=f"Python syntax error: {str(e)}",
                )

        return self._create_fallback_report(constraint)

    def _check_content_constraint(
        self, constraint: Constraint, output: Any
    ) -> ConstraintReport:
        """Check content inclusion constraints."""
        text = str(output)

        # Extract what should be contained
        match = re.search(r'["\'](.+?)["\']', constraint.verification)
        if match:
            required = match.group(1)
            if required in text:
                return ConstraintReport(
                    id=constraint.id,
                    status="pass",
                    evidence=f"Required content '{required}' found",
                )
            else:
                return ConstraintReport(
                    id=constraint.id,
                    status="fail",
                    evidence=f"Required content '{required}' not found",
                )

        return self._create_fallback_report(constraint)

    def _check_range_constraint(
        self, constraint: Constraint, output: Any
    ) -> ConstraintReport:
        """Check numeric range constraints."""
        # Extract numbers
        numbers = re.findall(r"\d+", constraint.verification)

        if len(numbers) >= 2:
            min_val, max_val = int(numbers[0]), int(numbers[1])

            # Try to find numeric value in output
            output_str = str(output)
            output_nums = re.findall(r"\d+\.?\d*", output_str)

            if output_nums:
                val = float(output_nums[0])
                if min_val <= val <= max_val:
                    return ConstraintReport(
                        id=constraint.id,
                        status="pass",
                        evidence=f"Value {val} within range [{min_val}, {max_val}]",
                    )
                else:
                    return ConstraintReport(
                        id=constraint.id,
                        status="fail",
                        evidence=f"Value {val} outside range [{min_val}, {max_val}]",
                    )

        return self._create_fallback_report(constraint)

    def _create_fallback_report(self, constraint: Constraint) -> ConstraintReport:
        """Create fallback report for unverifiable constraints."""
        if constraint.type == ConstraintType.STRICT:
            return ConstraintReport(
                id=constraint.id,
                status="fail",
                evidence=f"Unable to automatically verify strict constraint: {constraint.statement}",
            )
        else:
            return ConstraintReport(
                id=constraint.id,
                status="pass",
                evidence=f"Soft constraint (manual verification required): {constraint.statement}",
            )

    @staticmethod
    def has_failures(reports: List[ConstraintReport]) -> bool:
        """Check if any constraint failed."""
        return any(r.status == "fail" for r in reports)

    @staticmethod
    def get_failure_summary(reports: List[ConstraintReport]) -> Dict[str, Any]:
        """Get summary of constraint failures."""
        failures = [r for r in reports if r.status == "fail"]
        return {
            "total": len(reports),
            "passed": len(reports) - len(failures),
            "failed": len(failures),
            "pass_rate": (len(reports) - len(failures)) / len(reports)
            if reports
            else 0,
            "failures": [{"id": r.id, "evidence": r.evidence} for r in failures],
        }
