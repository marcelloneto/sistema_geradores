"""
Resolução de documentos do Organizador por número de peça e construção de mapa
de códigos da OS para resolução rápida em lote.
"""

from __future__ import annotations

import re


def buscar_documento_por_numero_peca(numero_peca: str, os_obj=None, mapa_codigos: dict | None = None):
    """
    Resolve o campo `Nº DA PEÇA` de uma montagem (ex.: `DT.2788.003.011=0`, `DT.2788.005.014-R00`)
    para o respectivo `DocumentoItem` cadastrado no Organizador (priorizando a mesma OS).
    """
    raw = (numero_peca or "").strip()
    if not raw or raw in ("-", "—"):
        return None

    from organizador.models import DocumentoItem, _REGEX_CODIGO_E_REVISAO

    limpo = re.sub(r"\.(?:pdf|sldprt|sldasm|slddrw|dwg|dxf)$", "", raw, flags=re.IGNORECASE).strip()
    m = _REGEX_CODIGO_E_REVISAO.match(limpo)
    chave = (m.group("codigo") if m else limpo).strip().upper()
    if not chave or "." not in chave:
        return None

    if mapa_codigos is not None:
        return mapa_codigos.get(chave)

    qs_base = DocumentoItem.objects.select_related("item__subconjunto__conjunto__os")
    if os_obj is not None:
        for d in qs_base.filter(item__subconjunto__conjunto__os=os_obj):
            if d.codigo_completo.upper() == chave:
                return d

    for d in qs_base.all():
        if d.codigo_completo.upper() == chave:
            return d
    return None


def construir_mapa_documentos_os(os_obj=None) -> dict:
    """Constrói um dicionário `{CODIGO_UPPER: DocumentoItem}` para resolução rápida em lote."""
    from organizador.models import DocumentoItem

    mapa: dict = {}
    qs = DocumentoItem.objects.select_related("item__subconjunto__conjunto__os")
    if os_obj is not None:
        for d in qs.filter(item__subconjunto__conjunto__os=os_obj):
            mapa[d.codigo_completo.upper()] = d
    return mapa
