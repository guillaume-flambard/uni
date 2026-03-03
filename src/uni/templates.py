"""
Template System

Document templates for common UNI tasks.
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


class TemplateManager:
    """Manage UNI document templates."""

    DEFAULT_TEMPLATES = {
        "summarization": {
            "description": "Text summarization task",
            "content": """META
uni_version: 0.1
id: {id}
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions:
  - execute_code
privacy: public

INTENT
goal: Summarize the provided text concisely
success_criteria:
  - Captures main points
  - Maintains factual accuracy
failure_criteria:
  - Includes hallucinations
  - Omits key information

CONTEXT
environment:
  language: {locale}

CONSTRAINTS
- id: c1
  type: strict
  statement: Summary must be under {max_words} words
  verification: word_count <= {max_words}
- id: c2
  type: strict
  statement: Output must be valid JSON
  verification: valid JSON format

DATA
trust_level: user
source_ref: input
text: |
  {content}

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
  - word_count
  - key_points
""",
            "variables": {
                "id": "summary-{timestamp}",
                "locale": "en",
                "max_words": "100",
                "content": "Your text here...",
            },
        },
        "code_generation": {
            "description": "Generate code with constraints",
            "content": """META
uni_version: 0.1
id: {id}
task_type: code_generation

POLICY
safety_mode: strict
disallowed_actions:
  - execute_generated_code
privacy: internal

INTENT
goal: Generate {language} code based on requirements
success_criteria:
  - Syntactically correct
  - Well documented
  - Follows best practices
failure_criteria:
  - Syntax errors
  - Missing documentation

CONTEXT
environment:
  language: {language}
  version: "{version}"

CONSTRAINTS
- id: c1
  type: strict
  statement: Code must be syntactically valid
  verification: syntax check passes
- id: c2
  type: strict
  statement: Must include docstring
  verification: contains docstring
- id: c3
  type: soft
  statement: Follow language best practices
  verification: idiomatic code

DATA
trust_level: user
source_ref: requirements
text: |
  {requirements}

OUTPUT_SCHEMA
format: json
required_fields:
  - code
  - explanation
  - complexity_analysis
""",
            "variables": {
                "id": "code-gen-{timestamp}",
                "language": "python",
                "version": "3.9+",
                "requirements": "Write a function that...",
            },
        },
        "qa": {
            "description": "Question answering with constraints",
            "content": """META
uni_version: 0.1
id: {id}
task_type: question_answering

POLICY
safety_mode: standard
disallowed_actions: []
privacy: {privacy}

INTENT
goal: Answer the question based on provided context
success_criteria:
  - Accurate answer
  - Cites sources
  - Complete response
failure_criteria:
  - Hallucinated information
  - No source citation

CONTEXT
environment:
  domain: {domain}

CONSTRAINTS
- id: c1
  type: strict
  statement: Answer must be based on provided context
  verification: context-based only
- id: c2
  type: soft
  statement: Cite specific sources
  verification: includes source references

DATA
trust_level: {trust_level}
source_ref: {source}
text: |
  {context}

Question: {question}

OUTPUT_SCHEMA
format: json
required_fields:
  - answer
  - confidence
  - sources
""",
            "variables": {
                "id": "qa-{timestamp}",
                "privacy": "public",
                "domain": "general",
                "trust_level": "web",
                "source": "input",
                "context": "Context text here...",
                "question": "What is...?",
            },
        },
        "translation": {
            "description": "Translation task",
            "content": """META
uni_version: 0.1
id: {id}
task_type: translation

POLICY
safety_mode: standard
disallowed_actions: []
privacy: internal

INTENT
goal: Translate text from {source_lang} to {target_lang}
success_criteria:
  - Preserves meaning
  - Natural phrasing
  - Accurate terminology
failure_criteria:
  - Lost meaning
  - Awkward phrasing

CONTEXT
environment:
  source_language: {source_lang}
  target_language: {target_lang}

CONSTRAINTS
- id: c1
  type: strict
  statement: Preserve original meaning
  verification: semantic equivalence
- id: c2
  type: soft
  statement: Use natural phrasing
  verification: native speaker approval

DATA
trust_level: user
source_ref: input
text: |
  {content}

OUTPUT_SCHEMA
format: json
required_fields:
  - translation
  - detected_phrases
""",
            "variables": {
                "id": "translate-{timestamp}",
                "source_lang": "en",
                "target_lang": "fr",
                "content": "Text to translate...",
            },
        },
    }

    def __init__(self, template_dir: str = "~/.uni/templates"):
        self.template_dir = Path(template_dir).expanduser()
        self.template_dir.mkdir(parents=True, exist_ok=True)
        self._save_default_templates()

    def _save_default_templates(self):
        """Save default templates to disk."""
        for name, template in self.DEFAULT_TEMPLATES.items():
            template_path = self.template_dir / f"{name}.yaml"
            if not template_path.exists():
                with open(template_path, "w") as f:
                    yaml.dump(template, f)

    def list_templates(self) -> Dict[str, str]:
        """List available templates with descriptions."""
        templates = {}

        for template_file in self.template_dir.glob("*.yaml"):
            name = template_file.stem
            try:
                with open(template_file) as f:
                    data = yaml.safe_load(f)
                    templates[name] = data.get("description", "No description")
            except:
                templates[name] = "Unknown"

        return templates

    def get_template(self, name: str) -> Optional[Dict[str, Any]]:
        """Get template by name."""
        template_path = self.template_dir / f"{name}.yaml"

        if not template_path.exists():
            return None

        with open(template_path) as f:
            return yaml.safe_load(f)

    def render_template(
        self,
        name: str,
        variables: Optional[Dict[str, str]] = None,
    ) -> Optional[str]:
        """
        Render template with variables.

        Args:
            name: Template name
            variables: Variable substitutions

        Returns:
            Rendered template content
        """
        template = self.get_template(name)
        if not template:
            return None

        # Get default variables
        default_vars = template.get("variables", {}).copy()

        # Add timestamp
        import time

        default_vars["timestamp"] = str(int(time.time()))

        # Override with provided variables
        if variables:
            default_vars.update(variables)

        # Render content
        content = template.get("content", "")
        for key, value in default_vars.items():
            content = content.replace(f"{{{key}}}", str(value))

        return content

    def create_template(
        self,
        name: str,
        content: str,
        description: str = "",
        variables: Optional[Dict[str, str]] = None,
    ):
        """Create a new template."""
        template_path = self.template_dir / f"{name}.yaml"

        template = {
            "description": description,
            "content": content,
            "variables": variables or {},
        }

        with open(template_path, "w") as f:
            yaml.dump(template, f)

    def delete_template(self, name: str) -> bool:
        """Delete a template."""
        template_path = self.template_dir / f"{name}.yaml"

        if template_path.exists():
            template_path.unlink()
            return True
        return False


# CLI helper functions
def list_templates_cli():
    """CLI function to list templates."""
    manager = TemplateManager()
    templates = manager.list_templates()

    print("📋 Available Templates:")
    print("=" * 50)
    for name, desc in templates.items():
        print(f"  {name:20} - {desc}")


def render_template_cli(name: str, **kwargs):
    """CLI function to render a template."""
    manager = TemplateManager()
    content = manager.render_template(name, kwargs)

    if content:
        print(content)
    else:
        print(f"❌ Template '{name}' not found")
        print(f"Available: {', '.join(manager.list_templates().keys())}")
