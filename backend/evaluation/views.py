from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import EvalTaskFilter
from .models import EvalTask, HumanRating, ModelResponse
from .serializers import (
    EvalTaskSerializer,
    HumanRatingSerializer,
    ModelResponseSerializer,
    RatingInputSerializer,
    TaskComparisonSerializer,
)
from .services import aggregation, dispatch
from .services.agreement import inter_rater_agreement
from .services.model_adapters import active_mode


class EvalTaskViewSet(viewsets.ModelViewSet):
    """CRUD for evaluation tasks, plus run/comparison actions."""

    queryset = EvalTask.objects.all()
    serializer_class = EvalTaskSerializer
    filterset_class = EvalTaskFilter
    search_fields = ["prompt_text"]
    ordering_fields = ["created_at", "difficulty", "category"]

    @action(detail=True, methods=["post"])
    def run(self, request, pk=None):
        """Send this task to every configured model and store the responses."""
        task = self.get_object()
        responses = dispatch.run_task(task)
        data = ModelResponseSerializer(responses, many=True).data
        return Response(
            {"mode": active_mode(), "responses": data}, status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["get"])
    def comparison(self, request, pk=None):
        """Side-by-side view of every model response with its ratings."""
        task = self.get_object()
        return Response(TaskComparisonSerializer(task).data)


class RateResponseView(APIView):
    """POST a human rating for a single model response (upsert per reviewer)."""

    def post(self, request, pk):
        response_obj = get_object_or_404(ModelResponse, pk=pk)
        serializer = RatingInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rating, _ = HumanRating.objects.update_or_create(
            response=response_obj,
            rated_by=serializer.validated_data["rated_by"],
            defaults={
                "scores": serializer.to_scores(),
                "notes": serializer.validated_data.get("notes", ""),
            },
        )
        return Response(
            HumanRatingSerializer(rating).data, status=status.HTTP_201_CREATED
        )


class LeaderboardView(APIView):
    """Aggregate per-model scores, filterable by category and difficulty."""

    def get(self, request):
        category = request.query_params.get("category")
        difficulty = request.query_params.get("difficulty")
        return Response(
            {
                "category": category,
                "difficulty": difficulty,
                "dimensions": settings.RATING_DIMENSIONS,
                "models": aggregation.leaderboard(category, difficulty),
            }
        )


class HeadToHeadView(APIView):
    """Two-model comparison with win/loss/tie counts over shared rated tasks."""

    def get(self, request):
        model_a = request.query_params.get("model_a")
        model_b = request.query_params.get("model_b")
        if not model_a or not model_b:
            return Response(
                {"detail": "model_a and model_b query params are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            margin = float(request.query_params.get("margin", 0.0))
        except ValueError:
            margin = 0.0
        return Response(
            aggregation.head_to_head(
                model_a,
                model_b,
                request.query_params.get("category"),
                request.query_params.get("difficulty"),
                margin=margin,
            )
        )


class InterRaterAgreementView(APIView):
    """Cohen's kappa + percent agreement across reviewers."""

    def get(self, request):
        return Response(inter_rater_agreement())


class ModelsView(APIView):
    """The configured model registry and current dispatch mode (for dropdowns)."""

    def get(self, request):
        return Response(
            {
                "mode": active_mode(),
                "models": [c["name"] for c in settings.MODEL_REGISTRY],
                "dimensions": settings.RATING_DIMENSIONS,
            }
        )


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok", "mode": active_mode()})
