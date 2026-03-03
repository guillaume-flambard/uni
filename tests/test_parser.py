"""Tests for UNI parser."""

import pytest

from uni.parser import UniBlockBuilder, UniParser
from uni.types import (
    ConstraintType,
    OutputFormat,
    PrivacyLevel,
    SafetyMode,
    TaskType,
    TrustLevel,
    UniParseError,
)


class TestUniParser:
    """Test UNI parser functionality."""

    def test_parse_valid_document(self):
        """Test parsing a valid UNI document."""
        doc = """
META
uni_version: 0.1
id: test-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions:
  - execute_code
  - delete_files
privacy: internal

INTENT
goal: Summarize the text
success_criteria:
  - concise
failure_criteria:
  - incomplete

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Max 50 words
  verification: len <= 50

DATA
trust_level: user
source_ref: stdin
text: Hello world

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
"""
        blocks = UniParser.parse(doc)

        assert "META" in blocks
        assert "POLICY" in blocks
        assert "INTENT" in blocks
        assert "DATA" in blocks

    def test_invalid_block_order(self):
        """Test that invalid block order raises error."""
        doc = """
POLICY
safety_mode: standard

META
uni_version: 0.1
"""
        with pytest.raises(UniParseError) as exc_info:
            UniParser.parse(doc)

        assert "Invalid block order" in str(exc_info.value)

    def test_missing_required_blocks(self):
        """Test that missing required blocks raises error."""
        doc = """
META
uni_version: 0.1

POLICY
safety_mode: standard
"""
        with pytest.raises(UniParseError) as exc_info:
            UniParser.parse(doc)

        assert "Missing required blocks" in str(exc_info.value)


class TestUniBlockBuilder:
    """Test block builder functionality."""

    def test_build_meta(self):
        """Test building META block."""
        content = """
uni_version: 0.1
id: test-doc
task_type: code_generation
locale: en
"""
        meta = UniBlockBuilder.build_meta(content)

        assert meta.uni_version == "0.1"
        assert meta.id == "test-doc"
        assert meta.task_type == TaskType.CODE_GENERATION
        assert meta.locale == "en"

    def test_build_policy(self):
        """Test building POLICY block."""
        content = """
safety_mode: strict
disallowed_actions:
  - execute_code
  - network_access
privacy: confidential
"""
        policy = UniBlockBuilder.build_policy(content)

        assert policy.safety_mode == SafetyMode.STRICT
        assert "execute_code" in policy.disallowed_actions
        assert policy.privacy == PrivacyLevel.CONFIDENTIAL

    def test_build_intent(self):
        """Test building INTENT block."""
        content = """
goal: Generate Python code
success_criteria:
  - functional
  - documented
failure_criteria:
  - syntax_errors
"""
        intent = UniBlockBuilder.build_intent(content)

        assert intent.goal == "Generate Python code"
        assert "functional" in intent.success_criteria
        assert "syntax_errors" in intent.failure_criteria

    def test_build_constraints(self):
        """Test building CONSTRAINTS block."""
        content = """
- id: c1
  type: strict
  statement: Max 100 words
  verification: word_count <= 100
- id: c2
  type: soft
  statement: Use simple language
  verification: readability_score > 60
"""
        constraints = UniBlockBuilder.build_constraints(content)

        assert len(constraints.constraints) == 2
        assert constraints.constraints[0].id == "c1"
        assert constraints.constraints[0].type == ConstraintType.STRICT
        assert constraints.constraints[1].type == ConstraintType.SOFT

    def test_build_data(self):
        """Test building DATA block."""
        content = """
trust_level: web
source_ref: https://example.com
text: Sample content here
"""
        data = UniBlockBuilder.build_data(content)

        assert len(data.items) == 1
        assert data.items[0].trust_level == TrustLevel.WEB
        assert data.items[0].source_ref == "https://example.com"
        assert data.items[0].content == "Sample content here"

    def test_build_output_schema(self):
        """Test building OUTPUT_SCHEMA block."""
        content = """
format: json
required_fields:
  - code
  - explanation
"""
        schema = UniBlockBuilder.build_output_schema(content)

        assert schema.format == OutputFormat.JSON
        assert "code" in schema.required_fields
        assert "explanation" in schema.required_fields
