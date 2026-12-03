"""
Serviço de configurações do Organizador (Finalidades de Adendos e Extensões Permitidas).
Usa cache em memória invalidado automaticamente por sinais `post_save`/`post_delete`.
"""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save

_CACHE: dict[str, Any] = {}
_SINAIS_REGISTRADOS = False


def invalidar_cache_organizador(*args, **kwargs) -> None:
    _CACHE.clear()


def registrar_sinais_cache_organizador() -> None:
    global _SINAIS_REGISTRADOS
    if _SINAIS_REGISTRADOS:
        return
    from organizador.models import ExtensaoTipoDocumentoConfig, FinalidadeAdendoConfig

    for modelo in (FinalidadeAdendoConfig, ExtensaoTipoDocumentoConfig):
        post_save.connect(invalidar_cache_organizador, sender=modelo, weak=False)
        post_delete.connect(invalidar_cache_organizador, sender=modelo, weak=False)
    _SINAIS_REGISTRADOS = True


def _obter_finalidades_cache() -> list[dict[str, str]]:
    if "finalidades" not in _CACHE:
        try:
            from organizador.models import FinalidadeAdendoConfig

            _CACHE["finalidades"] = [
                {
                    "codigo": obj.codigo,
                    "nome": obj.nome,
                    "nome_pasta": obj.nome_pasta,
                }
                for obj in FinalidadeAdendoConfig.objects.filter(ativo=True).order_by("ordem", "nome")
            ]
        except Exception:
            return []
    return _CACHE["finalidades"]


def _obter_extensoes_cache() -> dict[str, list[str]]:
    if "extensoes" not in _CACHE:
        try:
            from organizador.models import ExtensaoTipoDocumentoConfig

            mapa: dict[str, list[str]] = {}
            for obj in ExtensaoTipoDocumentoConfig.objects.filter(ativo=True):
                exts = []
                for p in (obj.extensoes_csv or "").split(","):
                    e = p.strip().lower()
                    if e:
                        if not e.startswith("."):
                            e = "." + e
                        exts.append(e)
                mapa[obj.tipo_documento] = exts
            _CACHE["extensoes"] = mapa
        except Exception:
            return {}
    return _CACHE["extensoes"]


def listar_finalidades_adendo_choices() -> list[tuple[str, str]]:
    itens = _obter_finalidades_cache()
    if itens:
        return [(it["codigo"], it["nome"]) for it in itens]
    from organizador.models import ArquivoAdicionalDocumento

    return list(ArquivoAdicionalDocumento.Finalidade.choices)


def obter_mapa_pastas_finalidades() -> dict[str, str]:
    itens = _obter_finalidades_cache()
    if itens:
        return {it["codigo"]: it["nome_pasta"] for it in itens}
    from organizador.models import ArquivoAdicionalDocumento

    return dict(ArquivoAdicionalDocumento.PASTA_POR_FINALIDADE)


def obter_nome_pasta_finalidade(codigo: str) -> str:
    mapa = obter_mapa_pastas_finalidades()
    return mapa.get(codigo, "")


def obter_label_finalidade(codigo: str) -> str:
    if not codigo:
        return ""
    mapa = dict(listar_finalidades_adendo_choices())
    return mapa.get(codigo, codigo)


def obter_extensoes_editaveis(tipo_documento: str) -> list[str]:
    mapa = _obter_extensoes_cache()
    if tipo_documento in mapa:
        return list(mapa[tipo_documento])
    from organizador.models import EXTENSOES_EDITAVEIS_PERMITIDAS

    return list(EXTENSOES_EDITAVEIS_PERMITIDAS.get(tipo_documento, []))
