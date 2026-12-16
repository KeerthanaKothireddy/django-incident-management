from django.db import transaction
from .models import Incident,AuditLog,Notification
from datetime import timedelta
from django.utils import timezone
from rest_framework.exceptions import ValidationError

SLA_HOURS = {
    Incident.Priority.CRITICAL:2,
    Incident.Priority.HIGH:4,
    Incident.Priority.MEDIUM:8,
    Incident.Priority.LOW:24,
}

ALLOWED_STATUS_TRANSITIONS = {
    Incident.Status.OPEN:[],
    Incident.Status.ASSIGNED:[Incident.Status.IN_PROGRESS,],
    Incident.Status.IN_PROGRESS:[Incident.Status.ON_HOLD,Incident.Status.RESOLVED,],
    Incident.Status.ON_HOLD:[Incident.Status.IN_PROGRESS,],
    Incident.Status.RESOLVED:[Incident.Status.CLOSED,],
    Incident.Status.CLOSED:[],
}


@transaction.atomic
def create_incident(validated_data,user):
    priority = validated_data.get("priority",Incident.Priority.MEDIUM)
    sla_due_at = timezone.now() + timedelta(hours=SLA_HOURS[priority])
    incident = Incident.objects.create(
        ticket_number = "TEMP",
        created_by = user,
        status = Incident.Status.OPEN,
        sla_due_at = sla_due_at,
        **validated_data
    )
    incident.ticket_number = f"INC{incident.id:06d}"
    incident.save(update_fields=["ticket_number"])

    AuditLog.objects.create(
        incident = incident,
        action = "INCIDENT_CREATED",
        old_value=None,
        new_value=Incident.Status.OPEN,
        changed_by=user
    )
    return incident


@transaction.atomic
def assign_incident(incident,team,engineer,changed_by):
    if incident.status != Incident.Status.OPEN:
        raise ValidationError("Only open incidents can be assigned")

    if engineer.team_id != team.id:
        raise ValidationError("Engineer does not belong to the team")

    old_assigned_to = incident.assigned_to_id
    incident.assigned_team = team
    incident.assigned_to = engineer
    incident.status = Incident.Status.ASSIGNED
    
    incident.save(
        update_fields=[
            "assigned_team",
            "assigned_to",
            "status",
            "updated_at",
        ]
    )
    
    AuditLog.objects.create(
        incident = incident,
        action = "ASSIGNMENT CHANGED",
        old_value = (str(old_assigned_to) if old_assigned_to else None),
        new_value = str(engineer.id),
        changed_by = changed_by
    )
    
    Notification.objects.create(
        user=engineer,
        message= f"{incident.ticket_number} has been assigned to you"
    )
    
    return incident


@transaction.atomic
def update_status(new_status,incident,changed_by):
    current_status = incident.status
    allowed_statuses= ALLOWED_STATUS_TRANSITIONS.get(current_status,[])
    
    if new_status not in allowed_statuses:
        raise ValidationError(f"Cannot change status from {current_status} to {new_status}.")
    
    incident.status = new_status
    update_fields = ["status","updated_at"]
    if new_status == Incident.Status.RESOLVED:
        incident.resolved_at = timezone.now()
        update_fields.append("resolved_at")
    
    incident.save(update_fields=update_fields)
    AuditLog.objects.create(
        incident=incident,
        action = "STATUS CHANGED",
        old_value=current_status,
        new_value=new_status,
        changed_by = changed_by
    )
    
    if new_status == Incident.Status.RESOLVED:
        Notification.objects.create(
           user = incident.created_by,
            message = f"{incident.ticket_number} has been resolved"
        )
    
    return incident