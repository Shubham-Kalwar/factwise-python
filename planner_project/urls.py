"""
URL configuration for planner_project.
"""
from django.urls import path, include

urlpatterns = [
    path('api/', include('planner.urls')),
]
