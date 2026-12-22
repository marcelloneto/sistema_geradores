from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from typing import Any


def _attr(obj: Any, name: str, default=None):
    return obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)


def parsear_proporcao_mistura(proporcao: str | None) -> list[Decimal]:
    """Parse weight ratios such as 100:40, 2 : 1, 100/40 or decimal commas."""
    if not proporcao:
        return []
    partes_txt = re.split(r"[:/]", str(proporcao).strip())
    if len(partes_txt) < 2:
        return []
    partes: list[Decimal] = []
    try:
        for texto in partes_txt:
            valor = Decimal(texto.strip().replace(",", "."))
            if not valor.is_finite() or valor <= 0:
                return []
            partes.append(valor)
    except (InvalidOperation, ValueError, TypeError):
        return []
    return partes if len(partes) >= 2 else []


def _ceil_div(numerador: Decimal, denominador: Decimal) -> int | None:
    if denominador <= 0:
        return None
    return int(math.ceil(numerador / denominador)) if numerador > 0 else 0


def _nome_material(material: Any) -> str:
    nome = str(_attr(material, "nome", "") or "")
    codigo = str(_attr(material, "codigo_material", "") or "")
    return nome or codigo or "Componente"


def _serializar_componente(*, material: Any, papel: str, partes: Decimal, soma: Decimal,
                           kg_total: Decimal, kg_margem: Decimal, origem: str,
                           embalagem_kg: Decimal | None = None, nome: str | None = None,
                           codigo: str | None = None, material_id: int | None = None) -> dict:
    fracao = partes / soma if soma else Decimal("0")
    kg = kg_total * fracao
    kg_com_margem = kg_margem * fracao
    emb = embalagem_kg
    return {
        "material_id": material_id if material_id is not None else _attr(material, "pk", None) or _attr(material, "id", None),
        "codigo_material": codigo if codigo is not None else _attr(material, "codigo_material", None),
        "nome": nome or _nome_material(material),
        "papel": papel,
        "partes_peso": partes,
        "proporcao": partes,
        "percentual": fracao * Decimal("100"),
        "kg_total": kg,
        "kg_total_margem": kg_com_margem,
        "embalagem_kg": emb,
        "embalagens_total": _ceil_div(kg, emb) if emb else None,
        "embalagens_total_margem": _ceil_div(kg_com_margem, emb) if emb else None,
        "origem": origem,
    }


def explodir_componentes_quimico(material: Any, kg_total: Decimal,
                                  kg_total_margem: Decimal,
                                  embalagem_padrao_kg: Decimal | None = None) -> list[dict]:
    """Return registered mixture parts or infer component shares from the ratio field."""
    if material is None:
        return []

    componentes = []
    relacao = _attr(material, "componentes_mistura", None)
    if relacao is not None:
        if isinstance(relacao, (list, tuple)):
            componentes = list(relacao)
        else:
            try:
                componentes = list(relacao.select_related("componente").all())
            except (AttributeError, TypeError):
                try:
                    componentes = list(relacao.all())
                except (AttributeError, TypeError):
                    componentes = []

    registrados = []
    for item in componentes:
        prop = _attr(item, "proporcao", None)
        try:
            valor = Decimal(str(prop).replace(",", "."))
        except (InvalidOperation, TypeError, ValueError):
            continue
        if valor.is_finite() and valor > 0:
            registrados.append((item, valor))

    if registrados:
        soma = sum((valor for _, valor in registrados), Decimal("0"))
        resultado = []
        for item, valor in registrados:
            componente = _attr(item, "componente", None)
            try:
                papel = item.get_papel_display()
            except (AttributeError, TypeError):
                papel = str(_attr(item, "papel", "Componente"))
            embalagem = _attr(componente, "quantidade_embalagem", None) or embalagem_padrao_kg
            try:
                embalagem = Decimal(str(embalagem)) if embalagem else None
            except (InvalidOperation, TypeError, ValueError):
                embalagem = None
            resultado.append(_serializar_componente(
                material=componente, papel=papel, partes=valor, soma=soma,
                kg_total=kg_total, kg_margem=kg_total_margem,
                origem="componentes_mistura", embalagem_kg=embalagem,
            ))
        return resultado

    partes = parsear_proporcao_mistura(_attr(material, "proporcao_mistura", ""))
    if not partes:
        return []
    soma = sum(partes, Decimal("0"))
    nomes = _nome_material(material).split(" + ") if len(partes) == 2 else []
    papis = ["resina", "endurecedor", "aditivo"]
    return [
        _serializar_componente(
            material=None, papel=papis[min(i, len(papis)-1)], partes=valor, soma=soma,
            kg_total=kg_total, kg_margem=kg_total_margem,
            origem="proporcao_mistura", nome=nomes[i].strip() if i < len(nomes) else f"Componente {chr(65+i)}",
            codigo=None, material_id=None,
        )
        for i, valor in enumerate(partes)
    ]
