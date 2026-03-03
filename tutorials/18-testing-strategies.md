# Tutorial 18: Testing Strategies

Comprehensive testing approaches for UNI applications.

## Testing Pyramid

```
    /\
   /  \
  / E2E \          Few tests, slow, expensive
 /________\
/Integration\     Medium tests, medium speed
/____________\
/   Unit Tests \  Many tests, fast, cheap
/________________\
```

## Unit Testing

### Test Structure

```python
import pytest
from unittest.mock import Mock, patch, MagicMock
from uni import load_uni, UNIEngine

class TestUNIEngine:
    """Unit tests for UNI Engine"""
    
    @pytest.fixture
    def mock_doc(self):
        """Create mock document"""
        doc = Mock()
        doc.id = "test-doc"
        doc.constraints = []
        doc.output_schema = {"format": "json"}
        return doc
    
    @pytest.fixture
    def engine(self, mock_doc):
        """Create engine with mock doc"""
        return UNIEngine(mock_doc)
    
    def test_engine_initialization(self, engine):
        """Test engine initializes correctly"""
        assert engine.document is not None
        assert engine.validator is not None
    
    def test_execute_with_valid_input(self, engine):
        """Test execution with valid input"""
        # Arrange
        input_data = {"text": "Hello world"}
        
        # Act
        with patch.object(engine, '_call_llm', return_value='{"result": "ok"}'):
            result = engine.execute(input_data)
        
        # Assert
        assert result["output"]["result"] == "ok"
    
    def test_execute_with_validation_error(self, engine):
        """Test validation error handling"""
        # Arrange
        input_data = {}  # Invalid input
        engine.document.constraints = [
            {"id": "c1", "type": "required", "field": "text"}
        ]
        
        # Act & Assert
        with pytest.raises(UNIValidationError):
            engine.execute(input_data)
```

### Mocking External Services

```python
class TestWithMockedLLM:
    """Tests with mocked LLM"""
    
    @pytest.fixture
    def mock_llm(self):
        """Create mock LLM"""
        mock = Mock()
        mock.chat.return_value = '{"sentiment": "positive"}'
        return mock
    
    def test_prompt_generation(self, mock_llm):
        """Test prompt generation"""
        # Arrange
        generator = PromptGenerator(llm=mock_llm)
        
        # Act
        result = generator.generate("Analyze sentiment")
        
        # Assert
        mock_llm.chat.assert_called_once()
        call_args = mock_llm.chat.call_args[0][0]
        assert "Analyze sentiment" in str(call_args)
    
    @patch('uni.llm.OpenAIProvider')
    def test_with_patch_decorator(self, mock_provider_class):
        """Test using patch decorator"""
        # Arrange
        mock_provider = Mock()
        mock_provider.chat.return_value = '{"result": "success"}'
        mock_provider_class.return_value = mock_provider
        
        # Act
        config = LLMConfig(provider="openai")
        executor = AutoUNIExecutor(config)
        result = executor.execute("Test prompt", execute=True)
        
        # Assert
        assert result is not None
```

## Integration Testing

### Database Integration

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture(scope="session")
def db_engine():
    """Create test database engine"""
    engine = create_engine(
        "postgresql://test:test@localhost/uni_test",
        echo=False
    )
    yield engine
    engine.dispose()

@pytest.fixture
def db_session(db_engine):
    """Create database session"""
    connection = db_engine.connect()
    transaction = connection.begin()
    
    Session = sessionmaker(bind=connection)
    session = Session()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

class TestDatabaseIntegration:
    """Integration tests with database"""
    
    def test_store_result(self, db_session):
        """Test storing execution result"""
        # Arrange
        result = {
            "document_id": "doc123",
            "output": {"sentiment": "positive"},
            "created_at": datetime.utcnow()
        }
        
        # Act
        db_session.add(UNIResult(**result))
        db_session.commit()
        
        # Assert
        stored = db_session.query(UNIResult).filter_by(document_id="doc123").first()
        assert stored.output["sentiment"] == "positive"
