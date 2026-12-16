from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import TeamViewSet,UserViewSet,IncidentViewSet

router = DefaultRouter()

router.register("teams",TeamViewSet,basename="teams")
router.register("users",UserViewSet,basename="users")
router.register("incidents",IncidentViewSet,basename="incidents")

urlpatterns = []

urlpatterns += router.urls