# UNI - Universal Neural Interface

A semantic intermediate representation (IR) for LLM systems. Version 0.1.

## Overview

UNI provides a structured format for defining LLM tasks with explicit:
- **Policy constraints** (safety, privacy, disallowed actions)
- **Intent specifications** (goals, success/failure criteria)
- **Data trust levels** (user, web, internal, tool)
- **Strict/Soft constraints** with verification rules
- **Output schemas** with required fields
- **Result tracking** with constraint compliance reports

## Installation

```bash
cd uni
pip install -e .
```

Set your Kimi API key:
```bash
export KIMI_API_KEY="your-api-key-here"
```

## Quick Start

### CLI Usage

```bash
# Validate a UNI document
uni validate examples/article_summary.uni

# Parse and display structure
uni parse examples/article_summary.uni

# Execute and generate RESULT
uni execute examples/article_summary.uni

# Execute and append RESULT to document
uni execute examples/article_summary.uni --append-result

# Execute and save RESULT to file
uni execute examples/article_summary.uni --output result.uni
```

### Library Usage

```python
from uni import UniEngine, LLMConfig

# Initialize with LLM config
config = LLMConfig(api_key="your-api-key")
engine = UniEngine(config)

# Process a document
with open("document.uni", "r") as f:
    document = f.read()

result_doc, success = engine.process(document)

# Access result
print(result_doc.result.output)
print(result_doc.result.constraints_report)
print(result_doc.result.confidence)
```

## UNI Document Structure

Blocks must appear in strict order:

1. **META** - Version, ID, task type, locale
2. **POLICY** - Safety mode, disallowed actions, privacy
3. **INTENT** - Goal, success/failure criteria
4. **CONTEXT** - Environment, assumptions, dependencies
5. **CONSTRAINTS** - Strict/soft constraints with verification
6. **DATA** - Input data with trust levels
7. **PLAN** - Execution plan (optional)
8. **TOOLS** - Available tools (optional)
9. **OUTPUT_SCHEMA** - Expected output format
10. **RESULT** - Generated output with compliance report

## Example Document

```uni
META
uni_version: 0.1
id: my-task-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions:
  - execute_code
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
  verification: word_count <= 50

DATA
trust_level: user
source_ref: stdin
text: Your input text here

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
```

## Project Structure

```
uni/
├── src/uni/
│   ├── __init__.py          # Package exports
│   ├── types.py             # Dataclasses and enums
│   ├── parser.py            # Block extraction & field parsing
│   ├── validator.py         # Field-level validation
│   ├── constraints.py       # Constraint evaluation
│   ├── llm.py               # LLM integration
│   ├── engine.py            # Main orchestrator
│   └── cli.py               # Command-line interface
├── tests/
│   ├── test_parser.py       # Parser tests
│   ├── test_validator.py    # Validator tests
│   └── test_integration.py  # End-to-end tests
├── examples/
│   ├── article_summary.uni  # Summarization example
│   └── code_generation.uni  # Code gen example
└── pyproject.toml           # Dependencies & config
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run specific test
pytest tests/test_parser.py -v

# Run with coverage
pytest --cov=uni

# Format code
black src/uni tests

# Type check
mypy src/uni
```

## License

MIT
