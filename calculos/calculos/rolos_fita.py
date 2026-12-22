"""
Cálculo compartilhado de conversão linear de fitas em rolos com reserva de perda
de 2 m por peça (bobina multiespira ou barra Roebel).

A fita aproveitável de um rolo pode seguir para a peça seguinte; a reserva de
perda acumulada do lote (2 m × quantidade de peças atendidas) é arredondada
separadamente para rolos inteiros e somada aos rolos equivalentes de consumo
antes do teto final de compra.
"""

from __future__ import annotations

from collections import OrderedDict
from decimal import Decimal, InvalidOperation
from typing import Any

PERDA_FITA_POR_PECA_M = Decimal("2")
POLITICA_ROLOS_PADRAO = "legado"
POLITICA_ROLOS_PERDA_FIXA = "perda_fixa_2m"


def _dec(valor: Any, default: Decimal = Decimal("0")) -> Decimal:
    if valor is None or valor == "":
        return default
    if isinstance(valor, Decimal):
        return valor if valor.is_finite() else default
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        return default
    return numero if numero.is_finite() else default


def ceil_div_decimal(numerador: Decimal, denominador: Decimal) -> int:
    """Teto exato de numerador ÷ denominador usando resto Decimal sem erro de dízima."""
    if numerador <= 0 or denominador <= 0:
        return 0
    quociente, resto = divmod(numerador, denominador)
    return int(quociente) + (1 if resto > 0 else 0)


def chave_material_fita(material: Any) -> tuple[str, Any]:
    if isinstance(material, dict):
        material_id = material.get("pk") or material.get("id")
        nome = str(material.get("nome") or "").strip().casefold()
    else:
        material_id = getattr(material, "pk", None) or getattr(material, "id", None)
        nome = str(getattr(material, "nome", "") or "").strip().casefold()
    if material_id is not None:
        return ("id", material_id)
    if nome:
        return ("nome", nome)
    return ("obj", id(material))


def nome_material_fita(material: Any) -> str:
    if isinstance(material, dict):
        return str(material.get("nome") or "").strip()
    if material is None:
        return ""
    return str(getattr(material, "nome", None) or material).strip()


