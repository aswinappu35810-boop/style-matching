import time

from django.core.management.base import BaseCommand, CommandError

from catalog.models import Product
from recommender.gemini import MatchError
from recommender.rag import index_products, vector_store


class Command(BaseCommand):
    help = "Embed products into the vector store. Safe to run again after a failure."

    def add_arguments(self, parser):
        parser.add_argument("--rebuild", action="store_true", help="Re-embed everything")
        parser.add_argument("--batch", type=int, default=50)
        parser.add_argument("--pause", type=float, default=2.0, help="Seconds between batches")

    def handle(self, *args, **options):
        try:
            store = vector_store()
        except MatchError as error:
            raise CommandError(str(error))

        if options["rebuild"]:
            store.reset_collection()
        indexed = set(store.get(include=[])["ids"])
        todo = [p for p in Product.objects.filter(in_stock=True) if str(p.pk) not in indexed]
        self.stdout.write(f"{len(todo)} products to index")

        size = options["batch"]
        for start in range(0, len(todo), size):
            index_products(todo[start : start + size], store)
            self.stdout.write(f"indexed {min(start + size, len(todo))}/{len(todo)}")
            time.sleep(options["pause"])
