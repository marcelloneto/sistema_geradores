"""Helper interno para referenciar parâmetros pendentes de materiais persistidos."""

from __future__ import annotations

from typing import Any, Iterable

from django.db.models import Model


def referencia_cadastro_material(
    material: Any,
    campos: Iterable[str],
) -> dict[str, Any] | None:
    """Retorna referência interna leve apenas para instâncias Django persistidas."""
    if not isinstance(material, Model) or not getattr(material, "pk", None):
        return None

    limpos: list[str] = []
    vistos: set[str] = set()
    for campo in campos:
        if not isinstance(campo, str):
            continue
        nome = campo.strip()
        if not nome or nome in vistos:
            continue
        vistos.add(nome)
        limpos.append(nome)

    if not limpos:
        return None

    return {
        "material_id": material.pk,
        "campos": limpos,
    }