def calcular_rolos_fita_com_perda(
    *,
    metros_total: Any,
    metros_total_margem: Any,
    quantidade_pecas: int,
    comprimento_rolo_m: Any,
    perda_por_peca_m: Decimal = PERDA_FITA_POR_PECA_M,
) -> dict[str, Any]:
    """
    Calcula perda acumulada, rolos equivalentes, rolos extras por perda e rolos
    inteiros para compra (sem e com margem) mantendo precisão integral Decimal.
    """
    m_total = max(Decimal("0"), _dec(metros_total))
    m_margem = max(Decimal("0"), _dec(metros_total_margem))
    comp_rolo = max(Decimal("0"), _dec(comprimento_rolo_m))
    perda_unit = max(Decimal("0"), _dec(perda_por_peca_m, PERDA_FITA_POR_PECA_M))
    qtd_raw = max(0, int(quantidade_pecas or 0))

    # Grupo com zero peças ou aplicação sem consumo não gera perda.
    tem_consumo = m_total > 0 or m_margem > 0
    qtd_efetiva = qtd_raw if (qtd_raw > 0 and tem_consumo) else 0
    perda_metros = perda_unit * Decimal(qtd_efetiva) if qtd_efetiva > 0 else Decimal("0")

    if not tem_consumo or qtd_efetiva == 0:
        rolos_disponiveis = comp_rolo > 0
        return {
            "politica_rolos": POLITICA_ROLOS_PERDA_FIXA,
            "perda_por_peca_m": perda_unit,
            "quantidade_pecas": 0,
            "comprimento_rolo_m": comp_rolo,
            "metros_total": m_total,
            "metros_total_margem": m_margem,
            "perda_metros": Decimal("0"),
            "rolos_disponiveis": rolos_disponiveis,
            "rolos_equivalentes_consumo": Decimal("0") if rolos_disponiveis else None,
            "rolos_equivalentes_consumo_margem": Decimal("0") if rolos_disponiveis else None,
            "rolos_extras_perda": 0 if rolos_disponiveis else None,
            "rolos_equivalentes_total": Decimal("0") if rolos_disponiveis else None,
            "rolos_equivalentes_total_margem": Decimal("0") if rolos_disponiveis else None,
            "rolos_total": 0,
            "rolos_total_margem": 0,
        }

    if comp_rolo <= 0:
        return {
            "politica_rolos": POLITICA_ROLOS_PERDA_FIXA,
            "perda_por_peca_m": perda_unit,
            "quantidade_pecas": qtd_efetiva,
            "comprimento_rolo_m": Decimal("0"),
            "metros_total": m_total,
            "metros_total_margem": m_margem,
            "perda_metros": perda_metros,
            "rolos_disponiveis": False,
            "rolos_equivalentes_consumo": None,
            "rolos_equivalentes_consumo_margem": None,
            "rolos_extras_perda": None,
            "rolos_equivalentes_total": None,
            "rolos_equivalentes_total_margem": None,
            "rolos_total": 0,
            "rolos_total_margem": 0,
        }

    rolos_eq_consumo = m_total / comp_rolo
    rolos_eq_consumo_margem = m_margem / comp_rolo
    rolos_extras_perda = ceil_div_decimal(perda_metros, comp_rolo)

    rolos_eq_total = rolos_eq_consumo + Decimal(rolos_extras_perda)
    rolos_eq_total_margem = rolos_eq_consumo_margem + Decimal(rolos_extras_perda)

    # Como rolos_extras_perda é inteiro, ceil(consumo/rolo + extras) == ceil(consumo/rolo) + extras.
    rolos_total = ceil_div_decimal(m_total, comp_rolo) + rolos_extras_perda
    rolos_total_margem = ceil_div_decimal(m_margem, comp_rolo) + rolos_extras_perda

    return {
        "politica_rolos": POLITICA_ROLOS_PERDA_FIXA,
        "perda_por_peca_m": perda_unit,
        "quantidade_pecas": qtd_efetiva,
        "comprimento_rolo_m": comp_rolo,
        "metros_total": m_total,
        "metros_total_margem": m_margem,
        "perda_metros": perda_metros,
        "rolos_disponiveis": True,
        "rolos_equivalentes_consumo": rolos_eq_consumo,
        "rolos_equivalentes_consumo_margem": rolos_eq_consumo_margem,
        "rolos_extras_perda": rolos_extras_perda,
        "rolos_equivalentes_total": rolos_eq_total,
        "rolos_equivalentes_total_margem": rolos_eq_total_margem,
        "rolos_total": rolos_total,
        "rolos_total_margem": rolos_total_margem,
    }


