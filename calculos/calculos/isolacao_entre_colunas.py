"""
Cálculo de consumo linear (metros) de isolação entre colunas para barras Roebel
simples e duplas, por corte longitudinal de tiras ao longo da largura do rolo.

Regras:
- Cada barra consome 1 tira inteira (tanto em Roebel simples quanto dupla).
- Comprimento da tira = parte reta da barra (L) + 20 mm em cada extremidade.
- Largura nominal da tira = altura interna do feixe na parte reta (`altura_feixe_reta_mm`).
- Largura reservada para corte = largura nominal × 1,05 (perda transversal de 5%).
- Rendimento por comprimento = piso(largura_rolo_mm ÷ largura_corte_mm).
- Comprimentos de corte = teto(tiras_necessarias ÷ tiras_por_comprimento).
- Metros necessários = comprimentos_de_corte × comprimento_tira_mm ÷ 1.000.
- Sem perda fixa de 2 m por peça, sem arredondamento comercial por rolo e sem
  conversão para kg (unidade principal sempre em metros).
"""

from __future__ import annotations

from collections import OrderedDict
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from typing import Any

from .isolacao_transposicao import formatar_decimal_br
from .pendencias_material import referencia_cadastro_material
from .rolos_fita import chave_material_fita, nome_material_fita

FATOR_PERDA_TRANSVERSAL_ENTRE_COLUNAS = Decimal("1.05")
PERDA_TRANSVERSAL_PCT = Decimal("5")
EXCEDENTE_POR_EXTREMIDADE_MM = Decimal("20")
_MIL = Decimal("1000")
ITEM_PENDENCIA_ENTRE_COLUNAS = "Isolação entre colunas"


