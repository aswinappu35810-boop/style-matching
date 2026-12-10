"""Read color and material out of shop text. Titles are often just codes like "Hint"."""

import re

# Each color family with the names shops use for it.
COLOR_FAMILIES = {
    "black": "black jet onyx ebony",
    "white": "white ivory",
    "cream": "cream ecru offwhite",
    "grey": "grey gray charcoal silver",
    "beige": "beige sand stone oatmeal",
    "brown": "brown tan coffee chocolate camel mocha rust",
    "blue": "blue navy indigo teal turquoise",
    "green": "green olive sage mint khaki",
    "red": "red maroon wine burgundy",
    "pink": "pink peach coral rose",
    "yellow": "yellow mustard gold",
    "orange": "orange",
    "purple": "purple lavender lilac violet",
}
COLOR_NAMES = {name: family for family, names in COLOR_FAMILIES.items() for name in names.split()}
MATERIALS = (
    "cotton linen denim polyester wool silk leather knit knitted rayon viscose corduroy "
    "nylon canvas fleece satin chiffon georgette suede mesh spandex"
).split()


def colors_in(text):
    """Color families named in the text, in order of appearance."""
    text = text.lower().replace("off-white", "offwhite").replace("off white", "offwhite")
    found = [COLOR_NAMES[word] for word in re.findall(r"[a-z]+", text) if word in COLOR_NAMES]
    return list(dict.fromkeys(found))


def product_colors(product):
    # An explicit "Color: X" line is the most reliable, then the title, then tags.
    labelled = re.search(r"colou?r\s*:\s*(.{0,25})", product.description, re.IGNORECASE)
    if labelled:
        # Some shops lose the line break: "YellowCountry of production".
        value = re.sub(r"([a-z])([A-Z])", r"\1 \2", labelled[1])
        if colors_in(value):
            return colors_in(value)[:1]
    return colors_in(product.title) or colors_in(product.tags)


def product_materials(product):
    text = f"{product.title} {product.tags} {product.description[:400]}".lower()
    return [m for m in MATERIALS if re.search(rf"\b{m}\b", text)][:3]
