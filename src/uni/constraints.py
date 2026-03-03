"""
UNI Constraint Engine

Evaluates constraints against output and provides reports.
"""

import json
import re
from typing import Any, Dict, List, Optional

from uni.types import (
    Constraint,
    ConstraintReport,
    ConstraintType,
    UniDocument,
)


class ConstraintEvaluator:
    """Evaluates constraints against output."""

    @staticmethod
    def evaluate_all(
        document: UniDocument,
        output: Any,
    ) -> List[ConstraintReport]:
        """
        Evaluate all constraints against output.

        Args:
            document: UNI document containing constraints
            output: Generated output to evaluate

        Returns:
            List of constraint reports
        """
        reports = []

        for constraint in document.constraints.constraints:
            report = ConstraintEvaluator.evaluate_constraint(
                constraint, output, document
            )
            reports.append(report)

        return reports

    @staticmethod
    def evaluate_constraint(
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """
        Evaluate a single constraint.

        Args:
            constraint: Constraint to evaluate
            output: Generated output
            document: Full UNI document for context

        Returns:
            Constraint report with status and evidence
        """
        verification = constraint.verification.lower()

        if "word" in verification or "length" in verification:
            return ConstraintEvaluator._check_length_constraint(
                constraint, output, document
            )

        if "format" in verification or "json" in verification:
            return ConstraintEvaluator._check_format_constraint(
                constraint, output, document
            )

        if "field" in verification:
            return ConstraintEvaluator._check_fields_constraint(
                constraint, output, document
            )

        return ConstraintEvaluator._check_generic_constraint(
            constraint, output, document
        )

    @staticmethod
    def _check_length_constraint(
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """Check length-related constraints."""
        verification = constraint.verification

        text = ""
        if isinstance(output, str):
            text = output
        elif isinstance(output, dict):
            text = json.dumps(output)

        word_count = len(text.split())
        char_count = len(text)

        numbers = re.findall(r"\d+", verification)

        if numbers:
            limit = int(numbers[0])

            if "word" in verification.lower():
                if word_count <= limit:
                    return ConstraintReport(
                        id=constraint.id,
                        status="pass",
                        evidence=f"Word count: {word_count} (limit: {limit})",
                    )
                else:
                    return ConstraintReport(
                        id=constraint.id,
                        status="fail",
                        evidence=f"Word count: {word_count} exceeds limit: {limit}",
                    )

            if "char" in verification.lower() or "character" in verification.lower():
                if char_count <= limit:
                    return ConstraintReport(
                        id=constraint.id,
                        status="pass",
                        evidence=f"Character count: {char_count} (limit: {limit})",
                    )
                else:
                    return ConstraintReport(
                        id=constraint.id,
                        status="fail",
                        evidence=f"Character count: {char_count} exceeds limit: {limit}",
                    )

        return ConstraintEvaluator._check_generic_constraint(
            constraint, output, document
        )

    @staticmethod
    def _check_format_constraint(
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """Check format-related constraints."""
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

        return ConstraintEvaluator._check_generic_constraint(
            constraint, output, document
        )

    @staticmethod
    def _check_fields_constraint(
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """Check required fields constraints."""
        if not isinstance(output, dict):
            return ConstraintReport(
                id=constraint.id,
                status="fail",
                evidence="Output is not an object, cannot check fields",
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

    @staticmethod
    def _check_generic_constraint(
        constraint: Constraint,
        output: Any,
        document: UniDocument,
    ) -> ConstraintReport:
        """Generic constraint check (best effort)."""
        if constraint.type == ConstraintType.STRICT:
            return ConstraintReport(
                id=constraint.id,
                status="fail",
                evidence=f"Unable to verify strict constraint: {constraint.statement}. "
                f"Manual verification required.",
            )
        else:
            return ConstraintReport(
                id=constraint.id,
                status="pass",
                evidence=f"Soft constraint (no automated check): {constraint.statement}",
            )

    @staticmethod
    def has_failures(reports: List[ConstraintReport]) -> bool:
        """Check if any constraint report has failed."""
        return any(r.status == "fail" for r in reports)

    @staticmethod
    def get_strict_failures(reports: List[ConstraintReport]) -> List[ConstraintReport]:
        """Get only the failed strict constraint reports."""
        return [r for r in reports if r.status == "fail"]
