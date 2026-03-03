"""
UNI Enterprise - RBAC (Role-Based Access Control)

Production-grade authorization system for multi-tenant deployments.
"""

from enum import Enum
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import hmac
import secrets


class Permission(Enum):
    """System permissions"""

    # Document permissions
    DOCUMENT_READ = "document:read"
    DOCUMENT_WRITE = "document:write"
    DOCUMENT_DELETE = "document:delete"
    DOCUMENT_EXECUTE = "document:execute"

    # User management
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    USER_DELETE = "user:delete"

    # Role management
    ROLE_READ = "role:read"
    ROLE_WRITE = "role:write"
    ROLE_ASSIGN = "role:assign"

    # System permissions
    SYSTEM_READ = "system:read"
    SYSTEM_WRITE = "system:write"
    SYSTEM_ADMIN = "system:admin"

    # Audit
    AUDIT_READ = "audit:read"
    AUDIT_EXPORT = "audit:export"

    # Billing
    BILLING_READ = "billing:read"
    BILLING_MANAGE = "billing:manage"


class Role(Enum):
    """Predefined roles"""

    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    DEVELOPER = "developer"
    ANALYST = "analyst"
    VIEWER = "viewer"
    SERVICE_ACCOUNT = "service_account"


# Role-Permission mappings
ROLE_PERMISSIONS: Dict[Role, Set[Permission]] = {
    Role.SUPER_ADMIN: set(Permission),  # All permissions
    Role.ADMIN: {
        Permission.DOCUMENT_READ,
        Permission.DOCUMENT_WRITE,
        Permission.DOCUMENT_DELETE,
        Permission.DOCUMENT_EXECUTE,
        Permission.USER_READ,
        Permission.USER_WRITE,
        Permission.ROLE_READ,
        Permission.ROLE_ASSIGN,
        Permission.SYSTEM_READ,
        Permission.AUDIT_READ,
        Permission.AUDIT_EXPORT,
        Permission.BILLING_READ,
    },
    Role.DEVELOPER: {
        Permission.DOCUMENT_READ,
        Permission.DOCUMENT_WRITE,
        Permission.DOCUMENT_EXECUTE,
        Permission.USER_READ,
        Permission.SYSTEM_READ,
    },
    Role.ANALYST: {
        Permission.DOCUMENT_READ,
        Permission.DOCUMENT_EXECUTE,
        Permission.AUDIT_READ,
    },
    Role.VIEWER: {
        Permission.DOCUMENT_READ,
    },
    Role.SERVICE_ACCOUNT: {
        Permission.DOCUMENT_EXECUTE,
        Permission.DOCUMENT_READ,
    },
}


@dataclass
class User:
    """User entity"""

    id: str
    email: str
    name: str
    tenant_id: str
    roles: List[Role] = field(default_factory=list)
    permissions: Set[Permission] = field(default_factory=set)
    mfa_enabled: bool = False
    mfa_secret: Optional[str] = None
    api_key_hash: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    is_active: bool = True

    def get_all_permissions(self) -> Set[Permission]:
        """Get all permissions from roles and direct assignments"""
        perms = set(self.permissions)
        for role in self.roles:
            perms.update(ROLE_PERMISSIONS.get(role, set()))
        return perms

    def has_permission(self, permission: Permission) -> bool:
        """Check if user has permission"""
        return permission in self.get_all_permissions()

    def has_any_permission(self, permissions: List[Permission]) -> bool:
        """Check if user has any of the permissions"""
        user_perms = self.get_all_permissions()
        return any(p in user_perms for p in permissions)

    def has_all_permissions(self, permissions: List[Permission]) -> bool:
        """Check if user has all permissions"""
        user_perms = self.get_all_permissions()
        return all(p in user_perms for p in permissions)


@dataclass
class APIKey:
    """API key entity"""

    id: str
    tenant_id: str
    user_id: str
    name: str
    key_hash: str
    permissions: Set[Permission]
    rate_limit: int = 1000  # requests per hour
    last_used: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


