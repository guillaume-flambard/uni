# Tutorial 4: Basic Validation

Learn the fundamentals of UNI validation system.

## What is Validation?

Validation ensures LLM outputs meet your requirements:
- Format consistency
- Data integrity
- Business rules
- Safety constraints

## Validation in Action

### Example Without Validation

```python
# Direct LLM call - no guarantees
response = llm.chat("Extract email from: Contact john at example.com")
# Output: "The email is john@example.com"
# Problem: Unstructured text, hard to parse
```

### Example With UNI Validation

```python
# With UNI - guaranteed structured output
result = engine.execute({"text": "Contact john at example.com"})
# Output: {"email": "john@example.com", "valid": true}
# Success: Structured JSON, validated format
```

## Built-in Validators

### 1. Type Validation

```yaml
output_schema:
  format: "json"
  fields:
    age:
      type: "integer"  # Must be whole number
    price:
      type: "float"    # Must be decimal number
    name:
      type: "string"   # Must be text
    active:
      type: "boolean"  # Must be true/false
    tags:
      type: "array"    # Must be list
      items:
        type: "string"
    metadata:
      type: "object"   # Must be dictionary
```

### 2. Format Validation

```yaml
constraints:
  # Email format
  - id: "c1"
    type: "format"
    field: "email"
    format: "email"
  
  # Date format
  - id: "c2"
    type: "format"
    field: "date"
    format: "date"
    pattern: "YYYY-MM-DD"
  
  # URL format
  - id: "c3"
    type: "format"
    field: "website"
    format: "url"
  
  # UUID format
  - id: "c4"
    type: "format"
    field: "id"
    format: "uuid"
```

### 3. Range Validation

```yaml
constraints:
  # Integer range
  - id: "c1"
    type: "range"
    field: "quantity"
    min: 1
    max: 100
  
  # Float range
  - id: "c2"
    type: "range"
    field: "confidence"
    min: 0.0
    max: 1.0
  
  # Negative allowed
  - id: "c3"
    type: "range"
    field: "temperature"
    min: -50
    max: 50
```

### 4. String Validation

```yaml
constraints:
  # Minimum length
  - id: "c1"
    type: "length"
    field: "username"
    min_chars: 3
  
  # Maximum length
  - id: "c2"
    type: "length"
    field: "bio"
    max_chars: 500
  
  # Word count
  - id: "c3"
    type: "length"
    field: "summary"
    min_words: 10
    max_words: 100
  
  # Regex pattern
  - id: "c4"
    type: "regex"
    field: "zipcode"
    pattern: "^\\d{5}(-\\d{4})?$"
```

## Complete Example

```yaml
# validation-example.yaml
version: "1.0"
id: "user-registration"
type: "form-processing"

intent:
  goal: "Process user registration with validation"

constraints:
  # Username validation
  - id: "c1"
    type: "length"
    field: "username"
    min_chars: 3
    max_chars: 20
  
  # Email validation
  - id: "c2"
    type: "format"
    field: "email"
    format: "email"
  
  # Age validation
  - id: "c3"
    type: "range"
    field: "age"
    min: 13
    max: 120
  
  # Password validation
  - id: "c4"
    type: "length"
    field: "password"
    min_chars: 8
  
  # Country validation
  - id: "c5"
    type: "enum"
    field: "country"
    values: ["US", "CA", "UK", "FR", "DE", "JP"]

output_schema:
  format: "json"
  fields:
    username: { type: "string" }
    email: { type: "string" }
    age: { type: "integer" }
    country: { type: "string" }
    created_at: { type: "string", format: "datetime" }
```

### Python Execution