def _get_attr(obj: Any, campo: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(campo, default)
    return getattr(obj, campo, default)


def _parse_decimal_finito(valor: Any) -> tuple[Decimal | None, bool]:
    if valor is None or valor == "":
        return None, False
    if isinstance(valor, bool):
        return None, True
    if isinstance(valor, Decimal):
        return (valor, False) if valor.is_finite() else (None, True)
    try:
        texto = str(valor).strip().replace(",", ".")
        if not texto:
            return None, False
        numero = Decimal(texto)
    except (InvalidOperation, TypeError, ValueError):
        return None, True
    if not numero.is_finite():
        return None, True
    return numero, False


def _parse_inteiro_nao_negativo(valor: Any) -> tuple[int | None, str | None]:
    if valor is None or valor == "":
        return None, "ausente"
    if isinstance(valor, bool):
        return None, "invalido"
    numero, invalido = _parse_decimal_finito(valor)
    if invalido or numero is None:
        return None, "invalido"
    if numero < 0 or numero != numero.to_integral_value():
        return None, "invalido"
    return int(numero), None


def _ceil_div_int(numerador: int, denominador: int) -> int:
    if numerador <= 0 or denominador <= 0:
        return 0
    return (numerador + denominador - 1) // denominador


def _ceil_decimal_int(valor: Decimal) -> int:
    if valor <= 0:
        return 0
    return int(valor.to_integral_value(rounding=ROUND_CEILING))


def calcular_isolacao_entre_colunas(
    *,
    material: Any,
    altura_feixe_reta_mm: Any,
    comprimento_parte_reta_mm: Any,
    n_barras: Any,
    fator_margem: Any = Decimal("1"),
    largura_rolo_mm: Any = None,
    comprimento_rolo_m: Any = None,
    fonte_altura: str = "geometria_roebel",
    motivo_altura_indisponivel: str | None = None,
) -> dict[str, Any]:
    """
    Dimensiona o corte da isolação entre colunas para um lado Roebel.
    Retorna resultado com `Decimal` para dimensões/metros e `int` para contagens.
    """
    fator_dec, fator_inv = _parse_decimal_finito(fator_margem)
    barras_int, barras_erro = _parse_inteiro_nao_negativo(n_barras)

    altura_dec, altura_inv = _parse_decimal_finito(altura_feixe_reta_mm)
    parte_reta_dec, _ = _parse_decimal_finito(comprimento_parte_reta_mm)
    comp_dec = (
        parte_reta_dec + 2 * EXCEDENTE_POR_EXTREMIDADE_MM
        if parte_reta_dec is not None and parte_reta_dec > 0
        else None
    )

    raw_largura = largura_rolo_mm if largura_rolo_mm is not None else _get_attr(material, "largura_mm")
    raw_comp_rolo = comprimento_rolo_m if comprimento_rolo_m is not None else _get_attr(material, "comprimento_rolo_m")
    largura_rolo_dec, largura_rolo_inv = _parse_decimal_finito(raw_largura)
    comp_rolo_dec, comp_rolo_inv = _parse_decimal_finito(raw_comp_rolo)
    espessura_dec, _ = _parse_decimal_finito(_get_attr(material, "espessura_mm"))

    comp_rolo_valido = (
        comp_rolo_dec
        if (not comp_rolo_inv and comp_rolo_dec is not None and comp_rolo_dec > 0)
        else None
    )

    def _montar_base(
        *,
        calculavel: bool,
        motivo: str | None = None,
        aviso: str | None = None,
        pendencias: list[dict[str, str]] | None = None,
        largura_corte_mm: Decimal | None = None,
        tiras_por_comprimento: int | None = None,
        tiras_necessarias: int = 0,
        comprimentos_de_corte: int = 0,
        tiras_obtidas: int = 0,
        tiras_sobrantes: int = 0,
        metros_total: Decimal = Decimal("0"),
        metros_barra: Decimal = Decimal("0"),
        tiras_necessarias_margem: int = 0,
        comprimentos_de_corte_margem: int = 0,
        tiras_obtidas_margem: int = 0,
        tiras_sobrantes_margem: int = 0,
        metros_total_margem: Decimal = Decimal("0"),
        metros_barra_margem: Decimal = Decimal("0"),
    ) -> dict[str, Any]:
        return {
            "calculavel": calculavel,
            "motivo_indisponivel": motivo,
            "aviso": aviso,
            "pendencias": list(pendencias or []),
            "material": material,
            "material_nome": nome_material_fita(material),
            "material_codigo": str(_get_attr(material, "codigo_material", "") or ""),
            "unidade_principal": "m",
            "espessura_isolacao_mm": espessura_dec if espessura_dec is not None else Decimal("0"),
            "largura_rolo_mm": largura_rolo_dec if not largura_rolo_inv else None,
            "comprimento_rolo_m": comp_rolo_valido,
            "altura_feixe_reta_mm": altura_dec if not altura_inv else None,
            "fonte_altura": fonte_altura,
            "perda_transversal_pct": PERDA_TRANSVERSAL_PCT,
            "fator_perda_transversal": FATOR_PERDA_TRANSVERSAL_ENTRE_COLUNAS,
            "largura_corte_mm": largura_corte_mm,
            "comprimento_tira_mm": comp_dec,
            "n_barras": barras_int if barras_int is not None else 0,
            "fator_margem": fator_dec if (not fator_inv and fator_dec is not None) else Decimal("1"),
            "tiras_por_barra": 1,
            "tiras_por_comprimento": tiras_por_comprimento,
            "tiras_necessarias": tiras_necessarias,
            "comprimentos_de_corte": comprimentos_de_corte,
            "tiras_obtidas": tiras_obtidas,
            "tiras_sobrantes": tiras_sobrantes,
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "tiras_necessarias_margem": tiras_necessarias_margem,
            "comprimentos_de_corte_margem": comprimentos_de_corte_margem,
            "tiras_obtidas_margem": tiras_obtidas_margem,
            "tiras_sobrantes_margem": tiras_sobrantes_margem,
            "base_calculo": {
                "largura_rolo_mm": largura_rolo_dec if not largura_rolo_inv else None,
                "comprimento_rolo_m": comp_rolo_valido,
                "altura_feixe_reta_mm": altura_dec if not altura_inv else None,
                "fonte_altura": fonte_altura,
                "perda_transversal_pct": PERDA_TRANSVERSAL_PCT,
                "largura_corte_mm": largura_corte_mm,
                "comprimento_tira_mm": comp_dec,
                "cotas_comprimento": {"L": parte_reta_dec},
                "n_barras": barras_int if barras_int is not None else 0,
                "tiras_por_barra": 1,
                "tiras_por_comprimento": tiras_por_comprimento,
                "tiras_necessarias": tiras_necessarias,
                "comprimentos_de_corte": comprimentos_de_corte,
                "tiras_obtidas": tiras_obtidas,
                "tiras_sobrantes": tiras_sobrantes,
                "tiras_necessarias_margem": tiras_necessarias_margem,
                "comprimentos_de_corte_margem": comprimentos_de_corte_margem,
                "tiras_obtidas_margem": tiras_obtidas_margem,
                "tiras_sobrantes_margem": tiras_sobrantes_margem,
            },
        }

    # Material opcional: sem material selecionado, não gera pendência
    if material is None:
        return _montar_base(
            calculavel=False,
            motivo="Material de isolação entre colunas não selecionado.",
            pendencias=[],
        )

    if barras_erro == "invalido":
        motivo = "Quantidade de barras inválida para isolação entre colunas: informe um inteiro não negativo."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": ITEM_PENDENCIA_ENTRE_COLUNAS, "motivo": motivo, "tipo": "erro"}],
        )

    if fator_inv or fator_dec is None or fator_dec < Decimal("1"):
        motivo = "Coeficiente de segurança inválido para isolação entre colunas: informe um valor finito >= 1,00."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": ITEM_PENDENCIA_ENTRE_COLUNAS, "motivo": motivo, "tipo": "erro"}],
        )

    if barras_erro == "ausente":
        motivo = "Quantidade de barras ausente para calcular a isolação entre colunas."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": ITEM_PENDENCIA_ENTRE_COLUNAS, "motivo": motivo, "tipo": "erro"}],
        )

    assert barras_int is not None
    # Lote explicitamente zerado -> consumo zero sem pendências
    if barras_int == 0:
        largura_corte_info = (
            altura_dec * FATOR_PERDA_TRANSVERSAL_ENTRE_COLUNAS
            if (not altura_inv and altura_dec is not None and altura_dec > 0)
            else None
        )
        rend_info = None
        if (
            largura_corte_info is not None
            and not largura_rolo_inv
            and largura_rolo_dec is not None
            and largura_rolo_dec > 0
        ):
            rend_calc = int(largura_rolo_dec // largura_corte_info)
            if rend_calc > 0:
                rend_info = rend_calc
        return _montar_base(
            calculavel=True,
            largura_corte_mm=largura_corte_info,
            tiras_por_comprimento=rend_info,
            tiras_necessarias=0,
            comprimentos_de_corte=0,
            tiras_obtidas=0,
            tiras_sobrantes=0,
            metros_total=Decimal("0"),
            metros_barra=Decimal("0"),
            tiras_necessarias_margem=0,
            comprimentos_de_corte_margem=0,
            tiras_obtidas_margem=0,
            tiras_sobrantes_margem=0,
            metros_total_margem=Decimal("0"),
            metros_barra_margem=Decimal("0"),
        )

    # Demanda positiva: exigir medidas positivas e finitas
    pendencias_erro: list[dict[str, str]] = []
    if largura_rolo_inv or largura_rolo_dec is None or largura_rolo_dec <= 0:
        pendencia_largura: dict[str, Any] = {
            "item": ITEM_PENDENCIA_ENTRE_COLUNAS,
            "motivo": (
                f"O material '{nome_material_fita(material) or ITEM_PENDENCIA_ENTRE_COLUNAS}' "
                "não possui largura útil do rolo (largura_mm) positiva cadastrada."
            ),
            "tipo": "erro",
        }
        if largura_rolo_mm is None:
            ref_largura = referencia_cadastro_material(material, ["largura_mm"])
            if ref_largura:
                pendencia_largura["cadastro_material"] = ref_largura
        pendencias_erro.append(pendencia_largura)

    if altura_inv or altura_dec is None or altura_dec <= 0:
        motivo_alt = motivo_altura_indisponivel or (
            "Altura interna do feixe na parte reta indisponível ou inválida para calcular a isolação entre colunas."
        )
        pendencias_erro.append({
            "item": ITEM_PENDENCIA_ENTRE_COLUNAS,
            "motivo": motivo_alt,
            "tipo": "erro",
        })

    if comp_dec is None:
        pendencias_erro.append({
            "item": ITEM_PENDENCIA_ENTRE_COLUNAS,
            "motivo": (
                "Comprimento da parte reta da barra (L) ausente ou inválido "
                "para calcular a isolação entre colunas."
            ),
            "tipo": "erro",
        })

    if comp_rolo_inv or (comp_rolo_dec is not None and comp_rolo_dec < 0):
        pendencia_comp: dict[str, Any] = {
            "item": ITEM_PENDENCIA_ENTRE_COLUNAS,
            "motivo": "Comprimento cadastrado do rolo/chapa (comprimento_rolo_m) inválido.",
            "tipo": "erro",
        }
        if comprimento_rolo_m is None:
            ref_comp = referencia_cadastro_material(material, ["comprimento_rolo_m"])
            if ref_comp:
                pendencia_comp["cadastro_material"] = ref_comp
        pendencias_erro.append(pendencia_comp)

    if pendencias_erro:
        return _montar_base(
            calculavel=False,
            motivo=" ".join(p["motivo"] for p in pendencias_erro),
            pendencias=pendencias_erro,
            tiras_necessarias=barras_int,
        )

    assert largura_rolo_dec is not None and altura_dec is not None and comp_dec is not None
    largura_corte_mm = altura_dec * FATOR_PERDA_TRANSVERSAL_ENTRE_COLUNAS

    if comp_rolo_valido is not None and (comp_rolo_valido * _MIL) < comp_dec:
        motivo = (
            f"O comprimento cadastrado do rolo/chapa ({formatar_decimal_br(comp_rolo_valido, max_casas=2)} m = "
            f"{formatar_decimal_br(comp_rolo_valido * _MIL, max_casas=2)} mm) é menor que o comprimento de uma tira "
            f"({formatar_decimal_br(comp_dec, max_casas=2)} mm), impedindo o corte contínuo."
        )
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": ITEM_PENDENCIA_ENTRE_COLUNAS, "motivo": motivo, "tipo": "erro"}],
            largura_corte_mm=largura_corte_mm,
            tiras_necessarias=barras_int,
        )

    tiras_por_comprimento = int(largura_rolo_dec // largura_corte_mm)
    if tiras_por_comprimento <= 0:
        motivo = (
            f"Nenhuma tira cabe na largura do rolo: largura_mm "
            f"({formatar_decimal_br(largura_rolo_dec, max_casas=2)} mm) é menor que a largura reservada "
            f"com 5% ({formatar_decimal_br(largura_corte_mm, max_casas=2)} mm)."
        )
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": ITEM_PENDENCIA_ENTRE_COLUNAS, "motivo": motivo, "tipo": "erro"}],
            largura_corte_mm=largura_corte_mm,
            tiras_por_comprimento=0,
            tiras_necessarias=barras_int,
        )

    tiras_necessarias = barras_int
    comprimentos_de_corte = _ceil_div_int(tiras_necessarias, tiras_por_comprimento)
    tiras_obtidas = comprimentos_de_corte * tiras_por_comprimento
    tiras_sobrantes = tiras_obtidas - tiras_necessarias
    metros_total = Decimal(comprimentos_de_corte) * comp_dec / _MIL
    metros_barra = metros_total / Decimal(barras_int)

    tiras_necessarias_margem = _ceil_decimal_int(Decimal(tiras_necessarias) * fator_dec)
    comprimentos_de_corte_margem = _ceil_div_int(tiras_necessarias_margem, tiras_por_comprimento)
    tiras_obtidas_margem = comprimentos_de_corte_margem * tiras_por_comprimento
    tiras_sobrantes_margem = tiras_obtidas_margem - tiras_necessarias_margem
    metros_total_margem = Decimal(comprimentos_de_corte_margem) * comp_dec / _MIL
    metros_barra_margem = metros_total_margem / Decimal(barras_int)

    return _montar_base(
        calculavel=True,
        motivo=None,
        aviso=None,
        pendencias=[],
        largura_corte_mm=largura_corte_mm,
        tiras_por_comprimento=tiras_por_comprimento,
        tiras_necessarias=tiras_necessarias,
        comprimentos_de_corte=comprimentos_de_corte,
        tiras_obtidas=tiras_obtidas,
        tiras_sobrantes=tiras_sobrantes,
        metros_total=metros_total,
        metros_barra=metros_barra,
        tiras_necessarias_margem=tiras_necessarias_margem,
        comprimentos_de_corte_margem=comprimentos_de_corte_margem,
        tiras_obtidas_margem=tiras_obtidas_margem,
        tiras_sobrantes_margem=tiras_sobrantes_margem,
        metros_total_margem=metros_total_margem,
        metros_barra_margem=metros_barra_margem,
    )