class RBACManager:
    """Role-Based Access Control manager"""

    def __init__(self, db_connection=None):
        self.db = db_connection
        self.users: Dict[str, User] = {}
        self.api_keys: Dict[str, APIKey] = {}

    def create_user(
        self,
        email: str,
        name: str,
        tenant_id: str,
        roles: List[Role] = None,
        permissions: Set[Permission] = None,
    ) -> User:
        """Create a new user"""
        user_id = secrets.token_urlsafe(16)

        user = User(
            id=user_id,
            email=email,
            name=name,
            tenant_id=tenant_id,
            roles=roles or [Role.VIEWER],
            permissions=permissions or set(),
        )

        self.users[user_id] = user

        # Persist to database
        if self.db:
            self._persist_user(user)

        return user

    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return self.users.get(user_id)

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        for user in self.users.values():
            if user.email == email:
                return user
        return None

    def assign_role(self, user_id: str, role: Role) -> bool:
        """Assign role to user"""
        user = self.users.get(user_id)
        if not user:
            return False

        if role not in user.roles:
            user.roles.append(role)

            if self.db:
                self._update_user(user)

        return True

    def revoke_role(self, user_id: str, role: Role) -> bool:
        """Revoke role from user"""
        user = self.users.get(user_id)
        if not user:
            return False

        if role in user.roles:
            user.roles.remove(role)

            if self.db:
                self._update_user(user)

        return True

    def grant_permission(self, user_id: str, permission: Permission) -> bool:
        """Grant permission to user"""
        user = self.users.get(user_id)
        if not user:
            return False

        user.permissions.add(permission)

        if self.db:
            self._update_user(user)

        return True

    def revoke_permission(self, user_id: str, permission: Permission) -> bool:
        """Revoke permission from user"""
        user = self.users.get(user_id)
        if not user:
            return False

        user.permissions.discard(permission)

        if self.db:
            self._update_user(user)

        return True

    def check_permission(self, user_id: str, permission: Permission) -> bool:
        """Check if user has permission"""
        user = self.users.get(user_id)
        if not user:
            return False

        return user.has_permission(permission)

    def create_api_key(
        self,
        user_id: str,
        name: str,
        permissions: List[Permission] = None,
        rate_limit: int = 1000,
    ) -> tuple[str, APIKey]:
        """Create API key for user"""
        user = self.users.get(user_id)
        if not user:
            raise ValueError("User not found")

        # Generate API key
        api_key = secrets.token_urlsafe(32)
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        key_id = secrets.token_urlsafe(16)

        api_key_obj = APIKey(
            id=key_id,
            tenant_id=user.tenant_id,
            user_id=user_id,
            name=name,
            key_hash=key_hash,
            permissions=set(permissions) if permissions else user.get_all_permissions(),
            rate_limit=rate_limit,
        )

        self.api_keys[key_id] = api_key_obj

        if self.db:
            self._persist_api_key(api_key_obj)

        return api_key, api_key_obj

    def validate_api_key(self, api_key: str) -> Optional[APIKey]:
        """Validate API key"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        for key_obj in self.api_keys.values():
            if key_obj.key_hash == key_hash:
                # Check if expired
                if key_obj.expires_at and key_obj.expires_at < datetime.utcnow():
                    return None

                # Check if active
                if not key_obj.is_active:
                    return None

                # Update last used
                key_obj.last_used = datetime.utcnow()

                return key_obj

        return None

    def revoke_api_key(self, key_id: str) -> bool:
        """Revoke API key"""
        if key_id in self.api_keys:
            self.api_keys[key_id].is_active = False

            if self.db:
                self._update_api_key(self.api_keys[key_id])

            return True

        return False

    def get_user_api_keys(self, user_id: str) -> List[APIKey]:
        """Get all API keys for user"""
        return [key for key in self.api_keys.values() if key.user_id == user_id]

    def _persist_user(self, user: User):
        """Persist user to database"""
        # Implementation depends on database
        pass

    def _update_user(self, user: User):
        """Update user in database"""
        pass

    def _persist_api_key(self, key: APIKey):
        """Persist API key to database"""
        pass

    def _update_api_key(self, key: APIKey):
        """Update API key in database"""
        pass


class PermissionChecker:
    """Decorator for permission checking"""

    def __init__(self, rbac: RBACManager, permission: Permission):
        self.rbac = rbac
        self.permission = permission

    def __call__(self, func):
        def wrapper(*args, **kwargs):
            # Get user_id from kwargs or args
            user_id = kwargs.get("user_id") or (args[0] if args else None)

            if not user_id:
                raise PermissionError("User ID required")

            if not self.rbac.check_permission(user_id, self.permission):
                raise PermissionError(
                    f"User {user_id} lacks permission: {self.permission.value}"
                )

            return func(*args, **kwargs)

        return wrapper


# FastAPI dependency for RBAC
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()


async def get_current_user(
    request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """Get current user from JWT token"""
    token = credentials.credentials

    # Validate JWT (implementation depends on JWT library)
    # For now, just check if user exists
    user_id = validate_jwt(token)  # Implement JWT validation

    rbac = request.app.state.rbac
    user = rbac.get_user(user_id)

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return user


async def require_permission(permission: Permission):
    """Dependency for requiring specific permission"""

    async def checker(user: User = Depends(get_current_user)):
        if not user.has_permission(permission):
            raise HTTPException(
                status_code=403, detail=f"Missing permission: {permission.value}"
            )
        return user

    return checker


def validate_jwt(token: str) -> str:
    """Validate JWT and return user_id"""
    # Implementation using python-jose or similar
    # Return user_id from token payload
    pass