```python
from uni import load_uni, UNIEngine

# Load document
doc = load_uni("validation-example.yaml")
engine = UNIEngine(doc)

# Valid input
result = engine.execute({
    "username": "johndoe",
    "email": "john@example.com",
    "age": 30,
    "password": "securepass123",
    "country": "US"
})

print(result)
# {
#   "output": {
#     "username": "johndoe",
#     "email": "john@example.com",
#     "age": 30,
#     "country": "US",
#     "created_at": "2026-03-03T14:30:00Z"
#   },
#   "constraints_report": [
#     {"id": "c1", "status": "pass", "evidence": "Username: 8 chars"},
#     {"id": "c2", "status": "pass", "evidence": "Valid email format"},
#     {"id": "c3", "status": "pass", "evidence": "Age: 30 (in range)"},
#     {"id": "c4", "status": "pass", "evidence": "Password: 13 chars"},
#     {"id": "c5", "status": "pass", "evidence": "Valid country: US"}
#   ],
#   "confidence": "high"
# }

# Invalid input
result = engine.execute({
    "username": "ab",  # Too short!
    "email": "invalid-email",  # Bad format!
    "age": 150,  # Out of range!
    "password": "123",  # Too short!
    "country": "XX"  # Not in enum!
})

print(result["constraints_report"])
# [
#   {"id": "c1", "status": "fail", "evidence": "Username: 2 chars (min 3)"},
#   {"id": "c2", "status": "fail", "evidence": "Invalid email format"},
#   {"id": "c3", "status": "fail", "evidence": "Age: 150 (max 120)"},
#   {"id": "c4", "status": "fail", "evidence": "Password: 3 chars (min 8)"},
#   {"id": "c5", "status": "fail", "evidence": "Invalid country: XX"}
# ]
```

## Validation Modes

### Strict Mode (Default)

All constraints must pass:

```python
engine = UNIEngine(doc, validation_mode="strict")
result = engine.execute(data)
# If any constraint fails, raises ValidationError
```

### Permissive Mode

Report failures but don't block:

```python
engine = UNIEngine(doc, validation_mode="permissive")
result = engine.execute(data)
# Returns result with warnings in constraints_report
```

### Partial Mode

Allow partial results:

```python
engine = UNIEngine(doc, validation_mode="partial")
result = engine.execute(data)
# Returns valid fields, excludes invalid ones
```

## Validation Report Format

```json
{
  "constraints_report": [
    {
      "id": "c1",
      "status": "pass",
      "evidence": "Detailed explanation",
      "metadata": {}
    },
    {
      "id": "c2",
      "status": "fail",
      "evidence": "Why it failed",
      "suggestion": "How to fix"
    },
    {
      "id": "c3",
      "status": "skip",
      "reason": "Not applicable"
    }
  ],
  "summary": {
    "total": 3,
    "passed": 1,
    "failed": 1,
    "skipped": 1
  }
}
```

## Best Practices

### 1. Start Simple

Begin with basic type validation, add complex rules gradually:

```yaml
# Phase 1: Type only
output_schema:
  fields:
    email: { type: "string" }

# Phase 2: Add format
constraints:
  - type: "format"
    field: "email"
    format: "email"

# Phase 3: Add business rules
constraints:
  - type: "custom"
    condition: "email.endswith('@company.com')"
```

### 2. Use Clear Constraint IDs

```yaml
# Good
c1_username_length: "c1"
c2_email_format: "c2"

# Bad
constraint1: "c1"
constraint2: "c2"
```

### 3. Provide Helpful Error Messages

```yaml
constraints:
  - id: "c1"
    type: "range"
    field: "age"
    min: 18
    max: 100
    error_message: "Age must be between 18 and 100"
```

### 4. Test Edge Cases

```python
test_cases = [
    {"email": "test@test.com", "expected": "pass"},
    {"email": "invalid", "expected": "fail"},
    {"email": "", "expected": "fail"},
    {"email": None, "expected": "fail"},
]
```

## Next Steps

- Learn about [CLI basics](05-cli-basics.md)
- Explore [Advanced constraints](06-advanced-constraints.md)
- Build [Custom validators](08-custom-validators.md)

---

*Previous: [Prompt → UNI → Result](03-prompt-workflow.md) | Next: [CLI Basics](05-cli-basics.md)*
