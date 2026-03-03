"""
UNI Enterprise - Multi-Tenancy

Support for multiple tenants/organizations with complete data isolation.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class Tenant:
    """Tenant/Organization entity"""

    id: str
    name: str
    slug: str
    plan: str = "free"  # free, starter, professional, enterprise
    status: str = "active"  # active, suspended, cancelled
    created_at: datetime = field(default_factory=datetime.utcnow)
    settings: Dict[str, Any] = field(default_factory=dict)
    limits: Dict[str, int] = field(default_factory=dict)
    features: List[str] = field(default_factory=list)
    custom_domain: Optional[str] = None
    billing_email: Optional[str] = None

    def __post_init__(self):
        # Set default limits based on plan
        self.limits = self._get_plan_limits()
        self.features = self._get_plan_features()

    def _get_plan_limits(self) -> Dict[str, int]:
        """Get resource limits for plan"""
        limits = {
            "free": {
                "documents": 10,
                "executions_per_day": 100,
                "storage_mb": 100,
                "users": 1,
                "api_keys": 1,
            },
            "starter": {
                "documents": 50,
                "executions_per_day": 1000,
                "storage_mb": 1000,
                "users": 5,
                "api_keys": 5,
            },
            "professional": {
                "documents": 200,
                "executions_per_day": 10000,
                "storage_mb": 10000,
                "users": 20,
                "api_keys": 20,
            },
            "enterprise": {
                "documents": -1,  # Unlimited
                "executions_per_day": -1,
                "storage_mb": -1,
                "users": -1,
                "api_keys": -1,
            },
        }
        return limits.get(self.plan, limits["free"])

    def _get_plan_features(self) -> List[str]:
        """Get features for plan"""
        features = {
            "free": ["basic_validation", "openai_integration"],
            "starter": [
                "basic_validation",
                "openai_integration",
                "anthropic_integration",
                "custom_validators",
                "audit_logs",
            ],
            "professional": [
                "basic_validation",
                "openai_integration",
                "anthropic_integration",
                "custom_validators",
                "audit_logs",
                "rbac",
                "sso",
                "advanced_analytics",
                "priority_support",
            ],
            "enterprise": [
                "basic_validation",
                "openai_integration",
                "anthropic_integration",
                "custom_validators",
                "audit_logs",
                "rbac",
                "sso",
                "advanced_analytics",
                "priority_support",
                "dedicated_infrastructure",
                "sla",
                "custom_contracts",
            ],
        }
        return features.get(self.plan, features["free"])

    def has_feature(self, feature: str) -> bool:
        """Check if tenant has feature"""
        return feature in self.features

    def check_limit(self, resource: str, current_usage: int) -> bool:
        """Check if tenant is within limits"""
        limit = self.limits.get(resource, 0)
        if limit == -1:  # Unlimited
            return True
        return current_usage < limit


class TenantManager:
    """Manage tenants and isolation"""

    def __init__(self, db_connection=None):
        self.db = db_connection
        self.tenants: Dict[str, Tenant] = {}
        self.usage_stats: Dict[str, Dict[str, int]] = {}

    def create_tenant(
        self, name: str, plan: str = "free", billing_email: str = None
    ) -> Tenant:
        """Create new tenant"""
        tenant_id = str(uuid.uuid4())
        slug = self._generate_slug(name)

        tenant = Tenant(
            id=tenant_id, name=name, slug=slug, plan=plan, billing_email=billing_email
        )

        self.tenants[tenant_id] = tenant
        self.usage_stats[tenant_id] = {
            "documents": 0,
            "executions_today": 0,
            "storage_mb": 0,
            "users": 0,
            "api_keys": 0,
        }

        if self.db:
            self._persist_tenant(tenant)

        return tenant

    def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID"""
        return self.tenants.get(tenant_id)

    def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug"""
        for tenant in self.tenants.values():
            if tenant.slug == slug:
                return tenant
        return None

    def update_tenant_plan(self, tenant_id: str, new_plan: str) -> bool:
        """Update tenant plan"""
        tenant = self.tenants.get(tenant_id)
        if not tenant:
            return False

        tenant.plan = new_plan
        tenant.limits = tenant._get_plan_limits()
        tenant.features = tenant._get_plan_features()

        if self.db:
            self._update_tenant(tenant)

        return True

    def check_and_increment_usage(
        self, tenant_id: str, resource: str, amount: int = 1
    ) -> bool:
        """Check limits and increment usage"""
        tenant = self.tenants.get(tenant_id)
        if not tenant:
            return False

        current = self.usage_stats[tenant_id].get(resource, 0)

        if not tenant.check_limit(resource, current + amount):
            return False

        self.usage_stats[tenant_id][resource] = current + amount
        return True

    def get_usage(self, tenant_id: str) -> Dict[str, Any]:
        """Get current usage for tenant"""
        tenant = self.tenants.get(tenant_id)
        if not tenant:
            return {}

        usage = self.usage_stats.get(tenant_id, {})

        return {
            "tenant_id": tenant_id,
            "plan": tenant.plan,
            "usage": usage,
            "limits": tenant.limits,
            "percentage": {
                k: (v / tenant.limits[k] * 100 if tenant.limits[k] > 0 else 0)
                for k, v in usage.items()
            },
        }

    def reset_daily_usage(self):
        """Reset daily usage counters"""
        for tenant_id in self.usage_stats:
            self.usage_stats[tenant_id]["executions_today"] = 0

    def _generate_slug(self, name: str) -> str:
        """Generate URL-friendly slug"""
        import re

        slug = re.sub(r"[^\w\s-]", "", name.lower())
        slug = re.sub(r"[-\s]+", "-", slug)
        return slug[:50]

    def _persist_tenant(self, tenant: Tenant):
        """Persist tenant to database"""
        pass

    def _update_tenant(self, tenant: Tenant):
        """Update tenant in database"""
        pass


class TenantIsolation:
    """Enforce tenant data isolation"""

    def __init__(self, tenant_manager: TenantManager):
        self.tenant_manager = tenant_manager

    def get_tenant_context(self, tenant_id: str) -> Dict[str, Any]:
        """Get context for tenant operations"""
        tenant = self.tenant_manager.get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant {tenant_id} not found")

        return {
            "tenant_id": tenant_id,
            "tenant_slug": tenant.slug,
            "plan": tenant.plan,
            "features": tenant.features,
            "limits": tenant.limits,
        }

    def enforce_isolation(self, query_filters: Dict, tenant_id: str) -> Dict:
        """Add tenant isolation to query filters"""
        filters = query_filters.copy()
        filters["tenant_id"] = tenant_id
        return filters

    def check_resource_access(
        self, resource_tenant_id: str, requesting_tenant_id: str
    ) -> bool:
        """Check if requesting tenant can access resource"""
        return resource_tenant_id == requesting_tenant_id


# Context manager for tenant-scoped operations
from contextvars import ContextVar
from contextlib import contextmanager

current_tenant: ContextVar[str] = ContextVar("current_tenant", default=None)


@contextmanager
def tenant_scope(tenant_id: str):
    """Context manager for tenant-scoped operations"""
    token = current_tenant.set(tenant_id)
    try:
        yield tenant_id
    finally:
        current_tenant.reset(token)


def get_current_tenant_id() -> Optional[str]:
    """Get current tenant ID from context"""
    return current_tenant.get()
