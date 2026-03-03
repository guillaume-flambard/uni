"""
UNI Validator

Validates field-level constraints for UNI blocks.
"""

from typing import Any, Dict, List, Optional

from uni.types import (
    ConstraintType,
    DataBlock,
    IntentBlock,
    MetaBlock,
    OutputSchemaBlock,
    PolicyBlock,
    UniDocument,
    UniValidationError,
)


class BlockValidator:
    """Validates individual UNI blocks."""

    @staticmethod
    def validate_meta(block: MetaBlock) -> List[str]:
        """Validate META block."""
        errors = []

        if not block.uni_version:
            errors.append("META.uni_version is required")

        if not block.id:
            errors.append("META.id is required")

        if not block.task_type:
            errors.append("META.task_type is required")

        return errors

    @staticmethod
    def validate_policy(block: PolicyBlock) -> List[str]:
        """Validate POLICY block."""
        errors = []

        if not block.safety_mode:
            errors.append("POLICY.safety_mode is required")

        if block.disallowed_actions is None:
            errors.append("POLICY.disallowed_actions is required")

        if not block.privacy:
            errors.append("POLICY.privacy is required")

        return errors

    @staticmethod
    def validate_intent(block: IntentBlock) -> List[str]:
        """Validate INTENT block."""
        errors = []

        if not block.goal:
            errors.append("INTENT.goal is required")

        if not block.success_criteria:
            errors.append("INTENT.success_criteria is required")

        if not block.failure_criteria:
            errors.append("INTENT.failure_criteria is required")

        return errors

    @staticmethod
    def validate_constraints(block) -> List[str]:
        """Validate CONSTRAINTS block."""
        errors = []

        if not block.constraints:
            errors.append("CONSTRAINTS must have at least one constraint")

        for i, constraint in enumerate(block.constraints):
            prefix = f"CONSTRAINTS[{i}]"

            if not constraint.id:
                errors.append(f"{prefix}.id is required")

            if not constraint.statement:
                errors.append(f"{prefix}.statement is required")

            if not constraint.verification:
                errors.append(f"{prefix}.verification is required")

        return errors

    @staticmethod
    def validate_data(block: DataBlock) -> List[str]:
        """Validate DATA block."""
        errors = []

        if not block.items:
            errors.append("DATA must have at least one item")

        for i, item in enumerate(block.items):
            prefix = f"DATA[{i}]"

            if not item.source_ref:
                errors.append(f"{prefix}.source_ref is required")

            if not item.content:
                errors.append(f"{prefix}.content is required")

        return errors

    @staticmethod
    def validate_output_schema(block: OutputSchemaBlock) -> List[str]:
        """Validate OUTPUT_SCHEMA block."""
        errors = []

        if not block.format:
            errors.append("OUTPUT_SCHEMA.format is required")

        if not block.required_fields:
            errors.append("OUTPUT_SCHEMA.required_fields is required")

        return errors


class DocumentValidator:
    """Validates complete UNI documents."""

    @staticmethod
    def validate(document: UniDocument) -> None:
        """
        Validate a complete UNI document.

        Args:
            document: UniDocument to validate

        Raises:
            UniValidationError: If validation fails
        """
        all_errors = []

        all_errors.extend(BlockValidator.validate_meta(document.meta))
        all_errors.extend(BlockValidator.validate_policy(document.policy))
        all_errors.extend(BlockValidator.validate_intent(document.intent))
        all_errors.extend(BlockValidator.validate_constraints(document.constraints))
        all_errors.extend(BlockValidator.validate_data(document.data))
        all_errors.extend(BlockValidator.validate_output_schema(document.output_schema))

        if all_errors:
            raise UniValidationError(
                f"Document validation failed:\n"
                + "\n".join(f"  - {e}" for e in all_errors)
            )

    @staticmethod
    def check_policy_compliance(document: UniDocument) -> List[str]:
        """
        Check if DATA respects POLICY constraints.

        Args:
            document: UniDocument to check

        Returns:
            List of compliance violations (empty if compliant)
        """
        violations = []

        disallowed = set(document.policy.disallowed_actions)
        policy = document.policy

        for i, item in enumerate(document.data.items):
            content_lower = item.content.lower()

            for action in disallowed:
                if action.lower() in content_lower:
                    violations.append(f"DATA[{i}] contains disallowed action: {action}")

        return violations
