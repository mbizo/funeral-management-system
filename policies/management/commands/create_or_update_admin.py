import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create or update the admin superuser using DJANGO_SUPERUSER_PASSWORD."

    def handle(self, *args, **options):
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        if not password:
            self.stdout.write(self.style.ERROR("DJANGO_SUPERUSER_PASSWORD not set"))
            return

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "is_staff": True,
                "is_superuser": True,
            },
        )

        if not created:
            admin.email = "admin@example.com"
            admin.is_staff = True
            admin.is_superuser = True

        admin.set_password(password)
        admin.save()

        if created:
            self.stdout.write(self.style.SUCCESS("Created admin superuser"))
        else:
            self.stdout.write(self.style.SUCCESS("Updated admin superuser password"))
