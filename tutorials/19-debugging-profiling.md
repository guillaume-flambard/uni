# Tutorial 19: Debugging and Profiling

Master debugging and profiling techniques for UNI.

## Debugging Techniques

### Logging Strategy

```python
import logging
import sys
from contextvars import ContextVar

# Context-aware logging
request_id_var = ContextVar('request_id', default='none')

class ContextFilter(logging.Filter):
    """Add context to log records"""
    
    def filter(self, record):
        record.request_id = request_id_var.get()
        return True

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(request_id)s] %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('app.log')
    ]
)

# Add context filter
for handler in logging.root.handlers:
    handler.addFilter(ContextFilter())

logger = logging.getLogger(__name__)

# Usage
def process_request(request_data):
    request_id_var.set(str(uuid.uuid4()))
    logger.info(f"Processing request: {request_data['id']}")
    
    try:
        result = engine.execute(request_data)
        logger.info(f"Request completed successfully")
        return result
    except Exception as e:
        logger.exception(f"Request failed: {e}")
        raise
```

### Structured Logging

```python
import structlog
import json

# Configure structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Usage - structured logging
logger.info(
    "document_processed",
    document_id="doc123",
    execution_time_ms=150,
    result_status="success",
    constraints_passed=5,
    constraints_failed=0
)

# Output:
# {"event": "document_processed", "document_id": "doc123", 
#  "execution_time_ms": 150, "result_status": "success", ...}
```

### Debug Mode

```python
class DebuggableEngine:
    """Engine with debugging capabilities"""
    
    def __init__(self, document, debug=False):
        self.document = document
        self.debug = debug
        self.debug_info = {}
    
    def execute(self, data):
        """Execute with optional debugging"""
        if self.debug:
            self.debug_info = {
                'start_time': time.time(),
                'steps': [],
                'intermediate_results': {}
            }
        
        try:
            # Step 1: Validate input
            if self.debug:
                self._debug_step('input_validation', data)
            
            validated_input = self._validate_input(data)
            
            # Step 2: Preprocess
            if self.debug:
                self._debug_step('preprocessing', validated_input)
            
            preprocessed = self._preprocess(validated_input)
            
            # Step 3: LLM call
            if self.debug:
                self._debug_step('llm_call', preprocessed)
            
            llm_output = self._call_llm(preprocessed)
            
            if self.debug:
                self.debug_info['intermediate_results']['llm_output'] = llm_output
            
            # Step 4: Parse output
            if self.debug:
                self._debug_step('parsing', llm_output)
            
            parsed = self._parse_output(llm_output)
            
            # Step 5: Validate output
            if self.debug:
                self._debug_step('output_validation', parsed)
            
            validated = self._validate_output(parsed)
            
            if self.debug:
                self.debug_info['end_time'] = time.time()
                self.debug_info['total_time'] = (
                    self.debug_info['end_time'] - self.debug_info['start_time']
                )
            
            return validated
            
        except Exception as e:
            if self.debug:
                self.debug_info['error'] = str(e)
                self.debug_info['error_traceback'] = traceback.format_exc()
            raise
    
    def _debug_step(self, step_name, data):
        """Record debug information for a step"""
        self.debug_info['steps'].append({
            'name': step_name,
            'timestamp': time.time(),
            'input': data if isinstance(data, (dict, list, str, int, float, bool)) else str(data)
        })
    
    def get_debug_info(self):
        """Get collected debug information"""
        return self.debug_info

# Usage
engine = DebuggableEngine(doc, debug=True)
result = engine.execute(data)

if result.get('error'):
    print(json.dumps(engine.get_debug_info(), indent=2))
```

## Profiling

### CPU Profiling

