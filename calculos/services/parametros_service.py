"""
Serviço cacheado de leitura de `ParametroCalculo` para o motor de cálculos de engenharia.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models.signals import post_delete, post_save

_CACHE: dict[str, Any] = {}
_SINAIS_REGISTRADOS = False


def invalidar_cache_parametros_calculo(*args, **kwargs) -> None:
    _CACHE.clear()


def registrar_sinais_cache_calculos() -> None:
    global _SINAIS_REGISTRADOS
    if _SINAIS_REGISTRADOS:
        return
    from calculos.models import ParametroCalculo

    post_save.connect(invalidar_cache_parametros_calculo, sender=ParametroCalculo, weak=False)
    post_delete.connect(invalidar_cache_parametros_calculo, sender=ParametroCalculo, weak=False)
    _SINAIS_REGISTRADOS = True


def _obter_mapa_parametros() -> dict[str, Decimal]:
    if "parametros" not in _CACHE:
        try:
            from calculos.models import ParametroCalculo

            _CACHE["parametros"] = {
                obj.chave: obj.valor
                for obj in ParametroCalculo.objects.filter(ativo=True)
            }
        except Exception:
            return {}
    return _CACHE["parametros"]


def obter_parametro_calculo(chave: str, default: Decimal | str = Decimal("0")) -> Decimal:
    """Retorna o valor decimal do parâmetro configurado no banco, ou `default` se ausente."""
    mapa = _obter_mapa_parametros()
    if chave in mapa:
        return mapa[chave]
    return default if isinstance(default, Decimal) else Decimal(str(default))
