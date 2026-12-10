"""Full flow with Gemini replaced by fakes, so no API key or network is needed."""

import io
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.runnables import RunnableLambda
from PIL import Image

from catalog.models import Product
from catalog.shopify import parse_product
from recommender import rag
from recommender.attributes import product_colors, product_materials
from recommender.gemini import Complement, ItemAnalysis
from recommender.sizes import price_for_size
from wardrobe.models import Match, SearchHistory


def make_product(pk, category, price, sizes=None, gender="men"):
    return Product.objects.create(
        pk=pk,
        store="shop.test",
        external_id=str(pk),
        title=f"Test {category} {pk}",
        category=category,
        gender=gender,
        price=price,
        sizes=sizes or {},
        image_url="https://shop.test/a.jpg",
        product_url="https://shop.test/a",
    )


ANALYSIS = ItemAnalysis(
    main_subject="a white shirt",
    is_clothing=True,
    item_name="shirt",
    category="top",
    color="white",
    pattern="solid",
    material="cotton",
    style="formal",
    gender="men",
    complements=[
        Complement(category="bottom", search_phrase="navy chinos", colors=["navy"]),
        Complement(category="footwear", search_phrase="brown loafers", colors=["brown"]),
    ],
)


class FakeStylist:
    def __init__(self, choices):
        self.choices = choices

    def with_structured_output(self, schema):
        return RunnableLambda(lambda _: rag.OutfitList(outfits=self.choices))


def photo():
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(buffer, format="PNG")
    return SimpleUploadedFile("shirt.png", buffer.getvalue(), content_type="image/png")


class ShopifyParsingTests(TestCase):
    def test_keeps_only_available_sizes(self):
        raw = {
            "id": 1,
            "title": "Men's Slim Chinos",
            "handle": "chinos",
            "product_type": "Trousers",
            "tags": [],
            "images": [{"src": "https://shop.test/a.jpg"}],
            "options": [{"name": "Size", "position": 1}],
            "variants": [
                {"option1": "30", "price": "999.00", "available": True},
                {"option1": "32", "price": "999.00", "available": False},
            ],
        }
        fields = parse_product(raw, "shop.test")
        self.assertEqual(fields["sizes"], {"30": 999.0})
        self.assertEqual((fields["category"], fields["gender"]), ("bottom", "men"))

    def test_reads_color_and_material_from_shop_text(self):
        product = make_product(7, "bottom", 900)
        product.title, product.tags = "Hint", "Brown, Formal, Polyester Blend"
        self.assertEqual(product_colors(product), ["brown"])
        self.assertEqual(product_materials(product), ["polyester"])
        product.description = "Color: YellowCountry of production: India"
        self.assertEqual(product_colors(product), ["yellow"])

    def test_size_matching(self):
        trousers = make_product(1, "bottom", 900, {"32": 900})
        shoes = make_product(2, "footwear", 1500, {"UK 8": 1500})
        self.assertEqual(price_for_size(trousers, "M", ""), 900)
        self.assertIsNone(price_for_size(trousers, "XXL", ""))
        self.assertEqual(price_for_size(shoes, "M", "8"), 1500)
        self.assertIsNone(price_for_size(shoes, "M", "10"))


class FlowTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        settings = override_settings(CHROMA_DIR=self.tmp.name, MEDIA_ROOT=self.tmp.name)
        settings.enable()
        self.addCleanup(settings.disable)
        fake = patch.object(rag, "embedding_model", lambda: DeterministicFakeEmbedding(size=32))
        fake.start()
        self.addCleanup(fake.stop)

        self.client.force_login(User.objects.create_user("flow@example.test"))
        rag.index_products(
            [
                make_product(1, "bottom", 900, {"32": 900}),
                make_product(2, "footwear", 1500, {"UK 8": 1500}),
                make_product(3, "bottom", 9000, {"32": 9000}),
                make_product(4, "bottom", 800, {"32": 800}, gender="women"),
            ]
        )

    def test_retrieval_respects_budget_and_gender(self):
        found = rag.retrieve(ANALYSIS, "Office", "M", "8", 3000)
        self.assertEqual([p.pk for p, _ in found["bottom"]], [1])
        self.assertEqual([p.pk for p, _ in found["footwear"]], [2])

    def test_upload_to_results(self):
        stylist = FakeStylist(
            [
                rag.OutfitChoice(name="Office", product_ids=[1, 2], explanation="Works well."),
                rag.OutfitChoice(name="Invented", product_ids=[999], explanation="No."),
            ]
        )
        with (
            patch("wardrobe.views.analyze_image", return_value=ANALYSIS),
            patch.object(rag, "chat_model", return_value=stylist),
        ):
            response = self.client.post(
                "/match/",
                {"image": photo(), "occasion": "Office", "size": "M", "shoe_size": "8", "budget": 3000},
                follow=True,
            )
        self.assertContains(response, "Total ₹2400")
        self.assertContains(response, "₹600 under budget")
        self.assertContains(response, "under+3000")
        self.assertContains(response, "Test bottom 1")
        self.assertNotContains(response, "Invented")
        self.assertContains(self.client.get("/history/"), "shirt")

    def test_overspending_model_still_gives_result_within_budget(self):
        stylist = FakeStylist(
            [rag.OutfitChoice(name="Too much", product_ids=[1, 2], explanation="Pricey.")]
        )
        found = rag.retrieve(ANALYSIS, "Office", "M", "8", 2000)
        with patch.object(rag, "chat_model", return_value=stylist):
            outfits = rag.build_outfits(ANALYSIS, found, "Office", 2000)
        self.assertEqual([(o["name"], o["total"]) for o in outfits], [("Budget pick", 900)])

    def test_non_clothing_photo_is_rejected(self):
        meeting = ANALYSIS.model_copy(
            update={"is_clothing": False, "main_subject": "a meeting table", "complements": []}
        )
        with (
            patch("wardrobe.views.analyze_image", return_value=meeting),
            patch("wardrobe.views.retrieve") as retrieve,
        ):
            response = self.client.post(
                "/match/", {"image": photo(), "occasion": "Office", "size": "M", "budget": 3000}
            )
        self.assertContains(response, "This is not a clothing image")
        retrieve.assert_not_called()
        self.assertFalse(Match.objects.exists())

    def test_missing_key_shows_message(self):
        with override_settings(GEMINI_API_KEY=""):
            response = self.client.post(
                "/match/", {"image": photo(), "occasion": "Office", "size": "M", "budget": 3000}
            )
        self.assertContains(response, "GEMINI_API_KEY is missing")


