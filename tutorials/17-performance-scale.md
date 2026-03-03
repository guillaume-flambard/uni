# Tutorial 17: Performance at Scale

Handle high-throughput scenarios with UNI.

## Architecture Patterns

### Microservices Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     API Gateway                              │
│              (Rate limiting, Auth, Routing)                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────┐ ┌──────────────┐
│   Document   │ │  Prompt  │ │   Execute    │
│   Service    │ │ Generator│ │   Service    │
└──────┬───────┘ └────┬─────┘ └──────┬───────┘
       │              │              │
       └──────────────┼──────────────┘
                      │
                      ▼
           ┌──────────────────┐
           │  Message Queue   │
           │   (RabbitMQ/     │
           │    Kafka)        │
           └──────────────────┘
```

### Event-Driven Scaling

```python
from kafka import KafkaConsumer, KafkaProducer
import json

class ScalableProcessor:
    """Event-driven document processing"""
    
    def __init__(self):
        self.producer = KafkaProducer(
            bootstrap_servers=['kafka:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        
        self.consumer = KafkaConsumer(
            'document-requests',
            bootstrap_servers=['kafka:9092'],
            value_deserializer=lambda v: json.loads(v.decode('utf-8')),
            group_id='uni-processors',
            auto_offset_reset='earliest'
        )
    
    def process_events(self):
        """Process events from queue"""
        for message in self.consumer:
            try:
                result = self.process_document(message.value)
                
                # Publish result
                self.producer.send(
                    'document-results',
                    value={
                        'request_id': message.value['request_id'],
                        'status': 'success',
                        'result': result
                    }
                )
                
            except Exception as e:
                # Publish error
                self.producer.send(
                    'document-errors',
                    value={
                        'request_id': message.value['request_id'],
                        'status': 'error',
                        'error': str(e)
                    }
                )
```

## Caching Strategies

### Multi-Layer Caching

```python
import redis
import hashlib
from functools import wraps

class MultiLayerCache:
    """L1: In-memory, L2: Redis, L3: Database"""
    
    def __init__(self):
        self.l1_cache = {}  # In-memory
        self.l2_cache = redis.Redis(host='redis', port=6379)  # Redis
    
    def get(self, key):
        """Get from cache (L1 → L2 → None)"""
        # Try L1
        if key in self.l1_cache:
            return self.l1_cache[key]
        
        # Try L2
        value = self.l2_cache.get(key)
        if value:
            # Promote to L1
            self.l1_cache[key] = value
            return value
        
        return None
    
    def set(self, key, value, l1_ttl=300, l2_ttl=3600):
        """Set in both caches"""
        self.l1_cache[key] = value
        self.l2_cache.setex(key, l2_ttl, value)
    
    def invalidate(self, pattern):
        """Invalidate cache entries"""
        # Clear L1
        keys_to_delete = [k for k in self.l1_cache.keys() if pattern in k]
        for k in keys_to_delete:
            del self.l1_cache[k]
        
        # Clear L2
        for key in self.l2_cache.scan_iter(match=f"*{pattern}*"):
            self.l2_cache.delete(key)

# Decorator for function caching
def cached(l1_ttl=300, l2_ttl=3600):
    cache = MultiLayerCache()
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Create cache key
            key = hashlib.sha256(
                f"{func.__name__}:{args}:{kwargs}".encode()
            ).hexdigest()
            
            # Try cache
            result = cache.get(key)
            if result is not None:
                return result
            
            # Execute and cache
            result = func(*args, **kwargs)
            cache.set(key, result, l1_ttl, l2_ttl)
            
            return result
        return wrapper
    return decorator
```

## Database Optimization

### Read Replicas

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

class DatabaseManager:
    """Manage primary and read replicas"""
    
    def __init__(self):
        # Primary for writes
        self.primary_engine = create_engine(
            "postgresql://user:pass@primary:5432/uni",
            pool_size=20,
            max_overflow=30
        )
        
        # Replicas for reads
        self.replica_engines = [
            create_engine(
                f"postgresql://user:pass@replica{i}:5432/uni",
                pool_size=50,
                max_overflow=50
            )
            for i in range(3)
        ]
        
        self.replica_index = 0
    
    def get_session(self, read_only=False):
        """Get database session"""
        if read_only:
            # Round-robin between replicas
            engine = self.replica_engines[self.replica_index]
            self.replica_index = (self.replica_index + 1) % len(self.replica_engines)
        else:
            engine = self.primary_engine
        
        Session = sessionmaker(bind=engine)
        return Session()
```

### Connection Pooling

```python
from sqlalchemy.pool import QueuePool

# Optimized connection pool
engine = create_engine(
    "postgresql://user:pass@localhost/uni",
    poolclass=QueuePool,
    pool_size=20,           # Base connections
    max_overflow=30,        # Extra connections under load
    pool_timeout=30,        # Wait time for connection
    pool_recycle=3600,      # Recycle connections after 1 hour
    pool_pre_ping=True,     # Verify connections before use
    echo=False              # Disable SQL logging in production
)
```

## Load Balancing

### Smart Load Balancer

```python
import random
import time
from dataclasses import dataclass
from typing import List

@dataclass
class Backend:
    """Backend server"""
    url: str
    healthy: bool = True
    current_load: int = 0
    avg_latency: float = 0.0
    last_check: float = 0

class SmartLoadBalancer:
    """Load balancer with health checks"""
    
    def __init__(self, backends: List[Backend]):
        self.backends = backends
    
    def get_backend(self) -> Backend:
        """Select best backend"""
        healthy = [b for b in self.backends if b.healthy]
        
        if not healthy:
            raise Exception("No healthy backends")
        
        # Sort by load and latency
        healthy.sort(key=lambda b: (b.current_load, b.avg_latency))
        
        # Return least loaded
        return healthy[0]
    
    def health_check(self):
        """Check backend health"""
        for backend in self.backends:
            try:
                start = time.time()
                # Ping backend
                response = requests.get(f"{backend.url}/health", timeout=5)
                latency = time.time() - start
                
                backend.healthy = response.status_code == 200
                backend.avg_latency = latency
                backend.last_check = time.time()
                
            except Exception:
                backend.healthy = False
    
    def report_load(self, backend_url: str, load: int):
        """Report current load from backend"""
        for backend in self.backends:
            if backend.url == backend_url:
                backend.current_load = load
                break
```

## Async Processing

### Worker Pools

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

class AsyncWorkerPool:
    """Process pool for CPU-intensive tasks"""
    
    def __init__(self, max_workers=None):
        self.max_workers = max_workers or mp.cpu_count()
        self.executor = ProcessPoolExecutor(max_workers=self.max_workers)
    
    async def process_batch(self, items, process_func):
        """Process batch of items"""
        loop = asyncio.get_event_loop()
        
        # Submit all tasks
        futures = [
            loop.run_in_executor(self.executor, process_func, item)
            for item in items
        ]
        
        # Wait for all
        results = await asyncio.gather(*futures, return_exceptions=True)
        
        return results
    
    async def process_with_semaphore(self, items, process_func, max_concurrent=10):
        """Process with concurrency limit"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_with_limit(item):
            async with semaphore:
                return await process_func(item)
        
        tasks = [process_with_limit(item) for item in items]
        return await asyncio.gather(*tasks)
```

## Circuit Breaker Pattern

```python
from enum import Enum
import time

class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered

class CircuitBreaker:
    """Circuit breaker for external services"""
    
    def __init__(self, 
                 failure_threshold=5, 
                 recovery_timeout=60,
                 half_open_max_calls=3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None
        self.half_open_calls = 0
    
    def call(self, func, *args, **kwargs):
        """Call function with circuit breaker"""
        
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
            else:
                raise CircuitBreakerOpen("Circuit breaker is open")
        
        if self.state == CircuitState.HALF_OPEN:
            if self.half_open_calls >= self.half_open_max_calls:
                raise CircuitBreakerOpen("Circuit breaker half-open limit reached")
            self.half_open_calls += 1
        
        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e
    
    def on_success(self):
        """Handle successful call"""
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
        else:
            self.failure_count = max(0, self.failure_count - 1)
    
    def on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
```

## Monitoring at Scale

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
    agent_host_name="jaeger-agent",
    agent_port=6831
)

span_processor = BatchSpanProcessor(jaeger_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Usage
@tracer.start_as_current_span("process_document")
def process_document(doc_id, data):
    with tracer.start_as_current_span("validate") as span:
        span.set_attribute("doc_id", doc_id)
        result = validate_document(data)
    
    with tracer.start_as_current_span("execute") as span:
        span.set_attribute("model", "gpt-4")
        output = execute_document(result)
    
    return output
```

### Metrics Aggregation

```python
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry
from prometheus_client.multiprocess import MultiProcessCollector

# Multi-process metrics
registry = CollectorRegistry()
MultiProcessCollector(registry)

# Define metrics
requests_total = Counter(
    'uni_requests_total',
    'Total requests',
    ['method', 'endpoint', 'status'],
    registry=registry
)

request_duration = Histogram(
    'uni_request_duration_seconds',
    'Request duration',
    ['method', 'endpoint'],
    buckets=[.005, .01, .025, .05, .075, .1, .25, .5, .75, 1.0, 2.5, 5.0, 7.5, 10.0],
    registry=registry
)

active_connections = Gauge(
    'uni_active_connections',
    'Number of active connections',
    registry=registry
)
```

## Auto-Scaling

### Kubernetes HPA

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: uni-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: uni-api
  minReplicas: 5
  maxReplicas: 100
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "1000"
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
      - type: Pods
        value: 4
        periodSeconds: 15
      selectPolicy: Max
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

## Next Steps

- Learn [Testing Strategies](18-testing-strategies.md)
- Study [Debugging and Profiling](19-debugging-profiling.md)
- Review [Best Practices](20-best-practices.md)

---

*Previous: [Security Deep Dive](16-security-deep-dive.md) | Next: [Testing Strategies](18-testing-strategies.md)*