def consolidar_rolos_fitas(
    resultados: list[dict[str, Any]],
    *,
    perda_por_peca_m: Decimal = PERDA_FITA_POR_PECA_M,
) -> dict[str, Any]:
    """
    Consolida resultados de uma mesma finalidade agrupando por (material, comprimento_rolo_m).
    Metragem e quantidade de peças são somadas antes de calcular a reserva inteira de perda
    e o teto final de compra de cada grupo de compra.
    """
    grupos: OrderedDict[tuple[tuple[str, Any], Decimal], dict[str, Any]] = OrderedDict()

    for item in resultados:
        if not isinstance(item, dict) or not item.get("calculavel"):
            continue
        m_total = max(Decimal("0"), _dec(item.get("metros_total")))
        m_margem = max(Decimal("0"), _dec(item.get("metros_total_margem")))
        if m_total <= 0 and m_margem <= 0:
            continue
        qtd = max(
            0,
            int(
                item.get("quantidade_pecas")
                if item.get("quantidade_pecas") is not None
                else (
                    item.get("n_barras")
                    or (item.get("base_calculo") or {}).get("n_bobinas")
                    or 0
                )
            ),
        )
        if qtd <= 0:
            continue
        material = item.get("material")
        comp_rolo = max(
            Decimal("0"),
            _dec(
                item.get("comprimento_rolo_m")
                or (item.get("base_calculo") or {}).get("comprimento_rolo_m")
            ),
        )
        chave = (chave_material_fita(material), comp_rolo)
        if chave not in grupos:
            grupos[chave] = {
                "material": material,
                "material_nome": nome_material_fita(material),
                "comprimento_rolo_m": comp_rolo,
                "metros_total": Decimal("0"),
                "metros_total_margem": Decimal("0"),
                "quantidade_pecas": 0,
            }
        grupos[chave]["metros_total"] += m_total
        grupos[chave]["metros_total_margem"] += m_margem
        grupos[chave]["quantidade_pecas"] += qtd

    if not grupos:
        return {
            "politica_rolos": POLITICA_ROLOS_PERDA_FIXA,
            "perda_por_peca_m": perda_por_peca_m,
            "quantidade_pecas": 0,
            "comprimento_rolo_m": None,
            "metros_total": Decimal("0"),
            "metros_total_margem": Decimal("0"),
            "perda_metros": Decimal("0"),
            "rolos_disponiveis": False,
            "parcial": False,
            "materiais_pendentes": [],
            "rolos_equivalentes_consumo": None,
            "rolos_equivalentes_consumo_margem": None,
            "rolos_extras_perda": None,
            "rolos_equivalentes_total": None,
            "rolos_equivalentes_total_margem": None,
            "rolos_total": 0,
            "rolos_total_margem": 0,
            "subgrupos": [],
        }

    subgrupos: list[dict[str, Any]] = []
    materiais_pendentes: list[str] = []
    metros_total_geral = Decimal("0")
    metros_margem_geral = Decimal("0")
    perda_geral = Decimal("0")
    qtd_geral = 0

    rolos_extras_soma = 0
    rolos_total_soma = 0
    rolos_margem_soma = 0
    grupos_com_rolo = 0

    for grupo in grupos.values():
        calculado = calcular_rolos_fita_com_perda(
            metros_total=grupo["metros_total"],
            metros_total_margem=grupo["metros_total_margem"],
            quantidade_pecas=grupo["quantidade_pecas"],
            comprimento_rolo_m=grupo["comprimento_rolo_m"],
            perda_por_peca_m=perda_por_peca_m,
        )
        calculado["material_nome"] = grupo["material_nome"]
        subgrupos.append(calculado)

        metros_total_geral += calculado["metros_total"]
        metros_margem_geral += calculado["metros_total_margem"]
        perda_geral += calculado["perda_metros"]
        qtd_geral += calculado["quantidade_pecas"]

        if calculado["rolos_disponiveis"]:
            grupos_com_rolo += 1
            rolos_extras_soma += int(calculado["rolos_extras_perda"] or 0)
            rolos_total_soma += int(calculado["rolos_total"] or 0)
            rolos_margem_soma += int(calculado["rolos_total_margem"] or 0)
        else:
            nome_pend = grupo["material_nome"] or "Material sem nome"
            if nome_pend not in materiais_pendentes:
                materiais_pendentes.append(nome_pend)

    parcial = grupos_com_rolo > 0 and len(materiais_pendentes) > 0
    todos_disponiveis = grupos_com_rolo > 0 and len(materiais_pendentes) == 0

    unico = subgrupos[0] if len(subgrupos) == 1 else None
    comp_unico = unico["comprimento_rolo_m"] if (unico and unico["comprimento_rolo_m"] > 0) else None

    return {
        "politica_rolos": POLITICA_ROLOS_PERDA_FIXA,
        "perda_por_peca_m": perda_por_peca_m,
        "quantidade_pecas": qtd_geral,
        "comprimento_rolo_m": comp_unico,
        "metros_total": metros_total_geral,
        "metros_total_margem": metros_margem_geral,
        "perda_metros": perda_geral,
        "rolos_disponiveis": todos_disponiveis,
        "parcial": parcial,
        "materiais_pendentes": materiais_pendentes,
        "rolos_equivalentes_consumo": unico["rolos_equivalentes_consumo"] if (unico and todos_disponiveis) else None,
        "rolos_equivalentes_consumo_margem": (
            unico["rolos_equivalentes_consumo_margem"] if (unico and todos_disponiveis) else None
        ),
        "rolos_extras_perda": rolos_extras_soma if grupos_com_rolo > 0 else None,
        "rolos_equivalentes_total": unico["rolos_equivalentes_total"] if (unico and todos_disponiveis) else None,
        "rolos_equivalentes_total_margem": (
            unico["rolos_equivalentes_total_margem"] if (unico and todos_disponiveis) else None
        ),
        "rolos_total": rolos_total_soma if grupos_com_rolo > 0 else 0,
        "rolos_total_margem": rolos_margem_soma if grupos_com_rolo > 0 else 0,
        "subgrupos": subgrupos,
    }
