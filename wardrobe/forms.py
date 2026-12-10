from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from catalog.models import Product

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
OCCASIONS = ["Casual", "Office", "Party", "Wedding", "Date", "Festive", "Travel", "Gym"]
SIZES = ["XS", "S", "M", "L", "XL", "XXL"]
SHOE_SIZES = [str(n) for n in range(3, 13)]


class MatchForm(forms.Form):
    image = forms.ImageField(label="Photo of your clothing")
    occasion = forms.ChoiceField(choices=[(o, o) for o in OCCASIONS])
    size = forms.ChoiceField(label="Clothing size", choices=[(s, s) for s in SIZES], initial="M")
    shoe_size = forms.ChoiceField(
        label="Shoe size (UK)",
        required=False,
        choices=[("", "Any")] + [(s, s) for s in SHOE_SIZES],
    )
    budget = forms.IntegerField(label="Budget (₹)", min_value=200, max_value=500000, initial=3000)

    def clean_image(self):
        image = self.cleaned_data["image"]
        if image.size > MAX_UPLOAD_BYTES:
            raise forms.ValidationError("Image must be 5 MB or smaller.")
        if image.image.format not in {"JPEG", "PNG", "WEBP"}:
            raise forms.ValidationError("Use a JPG, PNG or WebP image.")
        return image


class SearchForm(forms.Form):
    q = forms.CharField(label="Search", required=False, max_length=200)
    category = forms.ChoiceField(
        required=False, choices=[("", "All categories")] + Product.CATEGORIES
    )
    gender = forms.ChoiceField(required=False, choices=[("", "Everyone")] + Product.GENDERS[:2])
    size = forms.ChoiceField(
        label="Clothing size",
        required=False,
        choices=[("", "Any size")] + [(s, s) for s in SIZES],
    )
    shoe_size = forms.ChoiceField(
        label="Shoe size (UK)",
        required=False,
        choices=[("", "Any shoe size")] + [(s, s) for s in SHOE_SIZES],
    )
    min_price = forms.IntegerField(label="Min price (₹)", required=False, min_value=0)
    max_price = forms.IntegerField(label="Max price (₹)", required=False, min_value=0)
    store = forms.ChoiceField(required=False)
    sort = forms.ChoiceField(
        required=False,
        choices=[("", "Newest"), ("price_low", "Price: low to high"), ("price_high", "Price: high to low")],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        stores = Product.objects.values_list("store", flat=True).distinct().order_by("store")
        self.fields["store"].choices = [("", "All stores")] + [
            (s, s.removeprefix("www.")) for s in stores
        ]


class SignUpForm(UserCreationForm):
    """Accounts are identified by email address."""

    name = forms.CharField(max_length=150)
    email = forms.EmailField(max_length=150)

    class Meta:
        model = User
        fields = ["name", "email"]

    field_order = ["name", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def _post_clean(self):
        # Set before the password validators run, so they can compare against them.
        self.instance.username = self.cleaned_data.get("email", "")
        self.instance.email = self.cleaned_data.get("email", "")
        self.instance.first_name = self.cleaned_data.get("name", "")
        super()._post_clean()


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Email", widget=forms.TextInput(attrs={"autocomplete": "email"}))

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        return username.lower() if "@" in username else username
