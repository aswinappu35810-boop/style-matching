from django.db import models


class Product(models.Model):
    CATEGORIES = [
        ("top", "Top"),
        ("bottom", "Bottom"),
        ("dress", "Dress"),
        ("outerwear", "Outerwear"),
        ("footwear", "Footwear"),
        ("accessory", "Accessory"),
    ]
    GENDERS = [("men", "Men"), ("women", "Women"), ("unisex", "Unisex")]

    store = models.CharField(max_length=200)
    external_id = models.CharField(max_length=64)
    title = models.CharField(max_length=300)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    gender = models.CharField(max_length=10, choices=GENDERS, default="unisex")
    description = models.TextField(blank=True)
    tags = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    # Available sizes only, mapped to price: {"M": 999.0}. Empty means one size.
    sizes = models.JSONField(default=dict, blank=True)
    image_url = models.URLField(max_length=1000)
    product_url = models.URLField(max_length=1000)
    in_stock = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["store", "external_id"], name="unique_store_product")
        ]

    def __str__(self):
        return f"{self.title} ({self.store})"

    @property
    def thumbnail(self):
        """Smaller copy of the image. Shopify's CDN resizes with ?width=."""
        separator = "&" if "?" in self.image_url else "?"
        return f"{self.image_url}{separator}width=600"

    def search_text(self):
        return (
            f"{self.title}. {self.gender} {self.category}. "
            f"{self.tags}. {self.description[:500]}"
        )
