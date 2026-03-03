"""
UNI Enterprise - Audit Logger

Immutable audit logging with tamper detection for compliance (SOC 2, HIPAA, GDPR).
"""

import hashlib
import hmac
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import uuid


class AuditEventType(Enum):
    """Types of audit events"""

    # Authentication events
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILURE = "auth.login.failure"
    LOGOUT = "auth.logout"
    PASSWORD_CHANGE = "auth.password_change"
    MFA_ENABLED = "auth.mfa.enabled"
    MFA_DISABLED = "auth.mfa.disabled"

    # Authorization events
    PERMISSION_DENIED = "authz.permission_denied"
    ROLE_ASSIGNED = "authz.role.assigned"
    ROLE_REVOKED = "authz.role.revoked"

    # Document events
    DOCUMENT_CREATED = "document.created"
    DOCUMENT_READ = "document.read"
    DOCUMENT_UPDATED = "document.updated"
    DOCUMENT_DELETED = "document.deleted"
    DOCUMENT_EXECUTED = "document.executed"

    # API key events
    API_KEY_CREATED = "api_key.created"
    API_KEY_REVOKED = "api_key.revoked"
    API_KEY_USED = "api_key.used"

    # User management
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DEACTIVATED = "user.deactivated"

    # System events
    CONFIG_CHANGED = "system.config_changed"
    BACKUP_CREATED = "system.backup_created"
    RESTORE_COMPLETED = "system.restore_completed"

    # Data access
    DATA_EXPORTED = "data.exported"
    DATA_DELETED = "data.deleted"  # GDPR right to be forgotten
    DATA_ACCESSED = "data.accessed"


class SensitivityLevel(Enum):
    """Data sensitivity levels"""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass
class AuditEvent:
    """Audit event record"""

    id: str
    timestamp: datetime
    event_type: AuditEventType
    user_id: str
    tenant_id: str
    resource_type: str
    resource_id: str
    action: str
    status: str  # success, failure
    details: Dict[str, Any]
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    correlation_id: Optional[str] = None
    sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL

    # Integrity fields
    previous_hash: str = "0" * 64
    event_hash: str = ""
    hmac: str = ""
    chain_verified: bool = True


