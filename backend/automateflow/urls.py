from django.contrib import admin
from django.urls import path, include
from executions import run_views
from executions.action_views import Records, TestStep
from credentials.views import Credentials, Detail
from copilot.views import Copilot


urlpatterns = [
    path(f"api/copilot/{action}/", Copilot.as_view(action=action))
    for action in ("generate", "explain", "explain-failure", "propose-fix", "accept-fix", "reject-fix")
] + [
    path("api/credentials/", Credentials.as_view()),
    path("api/credentials/<int:pk>/", Detail.as_view()),
    path("api/records/", Records.as_view()),
    path("api/records/<int:pk>/", Records.as_view()),
    path("api/workflows/<int:pk>/test-step/", TestStep.as_view()),
    path("api/runs/<uuid:run_id>/retry/", run_views.RetryRun.as_view()),
    path("api/runs/", run_views.Runs.as_view()),
    path("api/runs/<uuid:run_id>/", run_views.RunDetail.as_view()),
    path("api/webhooks/<str:token>/", run_views.Webhook.as_view(), name="webhook"),
    path("api/webhooks/<path:token>", run_views.Webhook.as_view()),

    path("admin/", admin.site.urls),
    path("api/workflows/", include("workflows.urls")),

    path(
        "api/auth/",
        include("accounts.urls"),
    ),

    path(
        "api/executions/",
        include("executions.urls"),
    ),

]
