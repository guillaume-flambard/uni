# Tutorial 16: Security Deep Dive

Implement comprehensive security for UNI deployments.

## Threat Model

### STRIDE Analysis

**S**poofing:
- Fake API keys
- Impersonated users
- Man-in-the-middle attacks

**T**ampering:
- Modified UNI documents
- Tampered audit logs
- Altered configurations

**R**epudiation:
- Denied actions
- Missing audit trails

**I**nformation Disclosure:
- Leaked API keys
- Exposed PHI/PII
- Debug info in production

**D**enial of Service:
- Rate limit bypass
- Resource exhaustion
- Slowloris attacks

**E**levation of Privilege:
- RBAC bypass
- Container escape
- Privilege escalation

## Authentication

### Multi-Factor Authentication

```python
from uni.security import MFAAuth

class MFAProvider:
    """Multi-factor authentication"""
    
    def __init__(self):
        self.totp = TOTPProvider()
        self.sms = SMSProvider()
        self.webauthn = WebAuthnProvider()
    
    def authenticate(self, username, password, mfa_token=None):
        """Authenticate with MFA"""
        # Step 1: Verify password
        user = self.verify_password(username, password)
        if not user:
            raise AuthenticationError("Invalid credentials")
        
        # Step 2: Check if MFA required
        if user.mfa_enabled:
            if not mfa_token:
                raise MFARequiredError("MFA token required")
            
            if not self.verify_mfa(user, mfa_token):
                raise AuthenticationError("Invalid MFA token")
        
        return self.generate_session(user)
    
    def verify_mfa(self, user, token):
        """Verify MFA token"""
        if user.mfa_type == "totp":
            return self.totp.verify(user.mfa_secret, token)
        elif user.mfa_type == "sms":
            return self.sms.verify(user.phone, token)
        elif user.mfa_type == "webauthn":
            return self.webauthn.verify(user.webauthn_id, token)
```

### JWT Security

```python
import jwt
from datetime import datetime, timedelta

class JWTManager:
    """Secure JWT implementation"""
    
    def __init__(self, secret_key, algorithm='HS256'):
        self.secret_key = secret_key
        self.algorithm = algorithm
    
    def create_token(self, user_id, roles, expires_hours=1):
        """Create secure JWT"""
        payload = {
            'sub': user_id,
            'roles': roles,
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(hours=expires_hours),
            'jti': str(uuid.uuid4()),  # Unique token ID
            'type': 'access'
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token):
        """Verify and decode JWT"""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={
                    'require': ['exp', 'iat', 'sub'],
                    'verify_exp': True,
                    'verify_iat': True
                }
            )
            
            # Check if token is revoked
            if self.is_revoked(payload['jti']):
                raise jwt.InvalidTokenError("Token has been revoked")
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise AuthenticationError(f"Invalid token: {e}")
    
    def revoke_token(self, jti):
        """Revoke a token"""
        # Add to blacklist
        self.blacklist.add(jti)
```

## Authorization

### Attribute-Based Access Control (ABAC)

```python
from uni.security import ABACPolicy

class DocumentAccessPolicy(ABACPolicy):
    """ABAC for UNI document access"""
    
    def evaluate(self, user, resource, action, environment):
        """Evaluate access based on attributes"""
        
        # Subject attributes
        user_role = user.attributes.get('role')
        user_department = user.attributes.get('department')
        user_clearance = user.attributes.get('clearance_level', 0)
        
        # Resource attributes
        doc_sensitivity = resource.attributes.get('sensitivity', 'low')
        doc_department = resource.attributes.get('department')
        doc_owner = resource.attributes.get('owner')
        
        # Environment attributes
        time_of_day = environment.get('time')
        location = environment.get('location')
        is_business_hours = self.is_business_hours(time_of_day)
        
        # Policy rules
        rules = [
            # Admin can do anything
            user_role == 'admin',
            
            # Owner can access their documents
            user.id == doc_owner,
            
            # Department-based access
            (user_department == doc_department and 
             user_role in ['manager', 'analyst']),
            
            # Clearance level check
            (user_clearance >= self.get_clearance_required(doc_sensitivity) and
             is_business_hours)
        ]
        
        return any(rules)
```

### Dynamic Authorization

```python
class DynamicAuthorizer:
    """Authorization that changes based on context"""
    
    def check_access(self, user, resource, action, context):
        """Check access with dynamic rules"""
        
        # Load current policies
        policies = self.load_active_policies()
        
        # Apply emergency overrides
        if self.is_emergency_mode():
            policies = self.apply_emergency_policies(policies)
        
        # Check for temporary grants
        if self.has_temporary_grant(user, resource):
            return True
        
        # Evaluate all policies
        for policy in policies:
            if policy.matches(user, resource, action, context):
                return policy.effect == 'allow'
        
        # Default deny
        return False
```

