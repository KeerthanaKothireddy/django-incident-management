from rest_framework.permissions import BasePermission
from .models import User

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "ADMIN"

class IsSupportEngineer(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "SUPPORT_ENGINEER"

class IsSupportEngineerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ["ADMIN","SUPPORT_ENGINEER"]

class CanAccessIncident(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, incident):
        if request.user.role in ["ADMIN","SUPPORT_ENGINEER"]:
            return True
        elif request.user.role in ["EMPLOYEE"]:
            return incident.created_by.id == request.user.id
        else:
            return False