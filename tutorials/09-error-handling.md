# Tutorial 9: Error Handling

Master error handling in UNI for production-grade applications.

## Types of Errors

### 1. Validation Errors

Occurs when output doesn't meet constraints:

```python
from uni.exceptions import UNIValidationError

try:
    result = engine.execute({"text": "invalid data"})
except UNIValidationError as e:
    print(f"Validation failed: {e.message}")
    print(f"Failed constraints: {e.failed_constraints}")
    print(f"Suggestions: {e.suggestions}")
```

### 2. Execution Errors

Occurs during LLM execution:

```python
from uni.exceptions import UNIExecutionError

try:
    result = engine.execute(data)
except UNIExecutionError as e:
    print(f"Execution failed: {e.message}")
    print(f"Provider: {e.provider}")
    print(f"Model: {e.model}")
    print(f"Retryable: {e.is_retryable}")
```

### 3. Parse Errors

Occurs when LLM output can't be parsed:

```python
from uni.exceptions import UNIParseError

try:
    result = engine.execute(data)
except UNIParseError as e:
    print(f"Parse failed: {e.message}")
    print(f"Raw output: {e.raw_output}")
    print(f"Expected format: {e.expected_format}")
```

### 4. Configuration Errors

Occurs with invalid setup:

```python
from uni.exceptions import UNIConfigError

try:
    config = LLMConfig(api_key="invalid")
except UNIConfigError as e:
    print(f"Config error: {e.message}")
    print(f"Field: {e.field}")
    print(f"Hint: {e.hint}")
```

## Error Handling Patterns

### Pattern 1: Try-Except with Fallback

```python
def process_with_fallback(data):
    """Try primary method, fallback to secondary"""
    
    # Try complex UNI document
    try:
        doc = load_uni("complex.uni")
        engine = UNIEngine(doc)
        return engine.execute(data)
    except UNIValidationError:
        # Fallback to simpler document
        doc = load_uni("simple.uni")
        engine = UNIEngine(doc)
        return engine.execute(data)
    except UNIExecutionError:
        # Fallback to rule-based
        return rule_based_process(data)
```

### Pattern 2: Retry with Backoff

```python
import time
from functools import wraps

def retry_with_backoff(max_retries=3, backoff_factor=2):
    """Decorator for retry logic"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except UNIExecutionError as e:
                    if not e.is_retryable or retries >= max_retries - 1:
                        raise
                    
                    wait_time = backoff_factor ** retries
                    print(f"Retry {retries + 1}/{max_retries} in {wait_time}s...")
                    time.sleep(wait_time)
                    retries += 1
            
            return func(*args, **kwargs)
        return wrapper
    return decorator

@retry_with_backoff(max_retries=3)
def process_data(data):
    return engine.execute(data)
```

### Pattern 3: Circuit Breaker

```python
class CircuitBreaker:
    """Stop trying after repeated failures"""
    
    def __init__(self, failure_threshold=5, recovery_timeout=60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def call(self, func, *args, **kwargs):
        if self.state == "open":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e
    
    def on_success(self):
        self.failures = 0
        self.state = "closed"
    
    def on_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        
        if self.failures >= self.failure_threshold:
            self.state = "open"

# Usage
cb = CircuitBreaker()
result = cb.call(engine.execute, data)
```

### Pattern 4: Graceful Degradation

```python
class GracefulProcessor:
    """Degrade functionality on errors"""
    
    def __init__(self):
        self.validation_enabled = True
        self.enrichment_enabled = True
        self.fallback_enabled = True
    
    def process(self, data):
        try:
            # Try full processing
            return self._full_process(data)
        except UNIValidationError:
            if self.validation_enabled:
                print("Validation failed, disabling validation...")
                self.validation_enabled = False
                return self._partial_process(data)
            raise
        except UNIExecutionError:
            if self.fallback_enabled:
                print("Execution failed, using fallback...")
                return self._fallback_process(data)
            raise
    
    def _full_process(self, data):
        # Full processing with validation and enrichment
        pass
    
    def _partial_process(self, data):
        # Skip validation
        pass
    
    def _fallback_process(self, data):
        # Use simple rules
        pass
```

## Error Logging

### Structured Logging