class TamperProofAuditLogger:
    """Immutable audit logger with blockchain-style integrity"""

    def __init__(self, secret_key: str, storage_backend=None):
        self.secret_key = secret_key
        self.storage = storage_backend or InMemoryStorage()
        self.last_hash = "0" * 64

    def log(
        self,
        event_type: AuditEventType,
        user_id: str,
        tenant_id: str,
        resource_type: str,
        resource_id: str,
        action: str,
        status: str,
        details: Dict[str, Any],
        ip_address: str = None,
        user_agent: str = None,
        session_id: str = None,
        correlation_id: str = None,
        sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL,
    ) -> AuditEvent:
        """Create and log an audit event"""

        # Create event
        event = AuditEvent(
            id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            event_type=event_type,
            user_id=user_id,
            tenant_id=tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            status=status,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            correlation_id=correlation_id,
            sensitivity=sensitivity,
            previous_hash=self.last_hash,
        )

        # Calculate integrity hash
        event.event_hash = self._calculate_hash(event)
        event.hmac = self._calculate_hmac(event.event_hash)

        # Store event
        self.storage.store(event)

        # Update chain
        self.last_hash = event.event_hash

        return event

    def _calculate_hash(self, event: AuditEvent) -> str:
        """Calculate hash of event data"""
        # Create copy without integrity fields
        data = {
            "id": event.id,
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type.value,
            "user_id": event.user_id,
            "tenant_id": event.tenant_id,
            "resource_type": event.resource_type,
            "resource_id": event.resource_id,
            "action": event.action,
            "status": event.status,
            "details": event.details,
            "ip_address": event.ip_address,
            "user_agent": event.user_agent,
            "session_id": event.session_id,
            "correlation_id": event.correlation_id,
            "sensitivity": event.sensitivity.value,
            "previous_hash": event.previous_hash,
        }

        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()

    def _calculate_hmac(self, event_hash: str) -> str:
        """Calculate HMAC for integrity verification"""
        return hmac.new(
            self.secret_key.encode(), event_hash.encode(), hashlib.sha256
        ).hexdigest()

    def verify_integrity(self) -> tuple[bool, List[str]]:
        """Verify integrity of entire audit chain"""
        events = self.storage.get_all()
        errors = []

        if not events:
            return True, []

        previous_hash = "0" * 64

        for i, event in enumerate(events):
            # Verify event hash
            calculated_hash = self._calculate_hash(event)
            if calculated_hash != event.event_hash:
                errors.append(f"Event {i}: Hash mismatch")
                continue

            # Verify HMAC
            calculated_hmac = self._calculate_hmac(event.event_hash)
            if calculated_hmac != event.hmac:
                errors.append(f"Event {i}: HMAC mismatch")
                continue

            # Verify chain
            if event.previous_hash != previous_hash:
                errors.append(f"Event {i}: Chain broken")
                continue

            previous_hash = event.event_hash

        return len(errors) == 0, errors

    def query(
        self,
        tenant_id: str = None,
        user_id: str = None,
        event_type: AuditEventType = None,
        resource_type: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        """Query audit events"""
        return self.storage.query(
            tenant_id=tenant_id,
            user_id=user_id,
            event_type=event_type,
            resource_type=resource_type,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

    def export_for_compliance(
        self,
        tenant_id: str,
        start_time: datetime,
        end_time: datetime,
        format: str = "json",
    ) -> str:
        """Export audit logs for compliance purposes"""
        events = self.query(
            tenant_id=tenant_id, start_time=start_time, end_time=end_time, limit=10000
        )

        if format == "json":
            return json.dumps([self._event_to_dict(e) for e in events], indent=2)
        elif format == "csv":
            return self._to_csv(events)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _event_to_dict(self, event: AuditEvent) -> Dict[str, Any]:
        """Convert event to dictionary"""
        return {
            "id": event.id,
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type.value,
            "user_id": event.user_id,
            "tenant_id": event.tenant_id,
            "resource_type": event.resource_type,
            "resource_id": event.resource_id,
            "action": event.action,
            "status": event.status,
            "details": event.details,
            "ip_address": event.ip_address,
            "correlation_id": event.correlation_id,
            "hash": event.event_hash,
        }

    def _to_csv(self, events: List[AuditEvent]) -> str:
        """Convert events to CSV"""
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow(
            [
                "id",
                "timestamp",
                "event_type",
                "user_id",
                "tenant_id",
                "resource_type",
                "resource_id",
                "action",
                "status",
            ]
        )

        # Data
        for event in events:
            writer.writerow(
                [
                    event.id,
                    event.timestamp.isoformat(),
                    event.event_type.value,
                    event.user_id,
                    event.tenant_id,
                    event.resource_type,
                    event.resource_id,
                    event.action,
                    event.status,
                ]
            )

        return output.getvalue()


class InMemoryStorage:
    """In-memory storage for audit events (use database in production)"""

    def __init__(self):
        self.events: List[AuditEvent] = []

    def store(self, event: AuditEvent):
        """Store event"""
        self.events.append(event)

    def get_all(self) -> List[AuditEvent]:
        """Get all events"""
        return sorted(self.events, key=lambda e: e.timestamp)

    def query(
        self,
        tenant_id: str = None,
        user_id: str = None,
        event_type: AuditEventType = None,
        resource_type: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        """Query events with filters"""
        results = self.events

        if tenant_id:
            results = [e for e in results if e.tenant_id == tenant_id]

        if user_id:
            results = [e for e in results if e.user_id == user_id]

        if event_type:
            results = [e for e in results if e.event_type == event_type]

        if resource_type:
            results = [e for e in results if e.resource_type == resource_type]

        if start_time:
            results = [e for e in results if e.timestamp >= start_time]

        if end_time:
            results = [e for e in results if e.timestamp <= end_time]

        # Sort by timestamp and limit
        results = sorted(results, key=lambda e: e.timestamp, reverse=True)
        return results[:limit]


class DatabaseStorage:
    """Database storage for audit events (production use)"""

    def __init__(self, db_connection):
        self.db = db_connection

    def store(self, event: AuditEvent):
        """Store event in database"""
        # Implementation depends on your database
        # Example for SQLAlchemy:
        # self.db.add(AuditEventModel(**asdict(event)))
        # self.db.commit()
        pass

    def get_all(self) -> List[AuditEvent]:
        """Get all events from database"""
        pass

    def query(self, **filters) -> List[AuditEvent]:
        """Query events from database"""
        pass


# Convenience functions for common audit events
class AuditHelper:
    """Helper class for common audit operations"""

    def __init__(self, logger: TamperProofAuditLogger):
        self.logger = logger

    def log_login(
        self, user_id: str, tenant_id: str, success: bool, ip_address: str = None
    ):
        """Log login attempt"""
        self.logger.log(
            event_type=AuditEventType.LOGIN_SUCCESS
            if success
            else AuditEventType.LOGIN_FAILURE,
            user_id=user_id,
            tenant_id=tenant_id,
            resource_type="auth",
            resource_id=user_id,
            action="login",
            status="success" if success else "failure",
            details={},
            ip_address=ip_address,
        )

    def log_document_access(
        self,
        user_id: str,
        tenant_id: str,
        document_id: str,
        action: str,
        ip_address: str = None,
    ):
        """Log document access"""
        event_type_map = {
            "create": AuditEventType.DOCUMENT_CREATED,
            "read": AuditEventType.DOCUMENT_READ,
            "update": AuditEventType.DOCUMENT_UPDATED,
            "delete": AuditEventType.DOCUMENT_DELETED,
            "execute": AuditEventType.DOCUMENT_EXECUTED,
        }

        self.logger.log(
            event_type=event_type_map.get(action, AuditEventType.DOCUMENT_READ),
            user_id=user_id,
            tenant_id=tenant_id,
            resource_type="document",
            resource_id=document_id,
            action=action,
            status="success",
            details={},
            ip_address=ip_address,
        )

    def log_permission_denied(
        self,
        user_id: str,
        tenant_id: str,
        permission: str,
        resource: str,
        ip_address: str = None,
    ):
        """Log permission denial"""
        self.logger.log(
            event_type=AuditEventType.PERMISSION_DENIED,
            user_id=user_id,
            tenant_id=tenant_id,
            resource_type="authz",
            resource_id=resource,
            action="access_denied",
            status="failure",
            details={"permission": permission},
            ip_address=ip_address,
            sensitivity=SensitivityLevel.RESTRICTED,
        )
