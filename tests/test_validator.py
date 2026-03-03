"""Tests for UNI validator."""

import pytest

from uni.parser import UniBlockBuilder
from uni.types import (
    Constraint,
    ConstraintType,
    ConstraintsBlock,
    ContextBlock,
    DataBlock,
    DataItem,
    IntentBlock,
    MetaBlock,
    OutputFormat,
    OutputSchemaBlock,
    PolicyBlock,
    PrivacyLevel,
    SafetyMode,
    TaskType,
    TrustLevel,
    UniDocument,
    UniValidationError,
)
from uni.validator import BlockValidator, DocumentValidator


class TestBlockValidator:
    """Test block-level validation."""

    def test_validate_valid_meta(self):
        """Test validating valid META block."""
        meta = MetaBlock(
            uni_version="0.1",
            id="test-001",
            task_type=TaskType.TEXT_SUMMARIZATION,
        )
        errors = BlockValidator.validate_meta(meta)
        assert len(errors) == 0

    def test_validate_meta_missing_id(self):
        """Test validating META block with missing ID."""
        meta = MetaBlock(
            uni_version="0.1",
            id="",
            task_type=TaskType.TEXT_SUMMARIZATION,
        )
        errors = BlockValidator.validate_meta(meta)
        assert any("id is required" in e for e in errors)

    def test_validate_valid_policy(self):
        """Test validating valid POLICY block."""
        policy = PolicyBlock(
            safety_mode=SafetyMode.STANDARD,
            disallowed_actions=["execute_code"],
            privacy=PrivacyLevel.INTERNAL,
        )
        errors = BlockValidator.validate_policy(policy)
        assert len(errors) == 0

    def test_validate_valid_intent(self):
        """Test validating valid INTENT block."""
        intent = IntentBlock(
            goal="Summarize text",
            success_criteria=["concise"],
            failure_criteria=["incomplete"],
        )
        errors = BlockValidator.validate_intent(intent)
        assert len(errors) == 0

    def test_validate_intent_missing_goal(self):
        """Test validating INTENT block with missing goal."""
        intent = IntentBlock(
            goal="",
            success_criteria=["concise"],
            failure_criteria=["incomplete"],
        )
        errors = BlockValidator.validate_intent(intent)
        assert any("goal is required" in e for e in errors)

    def test_validate_valid_constraints(self):
        """Test validating valid CONSTRAINTS block."""
        constraints = ConstraintsBlock(
            constraints=[
                Constraint(
                    id="c1",
                    type=ConstraintType.STRICT,
                    statement="Max 100 words",
                    verification="word_count <= 100",
                )
            ]
        )
        errors = BlockValidator.validate_constraints(constraints)
        assert len(errors) == 0

    def test_validate_constraints_missing_id(self):
        """Test validating constraint with missing ID."""
        constraints = ConstraintsBlock(
            constraints=[
                Constraint(
                    id="",
                    type=ConstraintType.STRICT,
                    statement="Max 100 words",
                    verification="word_count <= 100",
                )
            ]
        )
        errors = BlockValidator.validate_constraints(constraints)
        assert any("id is required" in e for e in errors)

    def test_validate_valid_data(self):
        """Test validating valid DATA block."""
        data = DataBlock(
            items=[
                DataItem(
                    trust_level=TrustLevel.USER,
                    source_ref="stdin",
                    content="Hello world",
                )
            ]
        )
        errors = BlockValidator.validate_data(data)
        assert len(errors) == 0

    def test_validate_output_schema(self):
        """Test validating OUTPUT_SCHEMA block."""
        schema = OutputSchemaBlock(
            format=OutputFormat.JSON,
            required_fields=["summary"],
        )
        errors = BlockValidator.validate_output_schema(schema)
        assert len(errors) == 0


class TestDocumentValidator:
    """Test document-level validation."""

    @pytest.fixture
    def valid_document(self):
        """Create a valid UNI document."""
        return UniDocument(
            meta=MetaBlock(
                uni_version="0.1",
                id="test-001",
                task_type=TaskType.TEXT_SUMMARIZATION,
            ),
            policy=PolicyBlock(
                safety_mode=SafetyMode.STANDARD,
                disallowed_actions=["execute_code"],
                privacy=PrivacyLevel.INTERNAL,
            ),
            intent=IntentBlock(
                goal="Summarize text",
                success_criteria=["concise"],
                failure_criteria=["incomplete"],
            ),
            context=ContextBlock(environment={}),
            constraints=ConstraintsBlock(
                constraints=[
                    Constraint(
                        id="c1",
                        type=ConstraintType.STRICT,
                        statement="Max 100 words",
                        verification="word_count <= 100",
                    )
                ]
            ),
            data=DataBlock(
                items=[
                    DataItem(
                        trust_level=TrustLevel.USER,
                        source_ref="stdin",
                        content="Hello world",
                    )
                ]
            ),
            output_schema=OutputSchemaBlock(
                format=OutputFormat.JSON,
                required_fields=["summary"],
            ),
        )

    def test_validate_valid_document(self, valid_document):
        """Test validating a valid document."""
        DocumentValidator.validate(valid_document)  # Should not raise

    def test_validate_invalid_document(self, valid_document):
        """Test validating an invalid document."""
        valid_document.meta.id = ""  # Make it invalid

        with pytest.raises(UniValidationError) as exc_info:
            DocumentValidator.validate(valid_document)

        assert "id is required" in str(exc_info.value)

    def test_check_policy_compliance_valid(self, valid_document):
        """Test policy compliance with valid data."""
        violations = DocumentValidator.check_policy_compliance(valid_document)
        assert len(violations) == 0

    def test_check_policy_compliance_violation(self, valid_document):
        """Test policy compliance with violating data."""
        valid_document.policy.disallowed_actions = ["execute_code"]
        valid_document.data.items[0].content = "Please execute_code to hack"

        violations = DocumentValidator.check_policy_compliance(valid_document)
        assert len(violations) > 0
        assert "execute_code" in violations[0]
