"""
UNI Parser

Parses UNI documents into structured blocks.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from uni.types import (
    Constraint,
    ConstraintType,
    ContextBlock,
    ConstraintsBlock,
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
    UniParseError,
)


BLOCK_ORDER = [
    "META",
    "POLICY",
    "INTENT",
    "CONTEXT",
    "CONSTRAINTS",
    "DATA",
    "PLAN",
    "TOOLS",
    "OUTPUT_SCHEMA",
    "RESULT",
]

REQUIRED_BLOCKS = [
    "META",
    "POLICY",
    "INTENT",
    "CONTEXT",
    "CONSTRAINTS",
    "DATA",
    "OUTPUT_SCHEMA",
]


class UniParser:
    """Parser for UNI documents."""

    @staticmethod
    def parse(document: str) -> Dict[str, str]:
        """
        Parse a UNI document into raw blocks.

        Args:
            document: Raw UNI document string

        Returns:
            Dictionary of block_name -> raw content

        Raises:
            UniParseError: If block order is invalid
        """
        blocks = {}
        current_block = None
        buffer = []

        lines = document.splitlines()

        for line in lines:
            stripped = line.strip()

            if stripped in BLOCK_ORDER:
                if current_block:
                    blocks[current_block] = "\n".join(buffer).strip()
                    buffer = []

                current_block = stripped
                continue

            if current_block:
                buffer.append(line)

        if current_block:
            blocks[current_block] = "\n".join(buffer).strip()

        UniParser._validate_block_order(blocks)
        UniParser._validate_required_blocks(blocks)

        return blocks

    @staticmethod
    def _validate_block_order(blocks: Dict[str, str]) -> None:
        """Validate that blocks appear in correct order."""
        found_blocks = list(blocks.keys())
        expected = [b for b in BLOCK_ORDER if b in found_blocks]

        if found_blocks != expected:
            raise UniParseError(
                f"Invalid block order.\nExpected: {expected}\nFound: {found_blocks}"
            )

    @staticmethod
    def _validate_required_blocks(blocks: Dict[str, str]) -> None:
        """Validate that all required blocks are present."""
        missing = [b for b in REQUIRED_BLOCKS if b not in blocks]
        if missing:
            raise UniParseError(f"Missing required blocks: {missing}")

    @staticmethod
    def parse_fields(content: str) -> Dict[str, Any]:
        """
        Parse field key-value pairs from block content.

        Supports:
        - key: value (single line)
        - key:
            - item1
            - item2 (list)
        """
        fields = {}
        lines = content.splitlines()
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped or stripped.startswith("-"):
                i += 1
                continue

            if ":" in stripped:
                key, sep, value = stripped.partition(":")
                key = key.strip()
                value = value.strip()

                if not value and i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line.startswith("-"):
                        fields[key], i = UniParser._parse_list(lines, i + 1)
                        continue
                    else:
                        fields[key] = UniParser._parse_multiline(lines, i + 1)
                        i = UniParser._find_next_field(lines, i + 1)
                        continue
                else:
                    fields[key] = UniParser._parse_value(value)

            i += 1

        return fields

    @staticmethod
    def _parse_list(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
        """Parse a list of items starting at start_idx."""
        items = []
        i = start_idx

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if stripped.startswith("-"):
                items.append(stripped[1:].strip())
                i += 1
            elif not stripped:
                i += 1
            else:
                break

        return items, i - 1

    @staticmethod
    def _parse_multiline(lines: List[str], start_idx: int) -> str:
        """Parse multi-line value."""
        values = []
        i = start_idx

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            if ":" in stripped and not stripped.startswith("-"):
                break

            values.append(line)
            i += 1

        return "\n".join(values).strip()

    @staticmethod
    def _find_next_field(lines: List[str], start_idx: int) -> int:
        """Find index of next field definition."""
        i = start_idx

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if stripped and ":" in stripped and not stripped.startswith("-"):
                return i

            i += 1

        return i

    @staticmethod
    def _parse_value(value: str) -> Any:
        """Parse a single value, converting types if possible."""
        value = value.strip()

        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False
        if value.lower() == "null" or value.lower() == "none":
            return None

        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        if value.startswith('"') and value.endswith('"'):
            return value[1:-1]
        if value.startswith("'") and value.endswith("'"):
            return value[1:-1]

        return value

    @staticmethod
    def parse_constraints(content: str) -> List[Constraint]:
        """Parse constraints from CONSTRAINTS block."""
        constraints = []
        lines = content.splitlines()
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            if line.startswith("-"):
                constraint, i = UniParser._parse_constraint_item(lines, i)
                if constraint:
                    constraints.append(constraint)
            else:
                i += 1

        return constraints

    @staticmethod
    def _parse_constraint_item(
        lines: List[str], start_idx: int
    ) -> Tuple[Optional[Constraint], int]:
        """Parse a single constraint item."""
        i = start_idx
        constraint_data = {}

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped.startswith("-") and stripped:
                if ":" in stripped:
                    key, _, value = stripped.partition(":")
                    constraint_data[key.strip()] = value.strip()
                i += 1
            elif stripped.startswith("-") and i != start_idx:
                break
            else:
                i += 1

        if constraint_data:
            return (
                Constraint(
                    id=constraint_data.get("id", ""),
                    type=ConstraintType(constraint_data.get("type", "soft")),
                    statement=constraint_data.get("statement", ""),
                    verification=constraint_data.get("verification", ""),
                ),
                i - 1,
            )

        return None, i


class UniBlockBuilder:
    """Builds typed blocks from parsed content."""

    @staticmethod
    def build_meta(content: str) -> MetaBlock:
        """Build META block."""
        fields = UniParser.parse_fields(content)

        return MetaBlock(
            uni_version=fields.get("uni_version", "0.1"),
            id=fields.get("id", ""),
            task_type=TaskType(fields.get("task_type", "custom")),
            locale=fields.get("locale"),
        )

    @staticmethod
    def build_policy(content: str) -> PolicyBlock:
        """Build POLICY block."""
        fields = UniParser.parse_fields(content)

        disallowed = fields.get("disallowed_actions", [])
        if isinstance(disallowed, str):
            disallowed = [disallowed]

        return PolicyBlock(
            safety_mode=SafetyMode(fields.get("safety_mode", "standard")),
            disallowed_actions=disallowed,
            privacy=PrivacyLevel(fields.get("privacy", "internal")),
        )

    @staticmethod
    def build_intent(content: str) -> IntentBlock:
        """Build INTENT block."""
        fields = UniParser.parse_fields(content)

        success = fields.get("success_criteria", [])
        if isinstance(success, str):
            success = [success]

        failure = fields.get("failure_criteria", [])
        if isinstance(failure, str):
            failure = [failure]

        return IntentBlock(
            goal=fields.get("goal", ""),
            success_criteria=success,
            failure_criteria=failure,
        )

    @staticmethod
    def build_context(content: str) -> ContextBlock:
        """Build CONTEXT block."""
        fields = UniParser.parse_fields(content)

        assumptions = fields.get("assumptions", [])
        if isinstance(assumptions, str):
            assumptions = [assumptions]

        dependencies = fields.get("dependencies", [])
        if isinstance(dependencies, str):
            dependencies = [dependencies]

        return ContextBlock(
            environment=fields.get("environment", {}),
            assumptions=assumptions,
            dependencies=dependencies,
        )

    @staticmethod
    def build_constraints(content: str) -> ConstraintsBlock:
        """Build CONSTRAINTS block."""
        constraints = UniParser.parse_constraints(content)
        return ConstraintsBlock(constraints=constraints)

    @staticmethod
    def build_data(content: str) -> DataBlock:
        """Build DATA block."""
        fields = UniParser.parse_fields(content)

        trust = fields.get("trust_level", "user")
        source = fields.get("source_ref", "unknown")
        content_text = fields.get("text", fields.get("content", ""))

        if isinstance(content_text, list):
            content_text = "\n".join(content_text)

        item = DataItem(
            trust_level=TrustLevel(trust),
            source_ref=source,
            content=content_text,
        )

        return DataBlock(items=[item])

    @staticmethod
    def build_output_schema(content: str) -> OutputSchemaBlock:
        """Build OUTPUT_SCHEMA block."""
        fields = UniParser.parse_fields(content)

        required = fields.get("required_fields", [])
        if isinstance(required, str):
            required = [required]

        return OutputSchemaBlock(
            format=OutputFormat(fields.get("format", "text")),
            required_fields=required,
        )
