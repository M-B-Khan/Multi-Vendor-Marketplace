# users/permissions.py

from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """
    Custom permission that only allows access to users whose
    role field is 'admin'. Note: this checks OUR custom `role`
    field, not Django's built-in `is_staff` or `is_superuser`.
    """
    message = 'Only admin users are allowed to perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'admin'
        )