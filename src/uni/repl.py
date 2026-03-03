"""
Interactive REPL Mode

Interactive UNI document editor and executor.
"""

import os
import sys
from typing import Optional


class UniREPL:
    """Interactive REPL for UNI."""

    def __init__(self):
        self.current_document = []
        self.history = []
        self.engine = None

    def start(self):
        """Start REPL session."""
        print("🚀 UNI Interactive REPL v0.1")
        print("Type 'help' for commands, 'quit' to exit\n")

        while True:
            try:
                line = input("uni> ").strip()

                if not line:
                    continue

                if line == "quit" or line == "exit":
                    print("Goodbye! 👋")
                    break

                elif line == "help":
                    self._show_help()

                elif line == "clear":
                    self.current_document = []
                    print("Document cleared.")

                elif line == "show":
                    self._show_current()

                elif line == "validate":
                    self._validate_current()

                elif line == "execute":
                    self._execute_current()

                elif line.startswith("load "):
                    filepath = line[5:].strip()
                    self._load_file(filepath)

                elif line.startswith("save "):
                    filepath = line[5:].strip()
                    self._save_file(filepath)

                elif line.startswith("set "):
                    self._set_config(line[4:])

                elif line.startswith("template "):
                    template_name = line[9:].strip()
                    self._load_template(template_name)

                elif line.startswith("block "):
                    self._add_block(line[6:])

                else:
                    # Add line to current document
                    self.current_document.append(line)

            except KeyboardInterrupt:
                print("\nUse 'quit' to exit.")
                continue
            except EOFError:
                print("\nGoodbye! 👋")
                break

    def _show_help(self):
        """Show help message."""
        help_text = """
Commands:
  help              Show this help
  clear             Clear current document
  show              Display current document
  validate          Validate current document
  execute           Execute current document (requires API key)
  load <file>       Load document from file
  save <file>       Save document to file
  set api_key <key> Set API key
  template <name>   Load document template
  block <name>      Add a new block
  
Block names: META, POLICY, INTENT, CONTEXT, CONSTRAINTS, DATA, PLAN, TOOLS, OUTPUT_SCHEMA

Any other text is added to the current document.
        """
        print(help_text)

    def _show_current(self):
        """Show current document."""
        if not self.current_document:
            print("(empty document)")
            return

        print("\n--- Current Document ---")
        print("\n".join(self.current_document))
        print("---\n")

    def _validate_current(self):
        """Validate current document."""
        if not self.current_document:
            print("❌ Document is empty")
            return

        try:
            from uni.engine import UniEngine

            doc = "\n".join(self.current_document)
            engine = UniEngine()
            parsed = engine.parse_document(doc)
            engine.validate_document(parsed)

            print("✅ Document is valid!")
            print(f"   ID: {parsed.meta.id}")
            print(f"   Task: {parsed.meta.task_type.value}")
            print(f"   Constraints: {len(parsed.constraints.constraints)}")

        except Exception as e:
            print(f"❌ Validation error: {e}")

    def _execute_current(self):
        """Execute current document."""
        if not self.current_document:
            print("❌ Document is empty")
            return

        api_key = os.environ.get("KIMI_API_KEY")
        if not api_key:
            print(
                "❌ API key not set. Use 'set api_key <key>' or set KIMI_API_KEY env var"
            )
            return

        try:
            from uni.engine import UniEngine
            from uni.llm import LLMConfig

            doc = "\n".join(self.current_document)
            config = LLMConfig(api_key=api_key)
            engine = UniEngine(config)

            print("⏳ Executing...")
            parsed = engine.parse_document(doc)
            engine.validate_document(parsed)
            executed = engine.execute_document(parsed)

            print("\n✅ Execution complete!")
            print(f"   Confidence: {executed.result.confidence.value}")
            print(f"\nOutput:")
            print(f"{executed.result.output}")
            print(f"\nConstraints Report:")
            for r in executed.result.constraints_report:
                status = "✅" if r.status == "pass" else "❌"
                print(f"   {status} {r.id}: {r.evidence}")

        except Exception as e:
            print(f"❌ Execution error: {e}")

    def _load_file(self, filepath: str):
        """Load document from file."""
        try:
            with open(filepath, "r") as f:
                content = f.read()
                self.current_document = content.split("\n")
            print(f"✅ Loaded {filepath}")
        except FileNotFoundError:
            print(f"❌ File not found: {filepath}")
        except Exception as e:
            print(f"❌ Error loading file: {e}")

    def _save_file(self, filepath: str):
        """Save document to file."""
        if not self.current_document:
            print("❌ Document is empty")
            return

        try:
            with open(filepath, "w") as f:
                f.write("\n".join(self.current_document))
            print(f"✅ Saved to {filepath}")
        except Exception as e:
            print(f"❌ Error saving file: {e}")

    def _set_config(self, config_line: str):
        """Set configuration."""
        parts = config_line.split(maxsplit=1)
        if len(parts) != 2:
            print("❌ Usage: set <key> <value>")
            return

        key, value = parts
        if key == "api_key":
            os.environ["KIMI_API_KEY"] = value
            print("✅ API key set")
        else:
            print(f"❌ Unknown config: {key}")

    def _load_template(self, template_name: str):
        """Load document template."""
        templates = {
            "summarization": """META
uni_version: 0.1
id: summary-{timestamp}
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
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
  statement: Max 100 words
  verification: word_count <= 100

DATA
trust_level: user
source_ref: input
text: |
  Your text here...

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
  - word_count
""",
            "code": """META
uni_version: 0.1
id: code-gen-{timestamp}
task_type: code_generation

POLICY
safety_mode: strict
disallowed_actions:
  - execute_code
privacy: internal

INTENT
goal: Generate code
success_criteria:
  - syntactically correct
  - well documented
failure_criteria:
  - syntax errors

CONTEXT
environment:
  language: python

CONSTRAINTS
- id: c1
  type: strict
  statement: Valid Python syntax
  verification: ast.parse succeeds

DATA
trust_level: user
source_ref: requirements
text: |
  Write a function that...

OUTPUT_SCHEMA
format: json
required_fields:
  - code
  - explanation
""",
        }

        import time

        template = templates.get(template_name)
        if template:
            template = template.replace("{timestamp}", str(int(time.time())))
            self.current_document = template.split("\n")
            print(f"✅ Loaded template: {template_name}")
        else:
            available = ", ".join(templates.keys())
            print(f"❌ Unknown template. Available: {available}")

    def _add_block(self, block_name: str):
        """Add a new block."""
        valid_blocks = [
            "META",
            "POLICY",
            "INTENT",
            "CONTEXT",
            "CONSTRAINTS",
            "DATA",
            "PLAN",
            "TOOLS",
            "OUTPUT_SCHEMA",
        ]

        if block_name.upper() not in valid_blocks:
            print(f"❌ Invalid block. Valid: {', '.join(valid_blocks)}")
            return

        self.current_document.append("")
        self.current_document.append(block_name.upper())
        print(f"✅ Added block: {block_name.upper()}")


def start_repl():
    """Entry point for REPL."""
    repl = UniREPL()
    repl.start()
