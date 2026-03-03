# Tutorial 12: Enterprise Features

Implement enterprise-grade security, compliance, and scale.

## Security

### Authentication

```python
from uni.security import AuthManager

# Initialize auth
auth = AuthManager(
    secret_key="your-secret-key",
    algorithm="HS256",
    token_expire_minutes=30
)

# Create token
token = auth.create_token(
    user_id="user123",
    roles=["developer", "admin"]
)

# Verify token
user = auth.verify_token(token)
print(user.roles)  # ["developer", "admin"]
```

### RBAC (Role-Based Access Control)

```python
from uni.security import RBAC

# Define roles
rbac = RBAC()
rbac.add_role("admin", permissions=["*"])
rbac.add_role("developer", permissions=["read", "execute", "create"])
rbac.add_role("viewer", permissions=["read"])

# Check permissions
@rbac.require_permission("execute")
def execute_document(doc_id, user):
    doc = load_uni(doc_id)
    return UNIEngine(doc).execute(data)

# Usage
if rbac.check_permission(user, "execute"):
    result = execute_document("task.uni", user)
```

### API Key Management

```python
from uni.security import APIKeyManager

key_manager = APIKeyManager()

# Create API key
api_key = key_manager.create_key(
    user_id="user123",
    name="Production API",
    permissions=["read", "execute"],
    rate_limit=1000  # requests per hour
)

# Validate key
key_data = key_manager.validate_key(api_key)
if key_data:
    print(f"Rate limit: {key_data.rate_limit}")
else:
    raise AuthenticationError("Invalid API key")
```

## Audit Logging

### Immutable Audit Trail

```python
from uni.audit import AuditLogger
import hashlib

class ImmutableAuditLogger:
    """Tamper-proof audit logging"""
    
    def __init__(self, db):
        self.db = db
        self.previous_hash = "0" * 64  # Genesis hash
    
    def log(self, event_type, data, user_id):
        """Log event with blockchain-style hashing"""
        
        # Create event
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": event_type,
            "data": data,
            "user_id": user_id,
            "previous_hash": self.previous_hash
        }
        
        # Calculate hash
        event_str = json.dumps(event, sort_keys=True)
        event["hash"] = hashlib.sha256(event_str.encode()).hexdigest()
        
        # Store
        self.db.audit_logs.insert_one(event)
        
        # Update chain
        self.previous_hash = event["hash"]
        
        return event["hash"]

# Usage
audit = ImmutableAuditLogger(db)
audit.log("document_executed", {"doc_id": "task1"}, "user123")
```

### Audit Queries

```python
# Query audit trail
def get_audit_trail(doc_id, start_date, end_date):
    return db.audit_logs.find({
        "data.doc_id": doc_id,
        "timestamp": {
            "$gte": start_date,
            "$lte": end_date
        }
    }).sort("timestamp", 1)

# Verify integrity
def verify_integrity():
    """Verify audit chain hasn't been tampered"""
    logs = db.audit_logs.find().sort("timestamp", 1)
    
    previous_hash = "0" * 64
    for log in logs:
        # Remove hash before checking
        stored_hash = log.pop("hash")
        
        # Recalculate
        log_str = json.dumps(log, sort_keys=True)
        calculated_hash = hashlib.sha256(log_str.encode()).hexdigest()
        
        if calculated_hash != stored_hash:
            raise IntegrityError(f"Tampering detected at {log['timestamp']}")
        
        if log["previous_hash"] != previous_hash:
            raise IntegrityError(f"Chain broken at {log['timestamp']}")
        
        previous_hash = stored_hash
    
    return True
```

## Compliance

### SOC 2 Controls

```python
from uni.compliance import SOXControls

class SOXCompliance:
    """SOX compliance controls"""
    
    def __init__(self):
        self.controls = SOXControls()
    
    def validate_transaction(self, transaction, user):
        """Validate financial transaction"""
        
        # Control 1: Segregation of duties
        if transaction["created_by"] == transaction["approved_by"]:
            raise ComplianceError("Creator cannot approve transaction")
        
        # Control 2: Amount limits
        if transaction["amount"] > 10000:
            if not transaction.get("cfo_approval"):
                raise ComplianceError("Large transactions require CFO approval")
        
        # Control 3: Audit trail
        self.controls.log_access(user, transaction)
        
        return True
```

### HIPAA Compliance

```python
from uni.compliance import HIPAAControls

class HIPAAProcessor:
    """HIPAA-compliant document processing"""
    
    def __init__(self):
        self.hipaa = HIPAAControls()
    
    def process_phi(self, data, user):
        """Process Protected Health Information"""
        
        # 1. Access control
        if not self.hipaa.check_access(user, data["patient_id"]):
            raise AuthorizationError("Not authorized to access this PHI")
        
        # 2. Minimum necessary
        data = self.hipaa.minimize_phi(data)
        
        # 3. Audit logging
        self.hipaa.log_phi_access(user, data["patient_id"], "processing")
        
        # 4. Process
        result = engine.execute(data)
        
        # 5. Encrypt result
        result = self.hipaa.encrypt_result(result)
        
        return result
```

### GDPR Compliance

