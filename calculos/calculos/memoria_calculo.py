"""
Geração de memória de cálculo por extenso para o helper (ícone de info)
em todos os resultados do motor de cálculos.

Fonte única da verdade: lê diretamente os valores calculados pelo compilador
para montar a fórmula por extenso e a substituição numérica real.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_DOWN
from typing import Any

from calculos.calculos.isolacao_entre_colunas import EXCEDENTE_POR_EXTREMIDADE_MM
from calculos.calculos.isolacao_transposicao import (
    LARGURA_TIRA_TRANSPOSICAO_MM,
    formatar_metros_transposicao,
    formatar_rolos_transposicao,
    rotulo_rolo_exibicao,
)
from calculos.calculos.rolos_fita import PERDA_FITA_POR_PECA_M, POLITICA_ROLOS_PERDA_FIXA


def _dec(valor: Any) -> Decimal | None:
    if valor is None or valor == "":
        return None
    try:
        num = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return num if num.is_finite() else None


def _fmt(valor: Any, casas: int = 2) -> str:
    num = _dec(valor)
    if num is None:
        return "—"
    if casas == 0:
        return f"{int(round(num)):,}".replace(",", ".")
    texto = f"{num:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def _fmt_rolos_eq(valor: Any) -> str:
    """Formata rolos equivalentes preservando indicação de fração (ex.: 97,333… ou 4)."""
    num = _dec(valor)
    if num is None:
        return "—"
    if num == num.to_integral_value():
        return _fmt(num, 0)
    truncado = num.quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    texto = _fmt(truncado, 3)
    if truncado != num:
        return f"{texto}…"
    return texto.rstrip("0").rstrip(",")


def _attr(obj: Any, nome: str, default=None):
    if obj is None:
        return default
    return obj.get(nome, default) if isinstance(obj, dict) else getattr(obj, nome, default)


def _passo(titulo: str, formula: str, substituicao: str) -> dict[str, str]:
    return {"titulo": titulo, "formula": formula, "substituicao": substituicao}


def _fator_lado(lado: Any) -> Decimal:
    fator = _dec(_attr(lado, "fator_margem"))
    if fator is not None and fator > 0:
        return fator
    return Decimal("1")


def _pecas_lado(lado: Any, is_multiespira: bool) -> tuple[int, str, str]:
    if is_multiespira:
        n = int(_attr(lado, "n_bobinas") or 0)
        return n, "bobina", "bobinas"
    n = int(_attr(lado, "n_barras") or 0)
    return n, "barra", "barras"


def _rotulo_rolos_extras(qtd: int) -> str:
    return f"{_fmt(qtd, 0)} {'rolo extra' if qtd == 1 else 'rolos extras'}"


def _anexar_passo_massa_isolacao(
    passos: list[dict[str, str]],
    *,
    metros_calc: Any,
    metros_margem: Any,
    metros_por_kg: Any,
    kg_calc: Any,
    kg_margem: Any,
    sufixo_titulo: str = "",
    precisao_metros_transp: bool = False,
) -> bool:
    """Adiciona o passo de conversão linear -> massa (kg) quando `metros_por_kg` está ativo."""
    m_kg = _dec(metros_por_kg)
    kg_c = _dec(kg_calc)
    if m_kg is None or m_kg <= 0 or kg_c is None:
        return False
    kg_m = _dec(kg_margem) if kg_margem is not None else kg_c
    fmt_m = formatar_metros_transposicao if precisao_metros_transp else (lambda v: _fmt(v))
    sub = f"{fmt_m(metros_calc)} m ÷ {_fmt(m_kg)} m/kg = {_fmt(kg_c)} kg"
    if kg_m is not None and kg_m != kg_c:
        sub = (
            f"Calculado: {sub} | "
            f"Recomendado: {fmt_m(metros_margem)} m ÷ {_fmt(m_kg)} m/kg = {_fmt(kg_m)} kg"
        )
    passos.append(
        _passo(
            f"Massa total necessária (kg){sufixo_titulo}",
            "Metros necessários ÷ Rendimento linear (m/kg)",
            sub,
        )
    )
    return True


def _passos_fita_politica_perda(
    *,
    passos_base: list[dict[str, str]],
    res: dict,
    n_pecas: int,
    sing: str,
    plur: str,
    fator: Decimal,
    comp_rolo: Decimal | None,
    soma_descricao: str | None = None,
) -> tuple[list[dict[str, str]], str | None]:
    """Monta a sequência de passos de consumo, perda fixa (2 m/peça), rolos extras e compra."""
    passos = list(passos_base)
    m_peca = _attr(res, "metros_barra")
    m_total = _dec(_attr(res, "metros_total")) or Decimal("0")
    m_margem = _dec(_attr(res, "metros_total_margem")) or m_total
    perda_unit = _dec(_attr(res, "perda_por_peca_m")) or PERDA_FITA_POR_PECA_M
    qtd_efetiva = int(_attr(res, "quantidade_pecas") if _attr(res, "quantidade_pecas") is not None else n_pecas)
    perda_m = _dec(_attr(res, "perda_metros")) or Decimal("0")
    tem_margem = fator != Decimal("1")

    if soma_descricao:
        passos.append(_passo(
            "Consumo do lote",
            "Soma dos consumos de todos os grupos/lados atendidos por esta fita",
            f"{soma_descricao} = {_fmt(m_total)} m",
        ))
    else:
        passos.append(_passo(
            "Consumo do lote",
            f"Consumo por {sing} × Quantidade de {plur}",
            f"{_fmt(m_peca)} m × {_fmt(n_pecas, 0)} = {_fmt(m_total)} m",
        ))

    if tem_margem:
        passos.append(_passo(
            f"Consumo do lote com margem ({_fmt(fator)}×)",
            "Consumo do lote × Coeficiente de segurança",
            f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
        ))

    if qtd_efetiva <= 0 or (m_total <= 0 and m_margem <= 0):
        passos.append(_passo(
            "Perda estimada do lote",
            f"{_fmt(perda_unit)} m por {sing} × Quantidade de {plur} atendidas",
            "Sem consumo — não gera perda (0,00 m)",
        ))
        return passos, None

    passos.append(_passo(
        "Perda estimada do lote",
        f"{_fmt(perda_unit)} m por {sing} × Quantidade de {plur} atendidas",
        f"{_fmt(perda_unit)} m × {_fmt(qtd_efetiva, 0)} = {_fmt(perda_m)} m",
    ))

    if not comp_rolo or comp_rolo <= 0:
        return (
            passos,
            "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada.",
        )

    rolos_extras = int(_attr(res, "rolos_extras_perda") or 0)
    rolos_eq_total = _attr(res, "rolos_equivalentes_total")
    rolos_eq_total_margem = _attr(res, "rolos_equivalentes_total_margem")
    rolos_compra = int(_attr(res, "rolos_total") or 0)
    rolos_compra_margem = int(_attr(res, "rolos_total_margem") or 0)

    passos.append(_passo(
        "Rolos extras por perda",
        "Arredondar para cima (Perda estimada do lote ÷ Comprimento nominal do rolo)",
        f"teto({_fmt(perda_m)} m ÷ {_fmt(comp_rolo)} m) = {_rotulo_rolos_extras(rolos_extras)}",
    ))

    if not tem_margem:
        passos.append(_passo(
            "Total equivalente com perda",
            "(Consumo do lote ÷ Comprimento nominal do rolo) + Rolos extras por perda",
            f"{_fmt(m_total)} m ÷ {_fmt(comp_rolo)} m + {_fmt(rolos_extras, 0)} = "
            f"{_fmt_rolos_eq(rolos_eq_total)} rolos equivalentes",
        ))
        passos.append(_passo(
            "Rolos inteiros para compra",
            "Arredondar para cima (Total equivalente com perda)",
            f"teto({_fmt_rolos_eq(rolos_eq_total)}) = {_fmt(rolos_compra, 0)} rolos inteiros para compra",
        ))
    else:
        passos.append(_passo(
            "Rolos para compra (sem margem)",
            "Arredondar para cima ((Consumo do lote ÷ Comprimento nominal do rolo) + Rolos extras por perda)",
            f"{_fmt(m_total)} m ÷ {_fmt(comp_rolo)} m + {_fmt(rolos_extras, 0)} = "
            f"{_fmt_rolos_eq(rolos_eq_total)} → teto = {_fmt(rolos_compra, 0)} rolos inteiros",
        ))
        passos.append(_passo(
            f"Total equivalente com perda (margem {_fmt(fator)}×)",
            "(Consumo do lote com margem ÷ Comprimento nominal do rolo) + Rolos extras por perda",
            f"{_fmt(m_margem)} m ÷ {_fmt(comp_rolo)} m + {_fmt(rolos_extras, 0)} = "
            f"{_fmt_rolos_eq(rolos_eq_total_margem)} rolos equivalentes",
        ))
        passos.append(_passo(
            f"Rolos recomendados para compra (margem {_fmt(fator)}×)",
            "Arredondar para cima (Total equivalente com perda com margem)",
            f"teto({_fmt_rolos_eq(rolos_eq_total_margem)}) = {_fmt(rolos_compra_margem, 0)} rolos inteiros para compra",
        ))

    observacao = (
        "A sobra aproveitável de um rolo pode seguir para a próxima peça. "
        f"A reserva de perda ({_fmt(perda_unit)} m por {sing}) é arredondada separadamente em rolos inteiros."
    )
    return passos, observacao


def _memoria_condutor(lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    area_cond = _attr(res, "area_condutor_mm2") or _attr(lado, "area_condutor_mm2")
    area_total = _attr(res, "area_total_barra_mm2") or _attr(res, "area_espira_mm2") or _attr(lado, "area_total_cobre_barra_mm2")
    comp_mm = _attr(lado, "comprimento_total_cobre_mm")
    peso_peca = _attr(res, "peso_barra_kg")
    peso_total = _attr(res, "peso_total_kg")
    peso_margem = _attr(res, "peso_total_margem_kg")
    condutor = _attr(lado, "condutor")
    densidade = _attr(condutor, "densidade_kg_m3") or Decimal("8960")

    passos = []
    if is_multiespira:
        n_cond = _attr(lado, "n_condutores_espira") or 0
        n_esp = _attr(lado, "n_espiras_bobina") or 0
        passos.append(_passo(
            "Área de cobre por espira",
            "Área de um condutor × Condutores por espira",
            f"{_fmt(area_cond)} mm² × {_fmt(n_cond, 0)} = {_fmt(area_total)} mm²",
        ))
        if _attr(lado, "tipo_bobinado") == "cavalete":
            reta, cabeceira = _attr(lado, "H"), _dec(_attr(lado, "G")) or Decimal("0")
            cabeceira += _dec(_attr(lado, "I")) or Decimal("0")
            comp_espira = _attr(lado, "comprimento_espira_media_mm")
            passos.append(_passo(
                "Comprimento de uma espira Cavalete",
                "2 × (Comprimento de uma parte reta + Comprimento de uma cabeceira)",
                f"2 × ({_fmt(reta)} mm + {_fmt(cabeceira)} mm) = {_fmt(comp_espira)} mm",
            ))
            passos.append(_passo(
                "Comprimento de cobre por bobina",
                "(Comprimento de uma espira × Espiras por bobina) + Comprimento das duas pontas",
                f"({_fmt(comp_espira)} mm × {_fmt(n_esp, 0)}) + "
                f"{_fmt(_attr(lado, 'ponta_a'))} mm + {_fmt(_attr(lado, 'ponta_b'))} mm = {_fmt(comp_mm)} mm",
            ))
        passos.append(_passo(
            "Peso de cobre por bobina",
            "(Área de cobre por espira × Comprimento de cobre por bobina ÷ 1.000.000.000) × Densidade do metal",
            f"({_fmt(area_total)} mm² × {_fmt(comp_mm)} mm ÷ 1.000.000.000) × "
            f"{_fmt(densidade, 0)} kg/m³ = {_fmt(peso_peca)} kg",
        ))
    else:
        n_cond = _attr(lado, "n_condutores") or 0
        passos.append(_passo(
            "Área do feixe de cobre",
            "Área de um condutor × Quantidade de condutores por barra",
            f"{_fmt(area_cond)} mm² × {_fmt(n_cond, 0)} = {_fmt(area_total)} mm²",
        ))
        passos.append(_passo(
            "Peso de cobre por barra",
            "(Área do feixe de cobre × Comprimento de cobre por barra ÷ 1.000.000.000) × Densidade do metal",
            f"({_fmt(area_total)} mm² × {_fmt(comp_mm)} mm ÷ 1.000.000.000) × {_fmt(densidade, 0)} kg/m³ = {_fmt(peso_peca)} kg",
        ))

    passos.append(_passo(
        "Peso total calculado",
        f"Peso de cobre por {sing} × Quantidade de {plur}",
        f"{_fmt(peso_peca)} kg × {_fmt(n_pecas, 0)} = {_fmt(peso_total)} kg",
    ))
    passos.append(_passo(
        "Peso recomendado com margem",
        "Peso total calculado × Coeficiente de segurança",
        f"{_fmt(peso_total)} kg × {_fmt(fator)} = {_fmt(peso_margem)} kg",
    ))
    return {"titulo": "Cálculo de massa de cobre", "passos": passos}


def _memoria_iso_transposicao(lado: Any, res: dict) -> dict:
    fator = _dec(_attr(res, "fator_margem")) or _fator_lado(lado) or Decimal("1")
    if fator < Decimal("1"):
        fator = Decimal("1")
    tem_margem = fator > Decimal("1")

    comp_mm = _attr(res, "comprimento_transposicao_mm")
    largura_rolo = _attr(res, "largura_rolo_mm")
    largura_tira = _attr(res, "largura_tira_mm") or LARGURA_TIRA_TRANSPOSICAO_MM
    n_transp = _attr(res, "n_transposicao")
    n_barras = int(_attr(res, "n_barras") or _attr(lado, "n_barras") or 0)

    pecas_nec = int(_attr(res, "pecas_necessarias") or 0)
    pecas_nec_m = int(_attr(res, "pecas_necessarias_margem") or 0)
    pecas_por_tira = _attr(res, "pecas_por_tira")
    sobra_mm = _attr(res, "sobra_transversal_mm")
    tiras_nec = int(_attr(res, "tiras_necessarias") or 0)
    tiras_nec_m = int(_attr(res, "tiras_necessarias_margem") or 0)
    pecas_exc = int(_attr(res, "pecas_excedentes") or 0)
    pecas_exc_m = int(_attr(res, "pecas_excedentes_margem") or 0)
    m_total = _dec(_attr(res, "metros_total")) or Decimal("0")
    m_margem = _dec(_attr(res, "metros_total_margem")) or Decimal("0")
    comp_rolo = _attr(res, "comprimento_rolo_m")
    comp_rolo_dec = _dec(comp_rolo) or Decimal("0")
    rolos_eq = _attr(res, "rolos_equivalentes")
    rolos_eq_m = _attr(res, "rolos_equivalentes_margem")

    if pecas_nec == 0:
        passos = [
            _passo(
                "Demanda de peças",
                "Quantidade de barras × Transposições por barra",
                f"{_fmt(n_barras, 0)} × {_fmt(n_transp or 0, 0)} = 0 peças (consumo zero)",
            ),
            _passo(
                "Metragem necessária",
                "Tiras necessárias × Largura da tira ÷ 1.000",
                f"0 × {_fmt(largura_tira, 0)} mm ÷ 1.000 = 0 m",
            ),
        ]
        if _attr(res, "unidade_principal") == "kg":
            _anexar_passo_massa_isolacao(
                passos,
                metros_calc=Decimal("0"),
                metros_margem=Decimal("0"),
                metros_por_kg=_attr(res, "metros_por_kg"),
                kg_calc=Decimal("0"),
                kg_margem=Decimal("0"),
                precisao_metros_transp=True,
            )
        else:
            passos.append(_passo(
                "Rolos equivalentes",
                "Metros necessários ÷ Comprimento nominal do rolo",
                "0 rolo",
            ))
        return {"titulo": "Cálculo da isolação da transposição", "passos": passos, "observacao": None}

    demanda_sub = f"{_fmt(n_barras, 0)} × {_fmt(n_transp, 0)} = {_fmt(pecas_nec, 0)} peças"
    if tem_margem:
        demanda_sub += (
            f" | Com margem (coeficiente {_fmt(fator)} aplicado na demanda de peças): "
            f"teto({_fmt(pecas_nec, 0)} × {_fmt(fator)}) = {_fmt(pecas_nec_m, 0)} peças"
        )

    tiras_sub = (
        f"teto({_fmt(pecas_nec, 0)} ÷ {_fmt(pecas_por_tira, 0)}) = "
        f"{_fmt(tiras_nec, 0)} tiras (excedente: {_fmt(pecas_exc, 0)} peças)"
    )
    if tem_margem:
        tiras_sub = (
            f"Calculado: {tiras_sub} | "
            f"Recomendado: teto({_fmt(pecas_nec_m, 0)} ÷ {_fmt(pecas_por_tira, 0)}) = "
            f"{_fmt(tiras_nec_m, 0)} tiras (excedente: {_fmt(pecas_exc_m, 0)} peças)"
        )

    metros_sub = (
        f"{_fmt(tiras_nec, 0)} × {_fmt(largura_tira, 0)} mm ÷ 1.000 = "
        f"{formatar_metros_transposicao(m_total)} m"
    )
    if tem_margem:
        metros_sub = (
            f"Calculado: {metros_sub} | "
            f"Recomendado: {_fmt(tiras_nec_m, 0)} × {_fmt(largura_tira, 0)} mm ÷ 1.000 = "
            f"{formatar_metros_transposicao(m_margem)} m"
        )

    passos = [
        _passo(
            "Demanda de peças",
            "Quantidade de barras × Transposições por barra",
            demanda_sub,
        ),
        _passo(
            "Rendimento transversal (piso)",
            "piso(Largura útil do rolo ÷ Comprimento da transposição)",
            f"piso({_fmt(largura_rolo)} mm ÷ {_fmt(comp_mm)} mm) = {_fmt(pecas_por_tira, 0)} peças por tira",
        ),
        _passo(
            "Sobra transversal por tira",
            "Largura útil do rolo − (Peças por tira × Comprimento da transposição)",
            f"{_fmt(largura_rolo)} mm − ({_fmt(pecas_por_tira, 0)} × {_fmt(comp_mm)} mm) = {_fmt(sobra_mm)} mm por tira",
        ),
        _passo(
            "Quantidade de tiras inteiras (teto)",
            "teto(Peças necessárias ÷ Peças por tira)",
            tiras_sub,
        ),
        _passo(
            "Metragem necessária",
            "Tiras necessárias × Largura da tira ÷ 1.000",
            metros_sub,
        ),
    ]

    observacao = None
    if _attr(res, "unidade_principal") == "kg":
        _anexar_passo_massa_isolacao(
            passos,
            metros_calc=m_total,
            metros_margem=m_margem,
            metros_por_kg=_attr(res, "metros_por_kg"),
            kg_calc=_attr(res, "kg_total"),
            kg_margem=_attr(res, "kg_total_margem"),
            precisao_metros_transp=True,
        )
    elif comp_rolo_dec > 0 and rolos_eq is not None:
        rolos_sub = (
            f"{formatar_metros_transposicao(m_total)} m ÷ {_fmt(comp_rolo_dec)} m = "
            f"{formatar_rolos_transposicao(rolos_eq)} {rotulo_rolo_exibicao(rolos_eq)}"
        )
        if tem_margem and rolos_eq_m is not None:
            rolos_sub = (
                f"Calculado: {rolos_sub} | "
                f"Recomendado: {formatar_metros_transposicao(m_margem)} m ÷ {_fmt(comp_rolo_dec)} m = "
                f"{formatar_rolos_transposicao(rolos_eq_m)} {rotulo_rolo_exibicao(rolos_eq_m)}"
            )
        passos.append(_passo(
            "Rolos equivalentes",
            "Metros necessários ÷ Comprimento nominal do rolo",
            rolos_sub,
        ))
    else:
        passos.append(_passo(
            "Rolos equivalentes",
            "Metros necessários ÷ Comprimento nominal do rolo",
            "Indisponível — comprimento nominal do rolo (comprimento_rolo_m) não cadastrado no material.",
        ))
        observacao = (
            _attr(res, "aviso")
            or "Cadastre o comprimento nominal do rolo (comprimento_rolo_m) para calcular os rolos equivalentes."
        )

    return {"titulo": "Cálculo da isolação da transposição", "passos": passos, "observacao": observacao}


def _memoria_consolidada_iso_transposicao(cons_iso: dict) -> dict:
    materiais = cons_iso.get("materiais") or []
    cortes = cons_iso.get("cortes") or []
    lados_pendentes = cons_iso.get("lados_pendentes") or []
    passos: list[dict] = []

    if not cortes:
        passos.append(_passo(
            "Demanda consolidada de peças",
            "Soma das demandas dos lados ativos",
            "0 peças (consumo zero)",
        ))
        passos.append(_passo(
            "Metragem necessária",
            "Tiras necessárias × Largura da tira ÷ 1.000",
            "0 m",
        ))
        passos.append(_passo(
            "Rolos equivalentes",
            "Metros necessários ÷ Comprimento nominal do rolo",
            "0 rolo",
        ))
        return {
            "titulo": "Cálculo consolidado — Isolação da transposição",
            "passos": passos,
            "observacao": cons_iso.get("aviso"),
        }

    multiplos_cortes = len(cortes) > 1
    multiplos_materiais = len(materiais) > 1

    for idx_corte, corte in enumerate(cortes, start=1):
        lados_corte = corte.get("lados") or []
        lados_txt = " + ".join(corte.get("lados_labels") or [])
        prefixo = f"Corte {idx_corte} ({lados_txt}) — " if multiplos_cortes else ""
        if multiplos_materiais and corte.get("material_nome"):
            prefixo = f"Corte {idx_corte} ({corte['material_nome']} • {lados_txt}) — "

        partes_calc = [
            f"{item['lado']}: {_fmt(item['n_barras'], 0)} × {_fmt(item['n_transposicao'], 0)} = {_fmt(item['pecas_necessarias'], 0)}"
            for item in lados_corte
        ]
        tem_margem = any((_dec(item.get("fator_margem")) or Decimal("1")) > Decimal("1") for item in lados_corte)
        pecas_nec = int(corte.get("pecas_necessarias") or 0)
        pecas_nec_m = int(corte.get("pecas_necessarias_margem") or 0)

        if len(lados_corte) > 1:
            formula_dem = "Reunião das demandas de corte compatível antes do teto das tiras"
            sub_dem = f"{' + '.join(partes_calc)} = {_fmt(pecas_nec, 0)} peças"
            if tem_margem:
                partes_m = [
                    f"{_fmt(item['pecas_necessarias'], 0)} × {_fmt(item['fator_margem'])}"
                    for item in lados_corte
                ]
                sub_dem += (
                    f" | Com margem (coeficiente aplicado em cada lado antes da soma): "
                    f"teto({' + '.join(partes_m)}) = {_fmt(pecas_nec_m, 0)} peças"
                )
        else:
            formula_dem = "Quantidade de barras × Transposições por barra"
            sub_dem = partes_calc[0] + " peças" if partes_calc else f"{_fmt(pecas_nec, 0)} peças"
            if tem_margem:
                fator_u = lados_corte[0].get("fator_margem")
                sub_dem += (
                    f" | Com margem (coeficiente {_fmt(fator_u)} aplicado na demanda de peças): "
                    f"teto({_fmt(pecas_nec, 0)} × {_fmt(fator_u)}) = {_fmt(pecas_nec_m, 0)} peças"
                )

        largura_rolo = corte.get("largura_rolo_mm")
        comp_mm = corte.get("comprimento_transposicao_mm")
        largura_tira = corte.get("largura_tira_mm") or LARGURA_TIRA_TRANSPOSICAO_MM
        pecas_por_tira = corte.get("pecas_por_tira")
        sobra_mm = corte.get("sobra_transversal_mm")
        tiras_nec = int(corte.get("tiras_necessarias") or 0)
        tiras_nec_m = int(corte.get("tiras_necessarias_margem") or 0)
        pecas_exc = int(corte.get("pecas_excedentes") or 0)
        pecas_exc_m = int(corte.get("pecas_excedentes_margem") or 0)
        m_total = _dec(corte.get("metros_total")) or Decimal("0")
        m_margem = _dec(corte.get("metros_total_margem")) or Decimal("0")

        tiras_sub = (
            f"teto({_fmt(pecas_nec, 0)} ÷ {_fmt(pecas_por_tira, 0)}) = "
            f"{_fmt(tiras_nec, 0)} tiras (excedente: {_fmt(pecas_exc, 0)} peças)"
        )
        if tem_margem:
            tiras_sub = (
                f"Calculado: {tiras_sub} | "
                f"Recomendado: teto({_fmt(pecas_nec_m, 0)} ÷ {_fmt(pecas_por_tira, 0)}) = "
                f"{_fmt(tiras_nec_m, 0)} tiras (excedente: {_fmt(pecas_exc_m, 0)} peças)"
            )

        metros_sub = (
            f"{_fmt(tiras_nec, 0)} × {_fmt(largura_tira, 0)} mm ÷ 1.000 = "
            f"{formatar_metros_transposicao(m_total)} m"
        )
        if tem_margem:
            metros_sub = (
                f"Calculado: {metros_sub} | "
                f"Recomendado: {_fmt(tiras_nec_m, 0)} × {_fmt(largura_tira, 0)} mm ÷ 1.000 = "
                f"{formatar_metros_transposicao(m_margem)} m"
            )

        passos.extend([
            _passo(f"{prefixo}Demanda de peças", formula_dem, sub_dem),
            _passo(
                f"{prefixo}Rendimento transversal (piso)",
                "piso(Largura útil do rolo ÷ Comprimento da transposição)",
                f"piso({_fmt(largura_rolo)} mm ÷ {_fmt(comp_mm)} mm) = {_fmt(pecas_por_tira, 0)} peças por tira",
            ),
            _passo(
                f"{prefixo}Sobra transversal por tira",
                "Largura útil do rolo − (Peças por tira × Comprimento da transposição)",
                f"{_fmt(largura_rolo)} mm − ({_fmt(pecas_por_tira, 0)} × {_fmt(comp_mm)} mm) = {_fmt(sobra_mm)} mm por tira",
            ),
            _passo(
                f"{prefixo}Quantidade de tiras inteiras (teto)",
                "teto(Peças necessárias ÷ Peças por tira)",
                tiras_sub,
            ),
            _passo(
                f"{prefixo}Metragem necessária",
                "Tiras necessárias × Largura da tira ÷ 1.000",
                metros_sub,
            ),
        ])

    for mat_item in materiais:
        nome_mat = mat_item.get("material_nome") or "Isolação da transposição"
        cortes_mat = mat_item.get("cortes") or []
        m_mat = _dec(mat_item.get("metros_total")) or Decimal("0")
        m_mat_m = _dec(mat_item.get("metros_total_margem")) or Decimal("0")
        tem_margem_mat = m_mat_m != m_mat or int(mat_item.get("pecas_necessarias_margem") or 0) != int(mat_item.get("pecas_necessarias") or 0)
        comp_rolo = mat_item.get("comprimento_rolo_m")
        comp_rolo_dec = _dec(comp_rolo) or Decimal("0")
        rolos_eq = mat_item.get("rolos_equivalentes")
        rolos_eq_m = mat_item.get("rolos_equivalentes_margem")

        if len(cortes_mat) > 1:
            soma_c_txt = " + ".join(f"{formatar_metros_transposicao(c['metros_total'])} m" for c in cortes_mat)
            soma_m_txt = " + ".join(f"{formatar_metros_transposicao(c['metros_total_margem'])} m" for c in cortes_mat)
            sub_soma = f"Calculado: {soma_c_txt} = {formatar_metros_transposicao(m_mat)} m"
            if tem_margem_mat:
                sub_soma += f" | Recomendado: {soma_m_txt} = {formatar_metros_transposicao(m_mat_m)} m"
            passos.append(_passo(
                f"Metragem consolidada ({nome_mat})" if multiplos_materiais else "Metragem consolidada do material",
                "Soma dos metros dos cortes independentes do mesmo material",
                sub_soma,
            ))

        if mat_item.get("unidade_principal") == "kg":
            _anexar_passo_massa_isolacao(
                passos,
                metros_calc=m_mat,
                metros_margem=m_mat_m,
                metros_por_kg=mat_item.get("metros_por_kg"),
                kg_calc=mat_item.get("kg_total"),
                kg_margem=mat_item.get("kg_total_margem"),
                sufixo_titulo=f" ({nome_mat})" if multiplos_materiais else "",
                precisao_metros_transp=True,
            )
            continue

        titulo_rolos = f"Rolos equivalentes ({nome_mat})" if multiplos_materiais else "Rolos equivalentes"
        if comp_rolo_dec > 0 and rolos_eq is not None:
            rolos_sub = (
                f"{formatar_metros_transposicao(m_mat)} m ÷ {_fmt(comp_rolo_dec)} m = "
                f"{formatar_rolos_transposicao(rolos_eq)} {rotulo_rolo_exibicao(rolos_eq)}"
            )
            if tem_margem_mat and rolos_eq_m is not None:
                rolos_sub = (
                    f"Calculado: {rolos_sub} | "
                    f"Recomendado: {formatar_metros_transposicao(m_mat_m)} m ÷ {_fmt(comp_rolo_dec)} m = "
                    f"{formatar_rolos_transposicao(rolos_eq_m)} {rotulo_rolo_exibicao(rolos_eq_m)}"
                )
            passos.append(_passo(
                titulo_rolos,
                "Metros necessários ÷ Comprimento nominal do rolo",
                rolos_sub,
            ))
        else:
            passos.append(_passo(
                titulo_rolos,
                "Metros necessários ÷ Comprimento nominal do rolo",
                "Indisponível — comprimento nominal do rolo (comprimento_rolo_m) não cadastrado no material.",
            ))

    obs_partes = []
    if cons_iso.get("aviso"):
        obs_partes.append(str(cons_iso["aviso"]))
    if lados_pendentes and not any("parcial" in p.lower() for p in obs_partes):
        lados_txt = ", ".join(p["lado"] for p in lados_pendentes)
        obs_partes.append(f"Resultado parcial: lado(s) pendente(s) ({lados_txt}).")

    return {
        "titulo": "Cálculo consolidado — Isolação da transposição",
        "passos": passos,
        "observacao": " ".join(obs_partes) if obs_partes else None,
    }


def _rotulo_fonte_altura_entre_colunas(fonte: Any) -> str:
    if str(fonte or "") == "feixe_manual_orcamento":
        return "altura manual do feixe no orçamento sem condutor (feixe_altura_mm)"
    return "altura interna do feixe na parte reta (geometria Roebel)"


def _passo_comprimento_entre_colunas(comp_mm: Any, cotas: Any, prefixo: str = "") -> dict[str, str]:
    parte_reta_mm = _attr(cotas, "L")
    excedente = _fmt(EXCEDENTE_POR_EXTREMIDADE_MM, 0)
    substituicao = f"{_fmt(comp_mm)} mm"
    if parte_reta_mm is not None:
        substituicao = f"{_fmt(parte_reta_mm)} mm + {excedente} mm + {excedente} mm = {substituicao}"
    return _passo(
        f"{prefixo}Comprimento de cada tira",
        f"Parte reta (L) + {excedente} mm em cada extremidade",
        substituicao,
    )


def _memoria_iso_entre_colunas(lado: Any, res: dict) -> dict:
    fator = _dec(_attr(res, "fator_margem")) or _fator_lado(lado) or Decimal("1")
    if fator < Decimal("1"):
        fator = Decimal("1")
    tem_margem = fator > Decimal("1")

    base = _attr(res, "base_calculo") or {}
    altura_mm = _attr(res, "altura_feixe_reta_mm")
    largura_corte = _attr(res, "largura_corte_mm")
    largura_rolo = _attr(res, "largura_rolo_mm")
    comp_tira = _attr(res, "comprimento_tira_mm")
    cotas = _attr(base, "cotas_comprimento")
    fonte_altura = _attr(res, "fonte_altura") or _attr(base, "fonte_altura")
    n_barras = int(_attr(res, "n_barras") or _attr(lado, "n_barras") or 0)

    tiras_por_comp = _attr(res, "tiras_por_comprimento")
    tiras_nec = int(_attr(res, "tiras_necessarias") or 0)
    tiras_nec_m = int(_attr(res, "tiras_necessarias_margem") or 0)
    comps = int(_attr(res, "comprimentos_de_corte") or 0)
    comps_m = int(_attr(res, "comprimentos_de_corte_margem") or 0)
    tiras_obt = int(_attr(res, "tiras_obtidas") or 0)
    tiras_obt_m = int(_attr(res, "tiras_obtidas_margem") or 0)
    tiras_sob = int(_attr(res, "tiras_sobrantes") or 0)
    tiras_sob_m = int(_attr(res, "tiras_sobrantes_margem") or 0)
    m_total = _dec(_attr(res, "metros_total")) or Decimal("0")
    m_margem = _dec(_attr(res, "metros_total_margem")) or Decimal("0")

    obs_regra = (
        "1 tira por barra ao longo da parte reta, com excedente em cada extremidade, "
        "com perda transversal fixa de 5% apenas na largura de corte. "
        "Sem perda de 2 m por peça, sem arredondamento comercial por rolo e sempre em metros lineares."
    )

    if tiras_nec == 0:
        passos = [
            _passo(
                "Demanda de tiras",
                "Quantidade de barras × 1 tira por barra",
                f"{_fmt(n_barras, 0)} × 1 = 0 tiras (consumo zero)",
            ),
            _passo(
                "Metragem linear necessária",
                "Comprimentos de corte × Comprimento da tira ÷ 1.000",
                "0 comprimentos = 0 m",
            ),
        ]
        return {
            "titulo": "Cálculo da isolação entre colunas",
            "passos": passos,
            "observacao": obs_regra,
        }

    demanda_sub = f"{_fmt(n_barras, 0)} × 1 = {_fmt(tiras_nec, 0)} tiras"
    if tem_margem:
        demanda_sub += (
            f" | Com margem (coeficiente {_fmt(fator)} aplicado na demanda de tiras): "
            f"teto({_fmt(tiras_nec, 0)} × {_fmt(fator)}) = {_fmt(tiras_nec_m, 0)} tiras"
        )

    comps_sub = (
        f"teto({_fmt(tiras_nec, 0)} ÷ {_fmt(tiras_por_comp, 0)}) = {_fmt(comps, 0)} comprimentos "
        f"({_fmt(tiras_obt, 0)} tiras obtidas, {_fmt(tiras_sob, 0)} sobrantes)"
    )
    if tem_margem:
        comps_sub = (
            f"Calculado: {comps_sub} | "
            f"Recomendado: teto({_fmt(tiras_nec_m, 0)} ÷ {_fmt(tiras_por_comp, 0)}) = {_fmt(comps_m, 0)} comprimentos "
            f"({_fmt(tiras_obt_m, 0)} tiras obtidas, {_fmt(tiras_sob_m, 0)} sobrantes)"
        )

    metros_sub = (
        f"{_fmt(comps, 0)} × {_fmt(comp_tira)} mm ÷ 1.000 = "
        f"{formatar_metros_transposicao(m_total)} m"
    )
    if tem_margem:
        metros_sub = (
            f"Calculado: {metros_sub} | "
            f"Recomendado: {_fmt(comps_m, 0)} × {_fmt(comp_tira)} mm ÷ 1.000 = "
            f"{formatar_metros_transposicao(m_margem)} m"
        )

    passos = [
        _passo(
            "Largura reservada para corte (+5% transversal)",
            "Altura do feixe na parte reta × 1,05",
            f"{_fmt(altura_mm)} mm ({_rotulo_fonte_altura_entre_colunas(fonte_altura)}) × 1,05 = {_fmt(largura_corte)} mm",
        ),
        _passo_comprimento_entre_colunas(comp_tira, cotas),
        _passo(
            "Rendimento transversal por comprimento (piso)",
            "piso(Largura útil do rolo ÷ Largura reservada para corte)",
            f"piso({_fmt(largura_rolo)} mm ÷ {_fmt(largura_corte)} mm) = {_fmt(tiras_por_comp, 0)} tiras por comprimento",
        ),
        _passo(
            "Demanda de tiras",
            "Quantidade de barras × 1 tira por barra",
            demanda_sub,
        ),
        _passo(
            "Comprimentos de corte inteiros (teto)",
            "teto(Tiras necessárias ÷ Tiras por comprimento)",
            comps_sub,
        ),
        _passo(
            "Metragem linear necessária",
            "Comprimentos de corte × Comprimento da tira ÷ 1.000",
            metros_sub,
        ),
    ]
    return {
        "titulo": "Cálculo da isolação entre colunas",
        "passos": passos,
        "observacao": obs_regra,
    }


def _memoria_consolidada_iso_entre_colunas(cons_col: dict) -> dict:
    materiais = cons_col.get("materiais") or []
    cortes = cons_col.get("cortes") or []
    lados_pendentes = cons_col.get("lados_pendentes") or []
    passos: list[dict] = []

    if not cortes:
        passos.append(_passo(
            "Demanda consolidada de tiras",
            "Soma das barras dos lados ativos × 1 tira por barra",
            "0 tiras (consumo zero)",
        ))
        passos.append(_passo(
            "Metragem linear necessária",
            "Comprimentos de corte × Comprimento da tira ÷ 1.000",
            "0 m",
        ))
        return {
            "titulo": "Cálculo consolidado — Isolação entre colunas",
            "passos": passos,
            "observacao": cons_col.get("aviso") or cons_col.get("motivo_indisponivel"),
        }

    multiplos_cortes = len(cortes) > 1
    multiplos_materiais = len(materiais) > 1

    for idx_corte, corte in enumerate(cortes, start=1):
        lados_corte = corte.get("lados") or []
        lados_txt = " + ".join(corte.get("lados_labels") or [])
        prefixo = f"Corte {idx_corte} ({lados_txt}) — " if multiplos_cortes else ""
        if multiplos_materiais and corte.get("material_nome"):
            prefixo = f"Corte {idx_corte} ({corte['material_nome']} • {lados_txt}) — "

        partes_calc = [
            f"{item['lado']}: {_fmt(item['n_barras'], 0)} × 1 = {_fmt(item['tiras_necessarias'], 0)}"
            for item in lados_corte
        ]
        tem_margem = any((_dec(item.get("fator_margem")) or Decimal("1")) > Decimal("1") for item in lados_corte)
        tiras_nec = int(corte.get("tiras_necessarias") or 0)
        tiras_nec_m = int(corte.get("tiras_necessarias_margem") or 0)

        if len(lados_corte) > 1:
            formula_dem = "Reunião das demandas de corte compatível antes do teto de comprimentos"
            sub_dem = f"{' + '.join(partes_calc)} = {_fmt(tiras_nec, 0)} tiras"
            if tem_margem:
                partes_m = [
                    f"{_fmt(item['tiras_necessarias'], 0)} × {_fmt(item['fator_margem'])}"
                    for item in lados_corte
                ]
                sub_dem += (
                    f" | Com margem (coeficiente aplicado em cada lado antes da soma): "
                    f"teto({' + '.join(partes_m)}) = {_fmt(tiras_nec_m, 0)} tiras"
                )
        else:
            formula_dem = "Quantidade de barras × 1 tira por barra"
            sub_dem = partes_calc[0] + " tiras" if partes_calc else f"{_fmt(tiras_nec, 0)} tiras"
            if tem_margem:
                fator_u = lados_corte[0].get("fator_margem")
                sub_dem += (
                    f" | Com margem (coeficiente {_fmt(fator_u)} aplicado na demanda de tiras): "
                    f"teto({_fmt(tiras_nec, 0)} × {_fmt(fator_u)}) = {_fmt(tiras_nec_m, 0)} tiras"
                )

        altura_mm = corte.get("altura_feixe_reta_mm")
        largura_corte = corte.get("largura_corte_mm")
        largura_rolo = corte.get("largura_rolo_mm")
        comp_tira = corte.get("comprimento_tira_mm")
        cotas = corte.get("cotas_comprimento")
        fonte_altura = corte.get("fonte_altura")
        rend = corte.get("tiras_por_comprimento")
        comps = int(corte.get("comprimentos_de_corte") or 0)
        comps_m = int(corte.get("comprimentos_de_corte_margem") or 0)
        tiras_obt = int(corte.get("tiras_obtidas") or 0)
        tiras_obt_m = int(corte.get("tiras_obtidas_margem") or 0)
        tiras_sob = int(corte.get("tiras_sobrantes") or 0)
        tiras_sob_m = int(corte.get("tiras_sobrantes_margem") or 0)
        m_total = _dec(corte.get("metros_total")) or Decimal("0")
        m_margem = _dec(corte.get("metros_total_margem")) or Decimal("0")

        comps_sub = (
            f"teto({_fmt(tiras_nec, 0)} ÷ {_fmt(rend, 0)}) = {_fmt(comps, 0)} comprimentos "
            f"({_fmt(tiras_obt, 0)} tiras obtidas, {_fmt(tiras_sob, 0)} sobrantes)"
        )
        if tem_margem:
            comps_sub = (
                f"Calculado: {comps_sub} | "
                f"Recomendado: teto({_fmt(tiras_nec_m, 0)} ÷ {_fmt(rend, 0)}) = {_fmt(comps_m, 0)} comprimentos "
                f"({_fmt(tiras_obt_m, 0)} tiras obtidas, {_fmt(tiras_sob_m, 0)} sobrantes)"
            )

        metros_sub = (
            f"{_fmt(comps, 0)} × {_fmt(comp_tira)} mm ÷ 1.000 = "
            f"{formatar_metros_transposicao(m_total)} m"
        )
        if tem_margem:
            metros_sub = (
                f"Calculado: {metros_sub} | "
                f"Recomendado: {_fmt(comps_m, 0)} × {_fmt(comp_tira)} mm ÷ 1.000 = "
                f"{formatar_metros_transposicao(m_margem)} m"
            )

        passos.extend([
            _passo(
                f"{prefixo}Largura reservada para corte (+5% transversal)",
                "Altura do feixe na parte reta × 1,05",
                f"{_fmt(altura_mm)} mm ({_rotulo_fonte_altura_entre_colunas(fonte_altura)}) × 1,05 = {_fmt(largura_corte)} mm",
            ),
            _passo_comprimento_entre_colunas(comp_tira, cotas, prefixo),
            _passo(
                f"{prefixo}Rendimento transversal por comprimento (piso)",
                "piso(Largura útil do rolo ÷ Largura reservada para corte)",
                f"piso({_fmt(largura_rolo)} mm ÷ {_fmt(largura_corte)} mm) = {_fmt(rend, 0)} tiras por comprimento",
            ),
            _passo(f"{prefixo}Demanda de tiras", formula_dem, sub_dem),
            _passo(
                f"{prefixo}Comprimentos de corte inteiros (teto)",
                "teto(Tiras necessárias ÷ Tiras por comprimento)",
                comps_sub,
            ),
            _passo(
                f"{prefixo}Metragem linear necessária",
                "Comprimentos de corte × Comprimento da tira ÷ 1.000",
                metros_sub,
            ),
        ])

    for mat_item in materiais:
        if not mat_item.get("calculavel"):
            continue
        nome_mat = mat_item.get("material_nome") or "Isolação entre colunas"
        cortes_mat = mat_item.get("cortes") or []
        m_mat = _dec(mat_item.get("metros_total")) or Decimal("0")
        m_mat_m = _dec(mat_item.get("metros_total_margem")) or Decimal("0")
        tem_margem_mat = m_mat_m != m_mat or int(mat_item.get("tiras_necessarias_margem") or 0) != int(mat_item.get("tiras_necessarias") or 0)

        if len(cortes_mat) > 1:
            soma_c_txt = " + ".join(f"{formatar_metros_transposicao(c['metros_total'])} m" for c in cortes_mat)
            soma_m_txt = " + ".join(f"{formatar_metros_transposicao(c['metros_total_margem'])} m" for c in cortes_mat)
            sub_soma = f"Calculado: {soma_c_txt} = {formatar_metros_transposicao(m_mat)} m"
            if tem_margem_mat:
                sub_soma += f" | Recomendado: {soma_m_txt} = {formatar_metros_transposicao(m_mat_m)} m"
            passos.append(_passo(
                f"Metragem consolidada ({nome_mat})" if multiplos_materiais else "Metragem consolidada do material",
                "Soma dos metros dos cortes independentes do mesmo material",
                sub_soma,
            ))

    obs_partes = [
        "1 tira por barra com perda transversal de 5% apenas na largura de corte; sempre em metros lineares, sem perda de 2 m por peça e sem arredondamento comercial por rolo."
    ]
    if cons_col.get("aviso"):
        obs_partes.append(str(cons_col["aviso"]))
    if lados_pendentes and not any("parcial" in p.lower() for p in obs_partes):
        lados_txt = ", ".join(p["lado"] for p in lados_pendentes)
        obs_partes.append(f"Resultado parcial: lado(s) pendente(s) ({lados_txt}).")

    return {
        "titulo": "Cálculo consolidado — Isolação entre colunas",
        "passos": passos,
        "observacao": " ".join(obs_partes),
    }


def _memoria_iso_espiras(lado: Any, res: dict) -> dict:
    fator = _fator_lado(lado)
    base = _attr(res, "base_calculo") or {}
    interfaces = _attr(base, "interfaces_entre_espiras")
    comp_esp = _attr(base, "comprimento_espira_media_mm")
    n_bob = int(_attr(base, "n_bobinas") or _attr(lado, "n_bobinas") or 0)
    m_bob = _attr(res, "metros_barra")
    m_total = _attr(res, "metros_total")
    m_margem = _attr(res, "metros_total_margem")
    material = _attr(res, "material") or _attr(lado, "iso_espiras")
    comp_rolo = _dec(
        _attr(res, "comprimento_rolo_m")
        or _attr(base, "comprimento_rolo_m")
        or _attr(material, "comprimento_rolo_m")
    )
    rolos_margem = _attr(res, "rolos_total_margem")

    passo_unit = _passo(
        "Consumo por bobina",
        "Interfaces entre espiras × Comprimento médio de uma espira ÷ 1.000",
        f"{_fmt(interfaces, 0)} × {_fmt(comp_esp)} mm ÷ 1.000 = {_fmt(m_bob)} m",
    )

    if _attr(res, "unidade_principal") == "kg":
        passos = [
            passo_unit,
            _passo(
                "Consumo total calculado",
                "Consumo por bobina × Quantidade de bobinas",
                f"{_fmt(m_bob)} m × {_fmt(n_bob, 0)} = {_fmt(m_total)} m",
            ),
            _passo(
                "Consumo total recomendado",
                "Consumo total calculado × Coeficiente de segurança",
                f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
            ),
        ]
        _anexar_passo_massa_isolacao(
            passos,
            metros_calc=m_total,
            metros_margem=m_margem,
            metros_por_kg=_attr(res, "metros_por_kg"),
            kg_calc=_attr(res, "kg_total"),
            kg_margem=_attr(res, "kg_total_margem"),
        )
        return {"titulo": "Cálculo da isolação entre espiras", "passos": passos, "observacao": None}

    if _attr(res, "politica_rolos") == POLITICA_ROLOS_PERDA_FIXA:
        passos, observacao = _passos_fita_politica_perda(
            passos_base=[passo_unit],
            res=res,
            n_pecas=n_bob,
            sing="bobina",
            plur="bobinas",
            fator=fator,
            comp_rolo=comp_rolo,
        )
        return {"titulo": "Cálculo da isolação entre espiras", "passos": passos, "observacao": observacao}

    passos = [
        passo_unit,
        _passo(
            "Consumo total calculado",
            "Consumo por bobina × Quantidade de bobinas",
            f"{_fmt(m_bob)} m × {_fmt(n_bob, 0)} = {_fmt(m_total)} m",
        ),
        _passo(
            "Consumo total recomendado",
            "Consumo total calculado × Coeficiente de segurança",
            f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
        ),
    ]
    observacao = None
    if comp_rolo and comp_rolo > 0:
        passos.append(_passo(
            "Rolos recomendados",
            "Arredondar para cima (Consumo total recomendado ÷ Comprimento do rolo)",
            f"ceil({_fmt(m_margem)} m ÷ {_fmt(comp_rolo)} m) = {_fmt(rolos_margem, 0)} un.",
        ))
    else:
        observacao = "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada."
    return {"titulo": "Cálculo da isolação entre espiras", "passos": passos, "observacao": observacao}


def _passos_parede_isolacao_principal(res: dict, prefixo: str = "") -> tuple[list[dict[str, str]], str | None]:
    """Monta os passos de processo, classificação da fita, compactação e camadas da isolação principal."""
    parede = _dec(_attr(res, "parede_projeto_mm"))
    esp_nom = _dec(_attr(res, "espessura_nominal_fita_mm"))
    if parede is None or esp_nom is None:
        return [], None

    pref = f"{prefixo} — " if prefixo else ""
    proc_label = _attr(res, "processo_impregnacao_label") or "Não definido"
    por_fita = _attr(res, "trecho_isolacao") == "Cabeceiras"
    fita_mat = _attr(res, "material")
    fita_nome = _attr(fita_mat, "nome") or "Fita"
    fita_tipo_label = _attr(res, "tipo_fita_isolante_label") or "Não classificada"
    sobrep = _dec(_attr(res, "sobreposicao_pct")) or _dec(_attr(_attr(res, "base_calculo"), "sobreposicao_pct")) or Decimal("0")
    esp_camada = _dec(_attr(res, "espessura_por_camada_mm"))
    meta_nom = _dec(_attr(res, "meta_nominal_mm"))
    camadas = int(_attr(res, "n_camadas") or _attr(_attr(res, "base_calculo"), "camadas") or 0)
    esp_aplicada = _dec(_attr(res, "espessura_nominal_aplicada_mm"))
    esp_final = _dec(_attr(res, "espessura_final_estimada_mm"))
    excedente = _dec(_attr(res, "excedente_parede_mm"))
    provisorio = bool(_attr(res, "provisorio"))
    tem_compactacao = _attr(res, "fator_compactacao") is not None
    comp_label = _attr(res, "compactacao_texto")
    dados_fita = f"Fita: {fita_nome} ({fita_tipo_label}) | Compactação: {comp_label}"
    passos: list[dict[str, str]] = [
        _passo(
            f"{pref}Fita das cabeceiras" if por_fita else f"{pref}Processo de impregnação e fita",
            "Classificação da fita e fator de compactação" if por_fita else "Processo efetivo, classificação da fita e fator de compactação",
            dados_fita if por_fita else f"Processo: {proc_label} | {dados_fita}",
        ),
        _passo(
            f"{pref}Espessura nominal aplicada por camada",
            "Espessura nominal da fita ÷ (1 − Sobreposição em fração)",
            f"{_fmt(esp_nom, 3)} mm ÷ (1 − {_fmt(sobrep)}% ÷ 100) = {_fmt(esp_camada, 3)} mm/camada",
        ),
    ]

    if tem_compactacao:
        passos.append(_passo(
            f"{pref}Meta nominal antes da compactação (65%)",
            "Parede de projeto ÷ 0,65",
            f"{_fmt(parede)} mm ÷ 0,65 = {_fmt(meta_nom)} mm",
        ))
    else:
        passos.append(_passo(
            f"{pref}Meta nominal de parede",
            "Parede de projeto (provisório sem compactação)" if provisorio else "Parede de projeto (compactação: Não aplicável)",
            f"{_fmt(parede)} mm",
        ))

    passos.append(_passo(
        f"{pref}Camadas inteiras a aplicar",
        "Arredondar para cima (Meta nominal ÷ Espessura nominal por camada)",
        f"teto({_fmt(meta_nom)} mm ÷ {_fmt(esp_camada, 3)} mm) = {_fmt(camadas, 0)} camada(s)",
    ))

    if tem_compactacao:
        passos.append(_passo(
            f"{pref}Espessura nominal aplicada e estimativa final",
            "Total nominal = Camadas × Espessura por camada; Final estimada = Total nominal × 0,65",
            f"{_fmt(camadas, 0)} × {_fmt(esp_camada, 3)} mm = {_fmt(esp_aplicada)} mm nominais → "
            f"× 0,65 = {_fmt(esp_final)} mm finais (excedente de +{_fmt(excedente)} mm sobre {_fmt(parede)} mm de projeto)",
        ))
    else:
        passos.append(_passo(
            f"{pref}Espessura nominal aplicada e estimativa final",
            "Camadas × Espessura por camada (provisório)" if provisorio else "Camadas × Espessura por camada (compactação: Não aplicável)",
            f"{_fmt(camadas, 0)} × {_fmt(esp_camada, 3)} mm = {_fmt(esp_final)} mm "
            f"(excedente de +{_fmt(excedente)} mm sobre {_fmt(parede)} mm de projeto)",
        ))

    obs_prov = _attr(res, "aviso_provisorio") if provisorio else None
    return passos, obs_prov


def _memoria_fita(titulo: str, lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    base = _attr(res, "base_calculo") or {}
    larg_fita = _attr(base, "largura_fita_mm")
    sobrep = _attr(base, "sobreposicao_pct")
    passo_mm = _attr(base, "passo_fita_mm")
    camadas = _attr(base, "camadas")
    voltas = _attr(res, "voltas_barra")
    m_peca = _attr(res, "metros_barra")
    m_total = _attr(res, "metros_total")
    m_margem = _attr(res, "metros_total_margem")
    material = _attr(res, "material")
    comp_rolo = _dec(
        _attr(res, "comprimento_rolo_m")
        or _attr(base, "comprimento_rolo_m")
        or _attr(material, "comprimento_rolo_m")
    )
    rolos_margem = _attr(res, "rolos_total_margem")

    passos_parede, obs_parede = _passos_parede_isolacao_principal(res)
    passos_geom = [
        *passos_parede,
        _passo(
            "Avanço efetivo por volta",
            "Largura da fita × (1 − Sobreposição ÷ 100)",
            f"{_fmt(larg_fita)} mm × (1 − {_fmt(sobrep)}% ÷ 100) = {_fmt(passo_mm)} mm",
        ),
        _passo(
            f"Consumo por {sing}",
            "Soma dos trechos [(Comprimento do trecho ÷ Avanço efetivo) × Perímetro do trecho] × Camadas ÷ 1.000",
            f"{_fmt(voltas, 0)} voltas × {_fmt(camadas, 0)} camada(s) = {_fmt(m_peca)} m/{sing}",
        ),
    ]

    if _attr(res, "unidade_principal") == "kg":
        passos = [
            *passos_geom,
            _passo(
                "Consumo total calculado",
                f"Consumo por {sing} × Quantidade de {plur}",
                f"{_fmt(m_peca)} m × {_fmt(n_pecas, 0)} = {_fmt(m_total)} m",
            ),
            _passo(
                "Consumo total recomendado",
                "Consumo total calculado × Coeficiente de segurança",
                f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
            ),
        ]
        _anexar_passo_massa_isolacao(
            passos,
            metros_calc=m_total,
            metros_margem=m_margem,
            metros_por_kg=_attr(res, "metros_por_kg"),
            kg_calc=_attr(res, "kg_total"),
            kg_margem=_attr(res, "kg_total_margem"),
        )
        return {"titulo": f"Cálculo de {titulo.lower()}", "passos": passos, "observacao": obs_parede}

    if _attr(res, "politica_rolos") == POLITICA_ROLOS_PERDA_FIXA:
        passos, observacao = _passos_fita_politica_perda(
            passos_base=passos_geom,
            res=res,
            n_pecas=n_pecas,
            sing=sing,
            plur=plur,
            fator=fator,
            comp_rolo=comp_rolo,
        )
        obs_final = " ".join(p for p in (obs_parede, observacao) if p) or None
        return {"titulo": f"Cálculo de {titulo.lower()}", "passos": passos, "observacao": obs_final}

    passos = [
        *passos_geom,
        _passo(
            "Consumo total calculado",
            f"Consumo por {sing} × Quantidade de {plur}",
            f"{_fmt(m_peca)} m × {_fmt(n_pecas, 0)} = {_fmt(m_total)} m",
        ),
        _passo(
            "Consumo total recomendado",
            "Consumo total calculado × Coeficiente de segurança",
            f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
        ),
    ]
    observacao = None
    if comp_rolo and comp_rolo > 0:
        passos.append(_passo(
            "Rolos recomendados",
            "Arredondar para cima (Consumo total recomendado ÷ Comprimento do rolo)",
            f"ceil({_fmt(m_margem)} m ÷ {_fmt(comp_rolo)} m) = {_fmt(rolos_margem, 0)} un.",
        ))
    else:
        observacao = "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada."
    obs_final = " ".join(p for p in (obs_parede, observacao) if p) or None
    return {"titulo": f"Cálculo de {titulo.lower()}", "passos": passos, "observacao": obs_final}


def _memoria_armalon(titulo: str, lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    larg_tira = _attr(res, "largura_tira_mm")
    alt_tira = _attr(res, "altura_tira_mm")
    comp_tira = _attr(res, "comprimento_tira_mm")
    larg_rolo = _attr(res, "largura_rolo_mm")
    comp_rolo = _dec(_attr(res, "comprimento_rolo_m"))
    pares = _attr(res, "pares_rolinhos_por_rolo")
    tiras_rolinho = _attr(res, "tiras_por_rolinho")
    tiras_peca = _attr(res, "tiras_por_peca_cada_lado")
    pecas_rolo = _attr(res, "pecas_por_rolo")
    m_total = _attr(res, "metros_total")
    m_margem = _attr(res, "metros_total_margem")
    rolos_margem = _attr(res, "rolos_total_margem")

    passos = [
        _passo(
            "Pares de rolinhos na largura do rolo",
            "Arredondar para baixo [Largura do rolo ÷ (Largura da tira + Altura da tira)]",
            f"floor({_fmt(larg_rolo)} mm ÷ ({_fmt(larg_tira)} mm + {_fmt(alt_tira)} mm)) = {_fmt(pares, 0)} pares",
        ),
    ]
    if comp_rolo and comp_rolo > 0:
        passos.append(_passo(
            "Tiras por rolinho no comprimento",
            "Arredondar para baixo [(Comprimento do rolo × 1.000) ÷ Comprimento de cada tira]",
            f"floor(({_fmt(comp_rolo)} m × 1.000) ÷ {_fmt(comp_tira)} mm) = {_fmt(tiras_rolinho, 0)} tiras",
        ))
        passos.append(_passo(
            f"{plur.capitalize()} atendidas por rolo",
            f"(Pares de rolinhos por rolo × Tiras por rolinho) ÷ Tiras por {sing} em cada lado",
            f"({_fmt(pares, 0)} × {_fmt(tiras_rolinho, 0)}) ÷ {_fmt(tiras_peca, 0)} = {_fmt(pecas_rolo, 0)} {plur}/rolo",
        ))
    passos.append(_passo(
        "Consumo linear equivalente e margem",
        f"Consumo calculado para {_fmt(n_pecas, 0)} {plur} × Coeficiente de segurança",
        f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
    ))
    observacao = _attr(res, "aviso")
    if _attr(res, "unidade_principal") == "kg":
        _anexar_passo_massa_isolacao(
            passos,
            metros_calc=m_total,
            metros_margem=m_margem,
            metros_por_kg=_attr(res, "metros_por_kg"),
            kg_calc=_attr(res, "kg_total"),
            kg_margem=_attr(res, "kg_total_margem"),
        )
        observacao = None
    elif comp_rolo and comp_rolo > 0:
        passos.append(_passo(
            "Rolos recomendados",
            f"Arredondar para cima (Quantidade de {plur} × Coeficiente de segurança ÷ {plur.capitalize()} por rolo)",
            f"ceil({_fmt(n_pecas, 0)} × {_fmt(fator)} ÷ {_fmt(pecas_rolo, 0)}) = {_fmt(rolos_margem, 0)} un.",
        ))
    return {"titulo": f"Cálculo de {titulo.lower()}", "passos": passos, "observacao": observacao}


def _memoria_termoretratil(lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    base = _attr(res, "base_calculo") or {}
    m_peca = _attr(res, "metros_barra")
    m_total = _attr(res, "metros_total")
    m_margem = _attr(res, "metros_total_margem")
    comp_rolo = _dec(_attr(base, "comprimento_rolo_m"))
    rolos_margem = _attr(res, "rolos_total_margem")

    passos = [
        _passo(
            "Consumo total calculado",
            f"Consumo por {sing} × Quantidade de {plur}",
            f"{_fmt(m_peca)} m × {_fmt(n_pecas, 0)} = {_fmt(m_total)} m",
        ),
        _passo(
            "Consumo total recomendado",
            "Consumo total calculado × Coeficiente de segurança",
            f"{_fmt(m_total)} m × {_fmt(fator)} = {_fmt(m_margem)} m",
        ),
    ]
    observacao = None
    if comp_rolo and comp_rolo > 0:
        passos.append(_passo(
            "Rolos recomendados",
            "Arredondar para cima (Consumo total recomendado ÷ Comprimento do rolo)",
            f"ceil({_fmt(m_margem)} m ÷ {_fmt(comp_rolo)} m) = {_fmt(rolos_margem, 0)} un.",
        ))
    else:
        observacao = "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada."
    return {"titulo": "Cálculo de tubo termorretrátil", "passos": passos, "observacao": observacao}


def _memoria_quimico(titulo: str, lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    g_peca = _attr(res, "gramas_barra")
    kg_total = _attr(res, "kg_total")
    kg_margem = _attr(res, "kg_total_margem")
    emb_kg = _dec(_attr(res, "embalagem_kg"))
    embs_margem = _attr(res, "embalagens_total_margem")

    passos = [
        _passo(
            "Peso total calculado",
            f"(Dosagem por {sing} ÷ 1.000) × Quantidade de {plur}",
            f"({_fmt(g_peca)} g ÷ 1.000) × {_fmt(n_pecas, 0)} = {_fmt(kg_total)} kg",
        ),
        _passo(
            "Peso recomendado com margem",
            "Peso total calculado × Coeficiente de segurança",
            f"{_fmt(kg_total)} kg × {_fmt(fator)} = {_fmt(kg_margem)} kg",
        ),
    ]
    if emb_kg and emb_kg > 0:
        passos.append(_passo(
            "Embalagens recomendadas",
            "Arredondar para cima (Peso recomendado ÷ Tamanho da embalagem)",
            f"ceil({_fmt(kg_margem)} kg ÷ {_fmt(emb_kg)} kg) = {_fmt(embs_margem, 0)} un.",
        ))

    componentes = _attr(res, "componentes") or []
    for comp in componentes:
        nome = comp.get("nome") or comp.get("papel") or "Componente"
        pct = comp.get("percentual")
        passos.append(_passo(
            f"Fração — {nome}",
            "Peso recomendado do sistema × Percentual do componente na mistura",
            f"{_fmt(kg_margem)} kg × {_fmt(pct)}% = {_fmt(comp.get('kg_total_margem'))} kg",
        ))
    return {"titulo": f"Cálculo de {titulo.lower()}", "passos": passos}


def _memoria_massa_condutiva(lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, _, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    taxa = "1,40 kg a cada 5 bobinas" if is_multiespira else "1,40 kg a cada 10 barras"
    divisor = "5" if is_multiespira else "10"
    total_kg = _attr(res, "total_kg")
    total_margem = _attr(res, "total_kg_margem")

    passos = [
        _passo(
            "Massa total calculada",
            f"(1,40 kg ÷ {divisor} {plur}) × Quantidade de {plur}",
            f"(1,40 ÷ {divisor}) × {_fmt(n_pecas, 0)} = {_fmt(total_kg)} kg ({taxa})",
        ),
        _passo(
            "Massa recomendada com margem",
            "Massa total calculada × Coeficiente de segurança",
            f"{_fmt(total_kg)} kg × {_fmt(fator)} = {_fmt(total_margem)} kg",
        ),
    ]
    for comp in (_attr(res, "componentes") or []):
        nome = comp.get("nome") or comp.get("papel") or "Componente"
        passos.append(_passo(
            f"Fração — {nome}",
            "Massa recomendada × Percentual do componente na proporção da mistura",
            f"{_fmt(total_margem)} kg × {_fmt(comp.get('percentual'))}% = {_fmt(comp.get('kg_total_margem'))} kg",
        ))
    return {"titulo": "Cálculo de massa condutiva", "passos": passos}


def _memoria_silfoscoper(lado: Any, res: dict, is_multiespira: bool) -> dict:
    n_pecas, sing, plur = _pecas_lado(lado, is_multiespira)
    fator = _fator_lado(lado)
    v_peca = _attr(res, "varetas_barra")
    v_total = _attr(res, "varetas_total")
    v_margem = _attr(res, "varetas_total_margem")
    peso_v = _attr(res, "peso_vareta_g")
    kg_margem = _attr(res, "kg_total_margem")

    passos = [
        _passo(
            "Varetas calculadas",
            f"Varetas por {sing} × Quantidade de {plur}",
            f"{_fmt(v_peca, 0)} × {_fmt(n_pecas, 0)} = {_fmt(v_total, 0)} un.",
        ),
        _passo(
            "Varetas recomendadas",
            "Arredondar para cima (Varetas calculadas × Coeficiente de segurança)",
            f"ceil({_fmt(v_total, 0)} × {_fmt(fator)}) = {_fmt(v_margem, 0)} un.",
        ),
        _passo(
            "Peso recomendado",
            "Varetas recomendadas × Peso de cada vareta ÷ 1.000",
            f"{_fmt(v_margem, 0)} un. × {_fmt(peso_v)} g ÷ 1.000 = {_fmt(kg_margem)} kg",
        ),
    ]
    return {"titulo": "Cálculo de varetas de solda", "passos": passos}


def _memoria_consolidada_fita(
    *,
    titulo: str,
    detalhe: dict,
    entradas: list[tuple[str, Any, dict]],
    is_multiespira: bool,
) -> dict:
    """Monta a memória consolidada de uma fita reunindo grupos/lados antes da reserva e do teto."""
    sing = "bobina" if is_multiespira else "barra"
    plur = "bobinas" if is_multiespira else "barras"
    fator = _fator_lado(entradas[0][1]) if entradas else Decimal("1")
    subgrupos = detalhe.get("subgrupos") or []

    partes_m = []
    partes_q = []
    for rotulo, lado, res in entradas:
        n_g, _, _ = _pecas_lado(lado, is_multiespira)
        m_g = _dec(_attr(res, "metros_total")) or Decimal("0")
        if n_g > 0 and m_g > 0:
            partes_m.append(f"{_fmt(m_g)} m ({rotulo})")
            partes_q.append(f"{_fmt(n_g, 0)} ({rotulo})")

    soma_m_desc = " + ".join(partes_m) if partes_m else "0,00 m"
    if detalhe.get("unidade_principal") == "kg" and detalhe.get("kg_total") is not None:
        passos_kg = [
            _passo(
                "Consumo linear consolidado",
                "Soma dos consumos de todos os grupos/lados atendidos",
                f"{soma_m_desc} = {_fmt(detalhe.get('metros_total'))} m",
            ),
        ]
        if fator != Decimal("1"):
            passos_kg.append(_passo(
                f"Consumo linear consolidado com margem ({_fmt(fator)}×)",
                "Consumo linear consolidado × Coeficiente de segurança",
                f"{_fmt(detalhe.get('metros_total'))} m × {_fmt(fator)} = {_fmt(detalhe.get('metros_total_margem'))} m",
            ))
        if detalhe.get("metros_por_kg"):
            _anexar_passo_massa_isolacao(
                passos_kg,
                metros_calc=detalhe.get("metros_total"),
                metros_margem=detalhe.get("metros_total_margem"),
                metros_por_kg=detalhe.get("metros_por_kg"),
                kg_calc=detalhe.get("kg_total"),
                kg_margem=detalhe.get("kg_total_margem"),
            )
        else:
            partes_kg_c = [
                f"{_fmt(_attr(res, 'kg_total'))} kg ({rotulo})"
                for rotulo, _, res in entradas
                if _attr(res, "kg_total") is not None
            ]
            partes_kg_m = [
                f"{_fmt(_attr(res, 'kg_total_margem'))} kg ({rotulo})"
                for rotulo, _, res in entradas
                if _attr(res, "kg_total_margem") is not None
            ]
            passos_kg.append(_passo(
                "Massa total necessária (kg)",
                "Soma das massas convertidas em cada grupo/lado",
                f"Calculado: {' + '.join(partes_kg_c)} = {_fmt(detalhe.get('kg_total'))} kg | "
                f"Recomendado: {' + '.join(partes_kg_m)} = {_fmt(detalhe.get('kg_total_margem'))} kg",
            ))
        return {"titulo": f"Consolidado — {titulo}", "passos": passos_kg, "observacao": None}

    if len(subgrupos) == 1:
        sub = subgrupos[0]
        comp_rolo = _dec(sub.get("comprimento_rolo_m"))
        passos_base = []
        obs_parede_cons = None
        if not is_multiespira:
            for rot_lado, _, res_lado in entradas:
                if _attr(res_lado, "parede_projeto_mm") is not None:
                    p_lado, o_lado = _passos_parede_isolacao_principal(res_lado, prefixo=rot_lado)
                    passos_base.extend(p_lado)
                    if o_lado and not obs_parede_cons:
                        obs_parede_cons = o_lado
        elif entradas and _attr(entradas[0][2], "parede_projeto_mm") is not None:
            p_lado, obs_parede_cons = _passos_parede_isolacao_principal(entradas[0][2])
            passos_base.extend(p_lado)
        if len(partes_q) > 1:
            passos_base.append(_passo(
                f"Quantidade consolidada de {plur}",
                f"Soma das {plur} de todos os grupos/lados atendidos",
                f"{' + '.join(partes_q)} = {_fmt(detalhe.get('quantidade_pecas'), 0)} {plur}",
            ))
        passos, observacao = _passos_fita_politica_perda(
            passos_base=passos_base,
            res=sub,
            n_pecas=int(detalhe.get("quantidade_pecas") or 0),
            sing=sing,
            plur=plur,
            fator=fator,
            comp_rolo=comp_rolo,
            soma_descricao=soma_m_desc,
        )
        return {
            "titulo": f"Consolidado — {titulo}",
            "passos": passos,
            "observacao": " ".join(p for p in (obs_parede_cons, observacao) if p) or None,
        }

    # Múltiplos materiais ou comprimentos nominais distintos dentro da mesma finalidade
    passos = [
        _passo(
            "Consumo consolidado do lote",
            "Soma dos consumos de cada grupo/lado",
            f"{soma_m_desc} = {_fmt(detalhe.get('metros_total'))} m",
        ),
    ]
    if fator != Decimal("1"):
        passos.append(_passo(
            f"Consumo consolidado com margem ({_fmt(fator)}×)",
            "Soma dos consumos com margem",
            f"{_fmt(detalhe.get('metros_total'))} m × {_fmt(fator)} = {_fmt(detalhe.get('metros_total_margem'))} m",
        ))
    passos.append(_passo(
        "Perda consolidada do lote",
        f"{_fmt(detalhe.get('perda_por_peca_m') or PERDA_FITA_POR_PECA_M)} m por {sing} × Quantidade total",
        f"{_fmt(detalhe.get('perda_por_peca_m') or PERDA_FITA_POR_PECA_M)} m × "
        f"{_fmt(detalhe.get('quantidade_pecas'), 0)} = {_fmt(detalhe.get('perda_metros'))} m",
    ))

    partes_compra = []
    for sub in subgrupos:
        nome_mat = sub.get("material_nome") or "Material"
        comp_sub = _dec(sub.get("comprimento_rolo_m"))
        if sub.get("rolos_disponiveis") and comp_sub and comp_sub > 0:
            rolos_sub = int(sub.get("rolos_total_margem") or 0)
            extras_sub = int(sub.get("rolos_extras_perda") or 0)
            partes_compra.append(f"{_fmt(rolos_sub, 0)} ({nome_mat})")
            passos.append(_passo(
                f"Grupo de compra — {nome_mat}",
                f"Rolos extras = teto(Perda ÷ Rolo); Compra = teto(Consumo ÷ Rolo + Rolos extras)",
                f"Consumo: {_fmt(sub.get('metros_total_margem'))} m | Perda: {_fmt(sub.get('perda_metros'))} m "
                f"→ {_rotulo_rolos_extras(extras_sub)} | Compra: {_fmt(rolos_sub, 0)} rolos (rolo {_fmt(comp_sub)} m)",
            ))
        else:
            passos.append(_passo(
                f"Grupo de compra — {nome_mat}",
                "Comprimento do rolo ausente no cadastro",
                f"Consumo: {_fmt(sub.get('metros_total_margem'))} m | Perda: {_fmt(sub.get('perda_metros'))} m — rolos pendentes",
            ))

    if partes_compra:
        sufixo_parcial = " (subtotal parcial)" if detalhe.get("parcial") else ""
        passos.append(_passo(
            f"Total de rolos recomendados{sufixo_parcial}",
            "Soma dos rolos inteiros calculados em cada grupo de compra",
            f"{' + '.join(partes_compra)} = {_fmt(detalhe.get('rolos_total_margem'), 0)} rolos",
        ))

    pendentes = detalhe.get("materiais_pendentes") or []
    if pendentes:
        obs = f"Contagem parcial/indisponível: falta comprimento do rolo para {', '.join(pendentes)}."
    else:
        obs = (
            "A sobra aproveitável de um rolo pode seguir para a próxima peça dentro do mesmo material e comprimento. "
            "Materiais ou comprimentos distintos são arredondados separadamente."
        )
    return {"titulo": f"Consolidado — {titulo}", "passos": passos, "observacao": obs}


def _memoria_consolidada_generica(
    *,
    titulo: str,
    entradas: list[tuple[str, Any, dict]],
    chave_calc: str,
    chave_margem: str,
    unidade: str,
    inteiro: bool = False,
    total_calc: Any = None,
    total_margem: Any = None,
    extra_obs: str | None = None,
) -> dict:
    casas = 0 if inteiro else 2
    partes_c = []
    partes_m = []
    for rotulo, _, res in entradas:
        vc = _dec(_attr(res, chave_calc))
        vm = _dec(_attr(res, chave_margem))
        if vc is not None:
            partes_c.append(f"{_fmt(vc, casas)} {unidade} ({rotulo})")
        if vm is not None:
            partes_m.append(f"{_fmt(vm, casas)} {unidade} ({rotulo})")
    passos = []
    if partes_c:
        passos.append(_passo(
            "Total calculado consolidado",
            "Soma dos subtotais de cada grupo/lado",
            f"{' + '.join(partes_c)} = {_fmt(total_calc, casas)} {unidade}",
        ))
    if partes_m:
        passos.append(_passo(
            "Total recomendado consolidado",
            "Soma dos subtotais recomendados com margem",
            f"{' + '.join(partes_m)} = {_fmt(total_margem, casas)} {unidade}",
        ))
    return {"titulo": f"Consolidado — {titulo}", "passos": passos, "observacao": extra_obs}


def anexar_memorias_calculo(
    resultado: dict,
    *,
    calculos_variacoes: list | None = None,
    detalhes_variacoes: list[dict] | None = None,
) -> dict:
    """Anexa `memoria_calculo` em cada resultado individual e em `consolidado['memorias']`."""
    if not isinstance(resultado, dict) or resultado.get("status") != "ok":
        return resultado

    is_multiespira = bool(resultado.get("is_multiespira"))
    politica_fita = str(resultado.get("politica_rolos_fita") or "")

    def _builders(lado: Any):
        return [
            ("condutor", "resultado_cobre", "Condutor", lambda r: _memoria_condutor(lado, r, is_multiespira)),
            ("iso_transposicao", "resultado_iso_transposicao", "Isolação da transposição", lambda r: _memoria_iso_transposicao(lado, r)),
            ("iso_entre_colunas", "resultado_iso_entre_colunas", "Isolação entre colunas", lambda r: _memoria_iso_entre_colunas(lado, r)),
            ("iso_espiras", "resultado_iso_espiras", "Isolação entre espiras", lambda r: _memoria_iso_espiras(lado, r)),
            ("iso_panqueca", "resultado_iso_panqueca", "Isolação da panqueca", lambda r: _memoria_fita("Isolação da panqueca", lado, r, is_multiespira)),
            ("iso_principal", "resultado_iso_principal", "Isolação principal", lambda r: _memoria_fita(
                "Isolação principal — Parte reta" if r.get("trecho_isolacao") else "Isolação principal", lado, r, is_multiespira,
            )),
            ("iso_principal_cabeceira", "resultado_iso_principal_cabeceira", "Isolação principal — Cabeceiras", lambda r: _memoria_fita(
                "Isolação principal — Cabeceiras", lado, r, is_multiespira,
            )),
            ("fita_condutiva", "resultado_fita_condutiva", "Fita condutiva", lambda r: _memoria_fita("Fita condutiva", lado, r, is_multiespira)),
            ("fita_semicondutiva", "resultado_fita_semicondutiva", "Fita semicondutiva", lambda r: _memoria_fita("Fita semicondutiva", lado, r, is_multiespira)),
            ("fita_fibra_vidro", "resultado_fita_fibra_vidro", "Cadarço de fibra de vidro / Fita de acabamento", lambda r: _memoria_fita("Cadarço de fibra de vidro / Fita de acabamento", lado, r, is_multiespira)),
            ("armalon", "resultado_armalon", "Armalon adesivado", lambda r: _memoria_armalon("Armalon adesivado", lado, r, is_multiespira)),
            ("protecao_forma_sem_adesivo", "resultado_protecao_forma_sem_adesivo", "Armalon sem adesivo", lambda r: _memoria_armalon("Armalon sem adesivo", lado, r, is_multiespira)),
            ("termoretratil", "resultado_termoretratil", "Tubo termorretrátil", lambda r: _memoria_termoretratil(lado, r, is_multiespira)),
            ("verniz_condutivo", "resultado_verniz_condutivo", "Verniz condutivo", lambda r: _memoria_quimico("Verniz condutivo", lado, r, is_multiespira)),
            ("resina_consolidacao", "resultado_resina_consolidacao", "Resina para consolidação", lambda r: _memoria_quimico("Resina para consolidação", lado, r, is_multiespira)),
            ("resina_cy", "resultado_resina_cy", "Resina de impregnação (CY)", lambda r: _memoria_quimico("Resina de impregnação (CY)", lado, r, is_multiespira)),
            ("resina_f", "resultado_resina_f", "Resina de acabamento", lambda r: _memoria_quimico("Resina de acabamento", lado, r, is_multiespira)),
            ("tinta_acabamento", "resultado_tinta", "Tinta", lambda r: _memoria_quimico("Tinta", lado, r, is_multiespira)),
            ("massa_condutiva", "resultado_massa_condutiva", "Massa condutiva", lambda r: _memoria_massa_condutiva(lado, r, is_multiespira)),
            ("silfoscoper", "resultado_silfoscoper", "Vareta Silfoscoper", lambda r: _memoria_silfoscoper(lado, r, is_multiespira)),
        ]

    # Monta a lista de instâncias ativas com seus rótulos de escopo
    instancias: list[tuple[str, Any]] = []
    if calculos_variacoes and detalhes_variacoes:
        for detalhes, calculo in zip(detalhes_variacoes, calculos_variacoes):
            rotulo = f"{detalhes['nome']}, passo {detalhes['passo']}"
            instancias.append((rotulo, calculo))
    else:
        fundo = resultado.get("fundo")
        topo = resultado.get("topo")
        if fundo is not None:
            rot_f = "Bobina" if is_multiespira else "Barra de fundo"
            instancias.append((rot_f, fundo))
        if topo is not None:
            instancias.append(("Barra de topo", topo))

    # 1) Anexa memória individual em cada instância ativa
    multi_instancias = len(instancias) > 1
    for rotulo, lado in instancias:
        for _, attr_res, _, builder in _builders(lado):
            res = _attr(lado, attr_res)
            if isinstance(res, dict) and res.get("calculavel"):
                memoria = builder(res)
                if multi_instancias:
                    memoria["titulo"] += f" | {rotulo}"
                res["memoria_calculo"] = memoria

    # 2) Constrói memórias consolidadas para o lote completo
    consolidado = resultado.get("consolidado")
    if isinstance(consolidado, dict) and instancias:
        memorias_cons: dict[str, dict] = {}
        fitas_cons = consolidado.get("fitas") or {}
        fitas_ids = {
            "iso_espiras",
            "iso_panqueca",
            "iso_principal",
            "iso_principal_cabeceira",
            "fita_condutiva",
            "fita_semicondutiva",
            "fita_fibra_vidro",
        }
        mapa_generico = {
            "condutor": ("peso_total_kg", "peso_total_margem_kg", "kg", False, "peso_cobre_total_kg", "peso_cobre_total_margem_kg"),
            "armalon": ("metros_total", "metros_total_margem", "m", False, "armalon_metros_total", "armalon_metros_margem"),
            "protecao_forma_sem_adesivo": ("metros_total", "metros_total_margem", "m", False, "protecao_forma_sem_adesivo_metros_total", "protecao_forma_sem_adesivo_metros_margem"),
            "termoretratil": ("metros_total", "metros_total_margem", "m", False, "termoretratil_metros_total", "termoretratil_metros_margem"),
            "verniz_condutivo": ("kg_total", "kg_total_margem", "kg", False, "verniz_condutivo_kg_total", "verniz_condutivo_kg_margem"),
            "resina_consolidacao": ("kg_total", "kg_total_margem", "kg", False, "resina_consolidacao_kg_total", "resina_consolidacao_kg_margem"),
            "resina_cy": ("kg_total", "kg_total_margem", "kg", False, "resina_cy_kg_total", "resina_cy_kg_margem"),
            "resina_f": ("kg_total", "kg_total_margem", "kg", False, "resina_f_kg_total", "resina_f_kg_margem"),
            "tinta_acabamento": ("kg_total", "kg_total_margem", "kg", False, "tinta_kg_total", "tinta_kg_margem"),
            "massa_condutiva": ("total_kg", "total_kg_margem", "kg", False, "massa_condutiva_total_kg", "massa_condutiva_total_margem"),
            "silfoscoper": ("varetas_total", "varetas_total_margem", "un.", True, "silfoscoper_varetas_total", "silfoscoper_varetas_margem"),
        }

        for config_id, attr_res, titulo_item, _ in _builders(instancias[0][1]):
            entradas = []
            for rotulo, lado in instancias:
                res = _attr(lado, attr_res)
                if isinstance(res, dict) and res.get("calculavel"):
                    entradas.append((rotulo, lado, res))
            if not entradas:
                continue
            if config_id == "iso_transposicao":
                cons_iso = consolidado.get("iso_transposicao")
                if not is_multiespira and isinstance(cons_iso, dict) and cons_iso.get("calculavel"):
                    memorias_cons[config_id] = _memoria_consolidada_iso_transposicao(cons_iso)
                continue
            if config_id == "iso_entre_colunas":
                cons_col = consolidado.get("iso_entre_colunas")
                if not is_multiespira and isinstance(cons_col, dict) and cons_col.get("calculavel"):
                    memorias_cons[config_id] = _memoria_consolidada_iso_entre_colunas(cons_col)
                continue
            if len(entradas) == 1:
                mem_unica = entradas[0][2].get("memoria_calculo")
                if mem_unica:
                    memorias_cons[config_id] = mem_unica
                continue

            if config_id in fitas_ids and politica_fita == POLITICA_ROLOS_PERDA_FIXA and config_id in fitas_cons:
                memorias_cons[config_id] = _memoria_consolidada_fita(
                    titulo=titulo_item,
                    detalhe=fitas_cons[config_id],
                    entradas=entradas,
                    is_multiespira=is_multiespira,
                )
            elif config_id in mapa_generico:
                ch_c, ch_m, unid, eh_int, cons_c, cons_m = mapa_generico[config_id]
                obs = None
                if config_id in ("armalon", "protecao_forma_sem_adesivo") and consolidado.get(f"{config_id}_unidade_principal") == "kg":
                    ch_c, ch_m, unid = "kg_total", "kg_total_margem", "kg"
                    cons_c, cons_m = f"{config_id}_kg_total", f"{config_id}_kg_margem"
                elif config_id == "armalon" and consolidado.get("armalon_rolos_margem"):
                    obs = f"Rolos consolidados (manta): {_fmt(consolidado.get('armalon_rolos_margem'), 0)} un."
                elif config_id == "protecao_forma_sem_adesivo" and consolidado.get("protecao_forma_sem_adesivo_rolos_margem"):
                    obs = f"Rolos consolidados (manta): {_fmt(consolidado.get('protecao_forma_sem_adesivo_rolos_margem'), 0)} un."
                memorias_cons[config_id] = _memoria_consolidada_generica(
                    titulo=titulo_item,
                    entradas=entradas,
                    chave_calc=ch_c,
                    chave_margem=ch_m,
                    unidade=unid,
                    inteiro=eh_int,
                    total_calc=consolidado.get(cons_c),
                    total_margem=consolidado.get(cons_m),
                    extra_obs=obs,
                )
            else:
                mem_ref = entradas[0][2].get("memoria_calculo")
                if mem_ref:
                    memorias_cons[config_id] = mem_ref

        consolidado["memorias"] = memorias_cons

    insumos_corte = resultado.get("insumos_corte_condutores")
    if isinstance(insumos_corte, dict):
        _anexar_memoria_insumos_corte_condutores(insumos_corte)

    return resultado


def _anexar_memoria_insumos_corte_condutores(insumos: dict) -> None:
    """Anexa a memória de cálculo por extenso em fita_crepe e escova_rotativa (Etapa 1)."""
    fita = insumos.get("fita_crepe")
    if isinstance(fita, dict):
        capacidade = int(fita.get("capacidade") or 0)
        base_tipo = str(fita.get("base_tipo") or "barras")
        eh_bobinas = base_tipo == "bobinas"
        plur = "bobinas" if eh_bobinas else "barras"
        if fita.get("calculavel"):
            qtd_pecas = int(fita.get("quantidade_pecas") or 0)
            qtd_rolos = int(fita.get("quantidade") or 0)
            unid_rolo = "rolo" if qtd_rolos == 1 else "rolos"
            passos: list[dict[str, str]] = []
            barras_f = fita.get("barras_fundo")
            barras_t = fita.get("barras_topo")
            if not eh_bobinas and barras_f is not None and barras_t is not None:
                passos.append(
                    _passo(
                        "Total de barras no lote",
                        "Barras de fundo + Barras de topo",
                        f"{_fmt(barras_f, 0)} + {_fmt(barras_t, 0)} = {_fmt(qtd_pecas, 0)} barras",
                    )
                )
            else:
                passos.append(
                    _passo(
                        f"Total de {plur} no lote",
                        f"Quantidade efetiva de {plur} do lote",
                        f"{_fmt(qtd_pecas, 0)} {plur}",
                    )
                )
            passos.append(
                _passo(
                    "Rolos de fita crepe (teto)",
                    f"teto(Total de {plur} ÷ {_fmt(capacidade, 0)} {plur} por rolo)",
                    f"teto({_fmt(qtd_pecas, 0)} ÷ {_fmt(capacidade, 0)}) = {_fmt(qtd_rolos, 0)} {unid_rolo}",
                )
            )
            fita["memoria_calculo"] = {
                "titulo": "Cálculo da fita crepe",
                "passos": passos,
                "observacao": (
                    f"Capacidade fixa de {_fmt(capacidade, 0)} {plur} por rolo, "
                    "consolidada no lote sem margem de segurança adicional."
                ),
            }
        else:
            fita["memoria_calculo"] = {
                "titulo": "Cálculo da fita crepe",
                "passos": [],
                "observacao": str(fita.get("motivo_indisponivel") or "Quantidade indisponível para o cálculo."),
            }

    escova = insumos.get("escova_rotativa")
    if isinstance(escova, dict):
        capacidade = int(escova.get("capacidade") or 300)
        lados = escova.get("lados") if isinstance(escova.get("lados"), dict) else {}
        passos_escova: list[dict[str, str]] = []
        subtotais_ativos: list[int] = []
        for chave, rotulo_padrao in (("fundo", "Barra de Fundo"), ("topo", "Barra de Topo")):
            lado_info = lados.get(chave)
            if not isinstance(lado_info, dict):
                continue
            barras = lado_info.get("barras")
            if barras is None or int(barras) <= 0:
                continue
            rotulo = str(lado_info.get("rotulo") or rotulo_padrao)
            cond_barra = lado_info.get("condutores_por_barra")
            subtotal = lado_info.get("subtotal_condutores")
            if subtotal is not None and cond_barra is not None:
                sub_int = int(subtotal)
                subtotais_ativos.append(sub_int)
                passos_escova.append(
                    _passo(
                        f"Condutores — {rotulo}",
                        f"Barras ({rotulo}) × Condutores por barra",
                        f"{_fmt(barras, 0)} × {_fmt(cond_barra, 0)} = {_fmt(sub_int, 0)} condutores",
                    )
                )
            else:
                passos_escova.append(
                    _passo(
                        f"Condutores — {rotulo}",
                        f"Barras ({rotulo}) × Condutores por barra",
                        f"{_fmt(barras, 0)} barras — contagem de condutores por barra indisponível",
                    )
                )

        if escova.get("calculavel"):
            total_cond = int(escova.get("total_condutores") or 0)
            qtd_unidades = int(escova.get("quantidade") or 0)
            un_por_par = int(escova.get("unidades_por_par") or 2)
            pares = int(escova.get("pares") if escova.get("pares") is not None else (qtd_unidades // un_por_par))
            unid_par = "par" if pares == 1 else "pares"
            if len(subtotais_ativos) > 1:
                soma_txt = " + ".join(_fmt(v, 0) for v in subtotais_ativos) + f" = {_fmt(total_cond, 0)} condutores"
            else:
                soma_txt = f"{_fmt(total_cond, 0)} condutores"
            passos_escova.append(
                _passo(
                    "Total de condutores físicos",
                    "Condutores de fundo + Condutores de topo",
                    soma_txt,
                )
            )
            passos_escova.append(
                _passo(
                    "Pares de escovas (teto)",
                    f"teto(Total de condutores ÷ {_fmt(capacidade, 0)} condutores por par)",
                    f"teto({_fmt(total_cond, 0)} ÷ {_fmt(capacidade, 0)}) = {_fmt(pares, 0)} {unid_par}",
                )
            )
            passos_escova.append(
                _passo(
                    "Quantidade unitária de escovas",
                    f"Pares de escovas × {_fmt(un_por_par, 0)} escovas por par",
                    f"{_fmt(pares, 0)} × {_fmt(un_por_par, 0)} = {_fmt(qtd_unidades, 0)} un.",
                )
            )
            escova["memoria_calculo"] = {
                "titulo": "Cálculo da escova rotativa",
                "passos": passos_escova,
                "observacao": (
                    f"Capacidade fixa de {_fmt(capacidade, 0)} condutores físicos por par "
                    f"({_fmt(un_por_par, 0)} un./par), consolidada no lote sem margem de segurança adicional."
                ),
            }
        else:
            escova["memoria_calculo"] = {
                "titulo": "Cálculo da escova rotativa",
                "passos": passos_escova,
                "observacao": str(escova.get("motivo_indisponivel") or "Dados insuficientes para o cálculo."),
            }


def construir_memoria_ferramentas(ferramentas_resumo: dict | None) -> dict[str, dict]:
    """Gera a memória de cálculo das ferramentas automáticas (Etiquetas, Lixas e fixações Roebel de cura)."""
    if not isinstance(ferramentas_resumo, dict):
        return {}
    qtd = int(ferramentas_resumo.get("quantidade_pecas") or 0)
    unidade = str(ferramentas_resumo.get("unidade") or "barras")
    eh_bobina = unidade.startswith("bobina")
    etiq = ferramentas_resumo.get("etiquetas") or {}
    lixas = ferramentas_resumo.get("lixas") or {}
    mult_lixa = 2 if eh_bobina else 1

    memorias: dict[str, dict] = {
        "etiquetas": {
            "titulo": "Cálculo automático de etiquetas",
            "passos": [
                _passo(
                    "Quantidade automática",
                    f"1 etiqueta por {'bobina' if eh_bobina else 'barra'} × Quantidade total de {unidade}",
                    f"1 × {_fmt(qtd, 0)} = {_fmt(etiq.get('automatico'), 0)} un.",
                ),
            ],
            "observacao": (
                f"Substituído pelo ajuste manual cadastrado ({etiq.get('manual')} un.)."
                if etiq.get("manual") is not None
                else None
            ),
        },
        "lixas": {
            "titulo": "Cálculo automático de lixas pós-cura",
            "passos": [
                _passo(
                    "Quantidade automática",
                    f"{mult_lixa} {'lixas por bobina' if eh_bobina else 'lixa por barra'} × Quantidade total de {unidade}",
                    f"{mult_lixa} × {_fmt(qtd, 0)} = {_fmt(lixas.get('automatico'), 0)} un.",
                ),
            ],
            "observacao": (
                f"Substituído pelo ajuste manual cadastrado ({lixas.get('manual')} un.)."
                if lixas.get("manual") is not None
                else None
            ),
        },
    }

    if not eh_bobina:
        for chave, titulo_item, padrao_por_lote in (
            ("cura_cond_barra_roscada_1", 'Barra roscada 1"', 6),
            ("cura_cond_porca_1", 'Porca 1"', 96),
        ):
            bloco = ferramentas_resumo.get(chave) or {}
            if bloco.get("automatico") is None:
                continue
            tam_lote = int(bloco.get("tamanho_lote") or 50)
            lotes = int(bloco.get("lotes") or 0)
            por_lote = int(bloco.get("pecas_por_lote") or padrao_por_lote)
            auto = int(bloco.get("automatico") or 0)
            manual = bloco.get("manual")
            memorias[chave] = {
                "titulo": f"Cálculo automático — {titulo_item}",
                "passos": [
                    _passo(
                        "Quantidade de lotes (arredondado para cima)",
                        f"teto(Quantidade total de barras ÷ {_fmt(tam_lote, 0)} barras por lote)",
                        f"teto({_fmt(qtd, 0)} ÷ {_fmt(tam_lote, 0)}) = {_fmt(lotes, 0)} lote(s)",
                    ),
                    _passo(
                        "Quantidade automática por lote",
                        f"Quantidade de lotes × {_fmt(por_lote, 0)} peças por lote",
                        f"{_fmt(lotes, 0)} × {_fmt(por_lote, 0)} = {_fmt(auto, 0)} un.",
                    ),
                ],
                "observacao": (
                    f"Substituído pelo ajuste manual cadastrado ({manual} un.)."
                    if manual is not None
                    else f"Cálculo por lote inteiro de {_fmt(tam_lote, 0)} barras Roebel, sem incidência de margem de segurança."
                ),
            }

    return memorias
