"""
Export System

Export UNI documents to various formats.
"""

import json
from typing import Any, Dict

import yaml

from uni.types import UniDocument


class Exporter:
    """Export UNI documents to different formats."""

    @staticmethod
    def to_json(document: UniDocument, include_result: bool = True) -> str:
        """
        Export document to JSON.

        Args:
            document: UNI document
            include_result: Include RESULT block if present

        Returns:
            JSON string
        """
        data = {
            "meta": {
                "uni_version": document.meta.uni_version,
                "id": document.meta.id,
                "task_type": document.meta.task_type.value,
                "locale": document.meta.locale,
            },
            "policy": {
                "safety_mode": document.policy.safety_mode.value,
                "disallowed_actions": document.policy.disallowed_actions,
                "privacy": document.policy.privacy.value,
            },
            "intent": {
                "goal": document.intent.goal,
                "success_criteria": document.intent.success_criteria,
                "failure_criteria": document.intent.failure_criteria,
            },
            "context": {
                "environment": document.context.environment,
                "assumptions": document.context.assumptions,
                "dependencies": document.context.dependencies,
            },
            "constraints": [
                {
                    "id": c.id,
                    "type": c.type.value,
                    "statement": c.statement,
                    "verification": c.verification,
                }
                for c in document.constraints.constraints
            ],
            "data": [
                {
                    "trust_level": item.trust_level.value,
                    "source_ref": item.source_ref,
                    "content": item.content,
                }
                for item in document.data.items
            ],
            "output_schema": {
                "format": document.output_schema.format.value,
                "required_fields": document.output_schema.required_fields,
            },
        }

        if include_result and document.result:
            data["result"] = {
                "output": document.result.output,
                "constraints_report": [
                    {
                        "id": r.id,
                        "status": r.status,
                        "evidence": r.evidence,
                    }
                    for r in document.result.constraints_report
                ],
                "confidence": document.result.confidence.value,
                "unknowns": document.result.unknowns,
            }

        return json.dumps(data, indent=2)

    @staticmethod
    def to_yaml(document: UniDocument, include_result: bool = True) -> str:
        """
        Export document to YAML.

        Args:
            document: UNI document
            include_result: Include RESULT block if present

        Returns:
            YAML string
        """
        json_str = Exporter.to_json(document, include_result)
        data = json.loads(json_str)
        return yaml.dump(data, default_flow_style=False, sort_keys=False)

    @staticmethod
    def to_markdown(document: UniDocument, include_result: bool = True) -> str:
        """
        Export document to Markdown.

        Args:
            document: UNI document
            include_result: Include RESULT block if present

        Returns:
            Markdown string
        """
        lines = [f"# UNI Document: {document.meta.id}", ""]

        # Meta
        lines.extend(
            [
                "## Meta",
                f"- **Version**: {document.meta.uni_version}",
                f"- **Task Type**: {document.meta.task_type.value}",
                f"- **Locale**: {document.meta.locale or 'N/A'}",
                "",
            ]
        )

        # Intent
        lines.extend(
            [
                "## Intent",
                f"**Goal**: {document.intent.goal}",
                "",
                "**Success Criteria**:",
            ]
        )
        for criteria in document.intent.success_criteria:
            lines.append(f"- {criteria}")
        lines.append("")

        lines.append("**Failure Criteria**:")
        for criteria in document.intent.failure_criteria:
            lines.append(f"- {criteria}")
        lines.append("")

        # Constraints
        lines.extend(
            [
                "## Constraints",
                "",
            ]
        )
        for c in document.constraints.constraints:
            icon = "🔴" if c.type.value == "strict" else "🟡"
            lines.append(f"{icon} **{c.id}** ({c.type.value})")
            lines.append(f"   - {c.statement}")
            lines.append(f"   - Verification: `{c.verification}`")
            lines.append("")

        # Data
        lines.extend(
            [
                "## Data",
                "",
            ]
        )
        for i, item in enumerate(document.data.items):
            lines.append(f"**Source {i + 1}**: {item.source_ref}")
            lines.append(f"- Trust Level: {item.trust_level.value}")
            lines.append("- Content:")
            lines.append("```")
            lines.append(
                item.content[:500] + "..." if len(item.content) > 500 else item.content
            )
            lines.append("```")
            lines.append("")

        # Output Schema
        lines.extend(
            [
                "## Output Schema",
                f"- **Format**: {document.output_schema.format.value}",
                "- **Required Fields**:",
            ]
        )
        for field in document.output_schema.required_fields:
            lines.append(f"  - {field}")
        lines.append("")

        # Result
        if include_result and document.result:
            lines.extend(
                [
                    "## Result",
                    f"**Confidence**: {document.result.confidence.value}",
                    "",
                    "**Output**:",
                    "```json",
                    json.dumps(document.result.output, indent=2),
                    "```",
                    "",
                    "**Constraints Report**:",
                ]
            )

            for r in document.result.constraints_report:
                icon = "✅" if r.status == "pass" else "❌"
                lines.append(f"{icon} **{r.id}**: {r.evidence}")

            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def to_html(document: UniDocument, include_result: bool = True) -> str:
        """
        Export document to HTML.

        Args:
            document: UNI document
            include_result: Include RESULT block if present

        Returns:
            HTML string
        """
        md = Exporter.to_markdown(document, include_result)

        # Simple Markdown to HTML conversion
        html_lines = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            "  <title>UNI Document</title>",
            "  <style>",
            "    body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }",
            "    h1 { color: #333; }",
            "    h2 { color: #666; border-bottom: 2px solid #ddd; padding-bottom: 5px; }",
            "    code { background: #f4f4f4; padding: 2px 5px; border-radius: 3px; }",
            "    pre { background: #f4f4f4; padding: 10px; overflow-x: auto; }",
            "    .constraint { margin: 10px 0; padding: 10px; background: #f9f9f9; }",
            "  </style>",
            "</head>",
            "<body>",
        ]

        # Convert markdown to HTML (basic)
        for line in md.split("\n"):
            if line.startswith("# "):
                html_lines.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("## "):
                html_lines.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("**") and line.endswith("**"):
                content = line.strip("*")
                html_lines.append(f"<p><strong>{content}</strong></p>")
            elif line.startswith("```"):
                if "```" in line[3:]:
                    html_lines.append("</pre>")
                else:
                    html_lines.append("<pre>")
            elif line.startswith("- "):
                html_lines.append(f"<li>{line[2:]}</li>")
            elif line.strip():
                html_lines.append(f"<p>{line}</p>")

        html_lines.extend(
            [
                "</body>",
                "</html>",
            ]
        )

        return "\n".join(html_lines)


class BatchExporter:
    """Export multiple documents."""

    @staticmethod
    def export_batch(
        documents: list,
        format: str = "json",
        output_dir: str = "./exports",
    ):
        """
        Export multiple documents.

        Args:
            documents: List of (filename, UniDocument) tuples
            format: Export format (json, yaml, markdown, html)
            output_dir: Output directory
        """
        from pathlib import Path

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        for filename, document in documents:
            if format == "json":
                content = Exporter.to_json(document)
                ext = "json"
            elif format == "yaml":
                content = Exporter.to_yaml(document)
                ext = "yaml"
            elif format == "markdown":
                content = Exporter.to_markdown(document)
                ext = "md"
            elif format == "html":
                content = Exporter.to_html(document)
                ext = "html"
            else:
                raise ValueError(f"Unknown format: {format}")

            filepath = output_path / f"{filename}.{ext}"
            with open(filepath, "w") as f:
                f.write(content)

        print(f"✅ Exported {len(documents)} documents to {output_dir}")
