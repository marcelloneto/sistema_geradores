"""
Cálculo de consumo de isolação da transposição em barras Roebel por corte de
tiras transversais à largura do rolo.

Cada pedaço de isolação tem comprimento igual a `comprimento_transposicao_mm` e
largura igual a `LARGURA_TIRA_TRANSPOSICAO_MM` (16 mm no sentido de avanço do rolo).
"""

from __future__ import annotations

from collections import OrderedDict
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from typing import Any

from .massa_isolacao import anexar_massa_isolacao, obter_metros_por_kg_isolacao
from .pendencias_material import referencia_cadastro_material
from .rolos_fita import chave_material_fita, nome_material_fita

LARGURA_TIRA_TRANSPOSICAO_MM = Decimal("16")
_MIL = Decimal("1000")


def _get_attr(obj: Any, campo: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(campo, default)
    return getattr(obj, campo, default)


def _parse_decimal_finito(valor: Any) -> tuple[Decimal | None, bool]:
    """
    Interpreta um valor numérico como Decimal finito.
    Retorna `(valor_decimal, invalido)` diferenciando ausência `(None, False)`
    de erro de formato ou não finito `(None, True)`.
    """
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
    """
    Interpreta um valor como inteiro não negativo.
    Retorna `(valor_int, erro)` onde erro é None, 'ausente' ou 'invalido'.
    """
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


def arredondar_rolos_exibicao(valor: Decimal | int | float | None) -> Decimal | None:
    """
    Arredonda a fração equivalente em rolos apenas para exibição, para o décimo
    mais próximo, arredondando empates para cima (ROUND_HALF_UP).
    """
    if valor is None or valor == "":
        return None
    numero, invalido = _parse_decimal_finito(valor)
    if invalido or numero is None:
        return None
    return numero.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def formatar_decimal_br(
    valor: Decimal | int | float | None,
    *,
    max_casas: int = 3,
    min_casas: int = 0,
    rounding: str = ROUND_HALF_UP,
) -> str:
    if valor is None or valor == "":
        return "—"
    numero, invalido = _parse_decimal_finito(valor)
    if invalido or numero is None:
        return "—"
    if max_casas <= 0:
        quant = Decimal("1")
        arred = numero.quantize(quant, rounding=rounding)
        return f"{arred:,.0f}".replace(",", ".")
    quant = Decimal("10") ** (-max_casas)
    arred = numero.quantize(quant, rounding=rounding)
    texto = f"{arred:,.{max_casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    if "," in texto and max_casas > min_casas:
        inteiro, frac = texto.split(",", 1)
        frac = frac.rstrip("0")
        if len(frac) < min_casas:
            frac = frac.ljust(min_casas, "0")
        return f"{inteiro},{frac}" if frac else inteiro
    return texto


def formatar_metros_transposicao(valor: Decimal | int | float | None) -> str:
    """Formata metragem em padrão brasileiro com precisão de milímetros (até 3 casas)."""
    return formatar_decimal_br(valor, max_casas=3, min_casas=0, rounding=ROUND_HALF_UP)


def formatar_rolos_transposicao(valor: Decimal | int | float | None) -> str:
    """Formata rolos equivalentes em padrão brasileiro com até 1 casa decimal (empate para cima)."""
    arred = arredondar_rolos_exibicao(valor)
    if arred is None:
        return "—"
    return formatar_decimal_br(arred, max_casas=1, min_casas=0, rounding=ROUND_HALF_UP)


def rotulo_rolo_exibicao(valor: Decimal | int | float | None) -> str:
    """Retorna 'rolo' para valor exibido <= 1 e 'rolos' para valor exibido > 1."""
    arred = arredondar_rolos_exibicao(valor)
    if arred is None:
        return "rolos"
    return "rolo" if arred <= Decimal("1.0") else "rolos"


def calcular_isolacao_transposicao(
    *,
    material: Any,
    comprimento_transposicao_mm: Any,
    n_transposicao: Any,
    n_barras: Any,
    fator_margem: Any = Decimal("1"),
    largura_tira_mm: Any = LARGURA_TIRA_TRANSPOSICAO_MM,
    largura_rolo_mm: Any = None,
    comprimento_rolo_m: Any = None,
) -> dict[str, Any]:
    """
    Calcula o consumo de isolação da transposição para um corte/lado Roebel.

    Mantém `Decimal` para medidas e resultados e `int` para barras,
    transposições, peças e tiras. Diferencia `None` (indisponível) de `Decimal("0")`.
    """
    fator_dec, fator_inv = _parse_decimal_finito(fator_margem)
    if fator_inv or fator_dec is None or fator_dec < Decimal("1"):
        fator_dec = Decimal("1")

    tira_dec, tira_inv = _parse_decimal_finito(largura_tira_mm)
    comp_transp_dec, comp_transp_inv = _parse_decimal_finito(comprimento_transposicao_mm)

    raw_largura_rolo = largura_rolo_mm if largura_rolo_mm is not None else _get_attr(material, "largura_mm")
    raw_comp_rolo = comprimento_rolo_m if comprimento_rolo_m is not None else _get_attr(material, "comprimento_rolo_m")
    largura_rolo_dec, largura_rolo_inv = _parse_decimal_finito(raw_largura_rolo)
    comp_rolo_dec, comp_rolo_inv = _parse_decimal_finito(raw_comp_rolo)
    espessura_dec, _ = _parse_decimal_finito(_get_attr(material, "espessura_mm"))

    barras_int, barras_erro = _parse_inteiro_nao_negativo(n_barras)
    transp_int, transp_erro = _parse_inteiro_nao_negativo(n_transposicao)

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
        pecas_por_tira: int | None = None,
        sobra_transversal_mm: Decimal | None = None,
        pecas_necessarias: int = 0,
        tiras_necessarias: int = 0,
        pecas_excedentes: int = 0,
        metros_total: Decimal = Decimal("0"),
        metros_barra: Decimal = Decimal("0"),
        rolos_equivalentes: Decimal | None = None,
        pecas_necessarias_margem: int = 0,
        tiras_necessarias_margem: int = 0,
        pecas_excedentes_margem: int = 0,
        metros_total_margem: Decimal = Decimal("0"),
        metros_barra_margem: Decimal = Decimal("0"),
        rolos_equivalentes_margem: Decimal | None = None,
        rolos_disponiveis: bool = False,
    ) -> dict[str, Any]:
        resultado = {
            "calculavel": calculavel,
            "motivo_indisponivel": motivo,
            "aviso": aviso,
            "pendencias": list(pendencias or []),
            "material": material,
            "material_nome": nome_material_fita(material),
            "material_codigo": str(_get_attr(material, "codigo_material", "") or ""),
            "espessura_isolacao_mm": espessura_dec if espessura_dec is not None else Decimal("0"),
            "largura_rolo_mm": largura_rolo_dec if not largura_rolo_inv else None,
            "largura_tira_mm": tira_dec if not tira_inv else None,
            "comprimento_transposicao_mm": comp_transp_dec if not comp_transp_inv else None,
            "comprimento_rolo_m": comp_rolo_valido,
            "n_transposicao": transp_int,
            "n_barras": barras_int if barras_int is not None else 0,
            "fator_margem": fator_dec,
            "pecas_por_tira": pecas_por_tira,
            "sobra_transversal_mm": sobra_transversal_mm,
            "pecas_necessarias": pecas_necessarias,
            "tiras_necessarias": tiras_necessarias,
            "pecas_excedentes": pecas_excedentes,
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "pecas_necessarias_margem": pecas_necessarias_margem,
            "tiras_necessarias_margem": tiras_necessarias_margem,
            "pecas_excedentes_margem": pecas_excedentes_margem,
            "rolos_disponiveis": rolos_disponiveis,
            "rolos_equivalentes": rolos_equivalentes,
            "rolos_equivalentes_margem": rolos_equivalentes_margem,
            "rolos_total": rolos_equivalentes,
            "rolos_total_margem": rolos_equivalentes_margem,
        }
        if calculavel:
            anexar_massa_isolacao(resultado, material)
        return resultado

    # Validação de contagens explícitas inválidas mesmo sem material
    if barras_erro == "invalido":
        motivo = "Campo quantidade de barras inválido: informe um inteiro não negativo."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
        )

    if transp_erro == "invalido":
        motivo = "Campo n_transposicao inválido: a quantidade de transposições deve ser um inteiro não negativo."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
        )

    if material is None:
        return _montar_base(
            calculavel=False,
            motivo="Material de isolação da transposição não selecionado.",
            pendencias=[],
        )

    # Lado excluído do lote (0 barras) gera consumo zero sem pendências.
    if barras_int == 0:
        return _montar_base(
            calculavel=True,
            metros_total=Decimal("0"),
            metros_total_margem=Decimal("0"),
            metros_barra=Decimal("0"),
            metros_barra_margem=Decimal("0"),
            rolos_equivalentes=Decimal("0"),
            rolos_equivalentes_margem=Decimal("0"),
            rolos_disponiveis=True,
        )

    if barras_erro == "ausente":
        motivo = "Campo quantidade de barras ausente para calcular a isolação da transposição."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
        )

    if transp_erro == "ausente":
        motivo = "Campo n_transposicao ausente: informe a quantidade de transposições por barra."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
        )

    assert barras_int is not None and transp_int is not None
    pecas_necessarias = barras_int * transp_int

    # Rendimento informativo opcional quando já estiver disponível mesmo com demanda zero
    pecas_por_tira_info: int | None = None
    sobra_info: Decimal | None = None
    if (
        not largura_rolo_inv
        and largura_rolo_dec is not None
        and largura_rolo_dec > 0
        and not comp_transp_inv
        and comp_transp_dec is not None
        and comp_transp_dec > 0
    ):
        rend = int(largura_rolo_dec // comp_transp_dec)
        if rend > 0:
            pecas_por_tira_info = rend
            sobra_info = largura_rolo_dec - (Decimal(rend) * comp_transp_dec)

    # Demanda explicitamente nula: consumo zero, sem pendências de rendimento ou de comprimento do rolo.
    if pecas_necessarias == 0:
        return _montar_base(
            calculavel=True,
            pecas_por_tira=pecas_por_tira_info,
            sobra_transversal_mm=sobra_info,
            pecas_necessarias=0,
            tiras_necessarias=0,
            pecas_excedentes=0,
            metros_total=Decimal("0"),
            metros_barra=Decimal("0"),
            rolos_equivalentes=Decimal("0"),
            pecas_necessarias_margem=0,
            tiras_necessarias_margem=0,
            pecas_excedentes_margem=0,
            metros_total_margem=Decimal("0"),
            metros_barra_margem=Decimal("0"),
            rolos_equivalentes_margem=Decimal("0"),
            rolos_disponiveis=True,
        )

    # Demanda positiva: exigir medidas positivas e finitas
    if tira_inv or tira_dec is None or tira_dec <= 0:
        motivo = "Campo largura_tira_mm inválido: informe uma largura de tira positiva e finita."
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
            pecas_necessarias=pecas_necessarias,
        )

    pendencias_erro: list[dict[str, str]] = []
    if comp_transp_inv or comp_transp_dec is None or comp_transp_dec <= 0:
        pendencias_erro.append({
            "item": "Isolação da transposição",
            "motivo": (
                "Campo comprimento_transposicao_mm ausente ou inválido: informe um comprimento "
                "de transposição positivo em mm."
            ),
            "tipo": "erro",
        })

    if largura_rolo_inv or largura_rolo_dec is None or largura_rolo_dec <= 0:
        pendencia_largura: dict[str, Any] = {
            "item": "Isolação da transposição",
            "motivo": (
                "Campo largura_mm ausente ou inválido no material de isolação da transposição: "
                "cadastre a largura útil do rolo em mm."
            ),
            "tipo": "erro",
        }
        if largura_rolo_mm is None:
            ref_largura = referencia_cadastro_material(material, ["largura_mm"])
            if ref_largura:
                pendencia_largura["cadastro_material"] = ref_largura
        pendencias_erro.append(pendencia_largura)

    if pendencias_erro:
        return _montar_base(
            calculavel=False,
            motivo=" ".join(p["motivo"] for p in pendencias_erro),
            pendencias=pendencias_erro,
            pecas_necessarias=pecas_necessarias,
        )

    assert largura_rolo_dec is not None and comp_transp_dec is not None and tira_dec is not None
    pecas_por_tira = int(largura_rolo_dec // comp_transp_dec)
    if pecas_por_tira <= 0:
        motivo = (
            "Nenhuma peça cabe no corte: largura_mm do material "
            f"({formatar_decimal_br(largura_rolo_dec, max_casas=2)} mm) é menor que "
            f"comprimento_transposicao_mm ({formatar_decimal_br(comp_transp_dec, max_casas=2)} mm)."
        )
        return _montar_base(
            calculavel=False,
            motivo=motivo,
            pendencias=[{"item": "Isolação da transposição", "motivo": motivo, "tipo": "erro"}],
            pecas_por_tira=0,
            pecas_necessarias=pecas_necessarias,
        )

    sobra_transversal_mm = largura_rolo_dec - (Decimal(pecas_por_tira) * comp_transp_dec)
    tiras_necessarias = _ceil_div_int(pecas_necessarias, pecas_por_tira)
    pecas_excedentes = tiras_necessarias * pecas_por_tira - pecas_necessarias
    metros_total = Decimal(tiras_necessarias) * tira_dec / _MIL
    metros_barra = metros_total / Decimal(barras_int)

    pecas_necessarias_margem = _ceil_decimal_int(Decimal(pecas_necessarias) * fator_dec)
    tiras_necessarias_margem = _ceil_div_int(pecas_necessarias_margem, pecas_por_tira)
    pecas_excedentes_margem = tiras_necessarias_margem * pecas_por_tira - pecas_necessarias_margem
    metros_total_margem = Decimal(tiras_necessarias_margem) * tira_dec / _MIL
    metros_barra_margem = metros_total_margem / Decimal(barras_int)

    pendencias_aviso: list[dict[str, str]] = []
    usa_massa_kg = obter_metros_por_kg_isolacao(material) is not None
    if comp_rolo_valido is not None:
        rolos_disponiveis = True
        rolos_equivalentes = metros_total / comp_rolo_valido
        rolos_equivalentes_margem = metros_total_margem / comp_rolo_valido
        aviso_rolo = None
    else:
        rolos_disponiveis = False
        rolos_equivalentes = None
        rolos_equivalentes_margem = None
        if usa_massa_kg:
            aviso_rolo = None
        else:
            aviso_rolo = (
                "Campo comprimento_rolo_m ausente ou inválido no material — cadastre o comprimento "
                "nominal do rolo (m) para calcular os rolos equivalentes."
            )
            pendencia_rolo: dict[str, Any] = {
                "item": "Isolação da transposição",
                "motivo": aviso_rolo,
                "tipo": "aviso",
            }
            if comprimento_rolo_m is None:
                ref_comp = referencia_cadastro_material(material, ["comprimento_rolo_m"])
                if ref_comp:
                    pendencia_rolo["cadastro_material"] = ref_comp
            pendencias_aviso.append(pendencia_rolo)

    return _montar_base(
        calculavel=True,
        motivo=None,
        aviso=aviso_rolo,
        pendencias=pendencias_aviso,
        pecas_por_tira=pecas_por_tira,
        sobra_transversal_mm=sobra_transversal_mm,
        pecas_necessarias=pecas_necessarias,
        tiras_necessarias=tiras_necessarias,
        pecas_excedentes=pecas_excedentes,
        metros_total=metros_total,
        metros_barra=metros_barra,
        rolos_equivalentes=rolos_equivalentes,
        pecas_necessarias_margem=pecas_necessarias_margem,
        tiras_necessarias_margem=tiras_necessarias_margem,
        pecas_excedentes_margem=pecas_excedentes_margem,
        metros_total_margem=metros_total_margem,
        metros_barra_margem=metros_barra_margem,
        rolos_equivalentes_margem=rolos_equivalentes_margem,
        rolos_disponiveis=rolos_disponiveis,
    )


def consolidar_isolacao_transposicao(
    lados_resultados: list[tuple[str, dict[str, Any]]],
) -> dict[str, Any]:
    """
    Consolida a isolação da transposição entre lados Roebel ativos (ex.: Fundo e Topo).

    Regras:
    - Soma peças de lados com mesmo material, mesma largura de rolo, mesmo comprimento
      de transposição e mesma largura de tira ANTES do teto das tiras.
    - Para margem, multiplica a demanda de cada lado pelo seu fator de margem, soma as
      demandas dos cortes compatíveis, aplica teto nas peças recomendadas e deriva
      tiras e metros pela mesma fórmula (aplicando o coeficiente uma única vez).
    - Cortes com comprimentos de peça diferentes mantêm seus tetos de tiras individuais;
      em seguida, soma-se a metragem dos cortes do mesmo material para calcular os rolos
      equivalentes daquele material.
    - Materiais distintos mantêm entradas e equivalentes separados.
    """
    lados_pendentes: list[dict[str, str]] = []
    lados_calculaveis: list[tuple[str, dict[str, Any]]] = []
    tem_algum_material_ou_erro = False

    for nome_lado, res in lados_resultados:
        if not isinstance(res, dict):
            continue
        if res.get("calculavel"):
            lados_calculaveis.append((nome_lado, res))
            tem_algum_material_ou_erro = True
        else:
            motivo = res.get("motivo_indisponivel") or "Isolação da transposição indisponível."
            lados_pendentes.append({"lado": nome_lado, "motivo": motivo})
            if res.get("material") is not None or res.get("pendencias"):
                tem_algum_material_ou_erro = True

    if not lados_calculaveis:
        motivo_geral = (
            "; ".join(f"{p['lado']}: {p['motivo']}" for p in lados_pendentes)
            if tem_algum_material_ou_erro and lados_pendentes
            else None
        )
        return {
            "calculavel": False,
            "parcial": False,
            "motivo_indisponivel": motivo_geral,
            "aviso": None,
            "lados_pendentes": lados_pendentes if tem_algum_material_ou_erro else [],
            "multiplos_materiais": False,
            "multiplos_cortes": False,
            "materiais": [],
            "cortes": [],
            "pecas_necessarias": 0,
            "pecas_necessarias_margem": 0,
            "tiras_necessarias": 0,
            "tiras_necessarias_margem": 0,
            "pecas_excedentes": 0,
            "pecas_excedentes_margem": 0,
            "metros_total": Decimal("0"),
            "metros_total_margem": Decimal("0"),
            "rolos_disponiveis": False,
            "rolos_equivalentes": None,
            "rolos_equivalentes_margem": None,
            "comprimento_rolo_m": None,
            "largura_tira_mm": LARGURA_TIRA_TRANSPOSICAO_MM,
            "metros_por_kg": None,
            "kg_total": None,
            "kg_total_margem": None,
            "unidade_principal": "m",
        }

    # Agrupar por material preservando ordem de aparição
    materiais_map: OrderedDict[tuple[str, Any], dict[str, Any]] = OrderedDict()

    for nome_lado, res in lados_calculaveis:
        material = res.get("material")
        mat_key = chave_material_fita(material)
        if mat_key not in materiais_map:
            comp_rolo = res.get("comprimento_rolo_m")
            materiais_map[mat_key] = {
                "material": material,
                "material_nome": res.get("material_nome") or nome_material_fita(material),
                "material_codigo": res.get("material_codigo") or str(_get_attr(material, "codigo_material", "") or ""),
                "comprimento_rolo_m": comp_rolo if (isinstance(comp_rolo, Decimal) and comp_rolo > 0) else None,
                "largura_rolo_mm": res.get("largura_rolo_mm"),
                "lados": [],
                "cortes_map": OrderedDict(),
                "lados_zero": [],
            }
        entry_mat = materiais_map[mat_key]
        if entry_mat["comprimento_rolo_m"] is None and isinstance(res.get("comprimento_rolo_m"), Decimal) and res["comprimento_rolo_m"] > 0:
            entry_mat["comprimento_rolo_m"] = res["comprimento_rolo_m"]

        pecas = int(res.get("pecas_necessarias") or 0)
        n_barras = int(res.get("n_barras") or 0)
        n_transp = res.get("n_transposicao")
        fator = res.get("fator_margem")
        fator_dec, fator_inv = _parse_decimal_finito(fator)
        if fator_inv or fator_dec is None or fator_dec < Decimal("1"):
            fator_dec = Decimal("1")

        lado_info = {
            "lado": nome_lado,
            "n_barras": n_barras,
            "n_transposicao": n_transp,
            "pecas_necessarias": pecas,
            "fator_margem": fator_dec,
            "comprimento_transposicao_mm": res.get("comprimento_transposicao_mm"),
            "largura_rolo_mm": res.get("largura_rolo_mm"),
        }
        entry_mat["lados"].append(lado_info)

        if pecas == 0:
            entry_mat["lados_zero"].append(lado_info)
            continue

        largura_rolo_mm = res["largura_rolo_mm"]
        comprimento_transp_mm = res["comprimento_transposicao_mm"]
        largura_tira_mm = res.get("largura_tira_mm") or LARGURA_TIRA_TRANSPOSICAO_MM
        corte_key = (largura_rolo_mm, comprimento_transp_mm, largura_tira_mm)

        if corte_key not in entry_mat["cortes_map"]:
            entry_mat["cortes_map"][corte_key] = {
                "largura_rolo_mm": largura_rolo_mm,
                "comprimento_transposicao_mm": comprimento_transp_mm,
                "largura_tira_mm": largura_tira_mm,
                "pecas_por_tira": int(res["pecas_por_tira"]),
                "sobra_transversal_mm": res["sobra_transversal_mm"],
                "lados": [],
                "pecas_necessarias": 0,
                "demanda_margem_bruta": Decimal("0"),
                "n_barras_total": 0,
            }
        corte_entry = entry_mat["cortes_map"][corte_key]
        corte_entry["lados"].append(lado_info)
        corte_entry["pecas_necessarias"] += pecas
        corte_entry["demanda_margem_bruta"] += Decimal(pecas) * fator_dec
        corte_entry["n_barras_total"] += n_barras

    materiais_lista: list[dict[str, Any]] = []
    cortes_lista: list[dict[str, Any]] = []
    metros_total_geral = Decimal("0")
    metros_margem_geral = Decimal("0")
    pecas_total_geral = 0
    pecas_margem_geral = 0
    tiras_total_geral = 0
    tiras_margem_geral = 0
    excedentes_total_geral = 0
    excedentes_margem_geral = 0
    avisos: list[str] = []

    for entry_mat in materiais_map.values():
        cortes_do_material: list[dict[str, Any]] = []
        mat_metros_total = Decimal("0")
        mat_metros_margem = Decimal("0")
        mat_pecas_total = 0
        mat_pecas_margem = 0
        mat_tiras_total = 0
        mat_tiras_margem = 0
        mat_excedentes_total = 0
        mat_excedentes_margem = 0

        for corte_entry in entry_mat["cortes_map"].values():
            pecas_por_tira = corte_entry["pecas_por_tira"]
            pecas_nec = corte_entry["pecas_necessarias"]
            tiras_nec = _ceil_div_int(pecas_nec, pecas_por_tira)
            pecas_exc = tiras_nec * pecas_por_tira - pecas_nec
            metros = Decimal(tiras_nec) * corte_entry["largura_tira_mm"] / _MIL

            pecas_nec_margem = _ceil_decimal_int(corte_entry["demanda_margem_bruta"])
            tiras_nec_margem = _ceil_div_int(pecas_nec_margem, pecas_por_tira)
            pecas_exc_margem = tiras_nec_margem * pecas_por_tira - pecas_nec_margem
            metros_margem = Decimal(tiras_nec_margem) * corte_entry["largura_tira_mm"] / _MIL

            corte_res = {
                "material_nome": entry_mat["material_nome"],
                "material_codigo": entry_mat["material_codigo"],
                "lados": corte_entry["lados"],
                "lados_labels": [item["lado"] for item in corte_entry["lados"]],
                "n_barras_total": corte_entry["n_barras_total"],
                "largura_rolo_mm": corte_entry["largura_rolo_mm"],
                "largura_tira_mm": corte_entry["largura_tira_mm"],
                "comprimento_transposicao_mm": corte_entry["comprimento_transposicao_mm"],
                "comprimento_rolo_m": entry_mat["comprimento_rolo_m"],
                "pecas_por_tira": pecas_por_tira,
                "sobra_transversal_mm": corte_entry["sobra_transversal_mm"],
                "pecas_necessarias": pecas_nec,
                "tiras_necessarias": tiras_nec,
                "pecas_excedentes": pecas_exc,
                "metros_total": metros,
                "pecas_necessarias_margem": pecas_nec_margem,
                "tiras_necessarias_margem": tiras_nec_margem,
                "pecas_excedentes_margem": pecas_exc_margem,
                "metros_total_margem": metros_margem,
            }
            cortes_do_material.append(corte_res)
            cortes_lista.append(corte_res)

            mat_metros_total += metros
            mat_metros_margem += metros_margem
            mat_pecas_total += pecas_nec
            mat_pecas_margem += pecas_nec_margem
            mat_tiras_total += tiras_nec
            mat_tiras_margem += tiras_nec_margem
            mat_excedentes_total += pecas_exc
            mat_excedentes_margem += pecas_exc_margem

        comp_rolo_mat = entry_mat["comprimento_rolo_m"]
        usa_massa_mat = obter_metros_por_kg_isolacao(entry_mat["material"]) is not None
        if mat_metros_total == 0 and mat_metros_margem == 0:
            mat_rolos_disp = True
            mat_rolos_eq: Decimal | None = Decimal("0")
            mat_rolos_eq_margem: Decimal | None = Decimal("0")
            mat_aviso = None
        elif comp_rolo_mat is not None and comp_rolo_mat > 0:
            mat_rolos_disp = True
            mat_rolos_eq = mat_metros_total / comp_rolo_mat
            mat_rolos_eq_margem = mat_metros_margem / comp_rolo_mat
            mat_aviso = None
        else:
            mat_rolos_disp = False
            mat_rolos_eq = None
            mat_rolos_eq_margem = None
            if usa_massa_mat:
                mat_aviso = None
            else:
                mat_aviso = (
                    f"Cadastre o comprimento nominal do rolo (comprimento_rolo_m) em "
                    f"{entry_mat['material_nome'] or 'material de transposição'} para calcular os rolos equivalentes."
                )
                avisos.append(mat_aviso)

        lados_labels_mat = list(dict.fromkeys(item["lado"] for item in entry_mat["lados"]))
        mat_dict = {
            "material": entry_mat["material"],
            "material_nome": entry_mat["material_nome"],
            "material_codigo": entry_mat["material_codigo"],
            "lados": entry_mat["lados"],
            "lados_labels": lados_labels_mat,
            "n_barras_total": sum(item["n_barras"] for item in entry_mat["lados"]),
            "largura_rolo_mm": entry_mat["largura_rolo_mm"],
            "comprimento_rolo_m": comp_rolo_mat,
            "cortes": cortes_do_material,
            "pecas_necessarias": mat_pecas_total,
            "pecas_necessarias_margem": mat_pecas_margem,
            "tiras_necessarias": mat_tiras_total,
            "tiras_necessarias_margem": mat_tiras_margem,
            "pecas_excedentes": mat_excedentes_total,
            "pecas_excedentes_margem": mat_excedentes_margem,
            "metros_total": mat_metros_total,
            "metros_total_margem": mat_metros_margem,
            "rolos_disponiveis": mat_rolos_disp,
            "rolos_equivalentes": mat_rolos_eq,
            "rolos_equivalentes_margem": mat_rolos_eq_margem,
            "aviso": mat_aviso,
        }
        anexar_massa_isolacao(mat_dict, entry_mat["material"])
        materiais_lista.append(mat_dict)

        metros_total_geral += mat_metros_total
        metros_margem_geral += mat_metros_margem
        pecas_total_geral += mat_pecas_total
        pecas_margem_geral += mat_pecas_margem
        tiras_total_geral += mat_tiras_total
        tiras_margem_geral += mat_tiras_margem
        excedentes_total_geral += mat_excedentes_total
        excedentes_margem_geral += mat_excedentes_margem

    parcial = len(lados_pendentes) > 0
    if parcial:
        lados_txt = ", ".join(p["lado"] for p in lados_pendentes)
        avisos.append(
            f"Resultado parcial: lado(s) pendente(s) ({lados_txt}) não entraram no consolidado."
        )

    multiplos_materiais = len(materiais_lista) > 1
    multiplos_cortes = len(cortes_lista) > 1
    unico = materiais_lista[0] if len(materiais_lista) == 1 else None

    if unico is not None and unico["rolos_disponiveis"]:
        rolos_disp_geral = True
        rolos_eq_geral = unico["rolos_equivalentes"]
        rolos_eq_margem_geral = unico["rolos_equivalentes_margem"]
        comp_rolo_geral = unico["comprimento_rolo_m"]
    else:
        rolos_disp_geral = False
        rolos_eq_geral = None
        rolos_eq_margem_geral = None
        comp_rolo_geral = unico["comprimento_rolo_m"] if unico is not None else None

    todos_em_kg = bool(materiais_lista) and all(
        item.get("unidade_principal") == "kg" and item.get("kg_total") is not None
        for item in materiais_lista
    )
    if todos_em_kg:
        kg_total_geral: Decimal | None = sum(
            (item["kg_total"] for item in materiais_lista), Decimal("0")
        )
        kg_margem_geral: Decimal | None = sum(
            (item["kg_total_margem"] for item in materiais_lista), Decimal("0")
        )
        metros_por_kg_geral: Decimal | None = (
            unico.get("metros_por_kg") if unico is not None else None
        )
        unidade_principal_geral = "kg"
    else:
        kg_total_geral = None
        kg_margem_geral = None
        metros_por_kg_geral = None
        unidade_principal_geral = "m"

    return {
        "calculavel": True,
        "parcial": parcial,
        "motivo_indisponivel": None,
        "aviso": " ".join(avisos) if avisos else None,
        "lados_pendentes": lados_pendentes,
        "multiplos_materiais": multiplos_materiais,
        "multiplos_cortes": multiplos_cortes,
        "materiais": materiais_lista,
        "cortes": cortes_lista,
        "pecas_necessarias": pecas_total_geral,
        "pecas_necessarias_margem": pecas_margem_geral,
        "tiras_necessarias": tiras_total_geral,
        "tiras_necessarias_margem": tiras_margem_geral,
        "pecas_excedentes": excedentes_total_geral,
        "pecas_excedentes_margem": excedentes_margem_geral,
        "metros_total": metros_total_geral,
        "metros_total_margem": metros_margem_geral,
        "rolos_disponiveis": rolos_disp_geral,
        "rolos_equivalentes": rolos_eq_geral,
        "rolos_equivalentes_margem": rolos_eq_margem_geral,
        "comprimento_rolo_m": comp_rolo_geral,
        "largura_tira_mm": LARGURA_TIRA_TRANSPOSICAO_MM,
        "metros_por_kg": metros_por_kg_geral,
        "kg_total": kg_total_geral,
        "kg_total_margem": kg_margem_geral,
        "unidade_principal": unidade_principal_geral,
    }
