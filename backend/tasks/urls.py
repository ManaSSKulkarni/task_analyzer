from django.urls import path
from . import views
from django.views.generic import TemplateView

urlpatterns = [
    path("", TemplateView.as_view(template_name="index.html"), name="home"),
    path("api/tasks/analyze/", views.AnalyzeTasks.as_view(), name="analyze"),
    path("api/tasks/suggest/", views.SuggestTasks.as_view(), name="suggest"),
]
