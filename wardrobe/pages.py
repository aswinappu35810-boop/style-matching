"""Home, sign up, dashboard and search history pages."""

from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Product

from .forms import SearchForm, SignUpForm
from .models import SearchHistory
from .search import search_products
from .views import shop_links


def trending(count):
    """A varied mix: newest products, taking one category at a time."""
    by_category = [
        list(Product.objects.filter(in_stock=True, category=key).order_by("-updated_at", "pk")[:count])
        for key in ("top", "footwear", "dress", "bottom", "outerwear", "accessory")
    ]
    mixed = []
    while len(mixed) < count and any(by_category):
        for group in by_category:
            if group and len(mixed) < count:
                mixed.append(group.pop(0))
    return mixed


def landing(request):
    products = trending(20)
    # Close-up shoe photos look out of place in the large rolling picture.
    hero = [p for p in products if p.category != "footwear"][:6]
    return render(
        request,
        "wardrobe/landing.html",
        {
            "hero": hero,
            "trending": [p for p in products if p not in hero][:8],
            "product_count": Product.objects.filter(in_stock=True).count(),
            "store_count": Product.objects.values("store").distinct().count(),
        },
    )


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST or None)
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        if url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect("dashboard")
    return render(request, "registration/auth.html", {"form": form, "signup": True, "next": next_url})


def save_search(user, data, result_count):
    filters = {
        key: value
        for key, value in data.items()
        if key != "q" and value not in ("", None)
    }
    query = data.get("q", "").strip()
    if not query and not filters:
        return
    # A page reload is not a new search.
    latest = SearchHistory.objects.filter(user=user).first()
    if (
        latest
        and (latest.query, latest.filters) == (query, filters)
        and timezone.now() - latest.created_at < timedelta(seconds=30)
    ):
        return
    SearchHistory.objects.create(user=user, query=query, filters=filters, result_count=result_count)


@login_required
def dashboard(request):
    form = SearchForm(request.GET or None)
    searched = any(request.GET.get(name) for name in form.fields)
    page_number = request.GET.get("page")

    if searched and form.is_valid():
        products = search_products(form.cleaned_data)
        if not page_number:
            save_search(request.user, form.cleaned_data, len(products))
    elif searched:
        products = []
    else:
        products = trending(24)

    params = request.GET.copy()
    params.pop("page", None)

    # Big shops have no free product feed, so link to the same search on their sites.
    shop_query = ""
    if searched and form.is_valid():
        data = form.cleaned_data
        subject = data["q"].strip() or data["category"]
        if subject:
            shop_query = f"{data['gender']} {subject}".strip()

    in_stock = Product.objects.filter(in_stock=True)
    available = set(in_stock.values_list("category", flat=True))
    return render(
        request,
        "wardrobe/dashboard.html",
        {
            "nav": "dashboard",
            "form": form,
            "searched": searched,
            "shop_query": shop_query,
            "shops": shop_links(shop_query) if shop_query else {},
            "page": Paginator(products, 24).get_page(page_number),
            "total_results": len(products),
            "querystring": params.urlencode(),
            "product_count": in_stock.count(),
            "store_count": in_stock.values("store").distinct().count(),
            "categories": [(key, label) for key, label in Product.CATEGORIES if key in available],
            "suggestions": ["white sneakers", "oversized t-shirt", "saree", "black jeans", "jacket"],
            "has_filters": any(request.GET.get(name) for name in form.fields if name != "q"),
        },
    )


@login_required
def history(request):
    return render(
        request,
        "wardrobe/history.html",
        {
            "nav": "history",
            "searches": request.user.searches.all()[:100],
            "matches": request.user.matches.all()[:24],
        },
    )


@login_required
@require_POST
def delete_search(request, search_id):
    get_object_or_404(SearchHistory, pk=search_id, user=request.user).delete()
    return redirect("history")


@login_required
@require_POST
def clear_history(request):
    request.user.searches.all().delete()
    return redirect("history")
