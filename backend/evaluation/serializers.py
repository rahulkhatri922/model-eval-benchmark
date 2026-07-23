from django.conf import settings
from rest_framework import serializers

from .models import EvalTask, HumanRating, ModelResponse
from .services import aggregation


class HumanRatingSerializer(serializers.ModelSerializer):
    overall = serializers.FloatField(read_only=True)

    class Meta:
        model = HumanRating
        fields = ["id", "response", "rated_by", "scores", "notes", "overall", "created_at"]
        read_only_fields = ["id", "created_at", "overall"]


class RatingInputSerializer(serializers.Serializer):
    """Validates an incoming rating: each dimension is an integer 1-5."""

    rated_by = serializers.CharField(max_length=80, default="reviewer")
    notes = serializers.CharField(allow_blank=True, required=False, default="")
    accuracy = serializers.IntegerField(min_value=1, max_value=5)
    coherence = serializers.IntegerField(min_value=1, max_value=5)
    completeness = serializers.IntegerField(min_value=1, max_value=5)
    helpfulness = serializers.IntegerField(min_value=1, max_value=5)

    def to_scores(self) -> dict:
        return {dim: self.validated_data[dim] for dim in settings.RATING_DIMENSIONS}


class ModelResponseSerializer(serializers.ModelSerializer):
    ratings = HumanRatingSerializer(many=True, read_only=True)
    summary = serializers.SerializerMethodField()

    class Meta:
        model = ModelResponse
        fields = [
            "id",
            "task",
            "model_name",
            "response_text",
            "latency_ms",
            "token_count",
            "is_error",
            "ratings",
            "summary",
            "created_at",
        ]

    def get_summary(self, obj):
        return aggregation.response_summary(obj)


class EvalTaskSerializer(serializers.ModelSerializer):
    response_count = serializers.IntegerField(source="responses.count", read_only=True)

    class Meta:
        model = EvalTask
        fields = [
            "id",
            "prompt_text",
            "category",
            "difficulty",
            "expected_output",
            "response_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "response_count"]


class TaskComparisonSerializer(serializers.ModelSerializer):
    responses = ModelResponseSerializer(many=True, read_only=True)

    class Meta:
        model = EvalTask
        fields = [
            "id",
            "prompt_text",
            "category",
            "difficulty",
            "expected_output",
            "responses",
            "created_at",
        ]
