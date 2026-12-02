from django.core.management.base import BaseCommand

from workflow.document_loader import KNOWLEDGE_DIR
from workflow.ingest import ingest_document


class Command(BaseCommand):
    help = "Ingest travel knowledge guides from workflow/knowledge into pgvector"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            help="Optional single filename inside workflow/knowledge to ingest",
        )
        parser.add_argument(
            "--destination",
            type=str,
            help="Optional destination name override when using --file",
        )

    def handle(self, *args, **options):
        single_file = options.get("file")
        dest_override = options.get("destination")

        if single_file:
            files = [KNOWLEDGE_DIR / single_file]
        else:
            files = sorted(KNOWLEDGE_DIR.glob("*.txt"))

        if not files:
            self.stdout.write(self.style.WARNING("No knowledge files found."))
            return

        total_chunks = 0
        for file_path in files:
            if not file_path.exists():
                self.stderr.write(self.style.ERROR(f"File not found: {file_path.name}"))
                continue

            destination = dest_override or (
                file_path.stem.removesuffix("_guide").replace("_", " ").title()
            )
            count = ingest_document(file_path.name, destination)
            total_chunks += count
            self.stdout.write(
                self.style.SUCCESS(
                    f"Ingested {count} chunks for '{destination}' from {file_path.name}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(f"Ingestion complete. Total chunks stored: {total_chunks}")
        )