```

### API Integration Tests

```python
import pytest
from fastapi.testclient import TestClient
from uni.server import app

@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)

class TestAPIEndpoints:
    """Integration tests for API"""
    
    def test_health_endpoint(self, client):
        """Test health check"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_generate_endpoint(self, client):
        """Test document generation"""
        # Arrange
        payload = {
            "prompt": "Classify sentiment",
            "execute": False
        }
        
        # Act
        with patch('uni.prompt_generator.AutoUNIExecutor') as mock_executor:
            mock_executor.return_value.execute.return_value = {
                "uni_document": "version: '1.0'"
            }
            response = client.post("/generate", json=payload)
        
        # Assert
        assert response.status_code == 200
        assert "uni_document" in response.json()
    
    def test_execute_endpoint(self, client):
        """Test document execution"""
        # Arrange
        payload = {
            "document_id": "test-doc",
            "input": {"text": "Hello"}
        }
        
        # Act
        response = client.post("/execute", json=payload)
        
        # Assert
        assert response.status_code == 200
```

## End-to-End Testing

### Full Workflow Tests

```python
import pytest

@pytest.mark.e2e
class TestEndToEndWorkflow:
    """End-to-end workflow tests"""
    
    def test_complete_workflow(self):
        """Test complete Prompt → UNI → Result workflow"""
        # Step 1: Generate UNI from prompt
        executor = AutoUNIExecutor()
        gen_result = executor.execute(
            "Extract name and email from text",
            execute=False
        )
        
        assert "uni_document" in gen_result
        uni_doc = gen_result["uni_document"]
        
        # Step 2: Save UNI document
        doc_path = "/tmp/test.uni"
        with open(doc_path, "w") as f:
            f.write(uni_doc)
        
        # Step 3: Load and execute
        doc = load_uni(doc_path)
        engine = UNIEngine(doc)
        
        exec_result = engine.execute({
            "text": "Contact John at john@example.com"
        })
        
        # Step 4: Verify output
        assert "output" in exec_result
        assert "name" in exec_result["output"]
        assert "email" in exec_result["output"]
        assert exec_result["output"]["name"] == "John"
    
    def test_error_handling_workflow(self):
        """Test error handling in workflow"""
        # Arrange - invalid prompt
        executor = AutoUNIExecutor()
        
        # Act & Assert
        with pytest.raises(UNIError):
            executor.execute("", execute=True)  # Empty prompt
```

## Performance Testing

### Load Testing

```python
import asyncio
import aiohttp
import time
from statistics import mean, stdev

async def load_test(endpoint, num_requests=1000, concurrency=100):
    """Load test endpoint"""
    
    async def make_request(session):
        start = time.time()
        async with session.post(endpoint, json={"prompt": "test"}) as resp:
            await resp.json()
            return time.time() - start
    
    async with aiohttp.ClientSession() as session:
        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(concurrency)
        
        async def bounded_request():
            async with semaphore:
                return await make_request(session)
        
        # Run all requests
        tasks = [bounded_request() for _ in range(num_requests)]
        latencies = await asyncio.gather(*tasks)
    
    # Calculate statistics
    results = {
        "total_requests": num_requests,
        "successful": len(latencies),
        "failed": num_requests - len(latencies),
        "avg_latency": mean(latencies),
        "p50": sorted(latencies)[int(len(latencies) * 0.5)],
        "p95": sorted(latencies)[int(len(latencies) * 0.95)],
        "p99": sorted(latencies)[int(len(latencies) * 0.99)],
        "std_dev": stdev(latencies)
    }
    
    return results

# Usage
results = asyncio.run(load_test("http://localhost:8888/generate"))
print(f"Avg latency: {results['avg_latency']*1000:.2f}ms")
print(f"P95 latency: {results['p95']*1000:.2f}ms")
```

### Stress Testing

```python
import concurrent.futures
import time

def stress_test(engine, duration=60, max_workers=50):
    """Stress test for sustained load"""
    
    results = {
        "requests": 0,
        "errors": 0,
        "latencies": []
    }
    
    def worker():
        while time.time() < end_time:
            try:
                start = time.time()
                engine.execute({"text": "Test"})
                latency = time.time() - start
                
                results["requests"] += 1
                results["latencies"].append(latency)
            except Exception:
                results["errors"] += 1
    
    end_time = time.time() + duration
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker) for _ in range(max_workers)]
        concurrent.futures.wait(futures)
    
    return results
```

## Property-Based Testing

```python
from hypothesis import given, strategies as st, settings

class TestProperties:
    """Property-based tests"""
    
    @given(st.text(min_size=1, max_size=1000))
    @settings(max_examples=100)
    def test_output_always_valid_json(self, text):
        """Output should always be valid JSON"""
        engine = UNIEngine(load_uni("test.uni"))
        
        try:
            result = engine.execute({"text": text})
            # Should be valid JSON
            json.dumps(result)
        except UNIError:
            pass  # Errors are okay, invalid JSON is not
    
    @given(st.integers(min_value=0, max_value=10000))
    @settings(max_examples=50)
    def test_constraint_validation(self, number):
        """Constraints should always be validated"""
        doc = load_uni("constraint-test.uni")
        engine = UNIEngine(doc)
        
        result = engine.execute({"number": number})
        
        # Should have constraints report
        assert "constraints_report" in result
```

## Contract Testing

```python
import requests

class ContractTest:
    """API contract tests"""
    
    def test_api_contract(self):
        """Verify API contract hasn't changed"""
        response = requests.get("http://localhost:8888/openapi.json")
        spec = response.json()
        
        # Verify required endpoints exist
        assert "/generate" in spec["paths"]
        assert "/execute" in spec["paths"]
        assert "/health" in spec["paths"]
        
        # Verify /generate contract
        generate_schema = spec["paths"]["/generate"]["post"]["requestBody"]["content"]["application/json"]["schema"]
        assert "prompt" in generate_schema["properties"]
        assert generate_schema["required"] == ["prompt"]
