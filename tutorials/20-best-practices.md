# Tutorial 20: Best Practices

Production-proven best practices for UNI development.

## Code Organization

### Project Structure

```
my-uni-project/
├── src/
│   ├── uni_documents/         # UNI document templates
│   │   ├── classification/
│   │   ├── extraction/
│   │   └── generation/
│   ├── validators/            # Custom validators
│   │   ├── __init__.py
│   │   ├── business.py
│   │   └── compliance.py
│   ├── services/              # Business logic
│   │   ├── __init__.py
│   │   ├── document_service.py
│   │   └── execution_service.py
│   ├── api/                   # API layer
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── middleware.py
│   ├── config/                # Configuration
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   └── environments/
│   └── utils/                 # Utilities
│       ├── __init__.py
│       ├── logging.py
│       └── helpers.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── docs/
├── scripts/
├── docker/
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── README.md
└── Dockerfile
```

### Document Organization

```yaml
# Naming convention: {type}-{purpose}-{version}.uni
# Example: classification-support-ticket-v1.uni

src/uni_documents/
├── classification/
│   ├── classification-sentiment-v1.uni
│   ├── classification-support-ticket-v1.uni
│   └── classification-document-type-v2.uni
├── extraction/
│   ├── extraction-contact-info-v1.uni
│   ├── extraction-invoice-data-v1.uni
│   └── extraction-entities-v2.uni
└── generation/
    ├── generation-summary-v1.uni
    └── generation-response-v1.uni
```

## Configuration Management

### Environment-Based Config

```python
# src/config/settings.py
from pydantic import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    
    # API Keys
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Database
    DATABASE_URL: str = "postgresql://localhost/uni"
    DATABASE_POOL_SIZE: int = 20
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # Security
    JWT_SECRET: str
    ENCRYPTION_KEY: str
    
    # LLM Settings
    DEFAULT_MODEL: str = "gpt-4"
    DEFAULT_TEMPERATURE: float = 0.7
    MAX_TOKENS: int = 2000
    
    # Performance
    CACHE_TTL: int = 3600
    MAX_WORKERS: int = 10
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# Usage
settings = Settings()
```

### Environment Files

```bash
# .env.development
ENVIRONMENT=development
DEBUG=true
OPENAI_API_KEY=sk-dev-xxx
DATABASE_URL=postgresql://localhost/uni_dev
CACHE_TTL=300

# .env.staging
ENVIRONMENT=staging
DEBUG=false
OPENAI_API_KEY=sk-staging-xxx
DATABASE_URL=postgresql://staging-db/uni
CACHE_TTL=1800

# .env.production
ENVIRONMENT=production
DEBUG=false
OPENAI_API_KEY=sk-prod-xxx
DATABASE_URL=postgresql://prod-db/uni
CACHE_TTL=3600
```

## Error Handling

### Structured Error Responses

```python
from fastapi import HTTPException
from typing import Optional, Dict, Any

class UNIHTTPException(HTTPException):
    """Structured HTTP exception"""
    
    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        suggestion: Optional[str] = None
    ):
        super().__init__(status_code=status_code)
        self.error_code = error_code
        self.message = message
        self.details = details or {}
        self.suggestion = suggestion
    
    def to_dict(self):
        return {
            "error": {
                "code": self.error_code,
                "message": self.message,
                "details": self.details,
                "suggestion": self.suggestion,
                "timestamp": datetime.utcnow().isoformat()
            }
        }

# Usage
raise UNIHTTPException(
    status_code=400,
    error_code="VALIDATION_ERROR",
    message="Document validation failed",
    details={"field": "constraints", "issue": "Invalid syntax"},
    suggestion="Check constraint syntax in documentation"
)
```

### Global Exception Handler

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()

