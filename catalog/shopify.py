"""Read products from a Shopify store's public /products.json feed."""

import re

import requests
from django.utils.html import strip_tags

from .models import Product

# First match wins, so more specific categories come first.
CATEGORY_WORDS = {
    "footwear": "shoe shoes sneaker sneakers sandal sandals boot boots loafer loafers "
    "heel heels slipper slippers slides flip-flops juttis mojari",
    "accessory": "belt bag handbag wallet watch cap hat sunglasses scarf tie necklace "
    "earring earrings bracelet ring jewellery jewelry socks backpack tote clutch dupatta",
    "outerwear": "jacket blazer coat hoodie sweatshirt sweater cardigan shrug overshirt",
    "dress": "dress dresses gown jumpsuit saree sari lehenga",
    "bottom": "jeans trouser trousers pant pants chino chinos shorts skirt jogger joggers "
    "legging leggings palazzo cargo cargos bottoms",
    "top": "shirt shirts t-shirt t-shirts tshirt tee top tops blouse kurta kurti polo tank",
}
SKIP_WORDS = {"gift card", "giftcard", "e-gift"}


def _words(text):
    return re.findall(r"[a-z]+(?:-[a-z]+)*", text.lower())


def guess_category(product_type, title):
    # product_type is the store's own label, so trust it before the title.
    # Within a title the last matching word is usually the noun ("Shirt Dress").
    for text in (product_type, title):
        for word in reversed(_words(text)):
            for category, vocabulary in CATEGORY_WORDS.items():
                if word in vocabulary.split():
                    return category
    return None


def guess_gender(*texts):
    words = set(_words(" ".join(texts).replace("'", " ")))
    women = bool(words & {"women", "woman", "womens", "female", "ladies", "girls"})
    men = bool(words & {"men", "man", "mens", "male", "boys"})
    if women and not men:
        return "women"
    if men and not women:
        return "men"
    return "unisex"


def parse_product(raw, domain, default_gender=None):
    """Turn one Shopify product into Product field values, or None to skip it."""
    title = raw.get("title", "")
    product_type = raw.get("product_type") or ""
    if any(word in title.lower() for word in SKIP_WORDS):
        return None

    category = guess_category(product_type, title)
    images = raw.get("images") or []
    available = [v for v in raw.get("variants", []) if v.get("available")]
    if not category or not images or not available:
        return None

    size_position = next(
        (o.get("position") for o in raw.get("options", []) if "size" in o.get("name", "").lower()),
        None,
    )
    sizes = {}
    if size_position:
        for variant in available:
            size = variant.get(f"option{size_position}")
            if size:
                price = float(variant["price"])
                sizes[size] = min(price, sizes.get(size, price))

    price = min(float(v["price"]) for v in available)
    if price <= 0:
        return None

    tags = raw.get("tags") or []
    if isinstance(tags, str):
        tags = tags.split(",")
    tags = ", ".join(t.strip() for t in tags)

    return {
        "external_id": str(raw["id"]),
        "title": title[:300],
        "category": category,
        "gender": default_gender or guess_gender(title, product_type, tags),
        "description": strip_tags(raw.get("body_html") or "").strip()[:2000],
        "tags": tags[:1000],
        "price": price,
        "sizes": sizes,
        "image_url": images[0]["src"],
        "product_url": f"https://{domain}/products/{raw['handle']}",
        "in_stock": True,
    }


def import_store(domain, max_products=250, default_gender=None):
    """Fetch and save products. Returns the number saved."""
    domain = domain.replace("https://", "").replace("http://", "").strip("/")
    saved, fetched, page = 0, 0, 1
    seen = []
    complete = False
    while fetched < max_products:
        response = requests.get(
            f"https://{domain}/products.json",
            params={"limit": 250, "page": page},
            timeout=30,
        )
        response.raise_for_status()
        batch = response.json()["products"]
        if not batch:
            complete = True
            break
        for raw in batch[: max_products - fetched]:
            fields = parse_product(raw, domain, default_gender)
            if fields:
                external_id = fields.pop("external_id")
                Product.objects.update_or_create(
                    store=domain, external_id=external_id, defaults=fields
                )
                seen.append(external_id)
                saved += 1
        fetched += len(batch)
        page += 1

    # Only a full crawl proves that a missing product is gone or sold out.
    if complete:
        Product.objects.filter(store=domain).exclude(external_id__in=seen).update(in_stock=False)
    return saved
