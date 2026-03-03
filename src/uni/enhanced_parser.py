"""
Enhanced UNI Parser

Robust YAML-like parsing with nested objects and better list support.
"""

import re
from typing import Any, Dict, List, Optional, Tuple, Union

import yaml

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
    PlanBlock,
    PolicyBlock,
    PrivacyLevel,
    SafetyMode,
    TaskType,
    Tool,
    ToolsBlock,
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


class EnhancedUniParser:
    """Enhanced parser with YAML support and nested objects."""

    @staticmethod
    def parse(document: str) -> Dict[str, Any]:
        """
        Parse a UNI document using YAML for block content.

        Args:
            document: Raw UNI document string

        Returns:
            Dictionary of block_name -> parsed content

        Raises:
            UniParseError: If parsing fails
        """
        blocks = {}
        current_block = None
        buffer = []

        lines = document.splitlines()

        for line in lines:
            stripped = line.strip()

            if stripped in BLOCK_ORDER:
                if current_block:
                    # Parse previous block content as YAML
                    block_content = "\n".join(buffer).strip()
                    if block_content:
                        try:
                            blocks[current_block] = yaml.safe_load(block_content) or {}
                        except yaml.YAMLError as e:
                            raise UniParseError(f"YAML error in {current_block}: {e}")
                    else:
                        blocks[current_block] = {}
                    buffer = []

                current_block = stripped
                continue

            if current_block:
                buffer.append(line)

        # Don't forget last block
        if current_block:
            block_content = "\n".join(buffer).strip()
            if block_content:
                try:
                    blocks[current_block] = yaml.safe_load(block_content) or {}
                except yaml.YAMLError as e:
                    raise UniParseError(f"YAML error in {current_block}: {e}")
            else:
                blocks[current_block] = {}

        EnhancedUniParser._validate_block_order(blocks)
        EnhancedUniParser._validate_required_blocks(blocks)

        return blocks

    @staticmethod
    def _validate_block_order(blocks: Dict[str, Any]) -> None:
        """Validate block order."""
        found_blocks = list(blocks.keys())
        expected = [b for b in BLOCK_ORDER if b in found_blocks]

        if found_blocks != expected:
            raise UniParseError(
                f"Invalid block order.\nExpected: {expected}\nFound: {found_blocks}"
            )

    @staticmethod
    def _validate_required_blocks(blocks: Dict[str, Any]) -> None:
        """Validate required blocks."""
        missing = [b for b in REQUIRED_BLOCKS if b not in blocks]
        if missing:
            raise UniParseError(f"Missing required blocks: {missing}")


class EnhancedBlockBuilder:
    """Build typed blocks from YAML-parsed content."""

    @staticmethod
    def build_meta(content: Dict[str, Any]) -> MetaBlock:
        """Build META block."""
        return MetaBlock(
            uni_version=content.get("uni_version", "0.1"),
            id=content.get("id", ""),
            task_type=TaskType(content.get("task_type", "custom")),
            locale=content.get("locale"),
        )

    @staticmethod
    def build_policy(content: Dict[str, Any]) -> PolicyBlock:
        """Build POLICY block."""
        disallowed = content.get("disallowed_actions", [])
        if isinstance(disallowed, str):
            disallowed = [disallowed]

        return PolicyBlock(
            safety_mode=SafetyMode(content.get("safety_mode", "standard")),
            disallowed_actions=disallowed,
            privacy=PrivacyLevel(content.get("privacy", "internal")),
        )

    @staticmethod
    def build_intent(content: Dict[str, Any]) -> IntentBlock:
        """Build INTENT block."""
        success = content.get("success_criteria", [])
        if isinstance(success, str):
            success = [success]

        failure = content.get("failure_criteria", [])
        if isinstance(failure, str):
            failure = [failure]

        return IntentBlock(
            goal=content.get("goal", ""),
            success_criteria=success,
            failure_criteria=failure,
        )

    @staticmethod
    def build_context(content: Dict[str, Any]) -> ContextBlock:
        """Build CONTEXT block."""
        return ContextBlock(
            environment=content.get("environment", {}),
            assumptions=content.get("assumptions", []),
            dependencies=content.get("dependencies", []),
        )

    @staticmethod
    def build_constraints(content: Dict[str, Any]) -> ConstraintsBlock:
        """Build CONSTRAINTS block."""
        constraints = []

        # Support both list format and dict format
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    constraints.append(
                        Constraint(
                            id=item.get("id", ""),
                            type=ConstraintType(item.get("type", "soft")),
                            statement=item.get("statement", ""),
                            verification=item.get("verification", ""),
                        )
                    )
        elif isinstance(content, dict):
            for key, value in content.items():
                if isinstance(value, dict):
                    constraints.append(
                        Constraint(
                            id=key,
                            type=ConstraintType(value.get("type", "soft")),
                            statement=value.get("statement", ""),
                            verification=value.get("verification", ""),
                        )
                    )

        return ConstraintsBlock(constraints=constraints)

    @staticmethod
    def build_data(content: Dict[str, Any]) -> DataBlock:
        """Build DATA block."""
        items = []

        # Support multiple data items
        if isinstance(content, list):
            for item in content:
                items.append(
                    DataItem(
                        trust_level=TrustLevel(item.get("trust_level", "user")),
                        source_ref=item.get("source_ref", "unknown"),
                        content=item.get("text", item.get("content", "")),
                    )
                )
        else:
            # Single data item
            items.append(
                DataItem(
                    trust_level=TrustLevel(content.get("trust_level", "user")),
                    source_ref=content.get("source_ref", "unknown"),
                    content=content.get("text", content.get("content", "")),
                )
            )

        return DataBlock(items=items)

    @staticmethod
    def build_plan(content: Dict[str, Any]) -> Optional[PlanBlock]:
        """Build PLAN block (optional)."""
        if not content:
            return None

        steps = content.get("steps", [])
        if isinstance(steps, str):
            steps = [steps]

        return PlanBlock(steps=steps)

    @staticmethod
    def build_tools(content: Dict[str, Any]) -> Optional[ToolsBlock]:
        """Build TOOLS block (optional)."""
        if not content:
            return None

        tools = []
        tools_list = content.get("tools", [])

        if isinstance(tools_list, list):
            for tool in tools_list:
                if isinstance(tool, dict):
                    tools.append(
                        Tool(
                            name=tool.get("name", ""),
                            description=tool.get("description", ""),
                            parameters=tool.get("parameters"),
                        )
                    )
        elif isinstance(tools_list, dict):
            for name, config in tools_list.items():
                tools.append(
                    Tool(
                        name=name,
                        description=config.get("description", ""),
                        parameters=config.get("parameters"),
                    )
                )

        return ToolsBlock(tools=tools)

    @staticmethod
    def build_output_schema(content: Dict[str, Any]) -> OutputSchemaBlock:
        """Build OUTPUT_SCHEMA block."""
        required = content.get("required_fields", [])
        if isinstance(required, str):
            required = [required]

        return OutputSchemaBlock(
            format=OutputFormat(content.get("format", "text")),
            required_fields=required,
            schema=content.get("schema"),  # Optional JSON schema
        )
