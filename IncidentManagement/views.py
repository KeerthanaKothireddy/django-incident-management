from rest_framework import viewsets,status, filters
from .models import Team,User,Incident
from .serializers import (TeamSerializer,UserSerializer,
                          IncidentSerializer,IncidentAssignmentSerializer,
                          IncidentStatusSerializer,CommentCreateSerializer,
                          CommentSerializer,AuditLogSerializer)

from .services import create_incident,assign_incident,update_status
from .permissions import IsSupportEngineerOrAdmin
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

import logging

logger = logging.getLogger(__name__)

class TeamViewSet(viewsets.ModelViewSet):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer

    def list(self, request, *args, **kwargs):
        logger.info("In list team method")
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        logger.info("In create team method")
        return super().create(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        logger.info("In retreive team method")
        return super().retrieve(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        logger.info("In update team method")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        logger.info("In destroy team method")
        return super().destroy(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        logger.info("In partial update team method")
        return super().partial_update(request, *args, **kwargs)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("team").all()
    serializer_class = UserSerializer

    def list(self, request, *args, **kwargs):
        logger.info("In list user method")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        logger.info("In retrieve user method")
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        logger.info("In create user method")
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        logger.info("In update user method")
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        logger.info("In partial update user method")
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        logger.info("In destroy user method")
        return super().destroy(request, *args, **kwargs)

class IncidentViewSet(viewsets.ModelViewSet):
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]
    filterset_fields = [
        "status",
        "priority",
        "assigned_team",
        "assigned_to"
    ]
    search_fields =[
        "ticket_number",
        "title",
        "description"
    ]
    ordering_fields = [
        "created_at",
        "updated_at",
        "priority",
        "status"
    ]
    ordering = [
        "-created_at"
    ]
    http_method_names = [
        "get","post","head","options"
    ]

    def get_queryset(self):
        queryset = Incident.objects.select_related("created_by","assigned_to","assigned_team").all()
        user = self.request.user
        if user.role == User.Role.EMPLOYEE:
            return queryset.filter(created_by=user)

        if user.role in [User.Role.SUPPORT_ENGINEER, User.Role.ADMIN]:
            return queryset

        return queryset.none()

    def perform_create(self, serializer):
        incident = create_incident(validated_data=serializer.validated_data,user=self.request.user)
        serializer.instance = incident


    @action(detail=True,methods=["post"],url_path="assign",permission_classes=[IsSupportEngineerOrAdmin])
    def assign(self,request,pk=None):
        incident = self.get_object()
        serializer = IncidentAssignmentSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        team = serializer.validated_data["team"]
        engineer = serializer.validated_data["engineer"]
        incident = assign_incident(
            incident=incident,
            engineer=engineer,
            team=team,
            changed_by=request.user
        )
        return Response(IncidentSerializer(incident,context={"request":request}).data)

    @action(detail=True,methods=["post"],url_path="status",permission_classes=[IsSupportEngineerOrAdmin])
    def changeStatus(self,request,pk=None):
        incident = self.get_object()
        serializer = IncidentStatusSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        status = serializer.validated_data["status"]
        incident = update_status(
            incident=incident,
            new_status = status,
            changed_by = request.user
        )
        return Response(IncidentSerializer(incident).data)

    
    @action(detail=True,methods=["get","post"],url_path="comments")
    def comments(self,request,pk=None):
        incident= self.get_object()
        if request.method == "POST":
            serializer = CommentCreateSerializer(data=request.data,context={"request":request})
            serializer.is_valid(raise_exception=True)
            comment = serializer.save(incident=incident,user=request.user)
            return Response(CommentCreateSerializer(comment).data,status=status.HTTP_201_CREATED)

        comments = incident.comments.select_related("user").all()
        if request.user.role == User.Role.EMPLOYEE:
            comments = comments.filter(comment_type=Comment.Type.PUBLIC)
        serializer = CommentSerializer(comments,many=True)
        return Response(serializer.data)

    @action(detail=True,methods=["get"],url_path="history")
    def history(self,request,pk=None):
        incident = self.get_object()
        history = incident.audit_logs.select_related("changed_by").all()
        serializer = AuditLogSerializer(history,many=True)
        return Response(serializer.data)
