import django_filters
from .models import Job


class JobFilter(django_filters.FilterSet):
    status = django_filters.CharFilter(lookup_expr="exact")
    department = django_filters.CharFilter(lookup_expr="icontains")
    job_type = django_filters.CharFilter(lookup_expr="exact")
    experience_level = django_filters.CharFilter(lookup_expr="exact")
    deadline_before = django_filters.DateFilter(field_name="deadline", lookup_expr="lte")
    deadline_after = django_filters.DateFilter(field_name="deadline", lookup_expr="gte")

    class Meta:
        model = Job
        fields = ["status", "department", "job_type", "experience_level"]
