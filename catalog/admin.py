from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "store", "category", "gender", "price", "in_stock")
    list_filter = ("store", "category", "gender", "in_stock")
    search_fields = ("title", "tags")
