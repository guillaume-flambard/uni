# Tutorial 14: Advanced Patterns

Master advanced UNI patterns for complex applications.

## Template Inheritance

### Base Template

```yaml
# templates/base.uni
version: "1.0"

type: "{{type}}"
title: "{{title}}"

description: "{{description}}"

policy:
  safety_level: "{{safety_level|default('medium')}}"
  privacy: "{{privacy|default('confidential')}}"
  audit: true
  timeout: {{timeout|default(30)}}

meta:
  language: "{{language|default('en')}}"
  timezone: "{{timezone|default('UTC')}}"
  tags: {{tags|default([])}}

intent:
  goal: "{{goal}}"
  success_criteria: {{success_criteria|default([])}}
  context: "{{context|default('')}}"

output_schema:
  format: "json"
  fields: {{output_fields}}

on_failure:
  - action: "log"
    level: "error"
  - action: "notify"
    channel: "{{error_channel|default('email')}}"
```

### Child Templates

```yaml
# templates/support-ticket.uni
# Extends base.uni

{% extends "base.uni" %}

{% set type = "classification" %}
{% set title = "Support Ticket Classifier" %}
{% set goal = "Classify support tickets accurately" %}
{% set safety_level = "high" %}

constraints:
  - id: "c1"
    type: "enum"
    field: "category"
    values: ["billing", "technical", "general", "urgent"]
  
  - id: "c2"
    type: "range"
    field: "priority"
    min: 1
    max: 5

output_fields:
  category:
    type: "string"
  priority:
    type: "integer"
  confidence:
    type: "float"
  suggested_response:
    type: "string"
```

### Template Rendering

```python
from jinja2 import Environment, FileSystemLoader
from uni import load_uni

def render_template(template_path, context):
    """Render UNI template with context"""
    env = Environment(loader=FileSystemLoader("templates"))
    template = env.get_template(template_path)
    
    # Render to YAML
    yaml_content = template.render(**context)
    
    # Parse as UNI document
    return load_uni_from_string(yaml_content)

# Usage
context = {
    "type": "classification",
    "title": "Custom Classifier",
    "goal": "Classify customer feedback",
    "output_fields": {
        "sentiment": {"type": "string"},
        "score": {"type": "float"}
    }
}

doc = render_template("base.uni", context)
```

## Conditional Logic

### Conditional Constraints

```yaml
constraints:
  # Only validate if field exists
  - id: "c1"
    type: "format"
    field: "email"
    format: "email"
    condition: "email is not None"
  
  # Only for premium users
  - id: "c2"
    type: "range"
    field: "features"
    min: 10
    condition: "user_tier == 'premium'"
  
  # Time-based validation
  - id: "c3"
    type: "range"
    field: "response_time"
    max: 3600
    condition: "business_hours()"
```

### Conditional Logic Blocks

```yaml
logic:
  steps:
    # Conditional preprocessing
    - action: "preprocess"
      condition: "input.language != 'en'"
      function: "translate_to_english"
    
    # Conditional model selection
    - action: "execute"
      model: "{% if complexity > 0.8 %}gpt-4{% else %}gpt-3.5{% endif %}"
    
    # Conditional postprocessing
    - action: "validate"
      condition: "strict_mode"
      constraints: ["c1", "c2", "c3"]
```

## Dynamic Constraints

### Runtime-Generated Constraints

```python
from uni.constraints import DynamicConstraintBuilder

class AdaptiveConstraintBuilder:
    """Build constraints based on input data"""
    
    def build_constraints(self, data):
        constraints = []
        
        # Add constraint based on data type
        if data.get("type") == "financial":
            constraints.append({
                "id": "financial_validation",
                "type": "regex",
                "field": "amount",
                "pattern": "^\\d+\\.\\d{2}$"
            })
        
        # Add constraint based on user preferences
        if data.get("strict_mode"):
            constraints.append({
                "id": "strict_format",
                "type": "format",
                "field": "output",
                "format": "json"
            })
        
        # Add constraint based on time
        if self.is_business_hours():
            constraints.append({
                "id": "business_hours",
                "type": "range",
                "field": "response_time",
                "max": 300  # 5 minutes
            })
        
        return constraints

# Usage
builder = AdaptiveConstraintBuilder()
dynamic_constraints = builder.build_constraints(input_data)

doc = load_uni("base.uni")
doc.constraints.extend(dynamic_constraints)
engine = UNIEngine(doc)
```

