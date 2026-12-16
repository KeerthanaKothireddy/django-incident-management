from .models import Team,User,Incident,Comment,AuditLog
from rest_framework import serializers
from django.utils import timezone

import logging

logger = logging.getLogger(__name__)

from rest_framework import serializers

class StrictCharField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError("Input must be a valid string.")
        return super().to_internal_value(data)


class TeamSerializer(serializers.ModelSerializer):
    name = StrictCharField(max_length=20)
    class Meta:
        model = Team
        fields = [
            "name",
            "description",
            "id",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at"
        ]

    def validate(self, attrs):
        logger.info("In validate method")
        return super().validate(attrs)

    def validate_empty_values(self, data):
        logger.info("In validate empty fields methods")
        return super().validate_empty_values(data)


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True,required=True,min_length=8)
    team_name = serializers.CharField(source="team.name",read_only=True)
    class Meta:
        model = User
        fields = ["id","username","email","password","first_name","last_name","role","team","is_active","team_name"]
        read_only_fields = ["id"]

    def create(self,validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

class IncidentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.username",read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.username",read_only=True)
    assigned_team_name = serializers.CharField(source="assigned_team.name",read_only=True)
    sla_status = serializers.SerializerMethodField()
    class Meta:
        model = Incident
        fields = [
            "id",
            "ticket_number",
            "title",
            "description",
            "priority",
            "status",
            "created_by",
            "created_by_name",
            "assigned_to",
            "assigned_to_name",
            "assigned_team",
            "assigned_team_name",
            "sla_due_at",
            "resolved_at",
            "sla_status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "ticket_number",
            "status",
            "created_by",
            "assigned_to",
            "assigned_team",
            "sla_due_at",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
    def get_sla_status(self,incident):
        if incident.sla_due_at is None:
                return None
        now  = timezone.now()
        if incident.resolved_at:
            if(incident.resolved_at <= incident.sla_due_at):
                return "MET"
            return "BREACHED"
        if now > incident.sla_due_at:
                return "BREACHED"
        return "ON_TRACK"

class IncidentAssignmentSerializer(serializers.Serializer):
    team_id = serializers.PrimaryKeyRelatedField(queryset=Team.objects.all(),source="team")
    engineer_id = serializers.PrimaryKeyRelatedField(queryset = User.objects.filter(role=User.Role.SUPPORT_ENGINEER,is_active=True),source="engineer")

    def validate(self,attrs):
        logger.info("In Serializer validate call")
        team = attrs["team"]
        engineer = attrs["engineer"]
        if engineer.team_id != team.id:
            raise serializers.ValidationError({"engineer_id":"Engineer does not belong to the selected team."})
        return attrs
    
class IncidentStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices = Incident.Status.choices)

class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["message","comment_type"]

    def validate_comment_type(self,value):
        request = self.context["request"]
        if(value == Comment.Type.INTERNAL and request.user.role not in [User.Role.SUPPORT_ENGINEER,User.Role.ADMIN]):
            raise serializers.ValidationError({
                "Only Support Engineers and Admins can create internal work notes."
            })
        return value

class CommentSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username",read_only=True)
    class Meta:
        model = Comment
        fields = [
            "id",
            "incident",
            "user",
            "user_name",
            "message",
            "comment_type",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "incident",
            "user",
            "created_at"
        ]

class AuditLogSerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.username",read_only=True)
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "incident",
            "action",
            "old_value",
            "new_value",
            "changed_by",
            "changed_by_name",
            "created_at"
        ]
        read_only_fields = fields