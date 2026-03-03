# Tutorial 10: Performance Tuning

Optimize UNI for maximum throughput and minimal latency.

## Performance Metrics

### Target Benchmarks

| Metric | Target | Notes |
|--------|--------|-------|
| Validation Latency | <5ms | Document parsing + validation |
| Generation Latency | <1s | Full prompt → UNI → result |
| Throughput | 10K req/s | With caching enabled |
| Memory Usage | <200MB | Base memory footprint |
| CPU Usage | <50% | At target throughput |

## Optimization Strategies

### 1. Caching

#### Document Cache

```python
from functools import lru_cache
from uni import load_uni

@lru_cache(maxsize=1000)
def get_cached_document(doc_id):
    """Cache parsed UNI documents"""
    return load_uni(f"documents/{doc_id}.uni")

# Usage
doc = get_cached_document("support-ticket-classifier")
engine = UNIEngine(doc)
```

#### Result Cache

```python
import hashlib
from cachetools import TTLCache

# Cache results for 1 hour
result_cache = TTLCache(maxsize=10000, ttl=3600)

def execute_with_cache(engine, data):
    """Cache execution results"""
    cache_key = hashlib.sha256(
        json.dumps(data, sort_keys=True).encode()
    ).hexdigest()
    
    if cache_key in result_cache:
        return result_cache[cache_key]
    
    result = engine.execute(data)
    result_cache[cache_key] = result
    return result
```

#### Prompt Cache

```python
# Cache generated UNI documents
uni_cache = {}

def get_uni_document(prompt):
    """Generate and cache UNI document"""
    cache_key = hashlib.md5(prompt.encode()).hexdigest()
    
    if cache_key not in uni_cache:
        result = executor.execute(prompt, execute=False)
        uni_cache[cache_key] = result["uni_document"]
    
    return uni_cache[cache_key]
```

### 2. Connection Pooling

#### HTTP Connection Pool

```python
import httpx
from uni.llm import LLMConfig

# Use shared connection pool
http_client = httpx.Client(
    limits=httpx.Limits(
        max_keepalive_connections=20,
        max_connections=100
    )
)

config = LLMConfig(
    provider="openai",
    api_key="sk-xxx",
    http_client=http_client  # Reuse connection pool
)
```

### 3. Async Processing

#### Async Execution

```python
import asyncio
from uni.llm import AsyncLLMConfig

async def process_batch(items):
    """Process items concurrently"""
    config = AsyncLLMConfig(provider="openai")
    executor = AsyncAutoUNIExecutor(config)
    
    # Process 10 items concurrently
    tasks = [executor.execute(item, execute=True) for item in items]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return results

# Usage
items = ["item1", "item2", "item3", ...]
results = asyncio.run(process_batch(items))
```

#### Batch Processing

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def process_parallel(items, max_workers=10):
    """Process items in parallel"""
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(process_item, item): item 
            for item in items
        }
        
        for future in as_completed(futures):
            item = futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {item}: {e}")
    
    return results
```

### 4. Pre-compilation

#### Pre-compile Validators

```python
from uni.validator import compile_constraints

# Compile once, use many times
compiled_validator = compile_constraints(constraints)

# Fast validation
def validate_fast(data):
    return compiled_validator.validate(data)
```

#### Pre-parse Documents

```python
# At startup, parse all documents
documents = {}
for doc_file in Path("documents").glob("*.uni"):
    doc_id = doc_file.stem
    documents[doc_id] = load_uni(doc_file)

# Fast lookup at runtime
def get_engine(doc_id):
    return UNIEngine(documents[doc_id])
```

### 5. Lazy Loading

```python
class LazyEngine:
    """Load resources only when needed"""
    
    def __init__(self, doc_path):
        self.doc_path = doc_path
        self._engine = None
    
    @property
    def engine(self):
        if self._engine is None:
            doc = load_uni(self.doc_path)
            self._engine = UNIEngine(doc)
        return self._engine
    
    def execute(self, data):
        return self.engine.execute(data)
```

## Monitoring Performance

### Performance Profiler

```python
import time
import statistics
from contextlib import contextmanager

