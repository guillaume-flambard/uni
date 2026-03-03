# Tutorial 13: Contributing to Core

Learn how to contribute to UNI's core codebase.

## Getting Started

### Fork and Clone

```bash
# Fork on GitHub, then clone

git clone https://github.com/YOUR_USERNAME/uni.git
cd uni

# Add upstream remote
git remote add upstream https://github.com/uni/uni.git

# Create branch
git checkout -b feature/my-feature
```

### Development Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\\Scripts\\activate on Windows

# Install in development mode
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests
pytest
```

## Code Organization

```
src/uni/
├── __init__.py          # Public API
├── __main__.py          # CLI entry point
├── blocks/              # UNI block types
│   ├── __init__.py
│   ├── base.py
│   ├── meta.py
│   ├── policy.py
│   ├── intent.py
│   ├── constraints.py
│   ├── data.py
│   └── output.py
├── parser.py            # Document parsing
├── validator.py         # Constraint validation
├── engine.py            # Execution engine
├── llm.py              # LLM integrations
├── prompt_generator.py  # Auto-generation
├── server.py           # REST API
├── cli.py              # Command line
└── exceptions.py       # Custom exceptions
```

## Adding a New Block Type

### Step 1: Define the Block

```python
# src/uni/blocks/custom.py
from dataclasses import dataclass
from typing import Any, Dict

from .base import Block

@dataclass
class CustomBlock(Block):
    """Custom block for specialized use cases"""
    
    type: str = "custom"
    
    # Block-specific fields
    settings: Dict[str, Any] = None
    hooks: list = None
    
    def validate(self) -> bool:
        """Validate block structure"""
        if self.settings is None:
            return False
        
        # Add custom validation
        return True
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "type": self.type,
            "settings": self.settings,
            "hooks": self.hooks
        }
```

### Step 2: Register the Block

```python
# src/uni/blocks/__init__.py
from .custom import CustomBlock

BLOCK_REGISTRY = {
    "meta": MetaBlock,
    "policy": PolicyBlock,
    "intent": IntentBlock,
    "constraints": ConstraintsBlock,
    "data": DataBlock,
    "output": OutputBlock,
    "custom": CustomBlock,  # Add here
}
```

### Step 3: Add Parser Support

```python
# src/uni/parser.py
def parse_custom_block(self, yaml_data: dict) -> CustomBlock:
    """Parse custom block from YAML"""
    return CustomBlock(
        settings=yaml_data.get("settings", {}),
        hooks=yaml_data.get("hooks", [])
    )
```

### Step 4: Add Tests

```python
# tests/blocks/test_custom.py
import pytest
from uni.blocks import CustomBlock

class TestCustomBlock:
    def test_creation(self):
        block = CustomBlock(
            settings={"key": "value"},
            hooks=["pre", "post"]
        )
        assert block.type == "custom"
        assert block.settings["key"] == "value"
    
    def test_validation(self):
        block = CustomBlock(settings={})
        assert block.validate() is True
        
        block = CustomBlock(settings=None)
        assert block.validate() is False
    
    def test_to_dict(self):
        block = CustomBlock(
            settings={"key": "value"},
            hooks=["pre"]
        )
        data = block.to_dict()
        assert data["type"] == "custom"
        assert data["settings"]["key"] == "value"
```

## Adding a New Validator

### Step 1: Create Validator

```python
# src/uni/validators/custom.py
from uni.validator import BaseValidator, ValidationResult

class UniqueValidator(BaseValidator):
    """Validate uniqueness across dataset"""
    
    def __init__(self):
        super().__init__("unique")
        self.seen_values = set()
    
    def validate(self, value: str, context: dict) -> ValidationResult:
        """Validate value is unique"""
        
        if value in self.seen_values:
            return ValidationResult.fail(
                f"Duplicate value: {value}",
                suggestion="Ensure all values are unique"
            )
        
        self.seen_values.add(value)
        return ValidationResult.pass_("Value is unique")
    
    def reset(self):
        """Reset for new validation run"""
        self.seen_values.clear()
```

### Step 2: Register Validator

```python
# src/uni/validators/__init__.py
from .custom import UniqueValidator

VALIDATOR_REGISTRY = {
    "format": FormatValidator,
    "range": RangeValidator,
    "regex": RegexValidator,
    "unique": UniqueValidator,  # Add here
}
```

### Step 3: Add YAML Support

```python
# src/uni/parser.py
def parse_constraint(self, data: dict):
    """Parse constraint from YAML"""
    
    if data["type"] == "unique":
        return {
            "id": data["id"],
            "type": "unique",
            "field": data.get("field"),
            "scope": data.get("scope", "document")
        }
```

## Adding LLM Provider

### Step 1: Implement Provider

```python
# src/uni/llm/cohere.py
import httpx
from .base import BaseLLMProvider

