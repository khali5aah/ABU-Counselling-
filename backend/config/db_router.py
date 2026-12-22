from django.core.exceptions import ImproperlyConfigured
from django.conf import settings


class ExplicitDatabaseRouter:
    def db_for_read(self, model, **hints):
        raise ImproperlyConfigured(
            f"Database alias is required for reads from {model._meta.label}."
        )

    def db_for_write(self, model, **hints):
        raise ImproperlyConfigured(
            f"Database alias is required for writes to {model._meta.label}."
        )

    def allow_relation(self, obj1, obj2, **hints):
        return obj1._state.db == obj2._state.db

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return db == "migrator" or (
            settings.DJANGO_ENV == "test" and db == "default"
        ) or (settings.DB_ENGINE == "sqlite" and db == "default")
