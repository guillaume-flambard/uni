# Tutorial 6: Advanced Constraints

Master the constraint system for bulletproof LLM outputs.

## Constraint Types

### 1. Format Constraints

Ensure output follows specific format:

```yaml
constraints:
  - id: "c1"
    type: "format"
    field: "output"
    format: "json"
  
  - id: "c2"
    type: "format"
    field: "date"
    format: "date"
    pattern: "YYYY-MM-DD"
  
  - id: "c3"
    type: "format"
    field: "email"
    format: "email"
```

### 2. Range Constraints

Validate numeric ranges:

```yaml
constraints:
  - id: "c1"
    type: "range"
    field: "confidence"
    min: 0.0
    max: 1.0
  
  - id: "c2"
    type: "range"
    field: "priority"
    min: 1
    max: 5
    integer: true
  
  - id: "c3"
    type: "range"
    field: "temperature"
    min: -50
    max: 50
```

### 3. Length Constraints

Control text length:

```yaml
constraints:
  - id: "c1"
    type: "length"
    field: "summary"
    min_words: 10
    max_words: 100
  
  - id: "c2"
    type: "length"
    field: "description"
    max_chars: 500
  
  - id: "c3"
    type: "length"
    field: "tags"
    min_items: 1
    max_items: 10
```

### 4. Regex Constraints

Pattern matching:

```yaml
constraints:
  - id: "c1"
    type: "regex"
    field: "phone"
    pattern: "^\\+?[1-9]\\d{1,14}$"
    description: "E.164 phone format"
  
  - id: "c2"
    type: "regex"
    field: "url"
    pattern: "^https?://[^\\s/$.?#].[^\\s]*$"
  
  - id: "c3"
    type: "regex"
    field: "zipcode"
    pattern: "^\\d{5}(-\\d{4})?$"
```

### 5. Enum Constraints

Restrict to allowed values:

```yaml
constraints:
  - id: "c1"
    type: "enum"
    field: "priority"
    values: ["low", "medium", "high", "urgent"]
  
  - id: "c2"
    type: "enum"
    field: "category"
    values: ["billing", "technical", "general", "feature-request"]
```

### 6. Required Field Constraints

Ensure fields exist:

```yaml
constraints:
  - id: "c1"
    type: "required"
    fields: ["name", "email", "message"]
  
  - id: "c2"
    type: "required"
    fields: ["id"]
    condition: "action == 'update'"
```

### 7. Count Constraints

Control collection sizes:

```yaml
constraints:
  - id: "c1"
    type: "count"
    field: "paragraphs"
    exact: 3
  
  - id: "c2"
    type: "count"
    field: "suggestions"
    min: 2
    max: 5
```

### 8. Custom Logic Constraints

Complex conditions:

```yaml
constraints:
  - id: "c1"
    type: "custom"
    name: "valid_date_range"
    condition: "end_date > start_date"
    error_message: "End date must be after start date"
  
  - id: "c2"
    type: "custom"
    name: "consistent_currency"
    condition: "all(item.currency == 'USD' for item in line_items)"
```

## Combining Constraints

### Multi-Field Validation

```yaml
constraints:
  - id: "c1"
    type: "format"
    field: "email"
    format: "email"
  
  - id: "c2"
    type: "length"
    field: "name"
    min_chars: 2
    max_chars: 100
  
  - id: "c3"
    type: "enum"
    field: "role"
    values: ["admin", "user", "guest"]
  
  - id: "c4"
    type: "custom"
    name: "admin_has_email"
    condition: "role != 'admin' or email.endswith('@company.com')"
```

### Conditional Constraints

```yaml
constraints:
  - id: "c1"
    type: "required"
    fields: ["refund_reason"]
    condition: "status == 'refunded'"
  
  - id: "c2"
    type: "range"
    field: "discount_percent"
    min: 0
    max: 100
    condition: "has_discount == true"
```

## Real-World Examples

