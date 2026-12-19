import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError

from officer.models import OfficerUser


class Command(BaseCommand):
    help = "Create a named officer login."

    def handle(self, *args, **options):
        username = input("Officer username: ").strip().lower()
        password = getpass.getpass("Password: ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            raise CommandError("Passwords do not match.")
        if not username:
            raise CommandError("A username is required.")
        try:
            validate_password(password, user=OfficerUser(username=username))
        except ValidationError as exc:
            raise CommandError("The password does not meet the configured policy.") from exc
        try:
            OfficerUser.objects.create_user(
                username,
                password,
                using="officer",
            )
        except IntegrityError as exc:
            raise CommandError("The officer account could not be created.") from exc
        self.stdout.write(self.style.SUCCESS("Officer account created."))