@app.exception_handler(UNIHTTPException)
async def uni_exception_handler(request: Request, exc: UNIHTTPException):
    """Handle UNI exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.exception(f"Unexpected error: {exc}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "request_id": request.state.request_id
            }
        }
    )
```

## Document Versioning

### Semantic Versioning for Documents

```yaml
# classification-v1.2.3.uni
version: "1.2.3"
id: "sentiment-classifier"

meta:
  version_history:
    - version: "1.0.0"
      date: "2026-01-15"
      changes: ["Initial version"]
    - version: "1.1.0"
      date: "2026-02-01"
      changes: ["Added confidence score"]
    - version: "1.2.0"
      date: "2026-02-15"
      changes: ["Added neutral category"]
    - version: "1.2.3"
      date: "2026-03-01"
      changes: ["Fixed constraint bug"]
  
  deprecation:
    deprecated: false
    sunset_date: null
    replacement: null
```

### Migration Strategy

```python
class DocumentMigrator:
    """Migrate documents between versions"""
    
    MIGRATIONS = {
        ("1.0.0", "1.1.0"): ["add_confidence_field"],
        ("1.1.0", "1.2.0"): ["add_neutral_category"],
    }
    
    @classmethod
    def migrate(cls, document, target_version):
        """Migrate document to target version"""
        current_version = document.get("version", "1.0.0")
        
        while current_version != target_version:
            # Find next migration
            next_migration = None
            for (from_ver, to_ver), steps in cls.MIGRATIONS.items():
                if from_ver == current_version:
                    next_migration = (to_ver, steps)
                    break
            
            if not next_migration:
                raise MigrationError(f"No migration path from {current_version}")
            
            to_ver, steps = next_migration
            
            # Apply migration steps
            for step in steps:
                getattr(cls, step)(document)
            
            document["version"] = to_ver
            current_version = to_ver
        
        return document
    
    @staticmethod
    def add_confidence_field(doc):
        """Add confidence field to output schema"""
        doc["output_schema"]["fields"]["confidence"] = {
            "type": "float",
            "range": [0, 1]
        }
    
    @staticmethod
    def add_neutral_category(doc):
        """Add neutral to sentiment categories"""
        categories = doc["constraints"][0]["values"]
        if "neutral" not in categories:
            categories.append("neutral")
```

## Monitoring and Observability

### Health Checks

```python
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict

class HealthStatus(BaseModel):
    status: str
    version: str
    checks: Dict[str, bool]
    timestamp: str

@app.get("/health", response_model=HealthStatus)
async def health_check():
    """Comprehensive health check"""
    
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "llm_provider": await check_llm_provider(),
        "disk_space": check_disk_space(),
        "memory": check_memory()
    }
    
    healthy = all(checks.values())
    
    return HealthStatus(
        status="healthy" if healthy else "unhealthy",
        version=settings.VERSION,
        checks=checks,
        timestamp=datetime.utcnow().isoformat()
    )

async def check_database():
    """Check database connectivity"""
    try:
        await db.execute("SELECT 1")
        return True
    except Exception:
        return False

async def check_redis():
    """Check Redis connectivity"""
    try:
        await redis.ping()
        return True
    except Exception:
        return False
```

### Metrics Dashboard

```python
from prometheus_client import Counter, Histogram, Gauge, Info

# Application metrics
APP_INFO = Info('uni_app', 'Application information')
APP_INFO.info({'version': '1.0.0', 'environment': settings.ENVIRONMENT})

# Business metrics
DOCUMENTS_PROCESSED = Counter(
    'uni_documents_processed_total',
    'Total documents processed',
    ['document_type', 'status']
)

PROCESSING_DURATION = Histogram(
    'uni_processing_duration_seconds',
    'Document processing duration',
    ['document_type'],
    buckets=[.01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10]
)

ACTIVE_CONNECTIONS = Gauge(
    'uni_active_connections',
    'Number of active connections'
)

# Usage
DOCUMENTS_PROCESSED.labels(
    document_type='classification',
    status='success'
).inc()

with PROCESSING_DURATION.labels(document_type='classification').time():
    result = process_document()
```

## Testing Strategy

### Test Organization

```python
# tests/conftest.py
import pytest
from unittest.mock import Mock

@pytest.fixture(scope="session")
def test_settings():
    """Test-specific settings"""
    return Settings(
        ENVIRONMENT="test",
        DATABASE_URL="postgresql://localhost/uni_test",
        DEBUG=True
    )

@pytest.fixture
def mock_llm():
    """Mock LLM provider"""
    mock = Mock()
    mock.chat.return_value = '{"result": "test"}'
    return mock

@pytest.fixture
def sample_document():
    """Sample UNI document for testing"""
    return {
        "version": "1.0",
        "id": "test-doc",
        "type": "classification",
        "intent": {"goal": "Test classification"},
        "constraints": [],
        "output_schema": {
            "format": "json",
            "fields": {"result": {"type": "string"}}
        }
    }
```

### Test Categories

```python
# tests/unit/test_engine.py - Fast, isolated tests
class TestUNIEngine:
    """Unit tests for UNI Engine"""
    
    def test_execute_with_valid_input(self, sample_document):
        """Should execute successfully with valid input"""
        engine = UNIEngine(sample_document)
        result = engine.execute({"text": "test"})
        assert result["output"] is not None

# tests/integration/test_api.py - Integration tests
class TestAPIEndpoints:
    """Integration tests for API"""
    
    def test_generate_endpoint(self, client):
        """Should generate UNI document"""
        response = client.post("/generate", json={"prompt": "test"})
        assert response.status_code == 200

# tests/e2e/test_workflow.py - End-to-end tests
class TestCompleteWorkflow:
    """End-to-end workflow tests"""
    
    def test_prompt_to_result(self):
        """Should complete full workflow"""
        executor = AutoUNIExecutor()
        result = executor.execute("Classify sentiment", execute=True)
        assert "output" in result
```

## Documentation

### Code Documentation

```python
def process_document(
    document_id: str,
    input_data: Dict[str, Any],
    options: Optional[ProcessingOptions] = None
) -> ProcessingResult:
    """
    Process a UNI document with input data.
    
    This function loads the specified UNI document, validates the input
    data against the document's schema, executes the document, and
    returns the validated output.
    
    Args:
        document_id: Unique identifier of the UNI document to process.
            Must correspond to a file in the documents directory.
        input_data: Dictionary containing input data matching the
            document's input schema. Required fields depend on the
            specific document.
        options: Optional processing parameters including:
            - timeout: Maximum execution time in seconds (default: 30)
            - validate_output: Whether to validate output (default: True)
            - use_cache: Whether to use result cache (default: True)
    
    Returns:
        ProcessingResult containing:
            - output: Validated output data
            - execution_time_ms: Time taken to execute
            - constraints_report: Validation results
            - metadata: Additional processing metadata
    
    Raises:
        DocumentNotFoundError: If document_id doesn't exist
        ValidationError: If input_data fails validation
        ExecutionError: If document execution fails
        TimeoutError: If execution exceeds timeout
    
    Example:
        >>> result = process_document(
        ...     "sentiment-classifier",
        ...     {"text": "Great product!"},
        ...     options=ProcessingOptions(timeout=60)
        ... )
        >>> print(result.output["sentiment"])
        'positive'
    
    Note:
        This function is thread-safe and can be called concurrently
        from multiple threads.
    """
```

### API Documentation

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="UNI API",
    description="""
    Universal Neural Interface API
    
    This API provides endpoints for:
    - Generating UNI documents from prompts
    - Executing UNI documents
    - Managing document templates
    
    ## Authentication
    
    All API requests require an API key passed in the header:
    ```
    X-API-Key: your-api-key
    ```
    
    ## Rate Limiting
    
    API requests are limited to:
    - 100 requests per minute for free tier
    - 1000 requests per minute for premium tier
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)
```

## Performance Optimization

### Lazy Loading

```python
class LazyDocumentLoader:
    """Lazy loading for UNI documents"""
    
    def __init__(self, document_path: str):
        self._path = document_path
        self._document = None
        self._engine = None
    
    @property
    def document(self):
        if self._document is None:
            self._document = load_uni(self._path)
        return self._document
    
    @property
    def engine(self):
        if self._engine is None:
            self._engine = UNIEngine(self.document)
        return self._engine
    
    def execute(self, data):
        return self.engine.execute(data)
