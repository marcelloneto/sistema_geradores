from django.apps import AppConfig


class OrganizadorConfig(AppConfig):
    name = 'organizador'

    def ready(self):
        import organizador.signals  # noqa: F401
