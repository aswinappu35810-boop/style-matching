"""Keyword and filter search over the product catalog."""

import re

from django.db.models import Q

from catalog.models import Product
from recommender.sizes import price_for_size

GENDER_WORDS = {"men": "men", "mens": "men", "women": "women", "womens": "women"}


def search_products(data):
    """data is SearchForm.cleaned_data. Returns a list of products."""
    products = Product.objects.filter(in_stock=True)
    gender = data.get("gender")

    for word in re.findall(r"[\w-]+", (data.get("q") or "").lower()):
        # "men" must not match "women", so gender words filter by field instead.
        if word in GENDER_WORDS:
            gender = gender or GENDER_WORDS[word]
            continue
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        products = products.filter(
            Q(title__icontains=word)
            | Q(tags__icontains=word)
            | Q(description__icontains=word)
            | Q(category__icontains=word)
        )

    if gender:
        products = products.filter(gender__in=[gender, "unisex"])
    if data.get("category"):
        products = products.filter(category=data["category"])
    if data.get("store"):
        products = products.filter(store=data["store"])
    if data.get("min_price") is not None:
        products = products.filter(price__gte=data["min_price"])
    if data.get("max_price") is not None:
        products = products.filter(price__lte=data["max_price"])

    order = {"price_low": ("price", "pk"), "price_high": ("-price", "pk")}
    products = list(products.order_by(*order.get(data.get("sort"), ("-updated_at", "pk"))))

    size, shoe_size = data.get("size"), data.get("shoe_size")
    if size or shoe_size:

        def fits(product):
            wanted = shoe_size if product.category == "footwear" else size
            if not wanted:
                return True
            price = price_for_size(product, size, shoe_size)
            return price is not None and (
                data.get("max_price") is None or price <= data["max_price"]
            )

        products = [p for p in products if fits(p)]
    return products
