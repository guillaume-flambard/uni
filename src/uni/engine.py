"""
UNI Engine

Main orchestrator for UNI document processing.
"""

from typing import Optional, Tuple

from uni.llm import LLMConfig, ResultGenerator
from uni.enhanced_parser import EnhancedUniParser, EnhancedBlockBuilder
from uni.types import UniDocument, UniParseError, UniValidationError
from uni.validator import DocumentValidator


class UniEngine:
    """Main engine for UNI document processing."""

    def __init__(self, llm_config: Optional[LLMConfig] = None):
        self.llm_config = llm_config
        self.result_generator: Optional[ResultGenerator] = None

        if llm_config and llm_config.api_key:
            self.result_generator = ResultGenerator(llm_config)

    def parse_document(self, document: str) -> UniDocument:
        """
        Parse a UNI document string into a structured document.

        Args:
            document: Raw UNI document

        Returns:
            Parsed UniDocument

        Raises:
            UniParseError: If parsing fails
        """
        blocks = EnhancedUniParser.parse(document)

        return UniDocument(
            meta=EnhancedBlockBuilder.build_meta(blocks["META"]),
            policy=EnhancedBlockBuilder.build_policy(blocks["POLICY"]),
            intent=EnhancedBlockBuilder.build_intent(blocks["INTENT"]),
            context=EnhancedBlockBuilder.build_context(blocks["CONTEXT"]),
            constraints=EnhancedBlockBuilder.build_constraints(blocks["CONSTRAINTS"]),
            data=EnhancedBlockBuilder.build_data(blocks["DATA"]),
            output_schema=EnhancedBlockBuilder.build_output_schema(
                blocks["OUTPUT_SCHEMA"]
            ),
        )

    def validate_document(self, document: UniDocument) -> None:
        """
        Validate a parsed UNI document.

        Args:
            document: UniDocument to validate

        Raises:
            UniValidationError: If validation fails
        """
        DocumentValidator.validate(document)

        violations = DocumentValidator.check_policy_compliance(document)
        if violations:
            raise UniValidationError(
                f"Policy compliance violations:\n"
                + "\n".join(f"  - {v}" for v in violations)
            )

    def execute_document(
        self,
        document: UniDocument,
    ) -> UniDocument:
        """
        Execute a UNI document and generate RESULT block.

        Args:
            document: Validated UniDocument

        Returns:
            Document with RESULT block

        Raises:
            RuntimeError: If LLM not configured
        """
        if not self.result_generator:
            raise RuntimeError("LLM not configured. Provide api_key to UniEngine.")

        result = self.result_generator.generate(document)
        document.result = result

        return document

    def process(
        self,
        document: str,
        validate_only: bool = False,
    ) -> Tuple[UniDocument, bool]:
        """
        Process a UNI document through full pipeline.

        Args:
            document: Raw UNI document string
            validate_only: If True, skip execution

        Returns:
            Tuple of (UniDocument, success)
        """
        try:
            parsed = self.parse_document(document)
            self.validate_document(parsed)

            if validate_only:
                return parsed, True

            if self.result_generator:
                executed = self.execute_document(parsed)
                return executed, True
            else:
                return parsed, True

        except (UniParseError, UniValidationError) as e:
            raise

    @staticmethod
    def format_result_block(document: UniDocument) -> str:
        """Format RESULT block for output."""
        if not document.result:
            return ""

        lines = ["RESULT"]
        lines.append("")

        if isinstance(document.result.output, dict):
            lines.append("output:")
            for key, value in document.result.output.items():
                if isinstance(value, str) and "\n" in value:
                    lines.append(f"  {key}: |")
                    for line in value.split("\n"):
                        lines.append(f"    {line}")
                else:
                    lines.append(f"  {key}: {value}")
        else:
            lines.append(f"output: {document.result.output}")

        lines.append("")
        lines.append("constraints_report:")
        for report in document.result.constraints_report:
            lines.append(f"  - id: {report.id}")
            lines.append(f"    status: {report.status}")
            lines.append(f"    evidence: {report.evidence}")

        if document.result.unknowns:
            lines.append("")
            lines.append("unknowns:")
            for unknown in document.result.unknowns:
                lines.append(f"  - {unknown}")

        lines.append("")
        lines.append(f"confidence: {document.result.confidence.value}")

        return "\n".join(lines)
