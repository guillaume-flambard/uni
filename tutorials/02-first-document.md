# Tutorial 2: Understanding UNI Documents

Learn the structure and components of a UNI document.

## What is a UNI Document?

A UNI document is a structured YAML/JSON file that defines:
- What the AI should do (intent)
- How it should behave (policy)
- What rules to follow (constraints)
- What format to return (output schema)

## Document Structure

```yaml
# UNI Document Example
version: "1.0"
id: "support-ticket-classifier"

type: "classification"
title: "Support Ticket Classifier"
description: "Classify incoming support tickets by priority and category"

created_at: "2026-03-03T10:00:00Z"
author: "support-team"

meta:
  language: "en"
  timezone: "UTC"
  tags: ["support", "classification", "automation"]

policy:
  safety_level: "medium"
  privacy: "confidential"
  audit: true

intent:
  goal: "Classify support tickets accurately"
  success_criteria: ["Correct category", "Appropriate priority"]

constraints:
  - id: "c1"
    type: "format"
    condition: "output must be valid JSON"
  - id: "c2"
    type: "range"
    field: "priority"
    min: 1
    max: 4

data:
  sources:
    - name: "ticket_db"
      type: "database"
  schema:
    ticket_id: "string"
    subject: "string"
    body: "string"

output_schema:
  format: "json"
  fields:
    category:
      type: "string"
      enum: ["billing", "technical", "general"]
    priority:
      type: "integer"
      range: [1, 4]
    confidence:
      type: "float"
      range: [0.0, 1.0]

logic:
  steps:
    - action: "analyze"
      input: "ticket.subject + ticket.body"
    - action: "classify"
      model: "gpt-4"
    - action: "validate"
      constraints: ["c1", "c2"]

on_success:
  - action: "log"
    level: "info"
  - action: "notify"
    channel: "slack"

on_failure:
  - action: "log"
    level: "error"
  - action: "escalate"
    to: "human-agent"
```

## Key Components Explained

### 1. Metadata (META)

```yaml
meta:
  language: "en"              # Document language
  timezone: "UTC"             # Default timezone
  tags: ["support"]           # Organization tags
  version: "1.0"              # Document version
```

**Purpose:** Information about the document itself.

### 2. Policy (POLICY)

```yaml
policy:
  safety_level: "medium"      # strict/medium/low
  privacy: "confidential"     # public/internal/confidential
  audit: true                 # Enable audit logging
  timeout: 30                 # Max execution time (seconds)
```

**Purpose:** Security and operational settings.

### 3. Intent (INTENT)

```yaml
intent:
  goal: "What should be accomplished"
  success_criteria:
    - "Measurable outcome 1"
    - "Measurable outcome 2"
  context: "Background information"
```

**Purpose:** Define what success looks like.

### 4. Constraints (CONSTRAINTS)

```yaml
constraints:
  - id: "c1"
    type: "format"
    condition: "output.format == 'json'"
  
  - id: "c2"
    type: "range"
    field: "confidence"
    min: 0.0
    max: 1.0
  
  - id: "c3"
    type: "regex"
    field: "email"
    pattern: "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
```

**Purpose:** Rules that must be followed.

### 5. Data Sources (DATA)

```yaml
data:
  sources:
    - name: "users"
      type: "database"
      connection: "postgresql://..."
    - name: "api"
      type: "http"
      url: "https://api.example.com"
```

**Purpose:** External data inputs.

### 6. Output Schema (OUTPUT_SCHEMA)

```yaml
output_schema:
  format: "json"
  fields:
    category:
      type: "string"
      required: true
      enum: ["A", "B", "C"]
    score:
      type: "number"
      range: [0, 100]
```

**Purpose:** Define expected output format.

### 7. Logic Flow (LOGIC)

```yaml
logic:
  steps:
    - action: "preprocess"
      function: "clean_text"
    - action: "execute"
      model: "gpt-4"
      prompt: "{{input}}"
    - action: "postprocess"
      function: "validate_output"
```

**Purpose:** Define execution steps.

### 8. Error Handling (ON_SUCCESS / ON_FAILURE)

```yaml
on_success:
  - action: "save"
    destination: "database"
  - action: "notify"
    channel: "webhook"

on_failure:
  - action: "log"
    level: "error"
  - action: "retry"
    max_attempts: 3
```

**Purpose:** Handle execution outcomes.

## Hands-On Exercise

Create a UNI document for sentiment analysis:

```yaml
# sentiment.yaml
version: "1.0"
id: "sentiment-analyzer"
type: "classification"
title: "Customer Sentiment Analysis"

meta:
  language: "en"
  tags: ["sentiment", "nlp"]

policy:
  safety_level: "low"
  privacy: "public"
  audit: false

intent:
  goal: "Analyze customer feedback sentiment"
  success_criteria: 
    - "Correct sentiment label"
    - "Confidence score provided"

constraints:
  - id: "c1"
    type: "enum"
    field: "sentiment"
    values: ["positive", "negative", "neutral"]
  - id: "c2"
    type: "range"
    field: "confidence"
    min: 0.0
    max: 1.0

output_schema:
  format: "json"
  fields:
    sentiment:
      type: "string"
      enum: ["positive", "negative", "neutral"]
    confidence:
      type: "float"
      range: [0.0, 1.0]
    key_phrases:
      type: "array"
      items:
        type: "string"

logic:
  steps:
    - action: "analyze"
      model: "gpt-4"
      prompt: "Analyze sentiment: {{input.text}}"
    - action: "validate"
      constraints: ["c1", "c2"]
```

## Execute the Document

```python
from uni import load_uni, UNIEngine

# Load and execute
doc = load_uni("sentiment.yaml")
engine = UNIEngine(doc)

result = engine.execute({"text": "I love this product!"})
print(result)
```

## Next Steps

- Learn about [Prompt → UNI workflow](03-prompt-workflow.md)
- Explore [Constraint types](06-advanced-constraints.md)
- Build a [custom validator](08-custom-validators.md)

---

*Previous: [UNI in 5 Minutes](01-quickstart.md) | Next: [Prompt → UNI → Result](03-prompt-workflow.md)*
