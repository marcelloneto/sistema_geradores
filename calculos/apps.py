from django.apps import AppConfig


class CalculosConfig(AppConfig):
    name = 'calculos'
    verbose_name = 'Cálculos de Engenharia'

    def ready(self):
        from calculos.services.parametros_service import registrar_sinais_cache_calculos

        registrar_sinais_cache_calculos()