### Example 1: E-commerce Order Validation

```yaml
constraints:
  # Required fields
  - id: "c1"
    type: "required"
    fields: ["order_id", "customer_email", "items", "total"]
  
  # Order ID format
  - id: "c2"
    type: "regex"
    field: "order_id"
    pattern: "^ORD-[0-9]{8}$"
  
  # Valid email
  - id: "c3"
    type: "format"
    field: "customer_email"
    format: "email"
  
  # At least one item
  - id: "c4"
    type: "count"
    field: "items"
    min: 1
  
  # Valid price
  - id: "c5"
    type: "range"
    field: "total"
    min: 0.01
  
  # Discount validation
  - id: "c6"
    type: "range"
    field: "discount_percent"
    min: 0
    max: 100
    condition: "has_discount"
```

### Example 2: Content Generation

```yaml
constraints:
  # Title length
  - id: "c1"
    type: "length"
    field: "title"
    min_words: 3
    max_words: 15
  
  # Exactly 5 paragraphs
  - id: "c2"
    type: "count"
    field: "paragraphs"
    exact: 5
  
  # Each paragraph 50-200 words
  - id: "c3"
    type: "length"
    field: "paragraphs.*"
    min_words: 50
    max_words: 200
  
  # At least 3 tags
  - id: "c4"
    type: "count"
    field: "tags"
    min: 3
    max: 10
  
  # Valid tags only
  - id: "c5"
    type: "enum"
    field: "tags.*"
    values: ["tech", "business", "science", "health", "politics"]
```

### Example 3: API Response Validation

```yaml
constraints:
  # Required fields
  - id: "c1"
    type: "required"
    fields: ["status", "data"]
  
  # Status must be valid
  - id: "c2"
    type: "enum"
    field: "status"
    values: ["success", "error", "pending"]
  
  # Error requires message
  - id: "c3"
    type: "required"
    fields: ["error.message"]
    condition: "status == 'error'"
  
  # Data required on success
  - id: "c4"
    type: "required"
    fields: ["data.id", "data.created_at"]
    condition: "status == 'success'"
  
  # ID format
  - id: "c5"
    type: "regex"
    field: "data.id"
    pattern: "^[a-f0-9]{24}$"
```

## Validation Reports

### Understanding Results

```json
{
  "constraints_report": [
    {
      "id": "c1",
      "status": "pass",
      "evidence": "Email format valid: user@example.com"
    },
    {
      "id": "c2",
      "status": "pass",
      "evidence": "Name length: 25 characters"
    },
    {
      "id": "c3",
      "status": "fail",
      "evidence": "Priority 'critical' not in allowed values",
      "suggestion": "Use: low, medium, high, urgent"
    }
  ],
  "overall_status": "fail",
  "failed_count": 1,
  "passed_count": 2
}
```

### Handling Failures

```python
from uni.validator import ConstraintValidator

validator = ConstraintValidator(constraints)
result = validator.validate(output)

if not result.is_valid:
    for failure in result.failures:
        print(f"Constraint {failure.id} failed: {failure.message}")
        if failure.suggestion:
            print(f"Suggestion: {failure.suggestion}")
```

## Performance Optimization

### Lazy Validation

```yaml
constraints:
  - id: "c1"
    type: "format"
    field: "email"
    lazy: true  # Only validate if field exists
```

### Parallel Validation

```python
# Enable parallel validation for complex constraints
engine = UNIEngine(
    doc,
    validation_mode="parallel"  # Options: sequential, parallel
)
```

### Caching Validators

```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_validator(constraint_hash):
    # Reuse compiled validators
    return compile_constraints(constraint_hash)
```

## Next Steps

- Build [Custom Validators](08-custom-validators.md)
- Learn [Error Handling](09-error-handling.md)
- Explore [Performance Tuning](10-performance.md)

---

*Previous: [CLI Basics](05-cli-basics.md) | Next: [Custom Validators](08-custom-validators.md)*
