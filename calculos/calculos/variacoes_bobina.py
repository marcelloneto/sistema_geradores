from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def _campo(registro: Any, nome: str, default=None):
    if isinstance(registro, dict):
        return registro.get(nome, default)
    return getattr(registro, nome, default)


def _decimal(valor: Any, nome: str, *, opcional: bool = False, zero_permitido: bool = False) -> Decimal | None:
    if valor in (None, ""):
        if opcional:
            return None
        raise ValueError(f"Informe {nome}.")
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nome.capitalize()} deve ser numérico.") from None
    if not numero.is_finite() or numero < 0 or (numero == 0 and not zero_permitido) or numero >= Decimal("100000000"):
        regra = "não negativa" if zero_permitido else "maior que zero"
        raise ValueError(f"{nome.capitalize()} deve ser {regra}.")
    if numero.as_tuple().exponent < -2:
        raise ValueError(f"{nome.capitalize()} aceita no máximo duas casas decimais.")
    return numero


def preparar_variacoes_bobina(
    registros: Any,
    *,
    total_bobinas: int,
    sobressalentes: int,
    tipo_bobinado: str,
    espiras_por_bobina: int,
) -> list[dict[str, Any]]:
    """Normaliza medidas, valida a contagem e inclui sobressalentes na bobina mais longa."""
    if not isinstance(registros, (list, tuple)) or not registros or len(registros) > 100:
        raise ValueError("Informe de 1 a 100 tamanhos de bobina.")
    if total_bobinas <= 0:
        raise ValueError("A quantidade total de bobinas deve ser maior que zero.")

    resultado: list[dict[str, Any]] = []
    soma = 0
    for indice, registro in enumerate(registros, start=1):
        passo = str(_campo(registro, "passo", "") or "").strip()
        if not passo or len(passo) > 30:
            raise ValueError(f"Bobina {indice}: informe um passo com até 30 caracteres.")
        try:
            qtd_decimal = Decimal(str(_campo(registro, "quantidade", "")).strip())
            if not qtd_decimal.is_finite() or qtd_decimal != qtd_decimal.to_integral_value():
                raise InvalidOperation
            quantidade = int(qtd_decimal)
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError(f"Bobina {indice}: quantidade deve ser um inteiro maior que zero.") from None
        if quantidade <= 0 or quantidade > 1000000:
            raise ValueError(f"Bobina {indice}: quantidade deve ser um inteiro maior que zero.")

        try:
            reta = _decimal(_campo(registro, "parte_reta_mm"), "parte reta")
            cab_a = _decimal(_campo(registro, "cabeceira_a_mm"), "cabeceira")
            cab_b = Decimal("0") if tipo_bobinado == "cavalete" else _decimal(_campo(registro, "cabeceira_b_mm"), "cabeceira oposta")
            raio = _decimal(_campo(registro, "raio_cabeceira_mm"), "raio da cabeceira", opcional=True, zero_permitido=True)
            ponta = _decimal(_campo(registro, "ponta_mm"), "pontas", opcional=True, zero_permitido=True) or Decimal("0")
        except ValueError as exc:
            raise ValueError(f"Bobina {indice}: {exc}") from None

        comprimento_espira = (Decimal("2") * reta) + (Decimal("2") * (cab_a + cab_b))
        comprimento_cobre = (comprimento_espira * Decimal(max(1, espiras_por_bobina))) + (Decimal("2") * ponta)
        resultado.append({
            "id": _campo(registro, "id"),
            "ordem": indice,
            "passo": passo,
            "quantidade": quantidade,
            "quantidade_sobressalentes": 0,
            "quantidade_total": quantidade,
            "parte_reta_mm": reta,
            "cabeceira_a_mm": cab_a,
            "cabeceira_b_mm": cab_b,
            "raio_cabeceira_mm": raio,
            "ponta_mm": ponta,
            "comprimento_espira_media_mm": comprimento_espira,
            "comprimento_cobre_por_bobina_mm": comprimento_cobre,
        })
        soma += quantidade

    if soma != total_bobinas:
        raise ValueError(f"A soma das quantidades ({soma}) deve ser igual ao total de bobinas ({total_bobinas}).")

    if sobressalentes > 0:
        indice_mais_longa = max(range(len(resultado)), key=lambda i: resultado[i]["comprimento_cobre_por_bobina_mm"])
        resultado[indice_mais_longa]["quantidade_sobressalentes"] = sobressalentes
        resultado[indice_mais_longa]["quantidade_total"] += sobressalentes
    return resultado
