"""
Conversão de metragem linear para massa (kg) em Papel / Filme Isolante
quando o rendimento linear `metros_por_kg` (m/kg) estiver cadastrado.

Fórmula:
    massa_kg = metros ÷ metros_por_kg
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def obter_metros_por_kg_isolacao(material: Any) -> Decimal | None:
    """
    Retorna `metros_por_kg` (> 0) de um material de isolação na categoria `papel_filme`
    (ou dict/mock compatível). Retorna `None` para outras categorias ou valor ausente/inválido.
    """
    if material is None:
        return None
    categoria = (
        material.get("categoria")
        if isinstance(material, dict)
        else getattr(material, "categoria", None)
    )
    if categoria not in (None, "") and str(categoria).strip() != "papel_filme":
        return None

    raw = (
        material.get("metros_por_kg")
        if isinstance(material, dict)
        else getattr(material, "metros_por_kg", None)
    )
    if raw in (None, "") or isinstance(raw, bool):
        return None
    try:
        valor = Decimal(str(raw).strip().replace(",", "."))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not valor.is_finite() or valor <= 0:
        return None
    return valor


def anexar_massa_isolacao(resultado: dict[str, Any], material: Any = None) -> dict[str, Any]:
    """
    Quando o material possui `metros_por_kg > 0` (Papel / Filme Isolante) e o resultado
    é calculável com metragem, anexa `metros_por_kg`, `kg_total`, `kg_total_margem` e
    define `unidade_principal = "kg"`.
    """
    if not isinstance(resultado, dict) or resultado.get("calculavel") is False:
        return resultado
    mat = material if material is not None else resultado.get("material")
    metros_por_kg = obter_metros_por_kg_isolacao(mat)
    if metros_por_kg is None:
        return resultado

    raw_calc = resultado.get("metros_total")
    raw_marg = resultado.get("metros_total_margem")
    if raw_calc is None:
        return resultado
    try:
        m_calc = Decimal(str(raw_calc))
        m_marg = Decimal(str(raw_marg if raw_marg is not None else raw_calc))
    except (InvalidOperation, TypeError, ValueError):
        return resultado
    if not m_calc.is_finite() or not m_marg.is_finite():
        return resultado

    resultado["metros_por_kg"] = metros_por_kg
    resultado["kg_total"] = m_calc / metros_por_kg
    resultado["kg_total_margem"] = m_marg / metros_por_kg
    resultado["unidade_principal"] = "kg"
    if resultado.get("aviso") and "comprimento do rolo" in str(resultado["aviso"]).lower():
        resultado["aviso"] = None
    return resultado
