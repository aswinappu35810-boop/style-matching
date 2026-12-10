import uuid
from urllib.parse import urlencode

from django.conf import settings
from django.db import models
from django.urls import reverse


class Match(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name="matches"
    )
    session_key = models.CharField(max_length=40, db_index=True, blank=True)
    image = models.ImageField(upload_to="uploads/")
    occasion = models.CharField(max_length=30)
    size = models.CharField(max_length=5)
    shoe_size = models.CharField(max_length=5, blank=True)
    budget = models.PositiveIntegerField()
    analysis = models.JSONField()
    outfits = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class SearchHistory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="searches"
    )
    query = models.CharField(max_length=200, blank=True)
    # Only the filters the user actually set: {"category": "top", "max_price": 2000}
    filters = models.JSONField(default=dict)
    result_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name_plural = "search history"

    def __str__(self):
        return self.query or "Filtered search"

    def search_url(self):
        params = {"q": self.query, **self.filters} if self.query else self.filters
        return f"{reverse('dashboard')}?{urlencode(params)}#results"

    def filter_labels(self):
        formats = {
            "category": lambda v: v.title(),
            "gender": lambda v: v.title(),
            "size": lambda v: f"Size {v}",
            "shoe_size": lambda v: f"Shoe UK {v}",
            "min_price": lambda v: f"From ₹{v}",
            "max_price": lambda v: f"Up to ₹{v}",
            "store": lambda v: v.removeprefix("www."),
            "sort": lambda v: {"price_low": "Price: low first", "price_high": "Price: high first"}.get(v, v),
        }
        return [formats[k](v) for k, v in self.filters.items() if k in formats]
