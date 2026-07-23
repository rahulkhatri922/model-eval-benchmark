from django.contrib import admin

from .models import EvalTask, HumanRating, ModelResponse


@admin.register(EvalTask)
class EvalTaskAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "difficulty", "prompt_text", "created_at")
    list_filter = ("category", "difficulty")
    search_fields = ("prompt_text",)


@admin.register(ModelResponse)
class ModelResponseAdmin(admin.ModelAdmin):
    list_display = ("id", "task", "model_name", "latency_ms", "token_count", "is_error")
    list_filter = ("model_name", "is_error")


@admin.register(HumanRating)
class HumanRatingAdmin(admin.ModelAdmin):
    list_display = ("id", "response", "rated_by", "overall", "created_at")
    list_filter = ("rated_by",)
