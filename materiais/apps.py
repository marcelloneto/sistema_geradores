from django.apps import AppConfig


class MateriaisConfig(AppConfig):
    name = 'materiais'
    verbose_name = 'Catálogo de Materiais'

    def ready(self):
        from .services.config_service import registrar_sinais_cache_config

        registrar_sinais_cache_config()

