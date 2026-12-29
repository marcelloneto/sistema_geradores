from collections import OrderedDict
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from calculos.calculos.rolos_fita import (
    POLITICA_ROLOS_PERDA_FIXA,
    ceil_div_decimal,
    consolidar_rolos_fitas,
)
from calculos.services.unidades_exportacao import (
    decimal_finito as _decimal,
    obter_cadastro_comercial,
    quantidades_comerciais,
)

# Cada especificação aponta para o material e resultado já calculados pelo compilador.
# Os valores exportados são consumo total e consumo total com a margem calculada.
ESPECIFICACOES = (
    {"designacao": "Condutor", "familia": "condutor", "material": "condutor", "resultado": "resultado_cobre", "calculado": "peso_total_kg", "margem": "peso_total_margem_kg", "unidade": "kg", "fita_perda": False},
    {"designacao": "Isolação entre espiras", "familia": "isolacao", "material": "iso_espiras", "resultado": "resultado_iso_espiras", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Isolação da panqueca", "familia": "isolacao", "material": "iso_panqueca", "resultado": "resultado_iso_panqueca", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Isolação principal", "familia": "isolacao", "material": "iso_principal", "resultado": "resultado_iso_principal", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Isolação principal — Cabeceiras", "familia": "isolacao", "material": "iso_principal_cabeceira", "resultado": "resultado_iso_principal_cabeceira", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Fita condutiva", "familia": "fita", "material": "fita_condutiva", "resultado": "resultado_fita_condutiva", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Fita semicondutiva", "familia": "fita", "material": "fita_semicondutiva", "resultado": "resultado_fita_semicondutiva", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Fibra de vidro / acabamento", "familia": "fita", "material": "fita_fibra_vidro", "resultado": "resultado_fita_fibra_vidro", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": True},
    {"designacao": "Armalon adesivado", "familia": "isolacao", "material": "armalon_adesivado", "resultado": "resultado_armalon", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": False},
    {"designacao": "Armalon sem adesivo (prote\u00e7\u00e3o de forma)", "familia": "isolacao", "material": "protecao_forma_sem_adesivo", "resultado": "resultado_protecao_forma_sem_adesivo", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": False},
    {"designacao": "Tubo termorretrátil", "familia": "termorretratil", "material": "termoretratil", "resultado": "resultado_termoretratil", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m", "fita_perda": False},
    {"designacao": "Verniz condutivo", "familia": "quimico", "material": "verniz_condutivo", "resultado": "resultado_verniz_condutivo", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Resina para consolidação", "familia": "quimico", "material": "consolidacao_condutores", "resultado": "resultado_resina_consolidacao", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Resina de impregnação (CY)", "familia": "quimico", "material": "resina_cy", "resultado": "resultado_resina_cy", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Tinta", "familia": "quimico", "material": "tinta_acabamento", "resultado": "resultado_tinta", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Resina de acabamento", "familia": "quimico", "material": "resina_f", "resultado": "resultado_resina_f", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Massa condutiva", "familia": "quimico", "material": "massa_condutiva", "resultado": "resultado_massa_condutiva", "calculado": "total_kg", "margem": "total_kg_margem", "unidade": "kg", "fita_perda": False},
    {"designacao": "Solda / brasagem", "familia": "solda", "material": "silfoscoper", "resultado": "resultado_silfoscoper", "calculado": "varetas_total", "margem": "varetas_total_margem", "unidade": "un.", "fita_perda": False},
)


def _material_id(material):
    return material.get("id") if isinstance(material, dict) else getattr(material, "pk", None)


def _rolos_inteiros(resultados, quantidade, recomendada):
    if not resultados:
        return None, None

    # Mantas compartilham o rendimento de corte. Aproveita as frações antes de arredondar.
    if any("fracao_rolos_total" in resultado for resultado in resultados):
        fracoes = [
            (_decimal(resultado.get("fracao_rolos_total")), _decimal(resultado.get("fracao_rolos_margem")))
            for resultado in resultados
        ]
        if all(calculada and recomendada for calculada, recomendada in fracoes):
            return tuple(ceil_div_decimal(sum(valores), Decimal(1)) for valores in zip(*fracoes))
        return None, None

    comprimentos = {
        _decimal(r.get("comprimento_rolo_m") or (r.get("base_calculo") or {}).get("comprimento_rolo_m"))
        for r in resultados
    }
    if len(comprimentos) == 1:
        (comprimento,) = comprimentos
        if comprimento and comprimento > 0:
            return ceil_div_decimal(quantidade, comprimento), ceil_div_decimal(recomendada, comprimento)
    return None, None


def _material_nome(material):
    if isinstance(material, dict):
        return str(material.get("nome") or "").strip()
    if material is None:
        return ""
    return str(material).strip()


def descrever_lote_exportacao(calculos: dict) -> str:
    lote = calculos.get("lote")
    multiespira = bool(calculos.get("is_multiespira"))
    if not isinstance(lote, dict):
        qtd = calculos.get("quantidade_barras_considerada")
        if qtd:
            unid = "bobinas" if multiespira else "barras"
            return f"Lote calculado: {qtd} {unid}"
        return ""

    qtd = int(lote.get("quantidade_aplicada") or 0)
    unid = lote.get("unidade_singular") if qtd == 1 else lote.get("unidade_plural")
    modo_txt = "simulado" if lote.get("modo") == "simulado" else f"padrão da máquina ({lote.get('descricao_padrao') or ''})".replace(" ()", "")
    detalhes = []
    if lote.get("tipo") == "roebel" and isinstance(lote.get("lados"), dict):
        lados = lote["lados"]
        detalhes.append(f"Fundo: {lados.get('fundo', {}).get('aplicada', 0)}")
        detalhes.append(f"Topo: {lados.get('topo', {}).get('aplicada', 0)}")
    elif lote.get("tipo") == "variacoes" and isinstance(lote.get("grupos"), list):
        for g in lote["grupos"]:
            detalhes.append(f"{g.get('nome', 'Bobina')} (Passo {g.get('passo', '-')}) = {g.get('aplicada', 0)}")

    texto = f"Lote calculado: {qtd} {unid} [{modo_txt}]"
    if detalhes:
        texto += " — " + "; ".join(detalhes)
    return texto


def coletar_itens_lista_materiais(calculos, ferramentas=None):
    """Consolida uma linha por material e finalidade, mantendo rolos com perda de 2 m/peça quando ativa."""
    if not isinstance(calculos, dict):
        return []

    multiespira = bool(calculos.get("is_multiespira"))
    politica_perda = calculos.get("politica_rolos_fita") == POLITICA_ROLOS_PERDA_FIXA
    fundo = calculos.get("fundo")
    topo = calculos.get("topo")
    variacoes = calculos.get("resultados_por_variacao")
    if variacoes:
        lados = [("Bobina", {**(fundo or {}), **item["dados"]}) for item in variacoes]
    elif multiespira:
        lados = [("Bobina", fundo)]
    else:
        lados = [("Barra de fundo", fundo), ("Barra de topo", topo)]

    lados_ativos = [(rotulo, dados) for rotulo, dados in lados if isinstance(dados, dict)]
    agrupados = OrderedDict()

    for rotulo_lado, dados_lado in lados_ativos:
        for spec in ESPECIFICACOES:
            resultado = dados_lado.get(spec["resultado"])
            if not isinstance(resultado, dict) or resultado.get("calculavel") is False:
                continue

            usa_massa_kg = (
                spec["familia"] == "isolacao"
                and resultado.get("unidade_principal") == "kg"
                and _decimal(resultado.get("kg_total")) is not None
            )
            if usa_massa_kg:
                quantidade = _decimal(resultado.get("kg_total"))
                if quantidade is None or quantidade <= 0:
                    continue
                recomendada = _decimal(resultado.get("kg_total_margem"))
                if recomendada is None:
                    recomendada = quantidade
                unidade_spec = "kg"
            else:
                quantidade = _decimal(resultado.get(spec["calculado"]))
                if quantidade is None or quantidade <= 0:
                    continue
                recomendada = _decimal(resultado.get(spec["margem"]))
                if recomendada is None:
                    recomendada = quantidade
                unidade_spec = spec["unidade"]

            componentes_pendentes = bool(resultado.get("componentes_pendentes"))
            componentes = resultado.get("componentes")
            if isinstance(componentes, list) and componentes and not componentes_pendentes:
                fontes = []
                for componente in componentes:
                    if not isinstance(componente, dict):
                        continue
                    nome = str(componente.get("nome") or "").strip()
                    qtd = _decimal(componente.get("kg_total"))
                    if not nome or qtd is None or qtd <= 0:
                        continue
                    fontes.append((
                        nome,
                        componente.get("material_id") or componente.get("codigo_material"),
                        componente.get("material_id"),
                        qtd,
                        _decimal(componente.get("kg_total_margem")) or qtd,
                        "kg",
                        componente.get("papel"),
                    ))
            else:
                fontes = []

            if not fontes:
                material = dados_lado.get(spec["material"]) or resultado.get("material")
                nome = _material_nome(material)
                if not nome:
                    continue
                material_id = _material_id(material)
                fontes = [(nome, material_id, material_id, quantidade, recomendada, unidade_spec, None)]

            designacao = spec["designacao"]
            if spec["resultado"] == "resultado_iso_principal" and resultado.get("trecho_isolacao") == "Parte reta":
                designacao = "Isolação principal — Parte reta"
            provisorio = bool(
                resultado.get("provisorio")
                or resultado.get("situacao_tecnica") == "provisorio"
                or componentes_pendentes
            )
            for nome, identificador, material_id, qtd, qtd_recomendada, unidade, papel in fontes:
                identidade = identificador or nome.casefold()
                familia = spec["familia"] if papel is None else "componente_quimico"
                chave = (familia, str(identidade), unidade, designacao, str(papel or ""), provisorio, componentes_pendentes)
                base_aplicacao = designacao if not papel else f"{designacao} — {papel}"

                item = agrupados.get(chave)
                if item is None:
                    item = {
                        "material": nome,
                        "material_id": material_id,
                        "origem": spec["resultado"],
                        "quantidade": Decimal("0"),
                        "recomendada": Decimal("0"),
                        "unidade": unidade,
                        "base_aplicacao": base_aplicacao,
                        "provisorio": provisorio,
                        "componentes_pendentes": componentes_pendentes,
                        "lados": [],
                        "fita_perda": bool(spec.get("fita_perda") and papel is None and politica_perda and not usa_massa_kg),
                        "resultados_fita": [],
                    }
                    agrupados[chave] = item
                item["quantidade"] += qtd
                item["recomendada"] += qtd_recomendada
                if rotulo_lado not in item["lados"]:
                    item["lados"].append(rotulo_lado)
                if spec["unidade"] == "m" and papel is None:
                    item["resultados_fita"].append(resultado)

    saida = []
    for item in agrupados.values():
        lados_item = item["lados"]
        if multiespira or ("Barra de fundo" in lados_item and "Barra de topo" in lados_item):
            aplicacao_txt = item["base_aplicacao"]
        else:
            aplicacao_txt = f"{item['base_aplicacao']} — {lados_item[0]}" if lados_item else item["base_aplicacao"]

        if item.get("componentes_pendentes"):
            aplicacao_txt += " (componentes pendentes — revisão técnica)"
        elif item["provisorio"]:
            aplicacao_txt += " (quantitativo provisório)"
        perda_metros = None
        rolos_extras = None
        rolos_calculados = None
        rolos_recomendados = None
        pendencia_rolo = None

        if item["fita_perda"] and item["resultados_fita"]:
            cons = consolidar_rolos_fitas(item["resultados_fita"])
            perda_metros = cons["perda_metros"]
            if cons["rolos_disponiveis"]:
                rolos_extras = int(cons["rolos_extras_perda"] or 0)
                rolos_calculados = cons["rolos_total"] - rolos_extras
                rolos_recomendados = cons["rolos_total_margem"]
            else:
                pendencia_rolo = "Pendente: comprimento do rolo não cadastrado"
                aplicacao_txt = f"{aplicacao_txt} ({pendencia_rolo})"

        elif item["resultados_fita"]:
            resultados = item["resultados_fita"]
            metros = sum((_decimal(r.get("metros_total")) or Decimal(0) for r in resultados), Decimal(0))
            metros_margem = sum(
                (_decimal(r.get("metros_total_margem")) or _decimal(r.get("metros_total")) or Decimal(0)
                 for r in resultados),
                Decimal(0),
            )
            rolos_calculados, rolos_recomendados = _rolos_inteiros(resultados, metros, metros_margem)

        saida.append({
            "material": item["material"],
            "material_id": item["material_id"],
            "origem": item["origem"],
            "quantidade": item["quantidade"],
            "recomendada": item["recomendada"],
            "unidade": item["unidade"],
            "perda_metros": perda_metros,
            "rolos_extras_perda": rolos_extras,
            "rolos_calculados": rolos_calculados,
            "rolos_recomendados": rolos_recomendados,
            "pendencia_rolo": pendencia_rolo,
            "provisorio": bool(item["provisorio"]),
            "componentes_pendentes": bool(item.get("componentes_pendentes")),
            "aplicacoes": [aplicacao_txt],
            "formato_quantidade": "#,##0.00##",
            "formato_rolos": "#,##0",
        })

    # Isolação da transposição (exclusiva de barras Roebel), a partir da base consolidada.
    if not multiespira:
        consolidado = calculos.get("consolidado") if isinstance(calculos.get("consolidado"), dict) else {}
        cons_iso = consolidado.get("iso_transposicao") if isinstance(consolidado.get("iso_transposicao"), dict) else None
        if cons_iso and cons_iso.get("calculavel"):
            materiais_transp = cons_iso.get("materiais") or []
            for mat_item in materiais_transp:
                if not isinstance(mat_item, dict):
                    continue
                usa_massa_transp = (
                    mat_item.get("unidade_principal") == "kg"
                    and _decimal(mat_item.get("kg_total")) is not None
                )
                if usa_massa_transp:
                    quantidade = _decimal(mat_item.get("kg_total"))
                    if quantidade is None or quantidade <= 0:
                        continue
                    recomendada = _decimal(mat_item.get("kg_total_margem"))
                    if recomendada is None:
                        recomendada = quantidade
                else:
                    quantidade = _decimal(mat_item.get("metros_total"))
                    if quantidade is None or quantidade <= 0:
                        continue
                    recomendada = _decimal(mat_item.get("metros_total_margem"))
                    if recomendada is None:
                        recomendada = quantidade

                nome = str(mat_item.get("material_nome") or "").strip() or _material_nome(mat_item.get("material"))
                if not nome:
                    continue

                lados_labels = [str(lbl) for lbl in (mat_item.get("lados_labels") or [])]
                tem_fundo = any("fundo" in lbl.lower() for lbl in lados_labels)
                tem_topo = any("topo" in lbl.lower() for lbl in lados_labels)
                if (tem_fundo and tem_topo) or len(lados_ativos) <= 1:
                    aplicacao_txt = "Isolação da transposição"
                elif tem_fundo:
                    aplicacao_txt = "Isolação da transposição — Barra de fundo"
                elif tem_topo:
                    aplicacao_txt = "Isolação da transposição — Barra de topo"
                else:
                    aplicacao_txt = "Isolação da transposição"

                rolos_eq_margem = (
                    _decimal(mat_item.get("rolos_equivalentes_margem"))
                    if mat_item.get("rolos_disponiveis") else None
                )
                pendencia_rolo = None
                if rolos_eq_margem is None and not usa_massa_transp:
                    pendencia_rolo = "Pendente: comprimento do rolo não cadastrado"
                    aplicacao_txt = f"{aplicacao_txt} ({pendencia_rolo})"

                saida.append({
                    "material": nome,
                    "quantidade": quantidade,
                    "recomendada": recomendada,
                    "unidade": "kg" if usa_massa_transp else "m",
                    "material_id": _material_id(mat_item.get("material")),
                    "origem": "resultado_iso_transposicao",
                    "perda_metros": None,
                    "rolos_extras_perda": None,
                    "rolos_calculados": (
                        _decimal(mat_item.get("rolos_equivalentes")) if rolos_eq_margem is not None else None
                    ),
                    "rolos_recomendados": rolos_eq_margem,
                    "pendencia_rolo": pendencia_rolo,
                    "aplicacoes": [aplicacao_txt],
                    "formato_quantidade": "#,##0.00##" if usa_massa_transp else "#,##0.00#",
                    "formato_rolos": "#,##0.0",
                })

        # Isolação entre colunas (exclusiva de barras Roebel), sempre em metros lineares (sem rolos/kg/perda 2 m).
        cons_col = consolidado.get("iso_entre_colunas") if isinstance(consolidado.get("iso_entre_colunas"), dict) else None
        if cons_col and cons_col.get("calculavel"):
            materiais_col = cons_col.get("materiais") or []
            for mat_item in materiais_col:
                if not isinstance(mat_item, dict) or not mat_item.get("calculavel"):
                    continue
                quantidade = _decimal(mat_item.get("metros_total"))
                if quantidade is None or quantidade <= 0:
                    continue
                recomendada = _decimal(mat_item.get("metros_total_margem"))
                if recomendada is None:
                    recomendada = quantidade

                nome = str(mat_item.get("material_nome") or "").strip() or _material_nome(mat_item.get("material"))
                if not nome:
                    continue

                lados_labels = [str(lbl) for lbl in (mat_item.get("lados_labels") or [])]
                tem_fundo = any("fundo" in lbl.lower() for lbl in lados_labels)
                tem_topo = any("topo" in lbl.lower() for lbl in lados_labels)
                if (tem_fundo and tem_topo) or len(lados_ativos) <= 1:
                    aplicacao_txt = "Isolação entre colunas — Montagem de barras"
                elif tem_fundo:
                    aplicacao_txt = "Isolação entre colunas — Montagem de barras — Barra de fundo"
                elif tem_topo:
                    aplicacao_txt = "Isolação entre colunas — Montagem de barras — Barra de topo"
                else:
                    aplicacao_txt = "Isolação entre colunas — Montagem de barras"

                saida.append({
                    "material": nome,
                    "quantidade": quantidade,
                    "recomendada": recomendada,
                    "unidade": "m",
                    "material_id": _material_id(mat_item.get("material")),
                    "origem": "resultado_iso_entre_colunas",
                    "comprimento_rolo_m": _decimal(mat_item.get("comprimento_rolo_m")),
                    "perda_metros": None,
                    "rolos_extras_perda": None,
                    "rolos_recomendados": None,
                    "pendencia_rolo": None,
                    "aplicacoes": [aplicacao_txt],
                    "formato_quantidade": "#,##0.00#",
                    "formato_rolos": "#,##0",
                })

        # Barra roscada 1" e Porca 1" (Etapa 4 — Cura dos condutores, cálculo por lote de 50 barras Roebel)
        from maquinas.prontuario.fabricacao import calcular_ferramentas_automaticas

        resumo_ferr = calcular_ferramentas_automaticas(calculos, ferramentas)
        for chave_ferr, nome_ferr in (
            ("cura_cond_barra_roscada_1", 'Barra roscada 1"'),
            ("cura_cond_porca_1", 'Porca 1"'),
        ):
            bloco = resumo_ferr.get(chave_ferr) or {}
            qtd_auto = bloco.get("automatico")
            qtd_efetiva = bloco.get("efetivo")
            if qtd_auto is None or qtd_efetiva is None or int(qtd_efetiva) <= 0:
                continue
            lotes = int(bloco.get("lotes") or 0)
            tam_lote = int(bloco.get("tamanho_lote") or 50)
            aplicacao = f"Cura dos condutores — lote de {tam_lote} barras ({lotes} lote(s))"
            if bloco.get("manual") is not None:
                aplicacao += " [ajuste manual]"
            saida.append({
                "material": nome_ferr,
                "quantidade": Decimal(int(qtd_auto)),
                "recomendada": Decimal(int(qtd_efetiva)),
                "unidade": "un.",
                "origem": "ferramentas_cura",
                "perda_metros": None,
                "rolos_extras_perda": None,
                "rolos_recomendados": None,
                "pendencia_rolo": None,
                "aplicacoes": [aplicacao],
                "formato_quantidade": "#,##0",
                "formato_rolos": "#,##0",
            })

    # Insumos da Etapa 1 (Fita crepe em todos os tipos; Escova rotativa exclusiva de Roebel)
    insumos_corte = calculos.get("insumos_corte_condutores")
    if isinstance(insumos_corte, dict):
        especs_insumos = (
            ("fita_crepe", "Fita crepe", "rolos"),
            ("escova_rotativa", "Escova rotativa", "un."),
        )
        for chave_insumo, nome_insumo, unidade_excel in especs_insumos:
            if multiespira and chave_insumo == "escova_rotativa":
                continue
            item_insumo = insumos_corte.get(chave_insumo)
            if not isinstance(item_insumo, dict) or not item_insumo.get("calculavel"):
                continue
            qtd_insumo = item_insumo.get("quantidade")
            if qtd_insumo is None or isinstance(qtd_insumo, bool):
                continue
            try:
                qtd_int = int(qtd_insumo)
            except (TypeError, ValueError):
                continue
            if qtd_int <= 0:
                continue
            saida.append({
                "material": nome_insumo,
                "quantidade": qtd_int,
                "recomendada": None,
                "unidade": unidade_excel,
                "origem": "insumos_corte_condutores",
                "perda_metros": None,
                "rolos_extras_perda": None,
                "rolos_recomendados": None,
                "pendencia_rolo": None,
                "aplicacoes": ["Corte de condutores + Limpeza de pontas"],
                "formato_quantidade": "#,##0",
                "formato_rolos": "#,##0",
            })

    return sorted(saida, key=lambda item: (item["material"].casefold(), item["aplicacoes"][0].casefold()))


def gerar_lista_materiais_excel(calculos, ordem_numero, projeto_nome="", ferramentas=None, *, maquina_serie="") -> bytes:
    itens = coletar_itens_lista_materiais(calculos, ferramentas=ferramentas)
    cadastro = obter_cadastro_comercial(itens)
    itens = [quantidades_comerciais(item, cadastro.get(item.get("material_id"))) for item in itens]
    workbook = Workbook()
    planilha = workbook.active
    planilha.title = "Lista de materiais"
    planilha.sheet_view.showGridLines = False

    ultima_col = "F"
    planilha.merge_cells(f"A1:{ultima_col}1")
    planilha["A1"] = f"Lista de materiais — OS {ordem_numero}"
    planilha["A1"].font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    planilha["A1"].fill = PatternFill("solid", fgColor="172554")
    planilha["A1"].alignment = Alignment(vertical="center")
    planilha.row_dimensions[1].height = 30

    partes_sub = []
    if projeto_nome:
        partes_sub.append(f"Projeto: {projeto_nome}")
    if maquina_serie:
        partes_sub.append(f"Máquina: {maquina_serie}")
    desc_lote = descrever_lote_exportacao(calculos)
    if desc_lote:
        partes_sub.append(desc_lote)
    partes_sub.append("A quantidade recomendada inclui a margem e a reserva de perda quando aplicáveis.")

    planilha.merge_cells(f"A2:{ultima_col}2")
    planilha["A2"] = " | ".join(partes_sub)
    planilha["A2"].font = Font(italic=True, color="475569", size=10)
    planilha["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    planilha.row_dimensions[2].height = 34

    linha_cabecalho = 4
    cabecalhos = (
        "Nº",
        "Material",
        "Quantidade total calculada",
        "Unidade",
        "Quantidade recomendada",
        "Aplicação (etapa)",
    )
    preenchimento_cabecalho = PatternFill("solid", fgColor="D97706")
    borda = Border(bottom=Side(style="thin", color="CBD5E1"))
    for coluna, titulo in enumerate(cabecalhos, start=1):
        celula = planilha.cell(row=linha_cabecalho, column=coluna, value=titulo)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = preenchimento_cabecalho
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = borda
    planilha.row_dimensions[linha_cabecalho].height = 34

    for indice, item in enumerate(itens, start=1):
        linha = linha_cabecalho + indice
        valores = (
            indice,
            item["material"],
            item["quantidade"],
            item["unidade"],
            item["recomendada"],
            "; ".join(item["aplicacoes"]),
        )
        fmt_qtd = item.get("formato_quantidade") or "#,##0.00##"
        for coluna, valor in enumerate(valores, start=1):
            celula = planilha.cell(row=linha, column=coluna, value=valor)
            celula.border = borda
            if isinstance(valor, str):
                celula.data_type = "s"
            celula.alignment = Alignment(vertical="top", wrap_text=(coluna in (2, 6)))
            if coluna in (3, 5) and valor is not None:
                celula.number_format = fmt_qtd
            elif coluna == 1:
                celula.alignment = Alignment(horizontal="center", vertical="top")
        if item.get("provisorio"):
            for celula in planilha[linha]:
                celula.fill = PatternFill("solid", fgColor="FEF3C7")
        elif indice % 2 == 0:
            for celula in planilha[linha]:
                celula.fill = PatternFill("solid", fgColor="F8FAFC")

    if not itens:
        planilha.merge_cells(f"A5:{ultima_col}5")
        planilha["A5"] = "Nenhum material com quantidade calculada para exportar."
        planilha["A5"].font = Font(italic=True, color="64748B")

    larguras = (8, 52, 23, 13, 24, 65)
    for coluna, largura in enumerate(larguras, start=1):
        planilha.column_dimensions[get_column_letter(coluna)].width = largura
    planilha.freeze_panes = "A5"
    planilha.auto_filter.ref = f"A{linha_cabecalho}:{ultima_col}{linha_cabecalho + len(itens)}"
    planilha.sheet_properties.pageSetUpPr.fitToPage = True
    planilha.page_setup.fitToWidth = 1
    planilha.page_setup.fitToHeight = 0
    planilha.page_setup.orientation = "landscape"

    arquivo = BytesIO()
    workbook.save(arquivo)
    workbook.close()
    return arquivo.getvalue()
