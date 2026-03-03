"""Integration tests for UNI engine."""

import pytest

from uni.engine import UniEngine
from uni.types import UniParseError, UniValidationError


class TestUniEngine:
    """Test UNI engine end-to-end."""

    @pytest.fixture
    def sample_document(self):
        """Create a sample valid UNI document."""
        return """
META
uni_version: 0.1
id: test-integration-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions:
  - execute_code
privacy: internal

INTENT
goal: Summarize the provided text
success_criteria:
  - concise summary
  - captures main points
failure_criteria:
  - includes hallucinations
  - omits key information

CONTEXT
environment:
  lang: en
assumptions:
  - text is factual
dependencies: []

CONSTRAINTS
- id: c1
  type: strict
  statement: Summary must be under 50 words
  verification: word_count <= 50
- id: c2
  type: soft
  statement: Use simple language
  verification: readability_score > 60

DATA
trust_level: user
source_ref: test_input
text: The quick brown fox jumps over the lazy dog. This is a sample text for testing the UNI system.

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
  - word_count
"""

    def test_parse_document(self, sample_document):
        """Test parsing a document."""
        engine = UniEngine()
        parsed = engine.parse_document(sample_document)

        assert parsed.meta.id == "test-integration-001"
        assert parsed.meta.task_type.value == "text_summarization"
        assert len(parsed.constraints.constraints) == 2
        assert len(parsed.data.items) == 1

    def test_validate_document(self, sample_document):
        """Test validating a document."""
        engine = UniEngine()
        parsed = engine.parse_document(sample_document)

        engine.validate_document(parsed)  # Should not raise

    def test_parse_invalid_block_order(self):
        """Test parsing document with wrong block order."""
        invalid_doc = """
POLICY
safety_mode: standard

META
uni_version: 0.1
id: invalid
"""
        engine = UniEngine()

        with pytest.raises(UniParseError):
            engine.parse_document(invalid_doc)

    def test_validate_missing_required_field(self):
        """Test validation catches missing required fields."""
        incomplete_doc = """
META
uni_version: 0.1
id: test

POLICY
safety_mode: standard
disallowed_actions: []
privacy: internal

INTENT
goal:
success_criteria: []
failure_criteria: []

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Test
  verification: true

DATA
trust_level: user
source_ref: stdin
text: Hello

OUTPUT_SCHEMA
format: json
required_fields: []
"""
        engine = UniEngine()
        parsed = engine.parse_document(incomplete_doc)

        with pytest.raises(UniValidationError) as exc_info:
            engine.validate_document(parsed)

        assert "goal is required" in str(exc_info.value)

    def test_format_result_block(self):
        """Test formatting RESULT block."""
        from uni.types import (
            ConfidenceLevel,
            ConstraintReport,
            ResultBlock,
        )

        doc = UniEngine().parse_document("""
META
uni_version: 0.1
id: test
task_type: custom

POLICY
safety_mode: standard
disallowed_actions: []
privacy: internal

INTENT
goal: Test
success_criteria: []
failure_criteria: []

CONTEXT
environment: {}

CONSTRAINTS

DATA
trust_level: user
source_ref: stdin
text: Hello

OUTPUT_SCHEMA
format: json
required_fields:
  - result
""")

        doc.result = ResultBlock(
            output={"result": "success"},
            constraints_report=[
                ConstraintReport(
                    id="c1",
                    status="pass",
                    evidence="All checks passed",
                )
            ],
            confidence=ConfidenceLevel.HIGH,
        )

        formatted = UniEngine.format_result_block(doc)

        assert "RESULT" in formatted
        assert "output:" in formatted
        assert "constraints_report:" in formatted
        assert "confidence: high" in formatted