```python
import cProfile
import pstats
import io

def profile_execution(func, *args, **kwargs):
    """Profile function execution"""
    
    profiler = cProfile.Profile()
    profiler.enable()
    
    result = func(*args, **kwargs)
    
    profiler.disable()
    
    # Print stats
    s = io.StringIO()
    stats = pstats.Stats(profiler, stream=s)
    stats.sort_stats('cumulative')
    stats.print_stats(20)  # Top 20 functions
    
    print(s.getvalue())
    
    return result

# Usage
result = profile_execution(engine.execute, data)
```

### Line-by-Line Profiling

```python
from line_profiler import LineProfiler

profiler = LineProfiler()

@profiler
def process_document(data):
    """Process document with line profiling"""
    doc = load_uni("test.uni")
    engine = UNIEngine(doc)
    result = engine.execute(data)
    return result

# Run
result = process_document(data)

# Print stats
profiler.print_stats()

# Save to file
profiler.dump_stats('profile.lprof')
```

### Memory Profiling

```python
from memory_profiler import profile
import tracemalloc

@profile
def memory_intensive_operation():
    """Function with memory profiling"""
    
    # Start tracking
    tracemalloc.start()
    
    # Your code here
    large_list = [i for i in range(1000000)]
    result = process_data(large_list)
    
    # Get memory usage
    current, peak = tracemalloc.get_traced_memory()
    print(f"Current: {current / 1024 / 1024:.2f} MB")
    print(f"Peak: {peak / 1024 / 1024:.2f} MB")
    
    tracemalloc.stop()
    
    return result

# Detailed memory analysis
def memory_analysis():
    """Detailed memory analysis"""
    tracemalloc.start()
    
    # Take snapshot before
    snapshot1 = tracemalloc.take_snapshot()
    
    # Run operation
    process_batch(large_dataset)
    
    # Take snapshot after
    snapshot2 = tracemalloc.take_snapshot()
    
    # Compare
    top_stats = snapshot2.compare_to(snapshot1, 'lineno')
    
    print("Top 10 memory differences:")
    for stat in top_stats[:10]:
        print(stat)
    
    tracemalloc.stop()
```

## Performance Bottlenecks

### Identifying Slow Operations

```python
import time
from functools import wraps
from collections import defaultdict

class PerformanceMonitor:
    """Monitor performance of operations"""
    
    def __init__(self):
        self.timings = defaultdict(list)
    
    def time_operation(self, name):
        """Decorator to time operations"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                start = time.perf_counter()
                result = func(*args, **kwargs)
                elapsed = time.perf_counter() - start
                
                self.timings[name].append(elapsed)
                
                return result
            return wrapper
        return decorator
    
    def report(self):
        """Generate performance report"""
        print("\nPerformance Report:")
        print("-" * 60)
        print(f"{'Operation':<30} {'Avg (ms)':<12} {'Max (ms)':<12} {'Count':<8}")
        print("-" * 60)
        
        for name, times in sorted(self.timings.items()):
            avg_ms = (sum(times) / len(times)) * 1000
            max_ms = max(times) * 1000
            count = len(times)
            
            print(f"{name:<30} {avg_ms:<12.2f} {max_ms:<12.2f} {count:<8}")

# Usage
monitor = PerformanceMonitor()

class MyEngine:
    @monitor.time_operation("document_loading")
    def load_document(self, path):
        return load_uni(path)
    
    @monitor.time_operation("validation")
    def validate(self, data):
        return self.validator.validate(data)
    
    @monitor.time_operation("llm_call")
    def call_llm(self, prompt):
        return self.llm.chat(prompt)

# After execution
monitor.report()
```

### Database Query Analysis

```python
from sqlalchemy import event

# Enable query logging
@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    context._query_start_time = time.time()
    logger.debug(f"Query: {statement}")

@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    total = time.time() - context._query_start_time
    logger.debug(f"Query time: {total:.4f}s")
    
    if total > 1.0:  # Log slow queries
        logger.warning(f"Slow query ({total:.2f}s): {statement}")
```

## Tracing

### Distributed Tracing

