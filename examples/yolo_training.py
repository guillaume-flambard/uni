"""
YOLO Training Examples

Examples pour entraîner le process UNI.
"""

# Example 1: Summarization
SUMMARIZATION_DOC = """META
uni_version: 0.1
id: yolo-summary-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Create a concise summary
success_criteria:
  - Under 100 words
  - Captures main points
failure_criteria:
  - Too long
  - Missing key info

CONTEXT
environment:
  domain: general

CONSTRAINTS
- id: c1
  type: strict
  statement: Summary must be under 100 words
  verification: word_count <= 100
- id: c2
  type: strict
  statement: Output must be JSON
  verification: valid JSON format

DATA
trust_level: user
source_ref: input
text: |
  The YOLO (You Only Look Once) approach to software development 
  emphasizes rapid iteration and continuous improvement. Instead of 
  over-planning, developers quickly build, test, and refine. This 
  methodology prioritizes working code over perfect documentation.

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
  - word_count
"""

# Example 2: Code Generation
CODE_DOC = """META
uni_version: 0.1
id: yolo-code-001
task_type: code_generation

POLICY
safety_mode: strict
disallowed_actions:
  - execute_code
privacy: internal

INTENT
goal: Generate a Python function
success_criteria:
  - Valid Python syntax
  - Well documented
failure_criteria:
  - Syntax errors
  - No docstring

CONTEXT
environment:
  language: python
  version: "3.9+"

CONSTRAINTS
- id: c1
  type: strict
  statement: Valid Python syntax
  verification: ast.parse succeeds
- id: c2
  type: strict
  statement: Must have docstring
  verification: contains docstring

DATA
trust_level: user
source_ref: requirements
text: |
  Create a function that calculates factorial recursively.
  Include type hints and proper error handling.

OUTPUT_SCHEMA
format: json
required_fields:
  - code
  - explanation
"""

# Example 3: Q&A
QA_DOC = """META
uni_version: 0.1
id: yolo-qa-001
task_type: question_answering

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Answer based on context
success_criteria:
  - Accurate answer
  - Cites sources
failure_criteria:
  - Hallucination
  - No citation

CONTEXT
environment:
  domain: technical

CONSTRAINTS
- id: c1
  type: strict
  statement: Answer from context only
  verification: context-based
- id: c2
  type: soft
  statement: Provide confidence score
  verification: confidence in output

DATA
trust_level: web
source_ref: context
text: |
  UNI (Universal Neural Interface) is a semantic IR for LLM systems.
  It provides structured format with explicit policy constraints.
  Version 0.1 supports 10 block types.

Question: What is UNI?

OUTPUT_SCHEMA
format: json
required_fields:
  - answer
  - confidence
"""


def get_example(name: str) -> str:
    """Get example by name"""
    examples = {
        "summarization": SUMMARIZATION_DOC,
        "code": CODE_DOC,
        "qa": QA_DOC,
    }
    return examples.get(name, SUMMARIZATION_DOC)


if __name__ == "__main__":
    print("🚀 YOLO Training Examples")
    print(
        f"\nAvailable: {list(get_example.__module__.keys() if hasattr(get_example, '__module__') else [])}"
    )
