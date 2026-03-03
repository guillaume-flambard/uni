# Tutorial 11: Building Integrations

Integrate UNI with popular frameworks and tools.

## LangChain Integration

### Basic Usage

```python
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from uni.langchain import UNIOutputParser

# Create UNI-validated chain
template = """Analyze the sentiment of: {text}"""
prompt = PromptTemplate(template=template, input_variables=["text"])

# UNI output parser ensures structured output
output_parser = UNIOutputParser(
    schema={
        "sentiment": {"type": "string", "enum": ["positive", "negative", "neutral"]},
        "confidence": {"type": "float", "range": [0, 1]},
        "keywords": {"type": "array", "items": {"type": "string"}}
    }
)

chain = LLMChain(
    llm=llm,
    prompt=prompt,
    output_parser=output_parser
)

result = chain.run(text="I love this product!")
# Result is validated JSON
```

### Advanced Chain

```python
from langchain.chains import SequentialChain
from uni.langchain import UNIChain

# Create UNI-powered sequential chain
chain = SequentialChain(
    chains=[
        UNIChain(
            prompt="Extract entities",
            output_schema={"entities": [{"name": "str", "type": "str"}]}
        ),
        UNIChain(
            prompt="Analyze relationships",
            output_schema={"relations": [{"from": "str", "to": "str", "type": "str"}]}
        )
    ],
    input_variables=["text"],
    output_variables=["entities", "relations"]
)
```

## FastAPI Integration

### Basic Endpoint

```python
from fastapi import FastAPI
from uni import load_uni, UNIEngine

app = FastAPI()

# Load document at startup
doc = load_uni("classifier.uni")
engine = UNIEngine(doc)

@app.post("/classify")
async def classify(text: str):
    """Classify text using UNI"""
    result = engine.execute({"text": text})
    return result

@app.post("/generate")
async def generate_uni(prompt: str):
    """Generate UNI from prompt"""
    from uni.prompt_generator import AutoUNIExecutor
    
    executor = AutoUNIExecutor()
    result = executor.execute(prompt, execute=True)
    return result
```

### Advanced with Validation

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

class ClassificationRequest(BaseModel):
    text: str
    min_confidence: float = 0.8

class ClassificationResponse(BaseModel):
    category: str
    confidence: float
    reasoning: str

@app.post("/classify", response_model=ClassificationResponse)
async def classify(request: ClassificationRequest):
    result = engine.execute({"text": request.text})
    
    # Check confidence threshold
    if result["output"]["confidence"] < request.min_confidence:
        raise HTTPException(
            status_code=422,
            detail="Confidence below threshold"
        )
    
    return ClassificationResponse(**result["output"])
```

## Docker Integration

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8888

# Run server
CMD ["uni", "server", "--host", "0.0.0.0", "--port", "8888"]
```

### Docker Compose

```yaml
version: '3.8'
services:
  uni-api:
    build: .
    ports:
      - "8888:8888"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - LOG_LEVEL=info
    volumes:
      - ./documents:/app/documents
    restart: unless-stopped
  
  redis:
    image: redis:alpine
    volumes:
      - redis_data:/data

volumes:
  redis_data:
```

## Celery Integration

### Background Tasks

```python
from celery import Celery
from uni import load_uni, UNIEngine

app = Celery('uni_tasks', broker='redis://localhost:6379')

@app.task(bind=True, max_retries=3)
def process_document(self, doc_id, data):
    """Process document asynchronously"""
    try:
        doc = load_uni(f"documents/{doc_id}.uni")
        engine = UNIEngine(doc)
        result = engine.execute(data)
        return result
    except Exception as exc:
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

# Usage
result = process_document.delay("classifier", {"text": "Hello"})
```

## Webhook Integration

### Sending Webhooks

```python
import requests
from uni import UNIEngine

def process_with_webhook(data, webhook_url):
    """Process and notify via webhook"""
    result = engine.execute(data)
    
    # Send webhook
    requests.post(webhook_url, json={
        "status": "success",
        "result": result,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return result
```

### Receiving Webhooks

