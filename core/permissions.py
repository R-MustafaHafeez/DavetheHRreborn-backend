from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Object is owned by the requesting user."""
    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


class IsAdminRole(BasePermission):
    """User has admin role."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsAdminOrRecruiter(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('admin', 'recruiter')
