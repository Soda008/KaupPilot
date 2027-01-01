from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    name = 'core'

    def ready(self):
        from .database_lockdown import lock_down_tables

        post_migrate.connect(lock_down_tables, sender=self)
