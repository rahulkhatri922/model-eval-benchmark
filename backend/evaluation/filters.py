from django_filters import rest_framework as filters

from .models import EvalTask


class EvalTaskFilter(filters.FilterSet):
    category = filters.CharFilter(field_name="category", lookup_expr="iexact")
    difficulty = filters.CharFilter(field_name="difficulty", lookup_expr="iexact")

    class Meta:
        model = EvalTask
        fields = ["category", "difficulty"]
