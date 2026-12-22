"""
Cálculo de insumos de consumo automático da Etapa 1 — Corte de condutores + Limpeza de pontas.

Regras:
- Fita crepe (Roebel simples e dupla): teto(total_barras / 10) rolos.
- Fita crepe (Multiespiras e Cavalete): teto(total_bobinas / 5) rolos.
- Escova rotativa (exclusiva de Roebel simples e dupla): teto(total_condutores / 300) pares.

Todas as capacidades são fixas por lote consolidado, sem coeficiente de segurança ou perda adicional.
"""

from __future__ import annotations

from typing import Any

CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS = 10
CAPACIDADE_FITA_CREPE_BOBINAS = 5
CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES = 300
ESCOVAS_POR_PAR = 2


def _parse_inteiro_nao_negativo(valor: Any) -> int | None:
    """Converte inteiros não negativos rejeitando booleanos, None, frações e negativos."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor if valor >= 0 else None
    try:
        texto = str(valor).strip()
        if not texto:
            return None
        numero = int(texto)
    except (TypeError, ValueError):
        return None
    return numero if numero >= 0 else None


def _parse_inteiro_positivo(valor: Any) -> int | None:
    numero = _parse_inteiro_nao_negativo(valor)
    if numero is None or numero <= 0:
        return None
    return numero


def _teto_divisao(total: int, capacidade: int) -> int:
    """Retorna ceil(total / capacidade) em aritmética inteira exata."""
    if total <= 0:
        return 0
    return (total + capacidade - 1) // capacidade


def calcular_fita_crepe_roebel(qtd_fundo: Any, qtd_topo: Any) -> dict[str, Any]:
    """Calcula rolos de fita crepe para barras Roebel sobre o lote consolidado (fundo + topo)."""
    barras_fundo = _parse_inteiro_nao_negativo(qtd_fundo)
    barras_topo = _parse_inteiro_nao_negativo(qtd_topo)

    lados_invalidos = []
    if barras_fundo is None:
        lados_invalidos.append("Barra de Fundo")
    if barras_topo is None:
        lados_invalidos.append("Barra de Topo")

    if lados_invalidos:
        lados_txt = " e ".join(lados_invalidos)
        return {
            "calculavel": False,
            "quantidade": None,
            "unidade": "rolo",
            "capacidade": CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS,
            "base_tipo": "barras",
            "quantidade_pecas": None,
            "barras_fundo": barras_fundo,
            "barras_topo": barras_topo,
            "motivo_indisponivel": f"Quantidade de barras indisponível ou inválida em {lados_txt}.",
        }

    total_barras = barras_fundo + barras_topo
    rolos = _teto_divisao(total_barras, CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS)
    return {
        "calculavel": True,
        "quantidade": rolos,
        "unidade": "rolo",
        "capacidade": CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS,
        "base_tipo": "barras",
        "quantidade_pecas": total_barras,
        "barras_fundo": barras_fundo,
        "barras_topo": barras_topo,
        "motivo_indisponivel": None,
    }


def calcular_fita_crepe_bobinas(quantidade_bobinas: Any) -> dict[str, Any]:
    """Calcula rolos de fita crepe para bobinas Multiespiras e Cavalete sobre o total consolidado."""
    total_bobinas = _parse_inteiro_nao_negativo(quantidade_bobinas)
    if total_bobinas is None:
        return {
            "calculavel": False,
            "quantidade": None,
            "unidade": "rolo",
            "capacidade": CAPACIDADE_FITA_CREPE_BOBINAS,
            "base_tipo": "bobinas",
            "quantidade_pecas": None,
            "motivo_indisponivel": "Quantidade efetiva de bobinas indisponível ou inválida.",
        }

    rolos = _teto_divisao(total_bobinas, CAPACIDADE_FITA_CREPE_BOBINAS)
    return {
        "calculavel": True,
        "quantidade": rolos,
        "unidade": "rolo",
        "capacidade": CAPACIDADE_FITA_CREPE_BOBINAS,
        "base_tipo": "bobinas",
        "quantidade_pecas": total_bobinas,
        "motivo_indisponivel": None,
    }


def calcular_escova_rotativa_roebel(
    qtd_fundo: Any,
    qtd_topo: Any,
    n_cond_fundo: Any,
    n_cond_topo: Any,
) -> dict[str, Any]:
    """
    Calcula escovas rotativas em quantidade unitária para barras Roebel.
    Soma todos os condutores físicos de fundo e topo, calcula os pares inteiros
    (capacidade de 300 condutores por par) e converte para unidades (2 escovas por par).
    """
    barras_fundo = _parse_inteiro_nao_negativo(qtd_fundo)
    barras_topo = _parse_inteiro_nao_negativo(qtd_topo)

    lados_qtd_invalidos = []
    if barras_fundo is None:
        lados_qtd_invalidos.append("Barra de Fundo")
    if barras_topo is None:
        lados_qtd_invalidos.append("Barra de Topo")

    if lados_qtd_invalidos:
        lados_txt = " e ".join(lados_qtd_invalidos)
        return {
            "calculavel": False,
            "quantidade": None,
            "pares": None,
            "unidade": "un.",
            "capacidade": CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES,
            "unidades_por_par": ESCOVAS_POR_PAR,
            "lados": {
                "fundo": {
                    "rotulo": "Barra de Fundo",
                    "barras": barras_fundo,
                    "condutores_por_barra": _parse_inteiro_positivo(n_cond_fundo),
                    "subtotal_condutores": None,
                },
                "topo": {
                    "rotulo": "Barra de Topo",
                    "barras": barras_topo,
                    "condutores_por_barra": _parse_inteiro_positivo(n_cond_topo),
                    "subtotal_condutores": None,
                },
            },
            "total_condutores": None,
            "motivo_indisponivel": f"Quantidade de barras indisponível ou inválida em {lados_txt}.",
        }

    lados: dict[str, dict[str, Any]] = {}
    lados_sem_condutores: list[str] = []
    total_condutores = 0

    for chave, rotulo, barras, n_cond_raw in (
        ("fundo", "Barra de Fundo", barras_fundo, n_cond_fundo),
        ("topo", "Barra de Topo", barras_topo, n_cond_topo),
    ):
        cond_barra = _parse_inteiro_positivo(n_cond_raw)
        if barras == 0:
            lados[chave] = {
                "rotulo": rotulo,
                "barras": 0,
                "condutores_por_barra": cond_barra,
                "subtotal_condutores": 0,
            }
            continue

        if cond_barra is None:
            lados_sem_condutores.append(rotulo)
            lados[chave] = {
                "rotulo": rotulo,
                "barras": barras,
                "condutores_por_barra": None,
                "subtotal_condutores": None,
            }
            continue

        subtotal = barras * cond_barra
        total_condutores += subtotal
        lados[chave] = {
            "rotulo": rotulo,
            "barras": barras,
            "condutores_por_barra": cond_barra,
            "subtotal_condutores": subtotal,
        }

    if lados_sem_condutores:
        lados_txt = " e ".join(lados_sem_condutores)
        return {
            "calculavel": False,
            "quantidade": None,
            "pares": None,
            "unidade": "un.",
            "capacidade": CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES,
            "unidades_por_par": ESCOVAS_POR_PAR,
            "lados": lados,
            "total_condutores": None,
            "motivo_indisponivel": (
                f"Contagem de condutores por barra ausente, zerada ou inválida em {lados_txt}."
            ),
        }

    pares = _teto_divisao(total_condutores, CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES)
    quantidade_unidades = pares * ESCOVAS_POR_PAR
    return {
        "calculavel": True,
        "quantidade": quantidade_unidades,
        "pares": pares,
        "unidade": "un.",
        "capacidade": CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES,
        "unidades_por_par": ESCOVAS_POR_PAR,
        "lados": lados,
        "total_condutores": total_condutores,
        "motivo_indisponivel": None,
    }


def calcular_insumos_corte_roebel(
    qtd_fundo: Any,
    qtd_topo: Any,
    n_cond_fundo: Any,
    n_cond_topo: Any,
) -> dict[str, dict[str, Any]]:
    """Retorna os insumos calculados da Etapa 1 para barras Roebel (simples e duplas)."""
    return {
        "fita_crepe": calcular_fita_crepe_roebel(qtd_fundo, qtd_topo),
        "escova_rotativa": calcular_escova_rotativa_roebel(
            qtd_fundo, qtd_topo, n_cond_fundo, n_cond_topo
        ),
    }


def calcular_insumos_corte_bobinas(quantidade_bobinas: Any) -> dict[str, dict[str, Any]]:
    """Retorna os insumos calculados da Etapa 1 para bobinas Multiespiras e Cavalete (sem escova)."""
    return {
        "fita_crepe": calcular_fita_crepe_bobinas(quantidade_bobinas),
    }
