from rest_framework.permissions import BasePermission


class IsActiveStaff(BasePermission):
    message = "Only active staff users can send notices."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_active and request.user.is_staff)
