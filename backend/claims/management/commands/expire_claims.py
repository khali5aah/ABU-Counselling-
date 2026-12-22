from django.core.management.base import BaseCommand
from claims.services import expire_expired_claims


class Command(BaseCommand):
    help = "Delete expired claims and their pending challenges."

    def handle(self, *args, **options):
        expire_expired_claims()