```python
from uni.compliance import GDPRControls

class GDPRManager:
    """GDPR compliance management"""
    
    def __init__(self):
        self.gdpr = GDPRControls()
    
    def handle_data_request(self, user_id, request_type):
        """Handle GDPR data requests"""
        
        if request_type == "access":
            # Right to access
            return self.gdpr.export_user_data(user_id)
        
        elif request_type == "deletion":
            # Right to be forgotten
            self.gdpr.delete_user_data(user_id)
            return {"status": "deleted"}
        
        elif request_type == "portability":
            # Data portability
            return self.gdpr.export_portable_format(user_id)
    
    def check_consent(self, user_id, purpose):
        """Check if user has consented"""
        consent = self.gdpr.get_consent(user_id, purpose)
        
        if not consent or not consent["valid"]:
            raise ConsentError(f"No valid consent for {purpose}")
        
        if consent["expires"] < datetime.utcnow():
            raise ConsentError(f"Consent expired for {purpose}")
        
        return True
```

## Multi-Tenancy

### Tenant Isolation

```python
from uni.tenancy import TenantManager

class MultiTenantEngine:
    """Multi-tenant UNI engine"""
    
    def __init__(self):
        self.tenant_manager = TenantManager()
    
    def execute_for_tenant(self, tenant_id, doc_id, data):
        """Execute document for specific tenant"""
        
        # Get tenant context
        tenant = self.tenant_manager.get_tenant(tenant_id)
        
        # Load tenant-specific document
        doc = load_uni(f"tenants/{tenant_id}/{doc_id}.uni")
        
        # Apply tenant policies
        doc = self.apply_tenant_policies(doc, tenant)
        
        # Execute with tenant context
        engine = UNIEngine(doc, tenant_context=tenant)
        result = engine.execute(data)
        
        # Store in tenant database
        self.store_tenant_result(tenant_id, result)
        
        return result
    
    def apply_tenant_policies(self, doc, tenant):
        """Apply tenant-specific policies"""
        
        # Override policy settings
        doc.policy.safety_level = tenant.safety_level
        doc.policy.privacy = tenant.privacy_level
        
        # Add tenant-specific constraints
        doc.constraints.extend(tenant.custom_constraints)
        
        return doc
```

## High Availability

### Replication

```python
from uni.ha import ReplicatedEngine

class HAEngine:
    """High availability engine"""
    
    def __init__(self, replicas):
        self.replicas = replicas
        self.primary = replicas[0]
        self.secondaries = replicas[1:]
    
    def execute(self, data):
        """Execute with failover"""
        
        # Try primary first
        try:
            return self.primary.execute(data)
        except Exception:
            # Failover to secondary
            for replica in self.secondaries:
                try:
                    return replica.execute(data)
                except Exception:
                    continue
            
            raise Exception("All replicas failed")
    
    def replicate(self, result):
        """Replicate result to secondaries"""
        for replica in self.secondaries:
            replica.sync(result)
```

### Health Checks

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health_check():
    """Health check endpoint"""
    
    checks = {
        "database": check_database(),
        "llm_providers": check_llm_providers(),
        "cache": check_cache(),
        "disk": check_disk_space()
    }
    
    healthy = all(checks.values())
    
    return {
        "status": "healthy" if healthy else "unhealthy",
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat()
    }

def check_database():
    try:
        db.ping()
        return True
    except:
        return False
```

## Scaling

### Horizontal Pod Autoscaling (Kubernetes)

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
  minReplicas: 3
  maxReplicas: 50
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
```

### Database Sharding

```python
class ShardedDatabase:
    """Database sharding for scale"""
    
    def __init__(self, shards):
        self.shards = shards
    
    def get_shard(self, tenant_id):
        """Get shard for tenant"""
        shard_index = hash(tenant_id) % len(self.shards)
        return self.shards[shard_index]
    
    def store_result(self, tenant_id, result):
        """Store result in correct shard"""
        shard = self.get_shard(tenant_id)
        shard.results.insert_one({
            "tenant_id": tenant_id,
            "result": result
        })
```

## Monitoring

### SLIs and SLOs

```python
from dataclasses import dataclass

@dataclass
class SLO:
    name: str
    target: float
    window: str

# Define SLOs
slos = [
    SLO("availability", 0.999, "30d"),      # 99.9% uptime
    SLO("latency_p95", 1.0, "7d"),           # 95% < 1s
    SLO("error_rate", 0.001, "7d"),          # 0.1% errors
    SLO("validation_accuracy", 0.99, "30d")  # 99% validation pass
]

# Track compliance
def check_slo_compliance(slo, metrics):
    """Check if SLO is being met"""
    actual = metrics.get(slo.name)
    return actual >= slo.target
```

### Incident Response

```python
class IncidentManager:
    """Manage incidents"""
    
    def __init__(self):
        self.pagerduty = PagerDutyClient()
        self.slack = SlackClient()
    
    def create_incident(self, severity, title, description):
        """Create incident"""
        
        # Page on-call
        if severity in ["P1", "P2"]:
            self.pagerduty.trigger_incident(
                title=title,
                description=description,
                severity=severity
            )
        
        # Notify Slack
        self.slack.send_alert(f"🚨 {severity}: {title}")
        
        # Create ticket
        ticket = self.create_ticket(title, description)
        
        return ticket
```

## Next Steps

- Learn [Contributing to Core](13-contributing.md)
- Read [Security Best Practices](../SECURITY.md)
- Review [Architecture Guide](../ARCHITECTURE.md)

---

*Previous: [Building Integrations](11-integrations.md) | Next: [Contributing to Core](13-contributing.md)*
