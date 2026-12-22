from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR
from typing import Any

ZERO = Decimal("0")
THOUSAND = Decimal("1000")


def _attr(obj: Any, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default) if obj is not None else default


def _decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return ZERO
    try:
        result = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return result if result.is_finite() else None


def _floor(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_FLOOR))


def _ceil(value: Decimal) -> int:
    return max(0, int(value.to_integral_value(rounding=ROUND_CEILING)))


def _resultado_base(material: Any, n_pernas: int, n_pecas: int) -> dict:
    return {
        "calculavel": False,
        "motivo_indisponivel": None,
        "material": material,
        # Chaves legadas mantidas para os consumidores atuais.
        "n_faixas_barra": 0,
        "metros_barra": ZERO,
        "metros_barra_margem": ZERO,
        "metros_total": ZERO,
        "metros_total_margem": ZERO,
        "rolos_barra": 0,
        "rolos_total": 0,
        "rolos_total_margem": 0,
        # Detalhamento do corte do rolo.
        "n_pernas": n_pernas,
        "tiras_por_peca_cada_lado": max(0, n_pernas * 2),
        "largura_tira_mm": ZERO,
        "altura_tira_mm": ZERO,
        "comprimento_tira_mm": ZERO,
        "pares_rolinhos_por_rolo": 0,
        "sobra_largura_rolo_mm": ZERO,
        "tiras_por_rolinho": 0,
        "tiras_por_rolo_cada_lado": 0,
        "pecas_por_rolo": 0,
        "tiras_total_cada_lado": max(0, n_pecas) * max(0, n_pernas * 2),
        "tiras_total_cada_lado_margem": 0,
        "fracao_rolos_total": ZERO,
        "fracao_rolos_margem": ZERO,
        "aviso": None,
    }


