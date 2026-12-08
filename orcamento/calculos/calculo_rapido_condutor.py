from decimal import Decimal, InvalidOperation
import math
import re
from typing import Any, Mapping


_MAX_INSTANCIAS = 100
_CASAS_DECIMAIS = 4


def _arredondar(valor: Decimal, casas: int) -> float:
    convertido = float(valor)
    if not math.isfinite(convertido):
        raise ValueError("O resultado excede o limite numérico suportado.")
    return round(convertido, casas)


def _numero(valor: Any, campo: str, indice: int | None = None) -> Decimal:
    prefixo = f"Instância {indice}: " if indice is not None else ""
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{prefixo}{campo} deve ser numérico.")
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{prefixo}{campo} deve ser numérico.") from exc
    if not numero.is_finite():
        raise ValueError(f"{prefixo}{campo} deve ser finito.")
    return numero


def _inteiro(valor: Any, campo: str, indice: int) -> int:
    if isinstance(valor, bool) or not re.fullmatch(r"[+-]?\d+", str(valor).strip()):
        raise ValueError(f"Instância {indice}: {campo} deve ser um inteiro.")
    return int(valor)


def _validar_campo(
    dados: Mapping[str, Any], campo: str, indice: int, *, inteiro: bool = False,
    minimo: Decimal = Decimal("0"), exclusivo: bool = False,
) -> Decimal | int:
    if campo not in dados or dados[campo] is None or str(dados[campo]).strip() == "":
        raise ValueError(f"Instância {indice}: campo obrigatório '{campo}' ausente.")
    valor = _inteiro(dados[campo], campo, indice) if inteiro else _numero(dados[campo], campo, indice)
    decimal = Decimal(valor)
    if (decimal <= minimo if exclusivo else decimal < minimo):
        comparador = ">" if exclusivo else ">="
        raise ValueError(f"Instância {indice}: {campo} deve ser {comparador} {minimo}.")
    return valor


def calcular_condutor_externo(
    instancias: Any,
    densidade_g_cm3: Any = None,
    casas_decimais: int = _CASAS_DECIMAIS,
) -> dict[str, Any]:
    """Calcula área, comprimentos, volume e massa para grupos externos de bobinas.

    Volume em cm? decorre de área em mm? multiplicada por comprimento em metros:
    1 mm? ? 1 m = 1 cm?.
    """
    if not isinstance(casas_decimais, int) or isinstance(casas_decimais, bool) or casas_decimais < 0:
        raise ValueError("casas_decimais deve ser um inteiro >= 0.")
    if not isinstance(instancias, list) or not instancias:
        raise ValueError("Informe uma lista com ao menos uma instância de bobina.")
    if len(instancias) > _MAX_INSTANCIAS:
        raise ValueError(f"O limite é de {_MAX_INSTANCIAS} instâncias por cálculo.")

    densidade_global = None
    if densidade_g_cm3 is not None:
        densidade_global = _numero(densidade_g_cm3, "densidade_g_cm3")
        if densidade_global <= 0:
            raise ValueError("densidade_g_cm3 deve ser > 0.")

    casas = casas_decimais
    saida: list[dict[str, Any]] = []
    totais = {
        "quantidade_instancias": 0,
        "quantidade_bobinas": 0,
        "comprimento_total_m": Decimal("0"),
        "volume_total_cm3": Decimal("0"),
        "massa_total_kg": Decimal("0"),
    }
    for indice, dados in enumerate(instancias, start=1):
        if not isinstance(dados, Mapping):
            raise ValueError(f"Instância {indice} deve ser um objeto.")
        qtd_bobinas = _validar_campo(dados, "quantidade_bobinas", indice, inteiro=True)
        comprimento = _validar_campo(dados, "comprimento_condutor_m", indice)
        largura = _validar_campo(dados, "largura_mm", indice, minimo=Decimal("0"), exclusivo=True)
        espessura = _validar_campo(dados, "espessura_mm", indice, minimo=Decimal("0"), exclusivo=True)
        condutores = _validar_campo(dados, "condutores_por_bobina", indice, inteiro=True)
        densidade_raw = dados.get("densidade_g_cm3", densidade_global)
        if densidade_raw is None or str(densidade_raw).strip() == "":
            raise ValueError(f"Instância {indice}: informe densidade_g_cm3 global ou nesta instância.")
        densidade = _numero(densidade_raw, "densidade_g_cm3", indice)
        if densidade <= 0:
            raise ValueError(f"Instância {indice}: densidade_g_cm3 deve ser > 0.")

        area = largura * espessura
        comprimento_por_bobina = comprimento * condutores
        comprimento_total = comprimento_por_bobina * qtd_bobinas
        volume = area * comprimento_total
        massa = volume * densidade / Decimal("1000")
        identificacao = str(dados.get("identificacao") or "").strip() or f"Instância {indice}"
        saida.append({
            "indice": indice,
            "identificacao": identificacao,
            "quantidade_bobinas": qtd_bobinas,
            "comprimento_condutor_m": _arredondar(comprimento, casas),
            "largura_mm": _arredondar(largura, casas),
            "espessura_mm": _arredondar(espessura, casas),
            "condutores_por_bobina": condutores,
            "densidade_g_cm3": _arredondar(densidade, casas),
            "area_secao_mm2": _arredondar(area, casas),
            "comprimento_por_bobina_m": _arredondar(comprimento_por_bobina, casas),
            "comprimento_total_m": _arredondar(comprimento_total, casas),
            "volume_total_cm3": _arredondar(volume, casas),
            "massa_total_kg": _arredondar(massa, casas),
        })
        totais["quantidade_instancias"] += 1
        totais["quantidade_bobinas"] += qtd_bobinas
        totais["comprimento_total_m"] += comprimento_total
        totais["volume_total_cm3"] += volume
        totais["massa_total_kg"] += massa

    return {
        "instancias": saida,
        "totais": {
            "quantidade_instancias": totais["quantidade_instancias"],
            "quantidade_bobinas": totais["quantidade_bobinas"],
            "comprimento_total_m": _arredondar(totais["comprimento_total_m"], casas),
            "volume_total_cm3": _arredondar(totais["volume_total_cm3"], casas),
            "massa_total_kg": _arredondar(totais["massa_total_kg"], casas),
        },
    }
