# Tutorial 7: Multi-LLM Setup

Configure and use multiple LLM providers with UNI.

## Why Multiple LLMs?

- **Cost optimization** - Use cheaper models for simple tasks
- **Capability matching** - Different models for different tasks
- **Redundancy** - Fallback if one provider fails
- **Compliance** - Some data requires specific providers

## Supported Providers

UNI supports multiple LLM providers out of the box:

| Provider | Best For | Cost | Speed |
|----------|----------|------|-------|
| OpenAI GPT-4 | Complex reasoning | $$$ | Medium |
| OpenAI GPT-3.5 | Simple tasks | $ | Fast |
| Anthropic Claude | Long context | $$ | Medium |
| Groq | Speed | $ | Very Fast |
| Local Models | Privacy | Free | Varies |

## Basic Configuration

### Single Provider

```python
from uni.llm import LLMConfig

# OpenAI
config = LLMConfig(
    provider="openai",
    api_key="sk-xxx",
    model="gpt-4"
)

# Anthropic
config = LLMConfig(
    provider="anthropic",
    api_key="sk-xxx",
    model="claude-3-opus-20240229"
)
```

### Multiple Providers

```python
from uni.llm import MultiLLMConfig

# Define multiple providers
configs = {
    "openai": LLMConfig(
        provider="openai",
        api_key="sk-xxx",
        model="gpt-4"
    ),
    "anthropic": LLMConfig(
        provider="anthropic",
        api_key="sk-xxx",
        model="claude-3-opus"
    ),
    "groq": LLMConfig(
        provider="groq",
        api_key="gsk-xxx",
        model="mixtral-8x7b"
    )
}

multi_config = MultiLLMConfig(configs)
```

## Routing Strategies

### 1. Task-Based Routing

Use different models for different tasks:

```python
from uni.llm import Router

router = Router(multi_config)

# Route by task complexity
router.add_rule(
    pattern=r"summarize|extract|classify",
    provider="groq",  # Fast, cheap
    priority=1
)

router.add_rule(
    pattern=r"analyze|reason|complex",
    provider="openai",
    model="gpt-4",
    priority=2
)

router.add_rule(
    pattern=r"creative|write|generate",
    provider="anthropic",
    priority=3
)

# Usage
executor = AutoUNIExecutor(router)

# Will use Groq (fast classification)
result = executor.execute("Classify this support ticket")

# Will use GPT-4 (complex analysis)
result = executor.execute("Analyze the implications of this decision")
```

### 2. Cost-Based Routing

```python
# Prioritize by cost
router.add_rule(
    pattern=".*",
    provider="groq",  # Cheapest first
    priority=1
)

router.add_rule(
    pattern=".*",
    provider="openai",
    model="gpt-3.5-turbo",  # Next cheapest
    priority=2
)

router.add_rule(
    pattern=".*",
    provider="openai",
    model="gpt-4",  # Most expensive
    priority=3
)
```

### 3. Fallback Routing

```python
from uni.llm import FallbackRouter

# Primary -> Secondary -> Tertiary
fallback_router = FallbackRouter([
    configs["groq"],
    configs["openai"],
    configs["anthropic"]
])

# If Groq fails, tries OpenAI, then Anthropic
executor = AutoUNIExecutor(fallback_router)
```

## Advanced Configuration

### Load Balancing

```python
from uni.llm import LoadBalancer

# Distribute load across providers
balancer = LoadBalancer([
    ("openai", 0.5),     # 50% of requests
    ("anthropic", 0.3),  # 30% of requests
    ("groq", 0.2)        # 20% of requests
])

executor = AutoUNIExecutor(balancer)
```

### Circuit Breaker

```python
from uni.llm import CircuitBreaker

# Stop using a provider if it fails repeatedly
cb = CircuitBreaker(
    configs["openai"],
    failure_threshold=5,
    recovery_timeout=60  # Try again after 60 seconds
)

executor = AutoUNIExecutor(cb)
```

### Rate Limiting

```python
from uni.llm import RateLimiter

# Respect provider rate limits
limiter = RateLimiter({
    "openai": {"requests_per_minute": 60},
    "anthropic": {"requests_per_minute": 40},
    "groq": {"requests_per_minute": 100}
})

executor = AutoUNIExecutor(limiter)
```

## Provider-Specific Features

### OpenAI

```python
config = LLMConfig(
    provider="openai",
    api_key="sk-xxx",
    model="gpt-4",
    temperature=0.7,
    max_tokens=2000,
    top_p=1.0,
    frequency_penalty=0.0,
    presence_penalty=0.0,
    organization="org-xxx"  # For enterprise accounts
)
```

### Anthropic

