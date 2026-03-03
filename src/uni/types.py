"""
UNI v0.1 Type Definitions

Type system for the Universal Neural Interface.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class TaskType(Enum):
    """Task types for META block."""

    TEXT_SUMMARIZATION = "text_summarization"
    CODE_GENERATION = "code_generation"
    QUESTION_ANSWERING = "question_answering"
    DATA_EXTRACTION = "data_extraction"
    TRANSLATION = "translation"
    CUSTOM = "custom"


class SafetyMode(Enum):
    """Safety modes for POLICY block."""

    STANDARD = "standard"
    STRICT = "strict"
    PERMISSIVE = "permissive"


class PrivacyLevel(Enum):
    """Privacy levels for POLICY block."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"


class TrustLevel(Enum):
    """Trust levels for DATA block."""

    USER = "user"
    WEB = "web"
    INTERNAL = "internal"
    TOOL = "tool"


class ConstraintType(Enum):
    """Constraint types."""

    STRICT = "strict"
    SOFT = "soft"


class OutputFormat(Enum):
    """Output formats for OUTPUT_SCHEMA."""

    JSON = "json"
    YAML = "yaml"
    TEXT = "text"
    MARKDOWN = "markdown"


class ConfidenceLevel(Enum):
    """Confidence levels for RESULT block."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class MetaBlock:
    """META block definition."""

    uni_version: str
    id: str
    task_type: TaskType
    locale: Optional[str] = None


@dataclass
class PolicyBlock:
    """POLICY block definition."""

    safety_mode: SafetyMode
    disallowed_actions: List[str]
    privacy: PrivacyLevel


@dataclass
class IntentBlock:
    """INTENT block definition."""

    goal: str
    success_criteria: List[str]
    failure_criteria: List[str]


@dataclass
class ContextBlock:
    """CONTEXT block definition."""

    environment: Dict[str, Any]
    assumptions: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)


@dataclass
class Constraint:
    """Single constraint definition."""

    id: str
    type: ConstraintType
    statement: str
    verification: str


@dataclass
class ConstraintsBlock:
    """CONSTRAINTS block definition."""

    constraints: List[Constraint]


@dataclass
class DataItem:
    """Single data item."""

    trust_level: TrustLevel
    source_ref: str
    content: str


@dataclass
class DataBlock:
    """DATA block definition."""

    items: List[DataItem]


@dataclass
class PlanBlock:
    """PLAN block definition (optional)."""

    steps: List[str]


@dataclass
class Tool:
    """Tool definition for TOOLS block."""

    name: str
    description: str
    parameters: Optional[Dict[str, Any]] = None


@dataclass
class ToolsBlock:
    """TOOLS block definition (optional)."""

    tools: List[Tool]


@dataclass
class OutputSchemaBlock:
    """OUTPUT_SCHEMA block definition."""

    format: OutputFormat
    required_fields: List[str]
    schema: Optional[Dict[str, Any]] = None


@dataclass
class ConstraintReport:
    """Constraint evaluation report."""

    id: str
    status: str  # "pass" or "fail"
    evidence: str


@dataclass
class ResultBlock:
    """RESULT block definition."""

    output: Union[str, Dict[str, Any]]
    constraints_report: List[ConstraintReport]
    confidence: ConfidenceLevel
    unknowns: List[str] = field(default_factory=list)


@dataclass
class UniDocument:
    """Complete UNI document."""

    meta: MetaBlock
    policy: PolicyBlock
    intent: IntentBlock
    context: ContextBlock
    constraints: ConstraintsBlock
    data: DataBlock
    output_schema: OutputSchemaBlock
    plan: Optional[PlanBlock] = None
    tools: Optional[ToolsBlock] = None
    result: Optional[ResultBlock] = None


class UniParseError(Exception):
    """Error parsing UNI document."""

    pass


class UniValidationError(Exception):
    """Error validating UNI document."""

    pass
