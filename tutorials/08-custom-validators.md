# Tutorial 8: Custom Validators

Build your own validators for domain-specific validation logic.

## Why Custom Validators?

When built-in constraints aren't enough:
- Domain-specific validation (medical, financial, legal)
- Complex business rules
- External API validation
- Machine learning model validation

## Creating a Custom Validator

### Basic Structure

```python
from uni.validator import BaseValidator, ValidationResult

class CreditCardValidator(BaseValidator):
    """Validate credit card numbers using Luhn algorithm"""
    
    def __init__(self):
        super().__init__("credit_card")
    
    def validate(self, value: str, context: dict) -> ValidationResult:
        # Remove spaces and dashes
        clean = value.replace(" ", "").replace("-", "")
        
        # Check length
        if len(clean) < 13 or len(clean) > 19:
            return ValidationResult.fail(
                f"Card number must be 13-19 digits, got {len(clean)}"
            )
        
        # Check digits only
        if not clean.isdigit():
            return ValidationResult.fail("Card number must contain only digits")
        
        # Luhn algorithm
        def luhn_check(card_num):
            digits = [int(d) for d in card_num]
            odd_digits = digits[-1::-2]
            even_digits = digits[-2::-2]
            checksum = sum(odd_digits)
            for d in even_digits:
                checksum += sum(divmod(d * 2, 10))
            return checksum % 10 == 0
        
        if not luhn_check(clean):
            return ValidationResult.fail("Invalid card number (Luhn check failed)")
        
        # Detect card type
        card_types = {
            "4": "Visa",
            "5": "MasterCard",
            "3": "American Express",
            "6": "Discover"
        }
        card_type = card_types.get(clean[0], "Unknown")
        
        return ValidationResult.pass_(
            f"Valid {card_type} card",
            metadata={"card_type": card_type}
        )
```

### Registering the Validator

```python
from uni.validator import ValidatorRegistry

# Register globally
registry = ValidatorRegistry()
registry.register(CreditCardValidator())

# Or register for specific document
engine = UNIEngine(doc)
engine.validator_registry.register(CreditCardValidator())
```

### Using in UNI Documents

```yaml
constraints:
  - id: "c1"
    type: "custom"
    validator: "credit_card"
    field: "payment.card_number"
```

## Advanced Examples

### Example 1: Geolocation Validator

```python
from uni.validator import BaseValidator, ValidationResult
import re

class GeoValidator(BaseValidator):
    """Validate geographic coordinates"""
    
    def __init__(self):
        super().__init__("geolocation")
    
    def validate(self, value: dict, context: dict) -> ValidationResult:
        lat = value.get("latitude")
        lon = value.get("longitude")
        
        # Check existence
        if lat is None or lon is None:
            return ValidationResult.fail("Latitude and longitude required")
        
        # Validate ranges
        if not (-90 <= lat <= 90):
            return ValidationResult.fail(f"Latitude {lat} out of range [-90, 90]")
        
        if not (-180 <= lon <= 180):
            return ValidationResult.fail(f"Longitude {lon} out of range [-180, 180]")
        
        # Check if location is on land (using external API)
        if context.get("check_land", False):
            if not self._is_on_land(lat, lon):
                return ValidationResult.fail("Coordinates are in water")
        
        # Calculate precision
        precision = self._calculate_precision(lat, lon)
        
        return ValidationResult.pass_(
            f"Valid coordinates ({precision}m precision)",
            metadata={"precision_meters": precision}
        )
    
    def _is_on_land(self, lat: float, lon: float) -> bool:
        # Integration with geocoding API
        # Return True if on land, False if water
        pass
    
    def _calculate_precision(self, lat: float, lon: float) -> float:
        # Calculate GPS precision based on decimal places
        lat_decimals = len(str(lat).split(".")[-1]) if "." in str(lat) else 0
        lon_decimals = len(str(lon).split(".")[-1]) if "." in str(lon) else 0
        min_decimals = min(lat_decimals, lon_decimals)
        return 111320 / (10 ** min_decimals)  # Approximate meters
```

### Example 2: Medical Code Validator

```python
class ICD10Validator(BaseValidator):
    """Validate ICD-10 medical diagnosis codes"""
    
    def __init__(self, icd10_database_path: str):
        super().__init__("icd10")
        self.codes = self._load_codes(icd10_database_path)
    
    def _load_codes(self, path: str) -> set:
        # Load ICD-10 codes from database
        with open(path) as f:
            return {line.strip() for line in f}
    
    def validate(self, value: str, context: dict) -> ValidationResult:
        # Normalize code
        code = value.upper().replace(".", "")
        
        # Check format (3-7 characters, alphanumeric)
        if not re.match(r'^[A-Z][0-9A-Z]{2,6}$', code):
            return ValidationResult.fail(
                "Invalid ICD-10 format. Expected: Letter + 2-6 alphanumeric"
            )
        
        # Check if code exists
        if code not in self.codes:
            # Find similar codes
            suggestions = self._find_similar(code)
            return ValidationResult.fail(
                f"Unknown ICD-10 code: {value}",
                suggestions=suggestions[:3]
            )
        
        # Get code details
        details = self._get_code_details(code)
        
        return ValidationResult.pass_(
            f"Valid ICD-10: {details['description']}",
            metadata={
                "category": details["category"],
                "description": details["description"]
            }
        )
    
    def _find_similar(self, code: str) -> list:
        # Find similar codes using edit distance
        from difflib import get_close_matches
        return get_close_matches(code, self.codes, n=5, cutoff=0.6)
```

### Example 3: Financial Compliance Validator

