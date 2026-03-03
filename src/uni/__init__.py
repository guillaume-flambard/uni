"""
UNI - Universal Neural Interface

A semantic intermediate representation (IR) for LLM systems v0.2 YOLO Edition
"""

# Core modules
from uni.engine import UniEngine
from uni.llm import LLMConfig
from uni.parser import UniBlockBuilder, UniParser
from uni.types import (
    ConfidenceLevel,
    Constraint,
    ConstraintReport,
    ConstraintType,
    ConstraintsBlock,
    ContextBlock,
    DataBlock,
    DataItem,
    IntentBlock,
    MetaBlock,
    OutputFormat,
    OutputSchemaBlock,
    PlanBlock,
    PolicyBlock,
    PrivacyLevel,
    ResultBlock,
    SafetyMode,
    TaskType,
    Tool,
    ToolsBlock,
    TrustLevel,
    UniDocument,
    UniParseError,
    UniValidationError,
)
from uni.validator import BlockValidator, DocumentValidator

# Enhanced modules
from uni.enhanced_parser import EnhancedUniParser, EnhancedBlockBuilder
from uni.intelligent_constraints import IntelligentConstraintEvaluator
from uni.multi_llm import MultiLLMEngine, StreamingResultGenerator
from uni.tools import Tool, ToolRegistry, ToolCallingEngine
from uni.repl import UniREPL, start_repl
from uni.watch import UniWatchMode, BatchWatcher
from uni.templates import TemplateManager
from uni.exporter import Exporter, BatchExporter
from uni.observability import (
    ExecutionMetrics,
    ExecutionRecord,
    ExecutionHistory,
    MetricsCollector,
    UniLogger,
    ConstraintVisualizer,
)

__version__ = "0.2.0-yolo"

__all__ = [
    # Core
    "UniEngine",
    "LLMConfig",
    "UniParser",
    "UniBlockBuilder",
    "BlockValidator",
    "DocumentValidator",
    "UniDocument",
    "MetaBlock",
    "PolicyBlock",
    "IntentBlock",
    "ContextBlock",
    "ConstraintsBlock",
    "Constraint",
    "DataBlock",
    "DataItem",
    "PlanBlock",
    "ToolsBlock",
    "Tool",
    "OutputSchemaBlock",
    "ResultBlock",
    "ConstraintReport",
    "TaskType",
    "SafetyMode",
    "PrivacyLevel",
    "TrustLevel",
    "ConstraintType",
    "OutputFormat",
    "ConfidenceLevel",
    "UniParseError",
    "UniValidationError",
    # Enhanced
    "EnhancedUniParser",
    "EnhancedBlockBuilder",
    "IntelligentConstraintEvaluator",
    "MultiLLMEngine",
    "StreamingResultGenerator",
    "ToolRegistry",
    "ToolCallingEngine",
    "UniREPL",
    "start_repl",
    "UniWatchMode",
    "BatchWatcher",
    "TemplateManager",
    "Exporter",
    "BatchExporter",
    "ExecutionMetrics",
    "ExecutionRecord",
    "ExecutionHistory",
    "MetricsCollector",
    "UniLogger",
    "ConstraintVisualizer",
]