```

## Chaos Engineering

```python
import random
import time

class ChaosMonkey:
    """Introduce failures to test resilience"""
    
    def __init__(self, failure_rate=0.1):
        self.failure_rate = failure_rate
    
    def maybe_fail(self):
        """Randomly fail"""
        if random.random() < self.failure_rate:
            raise Exception("Chaos monkey strikes!")
    
    def maybe_slow(self, max_delay=5):
        """Randomly add delays"""
        if random.random() < self.failure_rate:
            time.sleep(random.uniform(0, max_delay))

class TestChaosResilience:
    """Test system resilience"""
    
    def test_with_chaos(self):
        """Test system handles failures gracefully"""
        chaos = ChaosMonkey(failure_rate=0.2)
        
        successes = 0
        failures = 0
        
        for _ in range(100):
            try:
                chaos.maybe_fail()
                chaos.maybe_slow(max_delay=0.1)
                # Execute operation
                process_request()
                successes += 1
            except Exception:
                failures += 1
        
        # Should handle most failures gracefully
        assert successes > 50
```

## Test Automation

### CI/CD Integration

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run unit tests
      run: pytest tests/unit -v --cov=uni --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3

  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: uni_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
      redis:
        image: redis:7
        ports:
          - 6379:6379
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Run integration tests
      run: pytest tests/integration -v
      env:
        DATABASE_URL: postgresql://postgres:test@localhost/uni_test
        REDIS_URL: redis://localhost:6379

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Start services
      run: docker-compose up -d
    
    - name: Run E2E tests
      run: pytest tests/e2e -v
    
    - name: Stop services
      run: docker-compose down
```

## Next Steps

- Study [Debugging and Profiling](19-debugging-profiling.md)
- Review [Best Practices](20-best-practices.md)
- Explore [Contributing Guide](../CONTRIBUTING.md)

---

*Previous: [Performance at Scale](17-performance-scale.md) | Next: [Debugging and Profiling](19-debugging-profiling.md)*