```python
config = LLMConfig(
    provider="anthropic",
    api_key="sk-xxx",
    model="claude-3-opus",
    max_tokens=4096,
    temperature=0.7,
    top_p=0.9,
    top_k=50
)
```

### Groq

```python
config = LLMConfig(
    provider="groq",
    api_key="gsk-xxx",
    model="mixtral-8x7b-32768",
    temperature=0.7,
    max_tokens=2048
)
```

### Local Models (Ollama)

```python
config = LLMConfig(
    provider="ollama",
    base_url="http://localhost:11434",
    model="llama2:13b"
)
```

## Environment-Based Configuration

### Using Environment Variables

```bash
# .env file
UNI_LLM_PRIMARY_PROVIDER=openai
UNI_LLM_PRIMARY_API_KEY=sk-xxx
UNI_LLM_PRIMARY_MODEL=gpt-4

UNI_LLM_FALLBACK_PROVIDER=groq
UNI_LLM_FALLBACK_API_KEY=gsk-xxx
UNI_LLM_FALLBACK_MODEL=mixtral-8x7b
```

```python
from uni.llm import LLMConfig
import os

config = LLMConfig.from_env()
```

### YAML Configuration

```yaml
# llm-config.yaml
providers:
  primary:
    provider: openai
    api_key: ${OPENAI_API_KEY}
    model: gpt-4
    
  fallback:
    provider: groq
    api_key: ${GROQ_API_KEY}
    model: mixtral-8x7b
    
routing:
  strategy: cost_optimized
  rules:
    - pattern: "summarize|classify"
      provider: groq
    - pattern: "analyze|complex"
      provider: openai
```

```python
config = LLMConfig.from_yaml("llm-config.yaml")
```

## Monitoring and Analytics

### Track Provider Usage

```python
from uni.llm import MetricsCollector

metrics = MetricsCollector()

executor = AutoUNIExecutor(
    multi_config,
    metrics=metrics
)

# After execution
print(metrics.get_summary())
# {
#   "openai": {"requests": 150, "cost": "$12.50", "avg_latency": "2.1s"},
#   "groq": {"requests": 850, "cost": "$3.20", "avg_latency": "0.3s"},
#   "anthropic": {"requests": 50, "cost": "$5.80", "avg_latency": "1.8s"}
# }
```

### Cost Optimization Report

```python
report = metrics.get_cost_report()
print(f"Total cost: {report['total_cost']}")
print(f"Potential savings: {report['potential_savings']}")
print(f"Recommendations: {report['recommendations']}")
```

## Best Practices

### 1. Start Simple

```python
# Begin with single provider
config = LLMConfig(provider="groq")

# Add complexity as needed
```

### 2. Use Fallbacks

```python
# Always have a backup
fallback_router = FallbackRouter([
    primary_config,
    backup_config
])
```

### 3. Monitor Costs

```python
# Set budget limits
limiter = RateLimiter({
    "openai": {
        "max_cost_per_day": 50.00,  # $50/day limit
        "max_requests_per_minute": 60
    }
})
```

### 4. Match Model to Task

```python
# Simple tasks -> Fast models
# Complex tasks -> Powerful models

router.add_rule(
    pattern=r"extract|classify|summarize",
    provider="groq",  # Fast & cheap
    priority=1
)

router.add_rule(
    pattern=r"reason|analyze|synthesize",
    provider="openai",
    model="gpt-4",  # Best reasoning
    priority=1
)
```

## Complete Example

```python
from uni.llm import MultiLLMConfig, Router, FallbackRouter
from uni.prompt_generator import AutoUNIExecutor

# Configure all providers
configs = {
    "groq": LLMConfig(
        provider="groq",
        api_key=os.getenv("GROQ_API_KEY"),
        model="mixtral-8x7b"
    ),
    "openai": LLMConfig(
        provider="openai",
        api_key=os.getenv("OPENAI_API_KEY"),
        model="gpt-4"
    ),
    "anthropic": LLMConfig(
        provider="anthropic",
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        model="claude-3-opus"
    )
}

# Set up routing
router = Router(configs)
router.add_rule(r"summarize|classify|extract", "groq", priority=1)
router.add_rule(r"analyze|reason", "openai", priority=1)
router.add_rule(r"creative|write", "anthropic", priority=1)

# Add fallback
fallback = FallbackRouter([
    router,
    configs["openai"]  # Ultimate fallback
])

# Create executor
executor = AutoUNIExecutor(fallback)

# Use it
result = executor.execute("Summarize this article", execute=True)
```

## Next Steps

- Build [Custom validators](08-custom-validators.md)
- Learn [Error handling](09-error-handling.md)
- Explore [Performance tuning](10-performance.md)

---

*Previous: [Advanced Constraints](06-advanced-constraints.md) | Next: [Custom Validators](08-custom-validators.md)*
