"""Gemini models, through LangChain."""

import base64
import io
from typing import Literal

from django.conf import settings
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

Category = Literal["top", "bottom", "dress", "outerwear", "footwear", "accessory"]


class Complement(BaseModel):
    category: Category
    search_phrase: str = Field(
        description="Short shopping query naming a color and material that suit the user's "
        "item, e.g. 'beige cotton chinos'"
    )
    colors: list[str] = Field(
        description="2 to 4 plain color names for this piece that go well with the color of "
        "the user's item, best first"
    )


class ItemAnalysis(BaseModel):
    main_subject: str = Field(
        description="What the photo is mainly about, in a few words, e.g. 'a meeting table "
        "with laptops' or 'a red kurta on a hanger'"
    )
    is_clothing: bool = Field(
        description="True only if a clothing item, footwear or fashion accessory is the main "
        "subject: shown by itself, or worn by one person posing to show it. False for scenes, "
        "groups of people, objects, food, animals, documents or screenshots, even if someone "
        "in them is wearing clothes."
    )
    item_name: str
    category: Category
    color: str
    pattern: str
    material: str = Field(description="Fabric or material it appears to be made of")
    style: str
    gender: Literal["men", "women", "unisex"]
    complements: list[Complement] = Field(
        description="One entry for each other category needed to complete an outfit"
    )


class MatchError(Exception):
    """A problem that can be shown to the user."""


def _require_key():
    if not settings.GEMINI_API_KEY:
        raise MatchError("GEMINI_API_KEY is missing. Add it to the .env file and restart.")


def chat_model():
    _require_key()
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL, google_api_key=settings.GEMINI_API_KEY
    )


def embedding_model():
    _require_key()
    return GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBED_MODEL, google_api_key=settings.GEMINI_API_KEY
    )


def analyze_image(image_file, occasion):
    """Read a clothing photo and suggest what to wear with it."""
    image = ImageOps.exif_transpose(Image.open(image_file)).convert("RGB")
    image.thumbnail((1024, 1024))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    data = base64.b64encode(buffer.getvalue()).decode()

    message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": "First decide what this photo is mainly about, and whether the user is "
                "clearly showing a clothing item. Clothes that just happen to appear on people "
                "in a scene do not count. If it is a clothing photo, describe that item and "
                "list what else is needed to make a complete outfit for this occasion: "
                f"{occasion}. Do not repeat the category of the item in the photo. Pick the "
                "colors and materials of the other pieces to suit this particular item, not "
                "generic safe choices. If it is "
                "not a clothing photo, set is_clothing to false and leave complements empty.",
            },
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}},
        ]
    )
    return chat_model().with_structured_output(ItemAnalysis).invoke([message])
