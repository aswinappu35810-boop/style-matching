"""Match the user's size against the many ways stores write sizes."""

import re

# Trousers are often sold by waist inches instead of letters.
WAIST = {
    "XS": {"26", "28"},
    "S": {"28", "30"},
    "M": {"30", "32"},
    "L": {"32", "34"},
    "XL": {"34", "36"},
    "XXL": {"36", "38"},
}
ALIASES = {"2XL": "XXL", "SMALL": "S", "MEDIUM": "M", "LARGE": "L"}
ONE_SIZE = {"FREE", "ONESIZE", "OS"}


def _tokens(label):
    label = label.upper().replace("ONE SIZE", "ONESIZE")
    return {ALIASES.get(t, t) for t in re.split(r"[^A-Z0-9.]+", label) if t}


def price_for_size(product, size, shoe_size):
    """Price of the product in the user's size, or None if not available."""
    if not product.sizes:
        return float(product.price)

    if product.category == "footwear":
        wanted = {shoe_size} if shoe_size else None
    elif product.category == "accessory":
        wanted = None
    elif product.category == "bottom":
        wanted = {size} | WAIST.get(size, set())
    else:
        wanted = {size}

    if wanted is None:
        return float(product.price)

    prices = [
        price
        for label, price in product.sizes.items()
        if _tokens(label) & (wanted | ONE_SIZE)
    ]
    return min(prices) if prices else None
