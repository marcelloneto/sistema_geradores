from decimal import Decimal, InvalidOperation

from django.db.models import Prefetch

from calculos.calculos.massa_isolacao import obter_metros_por_kg_isolacao
from calculos.calculos.rolos_fita import ceil_div_decimal

_UNIDADES = {
    "rl": "rolos", "rolo": "rolos", "rolos": "rolos",
    "un": "un.", "un.": "un.", "und": "un.", "unidade": "un.",
    "gl": "galões", "galão": "galões", "galões": "galões",
    "lata": "latas", "latas": "latas",
    "l": "L", "litro": "L", "litros": "L",
}
_FORMATO_INTEIRO = "#,##0"


def decimal_finito(valor):
    if valor is None or valor == "":
        return None
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return numero if numero.is_finite() else None


def obter_cadastro_comercial(itens):
    ids = {item.get("material_id") for item in itens} - {None}
    if not ids:
        return {}

    from materiais.models import Material, PrecoFornecedorMaterial

    return Material.objects.select_related(
        "resinaverniz", "isolacao", "fita", "termorretratil",
    ).prefetch_related(
        Prefetch(
            "precos_fornecedores",
            queryset=PrecoFornecedorMaterial.objects.filter(ativo=True).select_related("unidade_preco"),
        ),
    ).in_bulk(ids)


def quantidades_comerciais(item, material):
    """Retorna a linha com as duas quantidades na mesma unidade."""
    cotacao = material.unidade_preco_vigente if material is not None else None
    simbolo = cotacao.simbolo.strip() if cotacao else ""
    unidade = _UNIDADES.get(simbolo.lower(), simbolo)
    base = item["unidade"]
    calculada, recomendada = item["quantidade"], item["recomendada"]
    perda = item.get("perda_metros") or Decimal(0)

    if not unidade:
        unidade = "rolos" if base == "m" and item.get("rolos_recomendados") is not None else base
    if unidade == base:
        saida = {**item, "recomendada": recomendada + perda if base == "m" else recomendada}
        if simbolo and item.get("pendencia_rolo"):
            sufixo = f" ({item['pendencia_rolo']})"
            saida["aplicacoes"] = [aplicacao.removesuffix(sufixo) for aplicacao in item["aplicacoes"]]
        return saida

    if base in ("m", "kg") and (unidade == "rolos" or (unidade == "un." and base == "m")):
        rolos = item.get("rolos_calculados")
        if rolos is not None:
            return _quantidades(item, "rolos", rolos, item["rolos_recomendados"], item["formato_rolos"])
        if unidade == "rolos" and item.get("comprimento_rolo_m"):
            comprimento = item["comprimento_rolo_m"]
            return _quantidades(
                item, unidade, ceil_div_decimal(calculada, comprimento),
                ceil_div_decimal(recomendada, comprimento), _FORMATO_INTEIRO,
            )

    especifico = material.instancia_especifica if material is not None else None
    metros_por_kg = obter_metros_por_kg_isolacao(especifico)
    if base == "kg":
        if unidade in ("g", "t"):
            fator = Decimal(1000) if unidade == "g" else Decimal("0.001")
            return _quantidades(item, unidade, calculada * fator, recomendada * fator)
        if unidade == "m" and metros_por_kg:
            return _quantidades(item, unidade, calculada * metros_por_kg, recomendada * metros_por_kg)
        if unidade == "L":
            densidade = decimal_finito(getattr(especifico, "densidade_kg_m3", None))
            if densidade and densidade > 0:
                fator = Decimal(1000) / densidade
                return _quantidades(item, unidade, calculada * fator, recomendada * fator)
        if unidade in ("un.", "galões", "latas"):
            embalagem = decimal_finito(getattr(especifico, "quantidade_embalagem", None))
            if embalagem and embalagem > 0:
                return _quantidades(
                    item, unidade, ceil_div_decimal(calculada, embalagem),
                    ceil_div_decimal(recomendada, embalagem), _FORMATO_INTEIRO,
                )
    elif base == "m":
        if unidade in ("kg", "g") and metros_por_kg:
            fator = (Decimal(1000) if unidade == "g" else Decimal(1)) / metros_por_kg
            return _quantidades(item, unidade, calculada * fator, (recomendada + perda) * fator)

    return {
        **item,
        "aplicacoes": [*item["aplicacoes"], f"Conversão para {simbolo} pendente no cadastro"],
    }


def _quantidades(item, unidade, calculada, recomendada, formato=None):
    return {
        **item,
        "unidade": unidade,
        "quantidade": calculada,
        "recomendada": recomendada,
        "formato_quantidade": formato or item["formato_quantidade"],
    }
