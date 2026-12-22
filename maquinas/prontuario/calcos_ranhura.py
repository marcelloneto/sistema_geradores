from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from cadastros.models import CalcoRanhura, DadosPerifericos


POSICOES = {choice for choice, _ in CalcoRanhura.Posicao.choices}


def _serializar_calcos_ranhura(perifericos: DadosPerifericos) -> list[dict[str, Any]]:
    return [
        {
            "id": item.pk,
            "posicao": item.posicao,
            "espessura_mm": str(item.espessura_mm),
            "quantidade": str(item.quantidade),
            "ordem": item.ordem,
            "total_mm": str(item.espessura_mm * item.quantidade),
        }
        for item in perifericos.calcos_ranhura.all()
    ]


def _validar_calcos_ranhura(perifericos: DadosPerifericos, dados: Any):
    if not isinstance(dados, list):
        return None, {"calcos_ranhura": ["Informe uma lista de cal\u00e7os v\u00e1lida."]}
    if len(dados) > 100:
        return None, {"calcos_ranhura": ["O limite \u00e9 de 100 registros de cal\u00e7os por m\u00e1quina."]}

    preparados: list[dict[str, Any]] = []
    erros: dict[str, list[str]] = {}
    for indice, item in enumerate(dados, start=1):
        prefixo = f"calcos_ranhura.{indice}"
        if not isinstance(item, dict):
            erros[prefixo] = ["Registro invalido."]
            continue
        posicao = str(item.get("posicao") or "")
        if posicao not in POSICOES:
            erros[prefixo + ".posicao"] = ["Selecione fundo, meio ou topo."]
        try:
            espessura = Decimal(str(item.get("espessura_mm", "")).strip().replace(",", "."))
            if not espessura.is_finite() or espessura <= 0 or espessura >= Decimal("10000") or espessura.as_tuple().exponent < -3:
                raise InvalidOperation
        except (InvalidOperation, ValueError, TypeError):
            erros[prefixo + ".espessura_mm"] = ["Informe uma espessura positiva com at\u00e9 tr\u00eas casas decimais."]
            espessura = Decimal("0")
        try:
            quantidade_raw = str(item.get("quantidade", "")).strip()
            quantidade = int(quantidade_raw)
            if quantidade_raw != str(quantidade) or quantidade <= 0 or quantidade > 1000000:
                raise ValueError
        except (ValueError, TypeError):
            erros[prefixo + ".quantidade"] = ["Informe uma quantidade inteira maior que zero."]
            quantidade = 1
        preparados.append({
            "posicao": posicao,
            "espessura_mm": espessura,
            "quantidade": quantidade,
        })
    return (None if erros else preparados), erros


def _salvar_calcos_ranhura(perifericos: DadosPerifericos, preparados: list[dict[str, Any]]) -> None:
    CalcoRanhura.objects.filter(dados_perifericos=perifericos).delete()
    ordens: dict[str, int] = {posicao: 0 for posicao in POSICOES}
    registros = []
    for item in preparados:
        posicao = item["posicao"]
        registros.append(CalcoRanhura(
            dados_perifericos=perifericos,
            posicao=posicao,
            espessura_mm=item["espessura_mm"],
            quantidade=item["quantidade"],
            ordem=ordens[posicao],
        ))
        ordens[posicao] += 1
    CalcoRanhura.objects.bulk_create(registros)