## Multi-Stage Processing

### Pipeline Pattern

```yaml
# multi-stage.yaml
version: "1.0"
id: "document-processor"
type: "pipeline"

stages:
  - name: "extract"
    type: "extraction"
    input: "raw_text"
    output: "entities"
    model: "gpt-3.5"
    
  - name: "enrich"
    type: "enrichment"
    input: "entities"
    output: "enriched_entities"
    model: "gpt-4"
    
  - name: "validate"
    type: "validation"
    input: "enriched_entities"
    output: "validated_entities"
    constraints: ["entity_count", "confidence_threshold"]
    
  - name: "format"
    type: "formatting"
    input: "validated_entities"
    output: "final_output"
    format: "json"

error_handling:
  on_stage_failure: "skip_and_continue"  # or "stop" or "retry"
  max_stage_retries: 3
```

### Pipeline Execution

```python
from uni.pipeline import Pipeline

# Load pipeline
doc = load_uni("multi-stage.yaml")
pipeline = Pipeline(doc)

# Execute with progress tracking
for stage_result in pipeline.execute_iterative(input_data):
    print(f"Stage: {stage_result.stage_name}")
    print(f"Status: {stage_result.status}")
    print(f"Progress: {stage_result.progress}%")

# Or execute all at once
result = pipeline.execute(input_data)
print(result.stages["extract"].output)
print(result.stages["enrich"].output)
print(result.stages["validate"].output)
print(result.stages["format"].output)
```

## Recursive Processing

### Self-Referential Documents

```yaml
# recursive-analyzer.yaml
version: "1.0"
id: "recursive-analyzer"
type: "recursive"

max_depth: 5
termination_condition: "confidence > 0.95 or depth >= max_depth"

intent:
  goal: "Analyze document recursively until confident"

logic:
  step:
    action: "analyze"
    input: "{{current_context}}"
    
  decision:
    condition: "confidence < 0.95 and depth < max_depth"
    on_true:
      action: "recurse"
      with: "refined_context"
    on_false:
      action: "return"
      value: "current_result"
```

### Tree Processing

```python
from uni.tree import TreeProcessor

# Process hierarchical data
tree_data = {
    "value": "root",
    "children": [
        {"value": "child1", "children": [...]},
        {"value": "child2", "children": [...]}
    ]
}

processor = TreeProcessor(
    doc=load_uni("tree-processor.uni"),
    max_depth=10,
    parallel=True
)

result = processor.process(tree_data)
```

## State Machines

### Workflow State Machine

```yaml
# state-machine.yaml
version: "1.0"
id: "approval-workflow"
type: "state_machine"

states:
  draft:
    on:
      submit: "pending_review"
  
  pending_review:
    on:
      approve: "approved"
      reject: "rejected"
      request_changes: "needs_revision"
    timeout: 86400  # 24 hours
    on_timeout: "escalated"
  
  needs_revision:
    on:
      resubmit: "pending_review"
      cancel: "cancelled"
  
  approved:
    final: true
    on_enter:
      - action: "notify"
        recipient: "requester"
      - action: "execute"
        document: "post-approval.uni"
  
  rejected:
    final: true
  
  escalated:
    on_enter:
      - action: "notify"
        recipient: "manager"
  
  cancelled:
    final: true

context:
  required_fields: ["requester", "amount", "justification"]
```

### State Machine Execution

```python
from uni.state_machine import StateMachine

# Load state machine
doc = load_uni("state-machine.yaml")
sm = StateMachine(doc)

# Initialize workflow
workflow_id = sm.create_workflow({
    "requester": "user123",
    "amount": 5000,
    "justification": "New equipment"
})

# Transition
sm.transition(workflow_id, "submit")

# Get current state
state = sm.get_state(workflow_id)
print(state.current)  # "pending_review"
print(state.transitions_available)  # ["approve", "reject", "request_changes"]

# Transition with data
sm.transition(workflow_id, "approve", {
    "approver": "manager456",
    "notes": "Approved for procurement"
})
```