## Data Protection

### Encryption at Rest

```python
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

class EncryptionManager:
    """Manage encryption for sensitive data"""
    
    def __init__(self, master_key):
        self.master_key = master_key
        self.keys = {}
    
    def generate_data_key(self, key_id):
        """Generate a unique data encryption key"""
        key = Fernet.generate_key()
        f = Fernet(self.master_key)
        encrypted_key = f.encrypt(key)
        
        self.keys[key_id] = {
            'encrypted_key': encrypted_key,
            'created_at': datetime.utcnow()
        }
        
        return key
    
    def encrypt_document(self, document, key_id):
        """Encrypt UNI document"""
        # Get or create data key
        if key_id not in self.keys:
            data_key = self.generate_data_key(key_id)
        else:
            data_key = self.decrypt_data_key(key_id)
        
        f = Fernet(data_key)
        
        # Encrypt sensitive fields
        encrypted = {}
        for field, value in document.items():
            if self.is_sensitive_field(field):
                encrypted[field] = f.encrypt(value.encode()).decode()
            else:
                encrypted[field] = value
        
        return encrypted
    
    def decrypt_document(self, encrypted_doc, key_id):
        """Decrypt UNI document"""
        data_key = self.decrypt_data_key(key_id)
        f = Fernet(data_key)
        
        decrypted = {}
        for field, value in encrypted_doc.items():
            if self.is_sensitive_field(field):
                decrypted[field] = f.decrypt(value.encode()).decode()
            else:
                decrypted[field] = value
        
        return decrypted
```

### Field-Level Encryption

```yaml
# encrypted-document.yaml
version: "1.0"
id: "sensitive-processor"

policy:
  encryption:
    enabled: true
    key_id: "production-key-001"
    fields:
      - "input.ssn"
      - "input.credit_card"
      - "output.phi"
    algorithm: "AES-256-GCM"
  
  masking:
    enabled: true
    rules:
      - field: "input.email"
        type: "partial"
        pattern: "***@domain.com"
      - field: "input.phone"
        type: "regex"
        pattern: "(\\d{3})-\\d{3}-(\\d{4})"
        replacement: "$1-***-$2"
```

## Audit Security

### Tamper-Proof Logging

```python
import hashlib
import hmac
from datetime import datetime

class TamperProofAuditLogger:
    """Immutable audit logging with integrity verification"""
    
    def __init__(self, secret_key):
        self.secret_key = secret_key
        self.chain = []
    
    def log(self, event_type, data, user_id):
        """Create tamper-proof audit entry"""
        
        # Previous hash (genesis if first)
        previous_hash = self.chain[-1]['hash'] if self.chain else '0' * 64
        
        # Create entry
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            'data': data,
            'user_id': user_id,
            'previous_hash': previous_hash,
            'sequence': len(self.chain)
        }
        
        # Calculate hash
        entry_str = json.dumps(entry, sort_keys=True)
        entry['hash'] = hashlib.sha256(entry_str.encode()).hexdigest()
        
        # Add HMAC for integrity
        entry['hmac'] = hmac.new(
            self.secret_key.encode(),
            entry['hash'].encode(),
            hashlib.sha256
        ).hexdigest()
        
        # Store
        self.chain.append(entry)
        self.persist(entry)
        
        return entry['hash']
    
    def verify_integrity(self):
        """Verify entire chain integrity"""
        for i, entry in enumerate(self.chain):
            # Verify sequence
            if entry['sequence'] != i:
                return False, f"Sequence mismatch at index {i}"
            
            # Verify hash
            entry_copy = entry.copy()
            stored_hash = entry_copy.pop('hash')
            entry_copy.pop('hmac')
            calculated_hash = hashlib.sha256(
                json.dumps(entry_copy, sort_keys=True).encode()
            ).hexdigest()
            
            if calculated_hash != stored_hash:
                return False, f"Hash mismatch at index {i}"
            
            # Verify HMAC
            calculated_hmac = hmac.new(
                self.secret_key.encode(),
                stored_hash.encode(),
                hashlib.sha256
            ).hexdigest()
            
            if calculated_hmac != entry['hmac']:
                return False, f"HMAC mismatch at index {i}"
            
            # Verify chain
            if i > 0:
                if entry['previous_hash'] != self.chain[i-1]['hash']:
                    return False, f"Chain broken at index {i}"
        
        return True, "Integrity verified"
```

