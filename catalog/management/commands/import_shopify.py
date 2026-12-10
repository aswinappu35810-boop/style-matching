import requests
from django.core.management.base import BaseCommand

from catalog.shopify import import_store


class Command(BaseCommand):
    help = "Import products from Shopify stores, e.g. import_shopify www.example.com"

    def add_arguments(self, parser):
        parser.add_argument("domains", nargs="+")
        parser.add_argument("--max", type=int, default=250, help="Products per store")
        parser.add_argument("--gender", choices=["men", "women", "unisex"])

    def handle(self, *args, **options):
        for domain in options["domains"]:
            try:
                count = import_store(domain, options["max"], options["gender"])
            except (requests.RequestException, ValueError, KeyError) as error:
                self.stderr.write(f"{domain}: failed ({error})")
                continue
            self.stdout.write(f"{domain}: saved {count} products")
