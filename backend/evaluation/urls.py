from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    EvalTaskViewSet,
    HeadToHeadView,
    HealthView,
    InterRaterAgreementView,
    LeaderboardView,
    ModelsView,
    RateResponseView,
)

router = DefaultRouter()
router.register(r"tasks", EvalTaskViewSet, basename="task")

urlpatterns = [
    path("", include(router.urls)),
    path("responses/<int:pk>/rate/", RateResponseView.as_view(), name="rate-response"),
    path("leaderboard/", LeaderboardView.as_view(), name="leaderboard"),
    path("head-to-head/", HeadToHeadView.as_view(), name="head-to-head"),
    path("stats/inter-rater-agreement/", InterRaterAgreementView.as_view(), name="agreement"),
    path("models/", ModelsView.as_view(), name="models"),
    path("health/", HealthView.as_view(), name="health"),
]