def consolidar_isolacao_entre_colunas(
    lados_resultados: list[tuple[str, dict[str, Any]]],
) -> dict[str, Any]:
    """
    Consolida a isolação entre colunas entre lados Roebel ativos (ex.: Fundo e Topo).

    Regras:
    - Agrupa por identidade do material (`chave_material_fita`) e medidas exatas de corte
      (`largura_rolo_mm`, `altura_feixe_reta_mm`, `largura_corte_mm`, `comprimento_tira_mm`).
    - Soma demandas de tiras compatíveis ANTES do teto de comprimentos.
    - Para margem, soma `quantidade_barras_lado × fator_margem_lado` em Decimal no grupo,
      arredonda para cima em tiras recomendadas e aplica o mesmo teto de comprimentos.
    - Cortes incompatíveis do mesmo material mantêm tetos separados e somam seus metros.
    - Materiais distintos mantêm entradas separadas em `materiais[]`.
    - Lados com material selecionado porém inválidos são preservados em `lados_pendentes`
      e nos respectivos registros de `materiais[]` para manter a seleção visível.
    """
    lados_pendentes: list[dict[str, str]] = []
    lados_calculaveis: list[tuple[str, dict[str, Any]]] = []
    lados_com_erro_material: list[tuple[str, dict[str, Any]]] = []
    tem_algum_material_ou_erro = False

    for nome_lado, res in lados_resultados:
        if not isinstance(res, dict):
            continue
        if res.get("calculavel"):
            lados_calculaveis.append((nome_lado, res))
            tem_algum_material_ou_erro = True
        elif res.get("material") is not None or res.get("pendencias"):
            tem_algum_material_ou_erro = True
            motivo = res.get("motivo_indisponivel") or "Isolação entre colunas indisponível."
            lados_pendentes.append({"lado": nome_lado, "motivo": motivo})
            lados_com_erro_material.append((nome_lado, res))

    if not tem_algum_material_ou_erro:
        return {
            "calculavel": False,
            "parcial": False,
            "motivo_indisponivel": None,
            "aviso": None,
            "lados_pendentes": [],
            "multiplos_materiais": False,
            "multiplos_cortes": False,
            "materiais": [],
            "cortes": [],
            "tiras_necessarias": 0,
            "tiras_necessarias_margem": 0,
            "comprimentos_de_corte": 0,
            "comprimentos_de_corte_margem": 0,
            "tiras_obtidas": 0,
            "tiras_obtidas_margem": 0,
            "tiras_sobrantes": 0,
            "tiras_sobrantes_margem": 0,
            "metros_total": Decimal("0"),
            "metros_total_margem": Decimal("0"),
            "unidade_principal": "m",
        }

    materiais_map: OrderedDict[tuple[str, Any], dict[str, Any]] = OrderedDict()

    def _garantir_entry(res: dict[str, Any]) -> dict[str, Any]:
        material = res.get("material")
        mat_key = chave_material_fita(material)
        if mat_key not in materiais_map:
            comp_rolo = res.get("comprimento_rolo_m")
            materiais_map[mat_key] = {
                "material": material,
                "material_nome": res.get("material_nome") or nome_material_fita(material),
                "material_codigo": res.get("material_codigo") or str(_get_attr(material, "codigo_material", "") or ""),
                "largura_rolo_mm": res.get("largura_rolo_mm"),
                "comprimento_rolo_m": comp_rolo if (isinstance(comp_rolo, Decimal) and comp_rolo > 0) else None,
                "lados": [],
                "lados_pendentes": [],
                "cortes_map": OrderedDict(),
                "tem_calculavel": False,
            }
        entry = materiais_map[mat_key]
        if entry["largura_rolo_mm"] is None and res.get("largura_rolo_mm") is not None:
            entry["largura_rolo_mm"] = res["largura_rolo_mm"]
        if entry["comprimento_rolo_m"] is None and isinstance(res.get("comprimento_rolo_m"), Decimal) and res["comprimento_rolo_m"] > 0:
            entry["comprimento_rolo_m"] = res["comprimento_rolo_m"]
        return entry

    for nome_lado, res in lados_calculaveis:
        entry_mat = _garantir_entry(res)
        entry_mat["tem_calculavel"] = True
        tiras = int(res.get("tiras_necessarias") or 0)
        n_barras = int(res.get("n_barras") or 0)
        fator_dec, fator_inv = _parse_decimal_finito(res.get("fator_margem"))
        if fator_inv or fator_dec is None or fator_dec < Decimal("1"):
            fator_dec = Decimal("1")

        lado_info = {
            "lado": nome_lado,
            "n_barras": n_barras,
            "tiras_necessarias": tiras,
            "fator_margem": fator_dec,
            "altura_feixe_reta_mm": res.get("altura_feixe_reta_mm"),
            "largura_corte_mm": res.get("largura_corte_mm"),
            "comprimento_tira_mm": res.get("comprimento_tira_mm"),
            "largura_rolo_mm": res.get("largura_rolo_mm"),
            "fonte_altura": res.get("fonte_altura") or "geometria_roebel",
        }
        entry_mat["lados"].append(lado_info)

        if tiras == 0:
            continue

        largura_rolo_mm = res["largura_rolo_mm"]
        altura_feixe_reta_mm = res["altura_feixe_reta_mm"]
        largura_corte_mm = res["largura_corte_mm"]
        comprimento_tira_mm = res["comprimento_tira_mm"]
        corte_key = (largura_rolo_mm, altura_feixe_reta_mm, largura_corte_mm, comprimento_tira_mm)

        if corte_key not in entry_mat["cortes_map"]:
            entry_mat["cortes_map"][corte_key] = {
                "largura_rolo_mm": largura_rolo_mm,
                "altura_feixe_reta_mm": altura_feixe_reta_mm,
                "largura_corte_mm": largura_corte_mm,
                "comprimento_tira_mm": comprimento_tira_mm,
                "tiras_por_comprimento": int(res["tiras_por_comprimento"]),
                "fonte_altura": res.get("fonte_altura") or "geometria_roebel",
                "cotas_comprimento": (res.get("base_calculo") or {}).get("cotas_comprimento"),
                "lados": [],
                "tiras_necessarias": 0,
                "demanda_margem_bruta": Decimal("0"),
                "n_barras_total": 0,
            }
        corte_entry = entry_mat["cortes_map"][corte_key]
        corte_entry["lados"].append(lado_info)
        corte_entry["tiras_necessarias"] += tiras
        corte_entry["demanda_margem_bruta"] += Decimal(tiras) * fator_dec
        corte_entry["n_barras_total"] += n_barras

    for nome_lado, res in lados_com_erro_material:
        entry_mat = _garantir_entry(res)
        motivo = res.get("motivo_indisponivel") or "Isolação entre colunas indisponível."
        entry_mat["lados_pendentes"].append({"lado": nome_lado, "motivo": motivo})
        entry_mat["lados"].append({
            "lado": nome_lado,
            "n_barras": int(res.get("n_barras") or 0),
            "tiras_necessarias": int(res.get("tiras_necessarias") or 0),
            "fator_margem": res.get("fator_margem") or Decimal("1"),
            "altura_feixe_reta_mm": res.get("altura_feixe_reta_mm"),
            "largura_corte_mm": res.get("largura_corte_mm"),
            "comprimento_tira_mm": res.get("comprimento_tira_mm"),
            "largura_rolo_mm": res.get("largura_rolo_mm"),
            "fonte_altura": res.get("fonte_altura") or "geometria_roebel",
            "indisponivel": True,
            "motivo": motivo,
        })

    materiais_lista: list[dict[str, Any]] = []
    cortes_lista: list[dict[str, Any]] = []
    metros_total_geral = Decimal("0")
    metros_margem_geral = Decimal("0")
    tiras_total_geral = 0
    tiras_margem_geral = 0
    comps_total_geral = 0
    comps_margem_geral = 0
    obtidas_total_geral = 0
    obtidas_margem_geral = 0
    sobrantes_total_geral = 0
    sobrantes_margem_geral = 0
    avisos_gerais: list[str] = []

    for entry_mat in materiais_map.values():
        cortes_do_material: list[dict[str, Any]] = []
        mat_metros_total = Decimal("0")
        mat_metros_margem = Decimal("0")
        mat_tiras_total = 0
        mat_tiras_margem = 0
        mat_comps_total = 0
        mat_comps_margem = 0
        mat_obtidas_total = 0
        mat_obtidas_margem = 0
        mat_sobrantes_total = 0
        mat_sobrantes_margem = 0

        for corte_entry in entry_mat["cortes_map"].values():
            rend = corte_entry["tiras_por_comprimento"]
            tiras_nec = corte_entry["tiras_necessarias"]
            comps_nec = _ceil_div_int(tiras_nec, rend)
            tiras_obt = comps_nec * rend
            tiras_sob = tiras_obt - tiras_nec
            metros = Decimal(comps_nec) * corte_entry["comprimento_tira_mm"] / _MIL

            tiras_nec_m = _ceil_decimal_int(corte_entry["demanda_margem_bruta"])
            comps_nec_m = _ceil_div_int(tiras_nec_m, rend)
            tiras_obt_m = comps_nec_m * rend
            tiras_sob_m = tiras_obt_m - tiras_nec_m
            metros_m = Decimal(comps_nec_m) * corte_entry["comprimento_tira_mm"] / _MIL

            corte_res = {
                "material_nome": entry_mat["material_nome"],
                "material_codigo": entry_mat["material_codigo"],
                "lados": corte_entry["lados"],
                "lados_labels": [item["lado"] for item in corte_entry["lados"]],
                "n_barras_total": corte_entry["n_barras_total"],
                "largura_rolo_mm": corte_entry["largura_rolo_mm"],
                "comprimento_rolo_m": entry_mat["comprimento_rolo_m"],
                "altura_feixe_reta_mm": corte_entry["altura_feixe_reta_mm"],
                "largura_corte_mm": corte_entry["largura_corte_mm"],
                "comprimento_tira_mm": corte_entry["comprimento_tira_mm"],
                "fonte_altura": corte_entry["fonte_altura"],
                "cotas_comprimento": corte_entry["cotas_comprimento"],
                "tiras_por_comprimento": rend,
                "tiras_necessarias": tiras_nec,
                "comprimentos_de_corte": comps_nec,
                "tiras_obtidas": tiras_obt,
                "tiras_sobrantes": tiras_sob,
                "metros_total": metros,
                "tiras_necessarias_margem": tiras_nec_m,
                "comprimentos_de_corte_margem": comps_nec_m,
                "tiras_obtidas_margem": tiras_obt_m,
                "tiras_sobrantes_margem": tiras_sob_m,
                "metros_total_margem": metros_m,
            }
            cortes_do_material.append(corte_res)
            cortes_lista.append(corte_res)

            mat_metros_total += metros
            mat_metros_margem += metros_m
            mat_tiras_total += tiras_nec
            mat_tiras_margem += tiras_nec_m
            mat_comps_total += comps_nec
            mat_comps_margem += comps_nec_m
            mat_obtidas_total += tiras_obt
            mat_obtidas_margem += tiras_obt_m
            mat_sobrantes_total += tiras_sob
            mat_sobrantes_margem += tiras_sob_m

        mat_calc = entry_mat["tem_calculavel"]
        mat_pendentes = entry_mat["lados_pendentes"]
        if mat_calc and mat_pendentes:
            status_mat = "parcial"
            lados_txt = ", ".join(p["lado"] for p in mat_pendentes)
            mat_aviso = f"Subtotal parcial: lado(s) pendente(s) ({lados_txt}) não entraram no cálculo."
            mat_motivo = None
        elif mat_calc:
            status_mat = "calculavel"
            mat_aviso = None
            mat_motivo = None
        else:
            status_mat = "indisponivel"
            mat_motivo = "; ".join(f"{p['lado']}: {p['motivo']}" for p in mat_pendentes)
            mat_aviso = mat_motivo

        lados_labels_mat = list(dict.fromkeys(item["lado"] for item in entry_mat["lados"]))
        materiais_lista.append({
            "material": entry_mat["material"],
            "material_nome": entry_mat["material_nome"],
            "material_codigo": entry_mat["material_codigo"],
            "lados": entry_mat["lados"],
            "lados_labels": lados_labels_mat,
            "lados_pendentes": mat_pendentes,
            "status": status_mat,
            "calculavel": mat_calc,
            "motivo_indisponivel": mat_motivo,
            "aviso": mat_aviso,
            "n_barras_total": sum(item["n_barras"] for item in entry_mat["lados"]),
            "largura_rolo_mm": entry_mat["largura_rolo_mm"],
            "comprimento_rolo_m": entry_mat["comprimento_rolo_m"],
            "cortes": cortes_do_material,
            "tiras_necessarias": mat_tiras_total,
            "tiras_necessarias_margem": mat_tiras_margem,
            "comprimentos_de_corte": mat_comps_total,
            "comprimentos_de_corte_margem": mat_comps_margem,
            "tiras_obtidas": mat_obtidas_total,
            "tiras_obtidas_margem": mat_obtidas_margem,
            "tiras_sobrantes": mat_sobrantes_total,
            "tiras_sobrantes_margem": mat_sobrantes_margem,
            "metros_total": mat_metros_total,
            "metros_total_margem": mat_metros_margem,
            "unidade_principal": "m",
        })

        if mat_calc:
            metros_total_geral += mat_metros_total
            metros_margem_geral += mat_metros_margem
            tiras_total_geral += mat_tiras_total
            tiras_margem_geral += mat_tiras_margem
            comps_total_geral += mat_comps_total
            comps_margem_geral += mat_comps_margem
            obtidas_total_geral += mat_obtidas_total
            obtidas_margem_geral += mat_obtidas_margem
            sobrantes_total_geral += mat_sobrantes_total
            sobrantes_margem_geral += mat_sobrantes_margem

    calculavel_geral = len(lados_calculaveis) > 0
    parcial = calculavel_geral and len(lados_pendentes) > 0
    if not calculavel_geral:
        motivo_geral = "; ".join(f"{p['lado']}: {p['motivo']}" for p in lados_pendentes) or None
    else:
        motivo_geral = None
    if parcial:
        lados_txt = ", ".join(p["lado"] for p in lados_pendentes)
        avisos_gerais.append(
            f"Resultado parcial: lado(s) pendente(s) ({lados_txt}) não entraram no consolidado."
        )

    return {
        "calculavel": calculavel_geral,
        "parcial": parcial,
        "motivo_indisponivel": motivo_geral,
        "aviso": " ".join(avisos_gerais) if avisos_gerais else None,
        "lados_pendentes": lados_pendentes,
        "multiplos_materiais": len(materiais_lista) > 1,
        "multiplos_cortes": len(cortes_lista) > 1,
        "materiais": materiais_lista,
        "cortes": cortes_lista,
        "tiras_necessarias": tiras_total_geral,
        "tiras_necessarias_margem": tiras_margem_geral,
        "comprimentos_de_corte": comps_total_geral,
        "comprimentos_de_corte_margem": comps_margem_geral,
        "tiras_obtidas": obtidas_total_geral,
        "tiras_obtidas_margem": obtidas_margem_geral,
        "tiras_sobrantes": sobrantes_total_geral,
        "tiras_sobrantes_margem": sobrantes_margem_geral,
        "metros_total": metros_total_geral,
        "metros_total_margem": metros_margem_geral,
        "unidade_principal": "m",
    }