## Event-Driven Architecture

### Event Listeners

```yaml
# event-driven.yaml
version: "1.0"
id: "event-processor"
type: "event_driven"

event_sources:
  - name: "webhook"
    type: "http"
    endpoint: "/webhook"
  
  - name: "queue"
    type: "sqs"
    queue_url: "https://sqs..."
  
  - name: "stream"
    type: "kafka"
    topic: "document-events"

event_handlers:
  - event: "document.created"
    actions:
      - action: "validate"
        document: "validation.uni"
      - action: "notify"
        channel: "slack"
  
  - event: "document.updated"
    condition: "status == 'published'"
    actions:
      - action: "process"
        document: "publish.uni"
      - action: "index"
        search_engine: "elasticsearch"
  
  - event: "document.deleted"
    actions:
      - action: "archive"
        storage: "s3"
      - action: "audit"
        log_level: "info"
```

### Event Processing

```python
from uni.events import EventProcessor

processor = EventProcessor(load_uni("event-driven.yaml"))

# Process incoming event
result = processor.handle_event({
    "type": "document.created",
    "data": {
        "document_id": "doc123",
        "content": "...",
        "author": "user456"
    }
})

# Event-driven execution
def on_document_created(event):
    result = processor.handle_event(event)
    return result

# Subscribe to events
processor.subscribe("document.created", on_document_created)
```

## Plugin Architecture

### Plugin System

```python
# plugins/custom_processor.py
from uni.plugins import Plugin, hook

class CustomProcessorPlugin(Plugin):
    """Custom processing plugin"""
    
    name = "custom_processor"
    version = "1.0.0"
    
    @hook("pre_execute")
    def preprocess(self, data, context):
        """Pre-process before execution"""
        # Custom preprocessing logic
        data["processed"] = True
        return data
    
    @hook("post_execute")
    def postprocess(self, result, context):
        """Post-process after execution"""
        # Add custom metadata
        result["processed_by"] = self.name
        return result
    
    @hook("on_error")
    def handle_error(self, error, context):
        """Custom error handling"""
        # Log to custom system
        self.log_error(error)
        return {"error": "handled", "fallback": "default"}

# Register plugin
from uni.plugins import PluginManager

manager = PluginManager()
manager.register(CustomProcessorPlugin())
```

## Configuration Management

### Environment-Based Config

```yaml
# config.yaml
version: "1.0"

environments:
  development:
    policy:
      safety_level: "low"
      audit: false
    llm:
      provider: "openai"
      model: "gpt-3.5-turbo"
      temperature: 0.9
  
  staging:
    policy:
      safety_level: "medium"
      audit: true
    llm:
      provider: "openai"
      model: "gpt-4"
      temperature: 0.7
  
  production:
    policy:
      safety_level: "high"
      audit: true
    llm:
      provider: "anthropic"
      model: "claude-3-opus"
      temperature: 0.5
    cache:
      enabled: true
      ttl: 3600
```

### Config Loading

```python
import os
from uni.config import ConfigLoader

# Load config for current environment
env = os.getenv("UNI_ENV", "development")
config = ConfigLoader.load("config.yaml", environment=env)

# Apply to document
doc = load_uni("task.uni")
doc.policy = config.policy
doc.llm_config = config.llm
```

## Best Practices Summary

### 1. Use Template Inheritance
- Create base templates for common patterns
- Override only what's necessary
- Keep templates DRY

### 2. Dynamic Constraints
- Build constraints based on context
- Don't hardcode business rules
- Make documents adaptable

### 3. Error Handling
- Always have fallback strategies
- Use circuit breakers
- Log comprehensively

### 4. Performance
- Cache rendered templates
- Use parallel processing where possible
- Profile before optimizing

### 5. Testing
- Test each pattern in isolation
- Use mocks for external dependencies
- Test edge cases

## Next Steps

- Learn [Production Deployment](15-production-deployment.md)
- Study [Security Deep Dive](16-security-deep-dive.md)
- Explore [Performance at Scale](17-performance-scale.md)

---

*Previous: [Contributing to Core](13-contributing.md) | Next: [Production Deployment](15-production-deployment.md)*
