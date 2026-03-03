# Tutorial 5: Using the CLI

Master the UNI command-line interface for rapid development.

## Installation

The CLI is included with UNI:

```bash
pip install uni
```

Verify installation:

```bash
uni --version
uni --help
```

## Core Commands

### 1. Generate UNI from Prompt

Convert natural language to UNI document:

```bash
# Basic generation
uni generate "Summarize this article in 3 sentences"

# Save to file
uni generate "Classify support tickets" --output ticket-classifier.uni

# Show generated document
uni generate "Extract names and emails" --show
```

### 2. Execute UNI Document

Run a UNI document with input data:

```bash
# Execute with inline input
uni execute my-task.uni --input '{"text": "Hello world"}'

# Execute with JSON file
uni execute my-task.uni --input-file data.json

# Execute with YAML file
uni execute my-task.uni --input-file data.yaml

# Pretty print output
uni execute my-task.uni --input-file data.json --pretty
```

### 3. Validate UNI Document

Check if a UNI document is valid:

```bash
# Validate syntax
uni validate my-task.uni

# Detailed validation report
uni validate my-task.uni --verbose

# Validate against specific schema
uni validate my-task.uni --schema schema.json
```

### 4. Server Mode

Start the REST API server:

```bash
# Start server (default port 8888)
uni server

# Custom port
uni server --port 9000

# Enable hot reload (dev mode)
uni server --reload

# Production mode
uni server --workers 4

# With SSL
uni server --ssl-cert cert.pem --ssl-key key.pem
```

### 5. Interactive Mode

Start an interactive shell:

```bash
uni shell

# Example session:
> load my-task.uni
> execute --input '{"text": "Hello"}'
> show constraints
> exit
```

## Complete Workflow Examples

### Example 1: Quick Data Extraction

```bash
# Step 1: Generate UNI document
uni generate "Extract email, subject, and date from emails" --output email-parser.uni

# Step 2: Review and edit (optional)
cat email-parser.uni

# Step 3: Execute with test data
echo '{"email": "Test subject\nFrom: john@example.com\nDate: 2026-03-03"}' > test-email.json
uni execute email-parser.uni --input-file test-email.json --pretty
```

### Example 2: Batch Processing

```bash
# Process multiple files
for file in data/*.json; do
    echo "Processing $file..."
    uni execute classifier.uni --input-file "$file" --output "results/$(basename $file)"
done
```

### Example 3: API Server

```bash
# Terminal 1: Start server
uni server --port 8888

# Terminal 2: Test API
curl -X POST http://localhost:8888/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Summarize article",
    "execute": true
  }'
```

## Advanced Options

### Environment Variables

Set default options via environment:

```bash
# API Keys
export OPENAI_API_KEY="sk-xxx"
export ANTHROPIC_API_KEY="sk-xxx"

# Default model
export UNI_DEFAULT_MODEL="gpt-4"

# API URL (for custom deployments)
export UNI_API_URL="http://localhost:8888"
```

### Configuration File

Create `~/.uni/config.yaml`:

```yaml
default_model: "gpt-4"
default_timeout: 30
log_level: "info"
cache_enabled: true
cache_dir: "~/.uni/cache"

api:
  host: "0.0.0.0"
  port: 8888
  workers: 1

providers:
  openai:
    api_key: "${OPENAI_API_KEY}"
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"
```

### Output Formats

```bash
# JSON output (default)
uni generate "task" --format json

# YAML output
uni generate "task" --format yaml

# Raw UNI document
uni generate "task" --format uni

# Table format (for results)
uni execute task.uni --input-file data.json --format table
```

## Tips & Tricks

### Tab Completion

Enable bash/zsh completion:

```bash
# Bash
uni --install-completion bash

# Zsh
uni --install-completion zsh

# Fish
uni --install-completion fish
```

### Piping

```bash
# Chain commands
echo '{"text": "Hello"}' | uni execute task.uni --input - --pretty

# Process output
uni generate "task" | jq '.constraints'
```

### Dry Run

```bash
# Simulate execution without calling LLM
uni execute task.uni --input-file data.json --dry-run
```

### Debugging

```bash
# Verbose output
uni generate "task" --verbose

# Show full request/response
uni execute task.uni --input-file data.json --debug

# Trace mode (shows all steps)
uni execute task.uni --input-file data.json --trace
```

## Common Patterns

### Pattern 1: Development Workflow

```bash
# 1. Generate and save
uni generate "Task description" --output draft.uni

# 2. Edit manually
vim draft.uni

# 3. Validate
uni validate draft.uni

# 4. Test
uni execute draft.uni --input '{"test": "data"}'

# 5. Deploy
cp draft.uni production/
```

### Pattern 2: CI/CD Integration

```bash
# In your CI pipeline
uni validate uni/*.uni || exit 1
uni test --all || exit 1
```

### Pattern 3: Monitoring

```bash
# Log all executions
uni execute task.uni --input-file data.json --log-file execution.log

# Check execution stats
uni stats --from 2026-03-01 --to 2026-03-03
```

## Troubleshooting

**Command not found**
```bash
# Make sure uni is in PATH
pip show uni | grep Location
export PATH="$PATH:$(python3 -m site --user-base)/bin"
```

**Permission denied**
```bash
chmod +x $(which uni)
```

**API key errors**
```bash
# Check if key is set
echo $OPENAI_API_KEY

# Or pass directly
uni generate "task" --api-key "sk-xxx"
```

## Next Steps

- Learn [Advanced Constraints](06-advanced-constraints.md)
- Build [Custom Validators](08-custom-validators.md)
- Explore [Error Handling](09-error-handling.md)

---

*Previous: [Prompt → UNI → Result](03-prompt-workflow.md) | Next: [Advanced Constraints](06-advanced-constraints.md)*