class CohereProvider(BaseLLMProvider):
    """Cohere LLM provider"""
    
    def __init__(self, api_key: str, model: str = "command"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.cohere.ai/v1"
    
    async def chat(self, messages: list, **kwargs) -> str:
        """Send chat request to Cohere"""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "message": messages[-1]["content"],
                    "temperature": kwargs.get("temperature", 0.7)
                }
            )
            
            response.raise_for_status()
            data = response.json()
            
            return data["text"]
    
    def validate_config(self) -> bool:
        """Validate provider configuration"""
        return bool(self.api_key) and bool(self.model)
```

### Step 2: Register Provider

```python
# src/uni/llm/__init__.py
from .cohere import CohereProvider

PROVIDER_REGISTRY = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "groq": GroqProvider,
    "cohere": CohereProvider,  # Add here
}
```

## Writing Documentation

### Docstring Format

```python
def execute(self, data: dict, options: dict = None) -> dict:
    """
    Execute UNI document with input data.
    
    Args:
        data: Input data matching document's input schema.
            Must contain all required fields.
        options: Optional execution parameters.
            - timeout: Maximum execution time in seconds
            - validate: Whether to validate output (default: True)
    
    Returns:
        dict: Execution result containing:
            - output: Validated output data
            - constraints_report: Validation results
            - confidence: Confidence score (high/medium/low)
            - execution_time_ms: Time taken
    
    Raises:
        UNIValidationError: If input data is invalid
        UNIExecutionError: If LLM execution fails
        UNITimeoutError: If execution exceeds timeout
    
    Example:
        >>> result = engine.execute({"text": "Hello"})
        >>> print(result["output"])
        {"sentiment": "neutral"}
    """
```

## Testing

### Unit Tests

```python
# tests/test_new_feature.py
import pytest
from unittest.mock import Mock, patch

class TestNewFeature:
    def test_basic_functionality(self):
        """Test basic feature works"""
        feature = NewFeature()
        result = feature.process("test")
        assert result == "expected"
    
    def test_edge_cases(self):
        """Test edge cases"""
        feature = NewFeature()
        
        # Empty input
        assert feature.process("") == ""
        
        # None input
        with pytest.raises(ValueError):
            feature.process(None)
    
    @patch('uni.llm.OpenAIProvider')
    def test_with_mock(self, mock_provider):
        """Test with mocked dependencies"""
        mock_provider.chat.return_value = '{"result": "ok"}'
        
        feature = NewFeature(provider=mock_provider)
        result = feature.process("test")
        
        assert result["result"] == "ok"
```

### Integration Tests

```python
# tests/integration/test_end_to_end.py
import pytest

@pytest.mark.integration
def test_full_workflow():
    """Test complete workflow"""
    
    # Generate UNI from prompt
    from uni.prompt_generator import AutoUNIExecutor
    executor = AutoUNIExecutor()
    
    result = executor.execute(
        "Classify sentiment of: Great product!",
        execute=True
    )
    
    # Verify structure
    assert "output" in result
    assert "constraints_report" in result
    assert result["output"]["sentiment"] in ["positive", "negative", "neutral"]
```

## Pull Request Process

### 1. Before Submitting

```bash
# Run all checks
./scripts/check.sh

# Or manually:
black src/ tests/ --check
flake8 src/ tests/
mypy src/
pytest
```

### 2. PR Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation

## Testing
- [ ] Unit tests added
- [ ] Integration tests added
- [ ] Manual testing performed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests pass
- [ ] No breaking changes (or documented)

## Related Issues
Fixes #123
```

### 3. Review Process

1. Automated checks must pass
2. Code review by maintainers
3. Address feedback
4. Merge by maintainer

## Code Review Guidelines

### For Reviewers

**Check for:**
- Correctness
- Test coverage
- Documentation
- Performance implications
- Security issues
- Backward compatibility

**Be Constructive:**
- Explain "why" not just "what"
- Suggest improvements
- Acknowledge good work

### For Contributors

**Respond to:**
- Questions promptly
- Feedback constructively
- Update PR as needed

## Release Process

### Versioning

We follow [Semantic Versioning](https://semver.org/):
- MAJOR: Breaking changes
- MINOR: New features (backward compatible)
- PATCH: Bug fixes

### Release Checklist

```markdown
- [ ] Update version in `__init__.py`
- [ ] Update CHANGELOG.md
- [ ] Run full test suite
- [ ] Update documentation
- [ ] Create git tag
- [ ] Push to PyPI
- [ ] Create GitHub release
```

## Community

### Communication

- GitHub Issues: Bug reports, feature requests
- GitHub Discussions: General questions
- Discord: Real-time chat
- Email: security@uni.sh (security issues only)

### Recognition

Contributors are:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Added to Hall of Fame

## Next Steps

- Read [Architecture Guide](../ARCHITECTURE.md)
- Review [API Design Principles](../API_DESIGN.md)
- Check [Performance Guidelines](../PERFORMANCE.md)

---

*Happy contributing! 🚀*
