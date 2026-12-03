from django.apps import AppConfig


class AppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app"
    label = "app"          # explicit — avoids collisions with the reserved name "app"
    verbose_name = "Smart Campus"

    def ready(self):
        # Import signals so @receiver decorators register on startup
        from . import signals  # noqa: F401