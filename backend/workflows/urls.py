from django.urls import path

from . import views
from executions import run_views

urlpatterns = [
    path("<int:pk>/run/", run_views.ManualRun.as_view()),
    path("<int:pk>/webhook-url/", run_views.WebhookURL.as_view()),
    path("<int:pk>/schedule/", run_views.ScheduleInfo.as_view()),
    path("", views.Workflows.as_view()),
    path("<int:pk>/", views.WorkflowDetail.as_view()),
    path("<int:pk>/versions/", views.Versions.as_view()),
    path("<int:pk>/versions/<int:version_id>/", views.VersionDetail.as_view()),
    path("<int:pk>/validate/", views.Validate.as_view()),
    path("<int:pk>/activate/", views.Activate.as_view()),
    path("<int:pk>/deactivate/", views.Deactivate.as_view()),
    path("<int:pk>/undo/", views.Restore.as_view()),
]
