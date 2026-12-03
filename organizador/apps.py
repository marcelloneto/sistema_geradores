from django.apps import AppConfig


class OrganizadorConfig(AppConfig):
    name = 'organizador'

    def ready(self):
        import organizador.signals  # noqa: F401
        from organizador.services.config_service import registrar_sinais_cache_organizador

        registrar_sinais_cache_organizador()