```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Configure tracing
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

jaeger_exporter = JaegerExporter(
    agent_host_name="jaeger",
    agent_port=6831
)

span_processor = BatchSpanProcessor(jaeger_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Usage with context manager
@tracer.start_as_current_span("process_document")
def process_document(doc_id, data):
    current_span = trace.get_current_span()
    current_span.set_attribute("doc_id", doc_id)
    current_span.set_attribute("input_size", len(data))
    
    with tracer.start_as_current_span("validation") as span:
        validated = validate_input(data)
        span.set_attribute("validation_result", "success")
    
    with tracer.start_as_current_span("execution") as span:
        result = execute_document(validated)
        span.set_attribute("execution_time_ms", result['time_ms'])
    
    return result
```

## Common Issues

### Issue: High Memory Usage

```python
# Problem: Loading all data into memory
results = []
for item in large_dataset:
    result = process(item)
    results.append(result)  # Keeps all results in memory

# Solution: Use generators
def process_generator(dataset):
    for item in dataset:
        yield process(item)

for result in process_generator(large_dataset):
    save_result(result)  # Process one at a time
```

### Issue: Slow LLM Calls

```python
# Problem: Sequential calls
for prompt in prompts:
    result = llm.chat(prompt)  # Slow sequential execution

# Solution: Batch and parallelize
async def batch_process(prompts):
    tasks = [llm.chat_async(prompt) for prompt in prompts]
    return await asyncio.gather(*tasks)

# Or use caching
@lru_cache(maxsize=1000)
def cached_llm_call(prompt_hash):
    return llm.chat(prompt)
```

### Issue: Database Connection Exhaustion

```python
# Problem: Creating connections in loop
for item in items:
    conn = create_connection()  # Creates new connection each time
    process(item, conn)
    conn.close()

# Solution: Connection pooling
pool = create_connection_pool()

for item in items:
    with pool.get_connection() as conn:
        process(item, conn)  # Reuses connection
```

## Debugging Tools

### Python Debugger (pdb)

```python
import pdb

def problematic_function():
    x = 1
    y = 2
    pdb.set_trace()  # Breakpoint
    z = x + y
    return z

# Commands:
# n - next line
# s - step into
# c - continue
# p variable - print variable
# l - list source
# q - quit
```

### IPython Debugger

```python
from IPython import embed

def debug_function():
    data = load_data()
    embed()  # Drop into IPython shell
    # Can inspect variables, call functions, etc.
    result = process(data)
    return result
```

### Visual Studio Code Debugging

```json
// .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: Current File",
            "type": "python",
            "request": "launch",
            "program": "${file}",
            "console": "integratedTerminal",
            "env": {
                "DEBUG": "1"
            }
        },
        {
            "name": "Python: FastAPI",
            "type": "python",
            "request": "launch",
            "module": "uvicorn",
            "args": [
                "uni.server:app",
                "--reload",
                "--port", "8888"
            ],
            "jinja": true
        }
    ]
}
```

## Best Practices

### 1. Use Appropriate Log Levels
```python
logger.debug("Detailed debug info")
logger.info("General information")
logger.warning("Warning signs")
logger.error("Error occurred")
logger.critical("Critical failure")
```

### 2. Never Log Sensitive Data
```python
# Bad
logger.info(f"User password: {user.password}")

# Good
logger.info(f"User login attempt: {user.id}")
```

### 3. Profile Before Optimizing
- Measure first
- Identify bottlenecks
- Optimize critical paths only

### 4. Use Context Managers
```python
# Good - automatic cleanup
with timer("operation"):
    do_something()

with memory_tracker():
    process_data()
```

## Next Steps

- Review [Best Practices](20-best-practices.md)
- Study [Contributing Guide](../CONTRIBUTING.md)
- Explore [Architecture Guide](../ARCHITECTURE.md)

---

*Previous: [Testing Strategies](18-testing-strategies.md) | Next: [Best Practices](20-best-practices.md)*