## API Security

### Rate Limiting

```python
from redis import Redis
import time

class RateLimiter:
    """Distributed rate limiting"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
    
    def is_allowed(self, key, limit, window):
        """Check if request is allowed"""
        current = int(time.time())
        window_start = current - window
        
        pipe = self.redis.pipeline()
        
        # Remove old entries
        pipe.zremrangebyscore(key, 0, window_start)
        
        # Count current entries
        pipe.zcard(key)
        
        # Add current request
        pipe.zadd(key, {str(current): current})
        
        # Set expiry
        pipe.expire(key, window)
        
        results = pipe.execute()
        current_count = results[1]
        
        return current_count <= limit
    
    def get_limit_info(self, key, window):
        """Get current rate limit status"""
        current = int(time.time())
        window_start = current - window
        
        count = self.redis.zcount(key, window_start, current)
        
        return {
            'current': count,
            'reset_time': current + window
        }
```

### Input Validation

```python
from pydantic import BaseModel, validator
import re

class APIRequest(BaseModel):
    """Validated API request"""
    
    prompt: str
    max_tokens: int = 2000
    temperature: float = 0.7
    user_id: str
    
    @validator('prompt')
    def validate_prompt(cls, v):
        # Check length
        if len(v) > 10000:
            raise ValueError('Prompt too long (max 10,000 chars)')
        
        # Check for injection attempts
        dangerous_patterns = [
            r'<script>',
            r'javascript:',
            r'on\\w+=',
            r'\\.\.\\/',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError('Potentially dangerous content detected')
        
        return v
    
    @validator('temperature')
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError('Temperature must be between 0 and 2')
        return v
    
    @validator('user_id')
    def validate_user_id(cls, v):
        if not re.match(r'^[a-zA-Z0-9_-]{1,64}$', v):
            raise ValueError('Invalid user ID format')
        return v
```

## Container Security

### Docker Security

```dockerfile
# Secure Dockerfile
FROM python:3.11-slim

# Create non-root user
RUN groupadd -r uni && useradd -r -g uni uni

# Install security updates
RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
    libexpat1 \
    && rm -rf /var/lib/apt/lists/*

# Copy application
WORKDIR /app
COPY --chown=uni:uni . .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip setuptools

# Remove unnecessary tools
RUN apt-get purge -y curl wget gcc

# Read-only filesystem
RUN chmod -R 555 /app

# Switch to non-root
USER uni

# Drop capabilities
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=3s \
    CMD python -c "import requests; requests.get('http://localhost:8888/health')" || exit 1

EXPOSE 8888

CMD ["python", "-m", "uni.server"]
```

## Secrets Management

### Runtime Secret Injection

```python
import os
from dataclasses import dataclass

@dataclass
class Secrets:
    """Runtime secrets (never hardcoded)"""
    openai_api_key: str
    db_password: str
    jwt_secret: str
    encryption_key: str
    
    @classmethod
    def from_environment(cls):
        """Load secrets from environment"""
        return cls(
            openai_api_key=os.environ['OPENAI_API_KEY'],
            db_password=os.environ['DB_PASSWORD'],
            jwt_secret=os.environ['JWT_SECRET'],
            encryption_key=os.environ['ENCRYPTION_KEY']
        )
    
    @classmethod
    def from_vault(cls, vault_client):
        """Load secrets from Vault"""
        return cls(
            openai_api_key=vault_client.get_secret('openai'),
            db_password=vault_client.get_secret('db'),
            jwt_secret=vault_client.get_secret('jwt'),
            encryption_key=vault_client.get_secret('encryption')
        )

# Usage
secrets = Secrets.from_environment()
```

## Security Headers

```python
from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Security headers middleware
@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    
    # Prevent clickjacking
    response.headers['X-Frame-Options'] = 'DENY'
    
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    
    # XSS protection
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # Content Security Policy
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline';"
    )
    
    # Referrer policy
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    # HSTS (only in production)
    response.headers['Strict-Transport-Security'] = (
        'max-age=31536000; includeSubDomains'
    )
    
    return response

# CORS (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.uni.sh"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Trusted hosts
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["api.uni.sh", "*.uni.sh"]
)
```

## Next Steps

- Learn [Performance at Scale](17-performance-scale.md)
- Review [Testing Strategies](18-testing-strategies.md)
- Study [Debugging and Profiling](19-debugging-profiling.md)

---

*Previous: [Production Deployment](15-production-deployment.md) | Next: [Performance at Scale](17-performance-scale.md)*