```python
import logging
import json

logger = logging.getLogger("uni")

def log_error(error, context):
    """Log error with context"""
    error_data = {
        "type": type(error).__name__,
        "message": str(error),
        "context": context,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if isinstance(error, UNIValidationError):
        error_data["failed_constraints"] = error.failed_constraints
        error_data["suggestions"] = error.suggestions
    
    elif isinstance(error, UNIExecutionError):
        error_data["provider"] = error.provider
        error_data["model"] = error.model
        error_data["retryable"] = error.is_retryable
    
    logger.error(json.dumps(error_data))
```

### Error Tracking Integration

```python
# Sentry integration
import sentry_sdk

sentry_sdk.init(dsn="your-sentry-dsn")

try:
    result = engine.execute(data)
except Exception as e:
    sentry_sdk.capture_exception(e)
    raise

# Datadog integration
from datadog import statsd

try:
    result = engine.execute(data)
    statsd.increment("uni.success")
except UNIValidationError:
    statsd.increment("uni.validation_error")
except UNIExecutionError:
    statsd.increment("uni.execution_error")
```

## User-Friendly Error Messages

### Error Translation

```python
ERROR_MESSAGES = {
    "validation_failed": {
        "en": "The result didn't meet our quality standards. Please try again.",
        "fr": "Le résultat ne répond pas à nos normes de qualité. Veuillez réessayer.",
    },
    "execution_failed": {
        "en": "Unable to process your request. Please try again in a moment.",
        "fr": "Impossible de traiter votre demande. Veuillez réessayer dans un moment.",
    },
    "rate_limited": {
        "en": "Too many requests. Please slow down.",
        "fr": "Trop de demandes. Veuillez ralentir.",
    }
}

def get_user_message(error, lang="en"):
    """Get user-friendly error message"""
    error_type = type(error).__name__
    
    if error_type == "UNIValidationError":
        return ERROR_MESSAGES["validation_failed"][lang]
    elif error_type == "UNIExecutionError":
        return ERROR_MESSAGES["execution_failed"][lang]
    else:
        return ERROR_MESSAGES["execution_failed"][lang]
```

## Best Practices

### 1. Catch Specific Exceptions

✅ Good:
```python
try:
    result = engine.execute(data)
except UNIValidationError:
    # Handle validation
except UNIExecutionError:
    # Handle execution
```

❌ Bad:
```python
try:
    result = engine.execute(data)
except Exception:
    # Too broad!
```

### 2. Always Log Errors

```python
import logging

logger = logging.getLogger(__name__)

try:
    result = engine.execute(data)
except Exception as e:
    logger.error(f"Processing failed: {e}", exc_info=True)
    raise
```

### 3. Provide Context

```python
try:
    result = engine.execute(data)
except UNIValidationError as e:
    e.context = {
        "document_id": doc.id,
        "input_hash": hash(data),
        "timestamp": time.time()
    }
    raise
```

### 4. Don't Expose Internal Details

```python
# Internal error
except UNIExecutionError as e:
    # Log full error internally
    logger.error(f"Provider {e.provider} failed: {e.message}")
    
    # Return generic message to user
    return {"error": "Processing failed. Please try again."}
```

## Monitoring and Alerting

### Error Rate Monitoring

```python
from collections import deque
import time

class ErrorMonitor:
    """Monitor error rates"""
    
    def __init__(self, window_seconds=300, threshold=0.1):
        self.errors = deque()
        self.total = 0
        self.window = window_seconds
        self.threshold = threshold
    
    def record_error(self):
        now = time.time()
        self.errors.append(now)
        self._cleanup(now)
        
        error_rate = len(self.errors) / max(self.total, 1)
        if error_rate > self.threshold:
            self._alert(f"Error rate {error_rate:.2%} exceeds threshold")
    
    def _cleanup(self, now):
        while self.errors and self.errors[0] < now - self.window:
            self.errors.popleft()
```

### Alerting

```python
def _alert(self, message):
    """Send alert"""
    # Slack
    send_slack_alert(f"🚨 UNI Alert: {message}")
    
    # PagerDuty
    trigger_pagerduty_incident(message)
    
    # Email
    send_email_alert("ops@company.com", "UNI Error Alert", message)
```

## Next Steps

- Learn [Performance Tuning](10-performance.md)
- Explore [Building Integrations](11-integrations.md)
- Study [Enterprise Features](12-enterprise.md)

---

*Previous: [Custom Validators](08-custom-validators.md) | Next: [Performance Tuning](10-performance.md)*
