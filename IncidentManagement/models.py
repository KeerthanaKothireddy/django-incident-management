from django.db import models
from django.contrib.auth.models import AbstractUser
from config import settings


class Team(models.Model):
    name = models.CharField(max_length=100,unique=True)
    description = models.CharField(max_length=255)
    created_at= models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "EMPLOYEE","Employee"
        SUPPORT_ENGINEER = "SUPPORT_ENGINEER", "Support Engineer"
        MANAGER = "MANAGER","Manager"
        ADMIN = "ADMIN","Admin"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=30,choices=Role.choices,default=Role.EMPLOYEE)
    team = models.ForeignKey(Team,on_delete=models.SET_NULL,null=True,blank=True,related_name="users")

class Incident(models.Model):
    class Priority(models.TextChoices):
        LOW = "LOW","Low"
        MEDIUM = "MEDIUM","Medium"
        HIGH = "HIGH","High"
        CRITICAL = "CRITICAL","Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN","Open"
        ASSIGNED = "ASSIGNED", "Assigned"
        IN_PROGRESS = "IN_PROGRESS","In Progress"
        ON_HOLD = "ON_HOLD","On Hold"
        RESOLVED = "RESOLVED","Resolved"
        CLOSED = "CLOSED","Closed"

    ticket_number = models.CharField(max_length=20,unique=True)
    title = models.CharField(max_length=200)
    description= models.TextField()
    priority = models.CharField(max_length=20,choices=Priority.choices,default=Priority.MEDIUM)
    status = models.CharField(max_length=30,choices=Status.choices,default=Status.OPEN)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="created_incidents")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="assigned_incidents")
    assigned_team = models.ForeignKey(Team,on_delete=models.SET_NULL,null=True,blank=True,related_name="Incidents")
    sla_due_at = models.DateTimeField(null=True,blank=True)
    resolved_at = models.DateTimeField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ticket_number} - {self.title}"

class Comment(models.Model):
    class Type(models.TextChoices):
        PUBLIC = "PUBLIC","Public"
        INTERNAL = "INTERNAL","Internal"

    incident = models.ForeignKey(Incident,on_delete=models.CASCADE,related_name="comments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="incident_comments")
    message = models.TextField()
    comment_type = models.CharField(max_length=20,choices=Type.choices,default=Type.PUBLIC)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.incident.ticket_number} - {self.comment_type}"

class AuditLog(models.Model):
    incident = models.ForeignKey(Incident,on_delete=models.CASCADE,related_name="audit_logs")
    action = models.CharField(max_length=50)
    old_value = models.CharField(max_length=255,null=True,blank=True)
    new_value = models.CharField(max_length=255,null=True,blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="incident_audit_actions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.incident.ticket_number} - {self.action}"

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="notifications")
    message = models.CharField(max_length=500)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} : {self.message[:40]}"