@contextmanager
def profile(name):
    """Profile a code block"""
    start = time.perf_counter()
    yield
    elapsed = time.perf_counter() - start
    print(f"{name}: {elapsed:.4f}s")

# Usage
with profile("document_loading"):
    doc = load_uni("task.uni")

with profile("execution"):
    result = engine.execute(data)
```

### Metrics Collection

```python
from dataclasses import dataclass
from typing import List
import statistics

@dataclass
class Metrics:
    latencies: List[float]
    
    @property
    def p50(self):
        return statistics.median(self.latencies)
    
    @property
    def p95(self):
        return sorted(self.latencies)[int(len(self.latencies) * 0.95)]
    
    @property
    def p99(self):
        return sorted(self.latencies)[int(len(self.latencies) * 0.99)]

# Collect metrics
metrics = Metrics(latencies=[])

for _ in range(100):
    start = time.time()
    result = engine.execute(data)
    metrics.latencies.append(time.time() - start)

print(f"P50: {metrics.p50*1000:.2f}ms")
print(f"P95: {metrics.p95*1000:.2f}ms")
print(f"P99: {metrics.p99*1000:.2f}ms")
```

## Scaling Strategies

### Horizontal Scaling

```yaml
# docker-compose.yml
version: '3.8'
services:
  uni-api:
    image: uni/uni-api:latest
    deploy:
      replicas: 5
    environment:
      - REDIS_URL=redis://redis:6379
  
  redis:
    image: redis:alpine
```

### Load Balancing

```python
from uni.llm import LoadBalancer

# Distribute load
balancer = LoadBalancer([
    ("openai", 0.5),
    ("anthropic", 0.3),
    ("groq", 0.2)
])

executor = AutoUNIExecutor(balancer)
```

### Database Optimization

```python
# Use connection pooling
from sqlalchemy import create_engine

db_engine = create_engine(
    "postgresql://user:pass@localhost/db",
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True
)
```

## Memory Optimization

### Streaming Results

```python
def stream_results(generator):
    """Process results as they arrive"""
    for item in generator:
        result = engine.execute(item)
        yield result
        # Memory freed after each iteration

# Usage
for result in stream_results(large_dataset):
    process(result)
```

### Generator-based Processing

```python
def batch_generator(items, batch_size=100):
    """Process in batches to limit memory"""
    for i in range(0, len(items), batch_size):
        batch = items[i:i+batch_size]
        yield process_batch(batch)
```

## Best Practices

### 1. Profile Before Optimizing

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
result = engine.execute(data)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumtime')
stats.print_stats(20)  # Top 20 functions
```

### 2. Optimize Hot Paths

```python
# Cache document parsing (slow)
doc = load_uni("task.uni")  # Do once

# Fast execution (hot path)
for item in items:
    result = engine.execute(item)  # Do many times
```

### 3. Use Appropriate Data Structures

```python
# Fast lookup
id_map = {item.id: item for item in items}  # O(1) lookup

vs

# Slow lookup
id_map = [(item.id, item) for item in items]  # O(n) lookup
```

## Benchmarking

### Load Testing

```python
import asyncio
import aiohttp

async def load_test(url, num_requests=1000, concurrency=100):
    """Load test the API"""
    
    async def make_request(session):
        async with session.post(url, json={"prompt": "test"}) as resp:
            return await resp.json()
    
    async with aiohttp.ClientSession() as session:
        tasks = [make_request(session) for _ in range(num_requests)]
        results = await asyncio.gather(*tasks)
    
    return results

# Run test
results = asyncio.run(load_test("http://localhost:8888/generate"))
```

### Performance Regression Testing

```python
def test_performance_regression():
    """Ensure performance doesn't degrade"""
    max_acceptable_latency = 1.0  # 1 second
    
    start = time.time()
    result = engine.execute(test_data)
    elapsed = time.time() - start
    
    assert elapsed < max_acceptable_latency, \
        f"Performance regression: {elapsed:.2f}s > {max_acceptable_latency}s"
```

## Next Steps

- Learn [Building Integrations](11-integrations.md)
- Study [Enterprise Features](12-enterprise.md)
- Read [Contributing Guide](../CONTRIBUTING.md)

---

*Previous: [Error Handling](09-error-handling.md) | Next: [Building Integrations](11-integrations.md)*