```

### Connection Pooling

```python
from sqlalchemy import create_engine
from contextlib import contextmanager

# Create engine once
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600
)

@contextmanager
def get_db_session():
    """Get database session from pool"""
    session = Session(bind=engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

## Deployment Checklist

### Pre-Deployment

```markdown
## Pre-Deployment Checklist

### Code Quality
- [ ] All tests passing
- [ ] Code coverage > 80%
- [ ] No linting errors
- [ ] Security scan passed
- [ ] Performance benchmarks met

### Documentation
- [ ] API documentation updated
- [ ] Changelog updated
- [ ] README updated
- [ ] Deployment guide ready

### Configuration
- [ ] Environment variables documented
- [ ] Secrets configured
- [ ] Feature flags set
- [ ] Monitoring enabled

### Database
- [ ] Migrations tested
- [ ] Backup strategy in place
- [ ] Rollback plan documented

### Testing
- [ ] Staging environment tested
- [ ] Load testing completed
- [ ] Security testing done
- [ ] Integration tests passing
```

## Summary

### Key Principles

1. **Separation of Concerns**
   - Documents, validators, services in separate modules
   - Clear interfaces between components

2. **Configuration Over Code**
   - Environment-specific configs
   - Feature flags for gradual rollout

3. **Defensive Programming**
   - Input validation at all boundaries
   - Graceful error handling
   - Comprehensive logging

4. **Observability**
   - Metrics for everything
   - Distributed tracing
   - Structured logging

5. **Testability**
   - Dependency injection
   - Mockable interfaces
   - Comprehensive test coverage

6. **Scalability**
   - Stateless design
   - Horizontal scaling ready
   - Efficient resource usage

7. **Security**
   - Defense in depth
   - Principle of least privilege
   - Regular security audits

8. **Maintainability**
   - Clear documentation
   - Consistent code style
   - Version control best practices

---

*Congratulations! You've completed the UNI tutorial series! 🎉*

*Previous: [Debugging and Profiling](19-debugging-profiling.md)*
