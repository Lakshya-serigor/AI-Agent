"""
Unit Tests for RBAC Permissions System

Tests the permission checking logic for thread access control.
"""

import pytest
from uuid import uuid4

from app.core.permissions import (
    Permission,
    ThreadRole,
    PermissionChecker,
    ROLE_PERMISSIONS,
    check_permission
)


class TestRolePermissions:
    """Test role-based permission definitions"""
    
    def test_owner_has_all_permissions(self):
        """Owner role should have all permissions"""
        owner_perms = ROLE_PERMISSIONS[ThreadRole.OWNER]
        all_perms = set(Permission)
        
        assert owner_perms == all_perms, "Owner should have all permissions"
    
    def test_admin_cannot_delete_thread(self):
        """Admin should not be able to delete thread"""
        admin_perms = ROLE_PERMISSIONS[ThreadRole.ADMIN]
        
        assert Permission.THREAD_DELETE not in admin_perms
        assert Permission.THREAD_UPDATE in admin_perms
    
    def test_member_basic_permissions(self):
        """Member should have basic read/write permissions"""
        member_perms = ROLE_PERMISSIONS[ThreadRole.MEMBER]
        
        assert Permission.THREAD_VIEW in member_perms
        assert Permission.MESSAGE_CREATE in member_perms
        assert Permission.MESSAGE_READ in member_perms
        assert Permission.THREAD_UPDATE not in member_perms
    
    def test_viewer_read_only(self):
        """Viewer should only have read permissions"""
        viewer_perms = ROLE_PERMISSIONS[ThreadRole.VIEWER]
        
        assert Permission.THREAD_VIEW in viewer_perms
        assert Permission.MESSAGE_READ in viewer_perms
        assert Permission.MESSAGE_CREATE not in viewer_perms
        assert Permission.AGENT_INVOKE not in viewer_perms


class TestPermissionChecker:
    """Test PermissionChecker class"""
    
    def test_owner_permission_check(self):
        """Owner should pass all permission checks"""
        checker = PermissionChecker(ThreadRole.OWNER)
        
        assert checker.has_permission(Permission.THREAD_DELETE) is True
        assert checker.has_permission(Permission.MEMBER_MANAGE) is True
        assert checker.has_permission(Permission.SETTINGS_MANAGE) is True
    
    def test_viewer_permission_check(self):
        """Viewer should fail write permission checks"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        
        assert checker.has_permission(Permission.THREAD_VIEW) is True
        assert checker.has_permission(Permission.MESSAGE_CREATE) is False
        assert checker.has_permission(Permission.AGENT_INVOKE) is False
    
    def test_multiple_permissions_all(self):
        """Test checking multiple permissions (all required)"""
        checker = PermissionChecker(ThreadRole.MEMBER)
        
        # Member has both
        result = checker.has_all_permissions([
            Permission.MESSAGE_CREATE,
            Permission.MESSAGE_READ
        ])
        assert result is True
        
        # Member doesn't have THREAD_DELETE
        result = checker.has_all_permissions([
            Permission.MESSAGE_CREATE,
            Permission.THREAD_DELETE
        ])
        assert result is False
    
    def test_multiple_permissions_any(self):
        """Test checking multiple permissions (any required)"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        
        # Viewer has MESSAGE_READ
        result = checker.has_any_permission([
            Permission.MESSAGE_CREATE,
            Permission.MESSAGE_READ
        ])
        assert result is True
        
        # Viewer has neither
        result = checker.has_any_permission([
            Permission.MESSAGE_CREATE,
            Permission.THREAD_DELETE
        ])
        assert result is False


class TestCheckPermissionFunction:
    """Test the check_permission utility function"""
    
    def test_check_permission_success(self):
        """check_permission should return True for allowed actions"""
        assert check_permission(ThreadRole.OWNER, Permission.THREAD_DELETE) is True
        assert check_permission(ThreadRole.MEMBER, Permission.MESSAGE_CREATE) is True
    
    def test_check_permission_failure(self):
        """check_permission should return False for denied actions"""
        assert check_permission(ThreadRole.VIEWER, Permission.MESSAGE_CREATE) is False
        assert check_permission(ThreadRole.MEMBER, Permission.MEMBER_MANAGE) is False
    
    def test_check_permission_with_string_role(self):
        """check_permission should handle string role names"""
        # This tests if the function can convert string to enum
        assert check_permission("owner", Permission.THREAD_DELETE) is True


class TestAgentPermissions:
    """Test agent-specific permissions"""
    
    def test_member_can_invoke_agent(self):
        """Members should be able to invoke agents"""
        checker = PermissionChecker(ThreadRole.MEMBER)
        assert checker.has_permission(Permission.AGENT_INVOKE) is True
    
    def test_viewer_cannot_invoke_agent(self):
        """Viewers should not be able to invoke agents"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        assert checker.has_permission(Permission.AGENT_INVOKE) is False
    
    def test_admin_can_configure_agents(self):
        """Admins should be able to configure agent settings"""
        checker = PermissionChecker(ThreadRole.ADMIN)
        # Assuming SETTINGS_MANAGE covers agent configuration
        assert checker.has_permission(Permission.SETTINGS_MANAGE) is True


class TestArtifactPermissions:
    """Test artifact-related permissions"""
    
    def test_member_can_create_artifacts(self):
        """Members should be able to create artifacts"""
        checker = PermissionChecker(ThreadRole.MEMBER)
        assert checker.has_permission(Permission.ARTIFACT_CREATE) is True
    
    def test_viewer_can_read_artifacts(self):
        """Viewers should be able to read artifacts"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        assert checker.has_permission(Permission.ARTIFACT_READ) is True
    
    def test_viewer_cannot_delete_artifacts(self):
        """Viewers should not be able to delete artifacts"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        assert checker.has_permission(Permission.ARTIFACT_DELETE) is False