```python
from flask import Flask, request

app = Flask(__name__)

@app.route('/webhook/uni', methods=['POST'])
def handle_webhook():
    """Handle incoming webhooks"""
    data = request.json
    
    # Process with UNI
    result = engine.execute(data)
    
    # Store result
    store_result(result)
    
    return {"status": "processed"}
```

## Database Integration

### SQLAlchemy

```python
from sqlalchemy import create_engine, Column, String, JSON, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class UNIResult(Base):
    __tablename__ = 'uni_results'
    
    id = Column(String, primary_key=True)
    document_id = Column(String)
    input_data = Column(JSON)
    output_data = Column(JSON)
    constraints_report = Column(JSON)
    created_at = Column(DateTime)

# Store results
def store_result(result):
    session = Session()
    record = UNIResult(
        id=str(uuid.uuid4()),
        document_id=doc.id,
        input_data=input_data,
        output_data=result["output"],
        constraints_report=result["constraints_report"],
        created_at=datetime.utcnow()
    )
    session.add(record)
    session.commit()
```

### MongoDB

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client.uni_db

# Store result
def store_result(result):
    db.results.insert_one({
        "document_id": doc.id,
        "result": result,
        "timestamp": datetime.utcnow()
    })

# Query results
def get_results(document_id, limit=100):
    return db.results.find(
        {"document_id": document_id}
    ).sort("timestamp", -1).limit(limit)
```

## Testing Integration

### pytest Fixtures

```python
import pytest
from uni import load_uni, UNIEngine

@pytest.fixture
def engine():
    """Provide UNI engine for tests"""
    doc = load_uni("tests/fixtures/test.uni")
    return UNIEngine(doc)

def test_classification(engine):
    """Test classification"""
    result = engine.execute({"text": "Great product!"})
    assert result["output"]["sentiment"] == "positive"
    assert result["constraints_report"][0]["status"] == "pass"
```

### Mock LLM

```python
from unittest.mock import Mock, patch

def test_with_mock():
    """Test without calling real LLM"""
    
    mock_llm = Mock()
    mock_llm.chat.return_value = '{"sentiment": "positive"}'
    
    with patch('uni.llm.LLMConfig', return_value=mock_llm):
        result = engine.execute({"text": "test"})
        assert result["output"]["sentiment"] == "positive"
```

## Logging Integration

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

def process_with_logging(data):
    """Process with structured logging"""
    logger.info(
        "processing_started",
        input_hash=hash(str(data)),
        document_id=doc.id
    )
    
    try:
        result = engine.execute(data)
        logger.info(
            "processing_completed",
            confidence=result["confidence"],
            duration_ms=elapsed * 1000
        )
        return result
    except Exception as e:
        logger.error(
            "processing_failed",
            error=str(e),
            error_type=type(e).__name__
        )
        raise
```

## Monitoring Integration

### Prometheus

```python
from prometheus_client import Counter, Histogram, generate_latest

# Metrics
uni_requests = Counter('uni_requests_total', 'Total requests')
uni_latency = Histogram('uni_latency_seconds', 'Request latency')
uni_errors = Counter('uni_errors_total', 'Total errors', ['type'])

@app.route('/metrics')
def metrics():
    return generate_latest()

# Usage
@uni_latency.time()
def process(data):
    uni_requests.inc()
    try:
        return engine.execute(data)
    except Exception as e:
        uni_errors.labels(type=type(e).__name__).inc()
        raise
```

### Datadog

```python
from datadog import statsd

# Track metrics
def process(data):
    statsd.increment("uni.request")
    
    start = time.time()
    result = engine.execute(data)
    elapsed = time.time() - start
    
    statsd.histogram("uni.latency", elapsed)
    statsd.gauge("uni.confidence", result["confidence"])
    
    return result
```

## Next Steps

- Study [Enterprise Features](12-enterprise.md)
- Learn [Contributing to Core](13-contributing.md)
- Read [Best Practices](../CONTRIBUTING.md)

---

*Previous: [Performance Tuning](10-performance.md) | Next: [Enterprise Features](12-enterprise.md)*
