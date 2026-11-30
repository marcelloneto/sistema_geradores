from decimal import Decimal, InvalidOperation, ROUND_CEILING


def _dec(val, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _ceil_int(val: Decimal) -> int:
    if val <= 0:
        return 0
    return int(val.to_integral_value(rounding=ROUND_CEILING))


def fmt_num_br(val: Decimal | int | float | None, casas: int = 2) -> str:
    if val is None:
        return "—"
    d = _dec(val)
    q = Decimal("10") ** (-casas) if casas > 0 else Decimal("1")
    d = d.quantize(q)
    s = f"{d:,.{casas}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_moeda_br(val: Decimal | None) -> str:
    if val is None:
        return "—"
    return f"R$ {fmt_num_br(val, 2)}"


def _obter_preco_e_unidade(material) -> tuple[Decimal | None, str]:
    if material is None:
        return None, ""
    inst = getattr(material, "instancia_especifica", material)
    preco_raw = getattr(inst, "preco", None)
    if preco_raw is None:
        return None, ""
    preco = _dec(preco_raw, "-1")
    if preco <= 0:
        return None, ""
    un_obj = getattr(inst, "unidade_preco", None)
    simbolo = getattr(un_obj, "simbolo", "") if un_obj else ""
    return preco, simbolo.strip()


def _montar_linha_peso(
    etapa: str,
    material,
    kg_calc: Decimal,
    kg_rec: Decimal,
    detalhe: str = "",
) -> dict:
    inst = getattr(material, "instancia_especifica", material)
    preco, un_simbolo = _obter_preco_e_unidade(inst)
    sem_preco = preco is None
    un_lower = un_simbolo.lower()

    subtotal_calc = None
    subtotal_rec = None
    aviso_conversao = ""

    if un_lower in ("gl", "un", "lata"):
        emb_kg = _dec(getattr(inst, "quantidade_embalagem", None), "0")
        if emb_kg <= 0 and un_lower == "gl":
            emb_kg = Decimal("3.600")
        if emb_kg > 0:
            emb_calc = _ceil_int(kg_calc / emb_kg)
            emb_rec = _ceil_int(kg_rec / emb_kg)
            qtd_calc_fmt = f"{emb_calc} {un_simbolo} ({fmt_num_br(kg_calc)} kg)"
            qtd_rec_fmt = f"{emb_rec} {un_simbolo} ({fmt_num_br(kg_rec)} kg)"
            if not sem_preco:
                subtotal_calc = Decimal(emb_calc) * preco
                subtotal_rec = Decimal(emb_rec) * preco
        else:
            qtd_calc_fmt = f"{fmt_num_br(kg_calc)} kg"
            qtd_rec_fmt = f"{fmt_num_br(kg_rec)} kg"
            aviso_conversao = "Peso da embalagem não informado"
    elif un_lower == "g":
        g_calc = kg_calc * Decimal("1000")
        g_rec = kg_rec * Decimal("1000")
        qtd_calc_fmt = f"{fmt_num_br(g_calc, 0)} g"
        qtd_rec_fmt = f"{fmt_num_br(g_rec, 0)} g"
        if not sem_preco:
            subtotal_calc = g_calc * preco
            subtotal_rec = g_rec * preco
    else:
        qtd_calc_fmt = f"{fmt_num_br(kg_calc)} kg"
        qtd_rec_fmt = f"{fmt_num_br(kg_rec)} kg"
        if not sem_preco:
            subtotal_calc = kg_calc * preco
            subtotal_rec = kg_rec * preco

    return {
        "etapa": etapa,
        "codigo": getattr(inst, "codigo_material", "") or "—",
        "ncm": getattr(inst, "ncm", "") or "",
        "nome": getattr(inst, "nome", str(inst)),
        "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
        "detalhe": aviso_conversao or detalhe,
        "qtd_calc_fmt": qtd_calc_fmt,
        "qtd_rec_fmt": qtd_rec_fmt,
        "preco_unitario": preco,
        "unidade_preco": un_simbolo,
        "preco_unitario_fmt": f"{fmt_moeda_br(preco)} / {un_simbolo}" if (not sem_preco and un_simbolo) else (fmt_moeda_br(preco) if not sem_preco else "—"),
        "subtotal_calc": subtotal_calc,
        "subtotal_rec": subtotal_rec,
        "subtotal_calc_fmt": fmt_moeda_br(subtotal_calc),
        "subtotal_rec_fmt": fmt_moeda_br(subtotal_rec),
        "sem_preco": sem_preco,
        "contabilizado": subtotal_rec is not None,
    }


def _montar_linha_fita_ou_manta(
    etapa: str,
    material,
    metros_calc: Decimal,
    metros_rec: Decimal,
    detalhe: str = "",
) -> dict:
    inst = getattr(material, "instancia_especifica", material)
    preco, un_simbolo = _obter_preco_e_unidade(inst)
    sem_preco = preco is None
    un_lower = un_simbolo.lower()
    comp_rolo = _dec(getattr(inst, "comprimento_rolo_m", None), "0")

    subtotal_calc = None
    subtotal_rec = None
    aviso = ""

    if un_lower in ("rl", "un"):
        if comp_rolo > 0:
            rl_calc = _ceil_int(metros_calc / comp_rolo)
            rl_rec = _ceil_int(metros_rec / comp_rolo)
            qtd_calc_fmt = f"{rl_calc} {un_simbolo} ({fmt_num_br(metros_calc)} m)"
            qtd_rec_fmt = f"{rl_rec} {un_simbolo} ({fmt_num_br(metros_rec)} m)"
            if not sem_preco:
                subtotal_calc = Decimal(rl_calc) * preco
                subtotal_rec = Decimal(rl_rec) * preco
        else:
            qtd_calc_fmt = f"{fmt_num_br(metros_calc)} m"
            qtd_rec_fmt = f"{fmt_num_br(metros_rec)} m"
            aviso = "Cadastre o comprimento do rolo (m) para converter o preço por rolo"
    else:
        if comp_rolo > 0:
            rl_rec = _ceil_int(metros_rec / comp_rolo)
            qtd_calc_fmt = f"{fmt_num_br(metros_calc)} m"
            qtd_rec_fmt = f"{fmt_num_br(metros_rec)} m ({rl_rec} rl)"
        else:
            qtd_calc_fmt = f"{fmt_num_br(metros_calc)} m"
            qtd_rec_fmt = f"{fmt_num_br(metros_rec)} m"
        if not sem_preco:
            subtotal_calc = metros_calc * preco
            subtotal_rec = metros_rec * preco

    return {
        "etapa": etapa,
        "codigo": getattr(inst, "codigo_material", "") or "—",
        "ncm": getattr(inst, "ncm", "") or "",
        "nome": getattr(inst, "nome", str(inst)),
        "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
        "detalhe": aviso or detalhe,
        "qtd_calc_fmt": qtd_calc_fmt,
        "qtd_rec_fmt": qtd_rec_fmt,
        "preco_unitario": preco,
        "unidade_preco": un_simbolo,
        "preco_unitario_fmt": f"{fmt_moeda_br(preco)} / {un_simbolo}" if (not sem_preco and un_simbolo) else (fmt_moeda_br(preco) if not sem_preco else "—"),
        "subtotal_calc": subtotal_calc,
        "subtotal_rec": subtotal_rec,
        "subtotal_calc_fmt": fmt_moeda_br(subtotal_calc),
        "subtotal_rec_fmt": fmt_moeda_br(subtotal_rec),
        "sem_preco": sem_preco,
        "contabilizado": subtotal_rec is not None,
    }


def _montar_linhas_sistema_quimico(
    etapa: str,
    material,
    kg_calc: Decimal,
    kg_rec: Decimal,
    detalhe: str = "",
) -> list[dict]:
    inst = getattr(material, "instancia_especifica", material)
    if hasattr(inst, "componentes_mistura"):
        componentes = list(
            inst.componentes_mistura.select_related(
                "componente__fornecedor",
                "componente__unidade_preco",
            ).order_by("papel", "id")
        )
        soma_partes = sum((_dec(c.proporcao) for c in componentes), Decimal("0"))
        if componentes and soma_partes > 0:
            linhas = []
            for comp in componentes:
                fracao = _dec(comp.proporcao) / soma_partes
                linhas.append(
                    _montar_linha_peso(
                        etapa=f"{etapa} — {comp.get_papel_display()}",
                        material=comp.componente,
                        kg_calc=kg_calc * fracao,
                        kg_rec=kg_rec * fracao,
                        detalhe=f"Sistema {inst.nome} ({fmt_num_br(comp.proporcao, 0)} partes)",
                    )
                )
            return linhas
    return [_montar_linha_peso(etapa, inst, kg_calc, kg_rec, detalhe)]


def calcular_valores_orcamento(orcamento, calculos: dict | None = None) -> dict:
    """
    Gera a memória financeira completa do orçamento a partir dos cálculos consolidados
    e dos materiais selecionados. Itens sem preço cadastrado são marcados com `sem_preco=True`,
    exibem `—` e nunca entram no somatório total (evitando erros de cálculo/carregamento).
    """
    if calculos is None:
        from calculos.calculos.compilador import CompiladorCalculosOrcamento

        calculos = CompiladorCalculosOrcamento(orcamento).executar()

    roebel = getattr(orcamento, "dados_roebel", None)
    mat = getattr(orcamento, "materiais_roebel", None)

    itens_quantificados: list[dict] = []
    itens_complementares: list[dict] = []
    campos_ja_tratados: set[str] = set()

    if calculos and calculos.get("status") == "ok" and mat:
        cons = calculos.get("consolidado") or {}
        fundo = calculos.get("fundo")
        topo = calculos.get("topo")
        base = fundo or topo

        # 1. Condutores (Cobre)
        cond_f = getattr(roebel, "fundo_condutor", None) if roebel else None
        cond_t = getattr(roebel, "topo_condutor", None) if roebel else None
        if cond_f and cond_t and cond_f.id != cond_t.id and fundo and topo:
            if getattr(fundo, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_peso(
                        "Condutor — Barra de Fundo",
                        cond_f,
                        _dec(fundo.peso_cobre_total_kg),
                        _dec(fundo.peso_cobre_total_margem_kg),
                        f"{fundo.n_barras} barras",
                    )
                )
            if getattr(topo, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_peso(
                        "Condutor — Barra de Topo",
                        cond_t,
                        _dec(topo.peso_cobre_total_kg),
                        _dec(topo.peso_cobre_total_margem_kg),
                        f"{topo.n_barras} barras",
                    )
                )
        else:
            cond_unico = cond_f or cond_t
            if cond_unico and base and getattr(base, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_peso(
                        "Condutor (Cobre)",
                        cond_unico,
                        _dec(cons.get("peso_cobre_total_kg")),
                        _dec(cons.get("peso_cobre_total_margem_kg")),
                        f"{calculos.get('quantidade_barras_considerada', 0)} barras",
                    )
                )

        # 2. Isolação Principal (Prepreg / Mica)
        if mat.isolacao_principal:
            campos_ja_tratados.add("isolacao_principal")
            if base and getattr(base, "resultado_iso_principal", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_fita_ou_manta(
                        "Isolação Principal",
                        mat.isolacao_principal,
                        _dec(cons.get("iso_principal_metros_total")),
                        _dec(cons.get("iso_principal_metros_margem")),
                        f"Sobrep. {fmt_num_br(mat.sobreposicao_iso_principal, 0)}%",
                    )
                )

        # 3. Fita Semicondutiva
        if mat.fita_semicondutiva:
            campos_ja_tratados.add("fita_semicondutiva")
            if base and getattr(base, "resultado_fita_semicondutiva", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_fita_ou_manta(
                        "Fita Semicondutiva",
                        mat.fita_semicondutiva,
                        _dec(cons.get("semicondutiva_metros_total")),
                        _dec(cons.get("semicondutiva_metros_margem")),
                        f"Sobrep. {fmt_num_br(mat.sobreposicao_semicondutiva, 0)}%",
                    )
                )

        # 4. Cadarço / Fita de Fibra de Vidro
        mat_vidro = mat.cadarco_fibra_vidro or mat.fita_acabamento
        if mat_vidro:
            campos_ja_tratados.add("cadarco_fibra_vidro" if mat.cadarco_fibra_vidro else "fita_acabamento")
            if base and getattr(base, "resultado_fita_fibra_vidro", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_fita_ou_manta(
                        "Cadarço / Fita Fibra de Vidro",
                        mat_vidro,
                        _dec(cons.get("fibra_vidro_metros_total")),
                        _dec(cons.get("fibra_vidro_metros_margem")),
                        f"Cabeceiras • Sobrep. {fmt_num_br(mat.sobreposicao_fibra_vidro, 0)}%",
                    )
                )

        # 5. Isolação Antiaderente (Teflon / Armalon)
        if mat.isolacao_antiaderente:
            campos_ja_tratados.add("isolacao_antiaderente")
            if base and getattr(base, "resultado_armalon", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_fita_ou_manta(
                        "Isolação Antiaderente (Desmolde)",
                        mat.isolacao_antiaderente,
                        _dec(cons.get("armalon_metros_total")),
                        _dec(cons.get("armalon_metros_margem")),
                    )
                )

        # 6. Tubo Termorretrátil
        if mat.termorretratil:
            campos_ja_tratados.add("termorretratil")
            if base and getattr(base, "resultado_termoretratil", {}).get("calculavel"):
                itens_quantificados.append(
                    _montar_linha_fita_ou_manta(
                        "Tubo Termorretrátil",
                        mat.termorretratil,
                        _dec(cons.get("termoretratil_metros_total")),
                        _dec(cons.get("termoretratil_metros_margem")),
                    )
                )

        # 7. Verniz Condutivo
        if mat.verniz_condutivo:
            campos_ja_tratados.add("verniz_condutivo")
            if base and getattr(base, "resultado_verniz_condutivo", {}).get("calculavel"):
                itens_quantificados.extend(
                    _montar_linhas_sistema_quimico(
                        "Verniz Condutivo",
                        mat.verniz_condutivo,
                        _dec(cons.get("verniz_condutivo_kg_total")),
                        _dec(cons.get("verniz_condutivo_kg_margem")),
                    )
                )

        # 8. Consolidação de Condutores
        if mat.consolidacao_condutores:
            campos_ja_tratados.add("consolidacao_condutores")
            if base and getattr(base, "resultado_iso_3004", {}).get("calculavel"):
                itens_quantificados.extend(
                    _montar_linhas_sistema_quimico(
                        "Consolidação de Condutores",
                        mat.consolidacao_condutores,
                        _dec(cons.get("iso_3004_kg_total")),
                        _dec(cons.get("iso_3004_kg_margem")),
                    )
                )

        # 9. Resina de Impregnação
        if mat.resina_impregnacao:
            campos_ja_tratados.add("resina_impregnacao")
            if base and getattr(base, "resultado_resina_cy", {}).get("calculavel"):
                itens_quantificados.extend(
                    _montar_linhas_sistema_quimico(
                        "Resina de Impregnação",
                        mat.resina_impregnacao,
                        _dec(cons.get("resina_cy_kg_total")),
                        _dec(cons.get("resina_cy_kg_margem")),
                    )
                )

        # 10. Resina / Tinta de Acabamento
        if mat.resina_acabamento:
            campos_ja_tratados.add("resina_acabamento")
            if base and getattr(base, "resultado_resina_f", {}).get("calculavel"):
                itens_quantificados.extend(
                    _montar_linhas_sistema_quimico(
                        "Resina / Tinta de Acabamento",
                        mat.resina_acabamento,
                        _dec(cons.get("resina_f_kg_total")),
                        _dec(cons.get("resina_f_kg_margem")),
                    )
                )

        # 11. Massa Condutiva
        if mat.massa_condutiva:
            campos_ja_tratados.add("massa_condutiva")
            if base and getattr(base, "resultado_massa_condutiva", {}).get("calculavel"):
                itens_quantificados.extend(
                    _montar_linhas_sistema_quimico(
                        "Massa Condutiva",
                        mat.massa_condutiva,
                        _dec(cons.get("massa_condutiva_total_kg")),
                        _dec(cons.get("massa_condutiva_total_margem")),
                    )
                )

        # 12. Vareta de Solda / Brasagem
        if mat.material_solda:
            campos_ja_tratados.add("material_solda")
            if base and getattr(base, "resultado_silfoscoper", {}).get("calculavel"):
                inst_solda = getattr(mat.material_solda, "instancia_especifica", mat.material_solda)
                preco_s, un_s = _obter_preco_e_unidade(inst_solda)
                if un_s.lower() in ("un", "pç", "pc"):
                    v_calc = int(cons.get("silfoscoper_varetas_total") or 0)
                    v_rec = int(cons.get("silfoscoper_varetas_margem") or 0)
                    sem_p = preco_s is None
                    sub_c = Decimal(v_calc) * preco_s if not sem_p else None
                    sub_r = Decimal(v_rec) * preco_s if not sem_p else None
                    itens_quantificados.append(
                        {
                            "etapa": "Vareta de Solda / Brasagem",
                            "codigo": getattr(inst_solda, "codigo_material", "") or "—",
                            "ncm": getattr(inst_solda, "ncm", "") or "",
                            "nome": getattr(inst_solda, "nome", str(inst_solda)),
                            "fornecedor": getattr(getattr(inst_solda, "fornecedor", None), "nome", "") or "—",
                            "detalhe": "10 varetas / barra",
                            "qtd_calc_fmt": f"{v_calc} {un_s}",
                            "qtd_rec_fmt": f"{v_rec} {un_s}",
                            "preco_unitario": preco_s,
                            "unidade_preco": un_s,
                            "preco_unitario_fmt": f"{fmt_moeda_br(preco_s)} / {un_s}" if not sem_p else "—",
                            "subtotal_calc": sub_c,
                            "subtotal_rec": sub_r,
                            "subtotal_calc_fmt": fmt_moeda_br(sub_c),
                            "subtotal_rec_fmt": fmt_moeda_br(sub_r),
                            "sem_preco": sem_p,
                            "contabilizado": sub_r is not None,
                        }
                    )
                else:
                    itens_quantificados.append(
                        _montar_linha_peso(
                            "Vareta de Solda / Brasagem",
                            inst_solda,
                            _dec(cons.get("silfoscoper_kg_total")),
                            _dec(cons.get("silfoscoper_kg_margem")),
                            f"{cons.get('silfoscoper_varetas_margem', 0)} varetas (c/ seg.)",
                        )
                    )

    # Demais materiais selecionados no orçamento (sem quantitativo geométrico automático)
    rotulos_campos = [
        ("isolacao_panqueca", "Isolação de Panqueca"),
        ("isolacao_condutores", "Isolação de Condutores (Transposição)"),
        ("isolacao_principal", "Isolação Principal"),
        ("isolacao_antiaderente", "Isolação Antiaderente"),
        ("consolidacao_condutores", "Consolidação de Condutores"),
        ("resina_impregnacao", "Resina de Impregnação"),
        ("resina_acabamento", "Resina / Tinta de Acabamento"),
        ("massa_enchimento", "Massa de Enchimento"),
        ("massa_condutiva", "Massa Condutiva"),
        ("verniz_condutivo", "Verniz Condutivo"),
        ("fita_condutiva", "Fita Condutiva"),
        ("verniz_semicondutivo", "Verniz Semicondutivo"),
        ("fita_semicondutiva", "Fita Semicondutiva"),
        ("fita_sacrificio", "Fita de Sacrifício"),
        ("cadarco_fibra_vidro", "Cadarço / Fita Fibra de Vidro"),
        ("fita_acabamento", "Fita de Acabamento"),
        ("termorretratil", "Tubo Termorretrátil"),
        ("material_solda", "Vareta de Solda / Brasagem"),
        ("pavio_central", "Pavio Central"),
        ("aros_amarracao", "Aros de Amarração"),
        ("calcos_radiais", "Calços Radiais"),
        ("calcos_tangenciais", "Calços Tangenciais"),
        ("conexoes", "Conexões"),
        ("barramentos_ligacao", "Barramentos de Ligação"),
        ("cunhagem", "Cunhagem"),
        ("sensor", "Sensor de Temperatura"),
    ]
    if mat:
        for campo, rotulo in rotulos_campos:
            if campo in campos_ja_tratados:
                continue
            obj_mat = getattr(mat, campo, None)
            if not obj_mat:
                continue
            inst = getattr(obj_mat, "instancia_especifica", obj_mat)
            preco, un_simbolo = _obter_preco_e_unidade(inst)
            sem_preco = preco is None
            itens_complementares.append(
                {
                    "etapa": rotulo,
                    "codigo": getattr(inst, "codigo_material", "") or "—",
                    "ncm": getattr(inst, "ncm", "") or "",
                    "nome": getattr(inst, "nome", str(inst)),
                    "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
                    "detalhe": "Quantitativo sob medição / projeto",
                    "qtd_calc_fmt": "—",
                    "qtd_rec_fmt": "—",
                    "preco_unitario": preco,
                    "unidade_preco": un_simbolo,
                    "preco_unitario_fmt": f"{fmt_moeda_br(preco)} / {un_simbolo}" if (not sem_preco and un_simbolo) else (fmt_moeda_br(preco) if not sem_preco else "—"),
                    "subtotal_calc": None,
                    "subtotal_rec": None,
                    "subtotal_calc_fmt": "—",
                    "subtotal_rec_fmt": "—",
                    "sem_preco": sem_preco,
                    "contabilizado": False,
                }
            )

    total_calc = sum(
        (item["subtotal_calc"] for item in itens_quantificados if item["subtotal_calc"] is not None),
        Decimal("0"),
    )
    total_rec = sum(
        (item["subtotal_rec"] for item in itens_quantificados if item["subtotal_rec"] is not None),
        Decimal("0"),
    )

    qtd_barras = int(
        (calculos or {}).get("quantidade_barras_considerada")
        or getattr(orcamento, "quantidade_barras", 0)
        or 0
    )
    custo_por_barra = (total_rec / Decimal(qtd_barras)) if qtd_barras > 0 and total_rec > 0 else None

    todos_itens = itens_quantificados + itens_complementares
    qtd_sem_preco = sum(1 for i in todos_itens if i["sem_preco"])
    qtd_precificados = sum(1 for i in todos_itens if not i["sem_preco"])

    return {
        "itens_quantificados": itens_quantificados,
        "itens_complementares": itens_complementares,
        "total_itens": len(todos_itens),
        "qtd_precificados": qtd_precificados,
        "qtd_sem_preco": qtd_sem_preco,
        "tem_sem_preco": qtd_sem_preco > 0,
        "total_calculado": total_calc,
        "total_calculado_fmt": fmt_moeda_br(total_calc) if itens_quantificados else "—",
        "total_recomendado": total_rec,
        "total_recomendado_fmt": fmt_moeda_br(total_rec) if itens_quantificados else "—",
        "custo_por_barra_fmt": fmt_moeda_br(custo_por_barra) if custo_por_barra is not None else "—",
        "quantidade_barras": qtd_barras,
    }
