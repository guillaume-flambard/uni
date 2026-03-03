# Tutorial 3: Prompt → UNI → Result Workflow

Master the complete workflow from natural language to structured output.

## The Workflow

```
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: PROMPT                                             │
│  Natural language request                                   │
│  "Extract names and emails from this text"                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 2: UNI GENERATION                                     │
│  AI analyzes intent and creates UNI document               │
│  • Structure • Constraints • Output schema                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 3: VALIDATION                                         │
│  System validates UNI document structure                    │
│  • Syntax check • Schema validation • Constraint review     │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 4: EXECUTION                                          │
│  LLM executes the task with constraints enforced           │
│  • Preprocessing • LLM call • Postprocessing               │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 5: OUTPUT                                             │
│  Validated JSON result with audit trail                     │
│  • Structured data • Constraint report • Confidence score  │
└─────────────────────────────────────────────────────────────┘
```

## Using AutoUNIExecutor

The `AutoUNIExecutor` handles the entire workflow automatically.

### Basic Usage

```python
from uni.llm import LLMConfig
from uni.prompt_generator import AutoUNIExecutor

# Initialize
config = LLMConfig(api_key="your-key")
executor = AutoUNIExecutor(config)

# Full workflow in one call
result = executor.execute(
    user_prompt="Extract names and emails from: Contact John at john@example.com",
    execute=True  # Execute after generating UNI document
)

# Result contains everything
print(result["uni_document"])      # Generated UNI YAML
print(result["execution_result"])  # Validated JSON output
```

### Step-by-Step Control

```python
# Generate UNI document only (no execution)
result = executor.execute(
    user_prompt="Summarize this article...",
    execute=False
)

uni_doc = result["uni_document"]
print("Generated UNI:")
print(uni_doc)

# Save for later
with open("my_task.uni", "w") as f:
    f.write(uni_doc)

# Execute later
from uni import load_uni, UNIEngine

doc = load_uni("my_task.uni")
engine = UNIEngine(doc)
output = engine.execute({"text": "article content here"})
```

## Real-World Examples

### Example 1: Data Extraction

**Input Prompt:**
```
Extract meeting details from this email:
"Let's meet on March 15th at 2pm in Conference Room B to discuss the Q1 budget."
```

**Generated UNI:**
```yaml
version: "1.0"
id: "meeting-extractor"
type: "extraction"

intent:
  goal: "Extract structured meeting information"

constraints:
  - id: "c1"
    type: "required"
    fields: ["date", "time", "location", "topic"]
  - id: "c2"
    type: "date_format"
    field: "date"
    format: "ISO8601"

output_schema:
  format: "json"
  fields:
    date: { type: "string", format: "date" }
    time: { type: "string" }
    location: { type: "string" }
    topic: { type: "string" }
```

**Execution Result:**
```json
{
  "output": {
    "date": "2026-03-15",
    "time": "14:00",
    "location": "Conference Room B",
    "topic": "Q1 budget discussion"
  },
  "constraints_report": [
    {"id": "c1", "status": "pass", "evidence": "All fields present"},
    {"id": "c2", "status": "pass", "evidence": "Valid ISO date"}
  ],
  "confidence": "high"
}
```

### Example 2: Classification

**Input Prompt:**
```
Classify support tickets as urgent, high, medium, or low priority based on keywords
```

**Generated UNI:**
```yaml
version: "1.0"
id: "ticket-priority-classifier"
type: "classification"

intent:
  goal: "Classify ticket priority"

constraints:
  - id: "c1"
    type: "enum"
    field: "priority"
    values: ["urgent", "high", "medium", "low"]

output_schema:
  format: "json"
  fields:
    priority: { 
      type: "string", 
      enum: ["urgent", "high", "medium", "low"]
    }
    reasoning: { type: "string" }
```

**Execution Result:**
```json
{
  "output": {
    "priority": "urgent",
    "reasoning": "Keywords 'down', 'critical', 'immediately' detected"
  },
  "constraints_report": [
    {"id": "c1", "status": "pass", "evidence": "Valid priority level"}
  ],
  "confidence": "high"
}
```

### Example 3: Content Generation