def calcular_manta_antiaderente(
    *,
    material: Any,
    largura_rolo_mm: Any,
    comprimento_rolo_m: Any,
    largura_secao_mm: Any,
    altura_secao_mm: Any,
    comprimento_tira_mm: Any,
    n_pernas: int,
    n_pecas: int,
    fator_margem: Any,
    folga_tira_mm: Any = ZERO,
) -> dict:
    """Calcula pares de tiras A/B obtidos do rolo de manta antiaderente."""
    try:
        n_pernas_int = int(n_pernas)
        n_pecas_int = int(n_pecas)
    except (TypeError, ValueError, OverflowError):
        n_pernas_int = n_pecas_int = 0
    resultado = _resultado_base(material, n_pernas_int, n_pecas_int)

    if material is None:
        resultado["motivo_indisponivel"] = "Selecione um material de manta antiaderente."
        return resultado
    if n_pernas_int <= 0 or n_pecas_int < 0:
        resultado["motivo_indisponivel"] = "A quantidade de pernas e de pecas deve ser valida."
        return resultado

    valores = {
        "largura_rolo": _decimal(largura_rolo_mm),
        "comprimento_rolo": _decimal(comprimento_rolo_m),
        "largura_secao": _decimal(largura_secao_mm),
        "altura_secao": _decimal(altura_secao_mm),
        "comprimento_tira": _decimal(comprimento_tira_mm),
        "folga": _decimal(folga_tira_mm),
        "fator_margem": _decimal(fator_margem),
    }
    if any(value is None for value in valores.values()):
        resultado["motivo_indisponivel"] = "Informe dimensoes numericas e finitas para calcular a manta."
        return resultado

    largura_rolo = valores["largura_rolo"]
    comprimento_rolo = valores["comprimento_rolo"] * THOUSAND
    folga = valores["folga"]
    largura_tira = valores["largura_secao"] + folga
    altura_tira = valores["altura_secao"] + folga
    comprimento_tira = valores["comprimento_tira"]
    fator = valores["fator_margem"]
    resultado.update({
        "largura_tira_mm": largura_tira,
        "altura_tira_mm": altura_tira,
        "comprimento_tira_mm": comprimento_tira,
    })

    if largura_rolo <= 0:
        resultado["motivo_indisponivel"] = "A largura cadastrada do rolo deve ser maior que zero."
        return resultado
    if largura_tira <= 0 or altura_tira <= 0 or comprimento_tira <= 0:
        resultado["motivo_indisponivel"] = "As larguras e o comprimento de corte da manta devem ser maiores que zero."
        return resultado
    if folga < 0 or fator < 0:
        resultado["motivo_indisponivel"] = "A folga e o fator de margem nao podem ser negativos."
        return resultado

    largura_par = largura_tira + altura_tira
    if largura_par > largura_rolo:
        resultado["motivo_indisponivel"] = (
            f"A largura do rolo ({largura_rolo} mm) e menor que a soma das tiras "
            f"de largura e altura da secao ({largura_par} mm)."
        )
        return resultado

    pares_rolinhos = _floor(largura_rolo / largura_par)
    if pares_rolinhos < 1:
        resultado["motivo_indisponivel"] = "O rolo nao comporta um par de tiras da secao."
        return resultado

    sobra_largura = largura_rolo - Decimal(pares_rolinhos) * largura_par
    tiras_por_peca = 2 * n_pernas_int
    metros_barra = (Decimal(tiras_por_peca) / Decimal(pares_rolinhos)) * (comprimento_tira / THOUSAND)
    metros_total = metros_barra * Decimal(n_pecas_int)
    metros_barra_margem = metros_barra * fator
    metros_total_margem = metros_total * fator
    tiras_total = n_pecas_int * tiras_por_peca
    tiras_total_margem = _ceil(Decimal(tiras_total) * fator)

    resultado.update({
        "calculavel": True,
        "motivo_indisponivel": None,
        "n_faixas_barra": pares_rolinhos,
        "metros_barra": metros_barra,
        "metros_barra_margem": metros_barra_margem,
        "metros_total": metros_total,
        "metros_total_margem": metros_total_margem,
        "pares_rolinhos_por_rolo": pares_rolinhos,
        "sobra_largura_rolo_mm": sobra_largura,
        "tiras_total_cada_lado": tiras_total,
        "tiras_total_cada_lado_margem": tiras_total_margem,
    })

    if comprimento_rolo <= 0:
        resultado["aviso"] = "Comprimento do rolo nao cadastrado; os metros foram calculados, mas os rolos nao."
        return resultado
    if comprimento_tira > comprimento_rolo:
        resultado.update({
            "calculavel": False,
            "motivo_indisponivel": (
                f"O comprimento da tira ({comprimento_tira} mm) excede o comprimento "
                f"do rolo cadastrado ({comprimento_rolo} mm)."
            ),
            "metros_barra": ZERO,
            "metros_barra_margem": ZERO,
            "metros_total": ZERO,
            "metros_total_margem": ZERO,
            "tiras_total_cada_lado": 0,
            "tiras_total_cada_lado_margem": 0,
        })
        return resultado

    tiras_por_rolinho = _floor(comprimento_rolo / comprimento_tira)
    tiras_por_rolo = pares_rolinhos * tiras_por_rolinho
    pecas_por_rolo = tiras_por_rolo // tiras_por_peca if tiras_por_peca else 0
    fracao_total = Decimal(tiras_total) / Decimal(tiras_por_rolo) if tiras_por_rolo else ZERO
    fracao_margem = Decimal(tiras_total_margem) / Decimal(tiras_por_rolo) if tiras_por_rolo else ZERO

    resultado.update({
        "tiras_por_rolinho": tiras_por_rolinho,
        "tiras_por_rolo_cada_lado": tiras_por_rolo,
        "pecas_por_rolo": pecas_por_rolo,
        "fracao_rolos_total": fracao_total,
        "fracao_rolos_margem": fracao_margem,
        "rolos_barra": _ceil(Decimal(tiras_por_peca) / Decimal(tiras_por_rolo)) if tiras_por_rolo else 0,
        "rolos_total": _ceil(fracao_total),
        "rolos_total_margem": _ceil(fracao_margem),
    })
    return resultado