```python
class SOXComplianceValidator(BaseValidator):
    """Validate SOX compliance for financial data"""
    
    def __init__(self):
        super().__init__("sox_compliance")
    
    def validate(self, value: dict, context: dict) -> ValidationResult:
        errors = []
        
        # Check required fields
        required = ["transaction_id", "amount", "date", "approver"]
        for field in required:
            if field not in value:
                errors.append(f"Missing required field: {field}")
        
        # Amount must be positive
        if "amount" in value and value["amount"] <= 0:
            errors.append("Amount must be positive")
        
        # Large transactions need additional approval
        if value.get("amount", 0) > 10000:
            if not value.get("cfo_approval"):
                errors.append("Transactions >$10K require CFO approval")
        
        # Check segregation of duties
        if value.get("created_by") == value.get("approver"):
            errors.append("Creator cannot approve own transaction (segregation of duties)")
        
        # Audit trail required
        if not value.get("audit_log"):
            errors.append("Audit log required for SOX compliance")
        
        if errors:
            return ValidationResult.fail(
                "SOX compliance violations detected",
                details=errors
            )
        
        return ValidationResult.pass_(
            "SOX compliant",
            metadata={
                "compliance_level": "full",
                "regulation": "SOX-2002"
            }
        )
```

## Async Validators

For validators that need external API calls:

```python
import asyncio
import aiohttp
from uni.validator import BaseAsyncValidator, ValidationResult

class EmailVerificationValidator(BaseAsyncValidator):
    """Verify email via external API"""
    
    def __init__(self, api_key: str):
        super().__init__("email_verification")
        self.api_key = api_key
    
    async def validate(self, value: str, context: dict) -> ValidationResult:
        async with aiohttp.ClientSession() as session:
            url = f"https://api.verify.com/v1/check?email={value}&key={self.api_key}"
            
            async with session.get(url) as response:
                data = await response.json()
                
                if data["deliverable"]:
                    return ValidationResult.pass_(
                        f"Email verified: {data['quality']}",
                        metadata={
                            "quality_score": data["score"],
                            "provider": data["provider"]
                        }
                    )
                else:
                    return ValidationResult.fail(
                        f"Email not deliverable: {data['reason']}",
                        suggestions=data.get("suggestions", [])
                    )

# Usage
async def main():
    validator = EmailVerificationValidator(api_key="xxx")
    result = await validator.validate("test@example.com", {})
    print(result)

asyncio.run(main())
```

## Validator Composition

### Combining Validators

```python
from uni.validator import CompositeValidator

# Create composite validator
composite = CompositeValidator("strong_password")
composite.add(MinLengthValidator(min=8))
composite.add(RegexValidator(pattern=r'[A-Z]', message="Need uppercase"))
composite.add(RegexValidator(pattern=r'[a-z]', message="Need lowercase"))
composite.add(RegexValidator(pattern=r'[0-9]', message="Need number"))
composite.add(RegexValidator(pattern=r'[!@#$%^&*]', message="Need special char"))

# Register
registry.register(composite)
```

```yaml
constraints:
  - id: "c1"
    type: "custom"
    validator: "strong_password"
    field: "user.password"
```

## Testing Validators

```python
import pytest
from my_validators import CreditCardValidator

class TestCreditCardValidator:
    def setup_method(self):
        self.validator = CreditCardValidator()
    
    def test_valid_visa(self):
        result = self.validator.validate("4532015112830366", {})
        assert result.is_valid
        assert result.metadata["card_type"] == "Visa"
    
    def test_valid_mastercard(self):
        result = self.validator.validate("5425233430109903", {})
        assert result.is_valid
        assert result.metadata["card_type"] == "MasterCard"
    
    def test_invalid_luhn(self):
        result = self.validator.validate("4532015112830367", {})
        assert not result.is_valid
        assert "Luhn" in result.message
    
    def test_invalid_characters(self):
        result = self.validator.validate("4532-0151-abcd-0366", {})
        assert not result.is_valid
        assert "digits" in result.message
    
    def test_valid_with_spaces(self):
        result = self.validator.validate("4532 0151 1283 0366", {})
        assert result.is_valid
```

## Best Practices

### 1. Keep Validators Focused

✅ Good: One validator per concern
❌ Bad: Monolithic validator doing everything

### 2. Provide Clear Error Messages

```python
return ValidationResult.fail(
    "Invalid email format",
    suggestion="Example: user@example.com"
)
```

### 3. Include Metadata

```python
return ValidationResult.pass_(
    "Valid",
    metadata={"normalized_value": normalized}
)
```

### 4. Handle Edge Cases

```python
def validate(self, value, context):
    if value is None:
        return ValidationResult.fail("Value cannot be None")
    
    if not isinstance(value, str):
        return ValidationResult.fail(f"Expected string, got {type(value)}")
    
    # Main validation logic...
```

### 5. Document Your Validators

```python
class TaxIDValidator(BaseValidator):
    """
    Validate US Tax ID (SSN or EIN).
    
    Supports:
    - SSN: XXX-XX-XXXX or XXXXXXXXX
    - EIN: XX-XXXXXXX or XXXXXXXXX
    
    Example:
        >>> validator = TaxIDValidator()
        >>> validator.validate("123-45-6789", {})
        ValidationResult(is_valid=True, ...)
    """
```

## Next Steps

- Learn [Error Handling](09-error-handling.md)
- Explore [Performance Tuning](10-performance.md)
- Contribute validators to the community

---

*Previous: [Advanced Constraints](06-advanced-constraints.md) | Next: [Error Handling](09-error-handling.md)*