**Input Prompt:**
```
Generate a product description in exactly 2 paragraphs, max 100 words each
```

**Generated UNI:**
```yaml
version: "1.0"
id: "product-description-gen"
type: "generation"

intent:
  goal: "Generate compelling product description"
  success_criteria: ["2 paragraphs", "100 words max each"]

constraints:
  - id: "c1"
    type: "count"
    field: "paragraphs"
    exact: 2
  - id: "c2"
    type: "length"
    field: "paragraph_1"
    max_words: 100
  - id: "c3"
    type: "length"
    field: "paragraph_2"
    max_words: 100

output_schema:
  format: "json"
  fields:
    paragraph_1: { type: "string" }
    paragraph_2: { type: "string" }
    word_count: { type: "integer" }
```

**Execution Result:**
```json
{
  "output": {
    "paragraph_1": "Our revolutionary AI platform...",
    "paragraph_2": "With enterprise-grade security...",
    "word_count": 87
  },
  "constraints_report": [
    {"id": "c1", "status": "pass", "evidence": "2 paragraphs"},
    {"id": "c2", "status": "pass", "evidence": "45 words"},
    {"id": "c3", "status": "pass", "evidence": "42 words"}
  ],
  "confidence": "high"
}
```

## Customizing the Workflow

### Adding Context

```python
result = executor.execute(
    user_prompt="Analyze sentiment",
    context={
        "industry": "healthcare",
        "language": "en",
        "tone": "professional"
    },
    execute=True
)
```

### Template Variables

```python
# Create reusable templates
template = """
Extract {fields} from the following {content_type}:
{input}
"""

result = executor.execute(
    user_prompt=template.format(
        fields="names, dates, amounts",
        content_type="invoice",
        input="Invoice #1234..."
    ),
    execute=True
)
```

### Batch Processing

```python
# Process multiple inputs
inputs = [
    "Summarize: Article A...",
    "Summarize: Article B...",
    "Summarize: Article C..."
]

results = []
for input_text in inputs:
    result = executor.execute(
        user_prompt=input_text,
        execute=True
    )
    results.append(result)
```

## Error Handling

```python
from uni.exceptions import UNIValidationError, UNIExecutionError

try:
    result = executor.execute(
        user_prompt="Process this",
        execute=True
    )
except UNIValidationError as e:
    print(f"Validation failed: {e}")
except UNIExecutionError as e:
    print(f"Execution failed: {e}")
```

## Best Practices

### 1. Be Specific in Prompts

✅ Good: "Extract product names, prices, and quantities from this receipt"
❌ Bad: "Process this text"

### 2. Review Generated UNI

```python
result = executor.execute(prompt, execute=False)
# Review uni_doc before executing
print(result["uni_document"])
```

### 3. Save Reusable Documents

```python
# Save good UNI documents for reuse
with open("templates/extraction.uni", "w") as f:
    f.write(result["uni_document"])
```

### 4. Add Custom Constraints

```yaml
# Edit generated UNI to add constraints
constraints:
  - id: "custom1"
    type: "regex"
    field: "email"
    pattern: "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
```

## Performance Tips

### Cache Generated UNI

```python
import hashlib

def get_cached_uni(prompt):
    cache_key = hashlib.md5(prompt.encode()).hexdigest()
    cache_file = f"cache/{cache_key}.uni"
    
    try:
        with open(cache_file) as f:
            return f.read()
    except FileNotFoundError:
        result = executor.execute(prompt, execute=False)
        uni_doc = result["uni_document"]
        with open(cache_file, "w") as f:
            f.write(uni_doc)
        return uni_doc
```

### Parallel Execution

```python
from concurrent.futures import ThreadPoolExecutor

def process_prompt(prompt):
    return executor.execute(prompt, execute=True)

with ThreadPoolExecutor(max_workers=5) as executor_pool:
    results = list(executor_pool.map(process_prompt, prompts))
```

## Next Steps

- Learn [CLI basics](05-cli-basics.md)
- Explore [Advanced constraints](06-advanced-constraints.md)
- Build [Custom validators](08-custom-validators.md)

---

*Previous: [Understanding UNI Documents](02-first-document.md) | Next: [CLI Basics](05-cli-basics.md)*