class AccountTests(TestCase):
    def test_signup_then_login_by_email(self):
        password = "Plum-Harbor-4821"
        response = self.client.post(
            "/signup/",
            {"name": "Asha", "email": "Asha@Example.test", "password1": password, "password2": password},
        )
        self.assertRedirects(response, "/dashboard/")
        self.client.post("/logout/")
        response = self.client.post("/login/", {"username": "ASHA@example.test", "password": password})
        self.assertRedirects(response, "/dashboard/")

    def test_signup_ignores_external_next(self):
        password = "Plum-Harbor-4821"
        response = self.client.post(
            "/signup/",
            {"name": "A", "email": "a@example.test", "password1": password, "password2": password,
             "next": "https://evil.example/"},
        )
        self.assertRedirects(response, "/dashboard/")

    def test_private_pages_need_login(self):
        for url in ["/dashboard/", "/history/", "/match/"]:
            self.assertRedirects(self.client.get(url), f"/login/?next={url}")

    def test_public_pages_load(self):
        for url in ["/", "/login/", "/signup/"]:
            self.assertEqual(self.client.get(url).status_code, 200)


class SearchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("s@example.test")
        self.client.force_login(self.user)
        make_product(1, "bottom", 900, {"32": 900})
        make_product(2, "footwear", 1500, {"UK 8": 1500})
        make_product(3, "bottom", 5000, {"40": 5000})
        make_product(4, "bottom", 800, {"32": 800}, gender="women")

    def titles(self, query):
        response = self.client.get("/dashboard/", query)
        return sorted(p.pk for p in response.context["page"])

    def test_filters(self):
        self.assertEqual(self.titles({"category": "bottom", "max_price": 1000}), [1, 4])
        self.assertEqual(self.titles({"q": "men bottoms"}), [1, 3])
        self.assertEqual(self.titles({"size": "M"}), [1, 2, 4])
        self.assertEqual(self.titles({"shoe_size": "10"}), [1, 3, 4])

    def test_search_is_saved_once_with_filters(self):
        query = {"q": "test", "category": "bottom", "max_price": "1000"}
        self.client.get("/dashboard/", query)
        self.client.get("/dashboard/", query)
        self.client.get("/dashboard/", {**query, "page": 1})
        saved = SearchHistory.objects.get()
        self.assertEqual(saved.filters, {"category": "bottom", "max_price": 1000})
        self.assertEqual(saved.result_count, 2)
        self.assertContains(self.client.get("/history/"), "Up to ₹1000")
        self.assertEqual(self.client.get(saved.search_url()).context["total_results"], 2)

    def test_search_links_to_other_shops(self):
        response = self.client.get("/dashboard/", {"q": "black jeans", "gender": "men"})
        self.assertContains(response, "https://www.amazon.in/s?k=men+black+jeans")
        self.assertContains(response, "https://www.flipkart.com/search?q=men+black+jeans")
        self.assertNotContains(self.client.get("/dashboard/"), "amazon.in")

    def test_plain_visit_and_bad_input_are_not_saved(self):
        self.client.get("/dashboard/")
        self.client.get("/dashboard/", {"max_price": "abc"})
        self.assertFalse(SearchHistory.objects.exists())

    def test_delete_only_own_search(self):
        mine = SearchHistory.objects.create(user=self.user, query="mine")
        other = SearchHistory.objects.create(
            user=User.objects.create_user("o@example.test"), query="other"
        )
        self.assertEqual(self.client.post(f"/history/{other.pk}/delete/").status_code, 404)
        self.assertEqual(self.client.get(f"/history/{mine.pk}/delete/").status_code, 405)
        self.client.post(f"/history/{mine.pk}/delete/")
        self.assertEqual(list(SearchHistory.objects.all()), [other])
