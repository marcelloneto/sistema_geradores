from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from types import SimpleNamespace
from .escopo import ITENS_POR_ID, SETORES_CATALOGO, SETORES_POR_ID, resolver_escopo_orcamento
from calculos.calculos.isolacao_transposicao import (
    formatar_metros_transposicao,
    formatar_rolos_transposicao,
    rotulo_rolo_exibicao,
)
from calculos.calculos.massa_isolacao import obter_metros_por_kg_isolacao
from calculos.calculos.quimicos import (
    explodir_componentes_quimico,
    explodir_componentes_quimico_detalhado,
)
from materiais.models import Material, ResinaVerniz
from materiais.services.aptidoes_tecnicas import verificar_parametros_consumo_revestimento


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
    d = d.quantize(q, rounding=ROUND_HALF_UP)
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
    rolos_calc_override: int | None = None,
    rolos_rec_override: int | None = None,
) -> dict:
    inst = getattr(material, "instancia_especifica", material)
    preco, un_simbolo = _obter_preco_e_unidade(inst)
    sem_preco = preco is None
    un_lower = un_simbolo.lower()
    comp_rolo = _dec(getattr(inst, "comprimento_rolo_m", None), "0")
    metros_por_kg = obter_metros_por_kg_isolacao(inst)

    subtotal_calc = None
    subtotal_rec = None
    aviso = ""
    detalhe_final = detalhe

    if metros_por_kg is not None:
        kg_calc = metros_calc / metros_por_kg
        kg_rec = metros_rec / metros_por_kg
        qtd_calc_fmt = f"{fmt_num_br(kg_calc)} kg"
        qtd_rec_fmt = f"{fmt_num_br(kg_rec)} kg"
        base_linear_txt = f"{fmt_num_br(metros_rec)} m ÷ {fmt_num_br(metros_por_kg)} m/kg"
        detalhe_final = f"{detalhe} • {base_linear_txt}" if detalhe else base_linear_txt
        if not sem_preco:
            if un_lower == "kg":
                subtotal_calc = kg_calc * preco
                subtotal_rec = kg_rec * preco
            elif un_lower == "g":
                subtotal_calc = kg_calc * Decimal("1000") * preco
                subtotal_rec = kg_rec * Decimal("1000") * preco
            elif un_lower in ("rl", "un"):
                if comp_rolo > 0:
                    rl_calc = (
                        int(rolos_calc_override)
                        if rolos_calc_override is not None and int(rolos_calc_override) >= 0
                        else _ceil_int(metros_calc / comp_rolo)
                    )
                    rl_rec = (
                        int(rolos_rec_override)
                        if rolos_rec_override is not None and int(rolos_rec_override) >= 0
                        else _ceil_int(metros_rec / comp_rolo)
                    )
                    subtotal_calc = Decimal(rl_calc) * preco
                    subtotal_rec = Decimal(rl_rec) * preco
                else:
                    aviso = "Cadastre o comprimento do rolo (m) para converter o preço por rolo"
            else:
                subtotal_calc = metros_calc * preco
                subtotal_rec = metros_rec * preco
    elif un_lower in ("rl", "un"):
        if comp_rolo > 0:
            rl_calc = (
                int(rolos_calc_override)
                if rolos_calc_override is not None and int(rolos_calc_override) >= 0
                else _ceil_int(metros_calc / comp_rolo)
            )
            rl_rec = (
                int(rolos_rec_override)
                if rolos_rec_override is not None and int(rolos_rec_override) >= 0
                else _ceil_int(metros_rec / comp_rolo)
            )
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
        "detalhe": aviso or detalhe_final,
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


def _montar_linha_transposicao(
    etapa: str,
    material,
    metros_calc: Decimal,
    metros_rec: Decimal,
    rolos_eq_calc: Decimal | None,
    rolos_eq_rec: Decimal | None,
    rolos_disponiveis: bool,
    comprimento_rolo_m: Decimal | None = None,
    detalhe: str = "",
) -> dict:
    """
    Monta linha financeira da isolação da transposição (exclusiva de Roebel).
    Em cotação por metro usa a metragem consolidada; em cotação por rolo ('rl'/'un')
    usa o equivalente fracionário exato (sem arredondamento de exibição) para o custo
    proporcional e exibe o equivalente arredondado para até 1 casa decimal.
    """
    inst = getattr(material, "instancia_especifica", material)
    preco, un_simbolo = _obter_preco_e_unidade(inst)
    sem_preco = preco is None
    un_lower = un_simbolo.lower()
    comp_rolo = (
        comprimento_rolo_m
        if (comprimento_rolo_m is not None and comprimento_rolo_m > 0)
        else _dec(getattr(inst, "comprimento_rolo_m", None), "0")
    )
    metros_por_kg = obter_metros_por_kg_isolacao(inst)

    subtotal_calc = None
    subtotal_rec = None
    aviso = ""
    detalhe_final = detalhe

    m_calc_fmt = formatar_metros_transposicao(metros_calc)
    m_rec_fmt = formatar_metros_transposicao(metros_rec)

    if metros_por_kg is not None:
        kg_calc = metros_calc / metros_por_kg
        kg_rec = metros_rec / metros_por_kg
        qtd_calc_fmt = f"{fmt_num_br(kg_calc)} kg"
        qtd_rec_fmt = f"{fmt_num_br(kg_rec)} kg"
        base_linear_txt = f"{m_rec_fmt} m ÷ {fmt_num_br(metros_por_kg)} m/kg"
        detalhe_final = f"{detalhe} • {base_linear_txt}" if detalhe else base_linear_txt
        if not sem_preco:
            if un_lower == "kg":
                subtotal_calc = kg_calc * preco
                subtotal_rec = kg_rec * preco
            elif un_lower == "g":
                subtotal_calc = kg_calc * Decimal("1000") * preco
                subtotal_rec = kg_rec * Decimal("1000") * preco
            elif un_lower in ("rl", "un"):
                if rolos_disponiveis and rolos_eq_calc is not None and rolos_eq_rec is not None:
                    if comp_rolo > 0:
                        subtotal_calc = (metros_calc * preco) / comp_rolo
                        subtotal_rec = (metros_rec * preco) / comp_rolo
                    else:
                        subtotal_calc = rolos_eq_calc * preco
                        subtotal_rec = rolos_eq_rec * preco
                else:
                    aviso = "Cadastre o comprimento do rolo (m) para converter o preço por rolo"
            else:
                subtotal_calc = metros_calc * preco
                subtotal_rec = metros_rec * preco
    elif un_lower in ("rl", "un"):
        if rolos_disponiveis and rolos_eq_calc is not None and rolos_eq_rec is not None:
            qtd_calc_fmt = f"{formatar_rolos_transposicao(rolos_eq_calc)} {un_simbolo} ({m_calc_fmt} m)"
            qtd_rec_fmt = f"{formatar_rolos_transposicao(rolos_eq_rec)} {un_simbolo} ({m_rec_fmt} m)"
            if not sem_preco:
                if comp_rolo > 0:
                    subtotal_calc = (metros_calc * preco) / comp_rolo
                    subtotal_rec = (metros_rec * preco) / comp_rolo
                else:
                    subtotal_calc = rolos_eq_calc * preco
                    subtotal_rec = rolos_eq_rec * preco
        else:
            qtd_calc_fmt = f"{m_calc_fmt} m"
            qtd_rec_fmt = f"{m_rec_fmt} m"
            aviso = "Cadastre o comprimento do rolo (m) para converter o preço por rolo"
    else:
        if rolos_disponiveis and rolos_eq_rec is not None:
            qtd_calc_fmt = f"{m_calc_fmt} m"
            qtd_rec_fmt = (
                f"{m_rec_fmt} m ({formatar_rolos_transposicao(rolos_eq_rec)} "
                f"{rotulo_rolo_exibicao(rolos_eq_rec)} eq.)"
            )
        else:
            qtd_calc_fmt = f"{m_calc_fmt} m"
            qtd_rec_fmt = f"{m_rec_fmt} m"
            if not rolos_disponiveis and (metros_calc > 0 or metros_rec > 0):
                aviso = "Comprimento do rolo (m) não cadastrado — rolos equivalentes indisponíveis"
        if not sem_preco:
            subtotal_calc = metros_calc * preco
            subtotal_rec = metros_rec * preco

    return {
        "etapa": etapa,
        "codigo": getattr(inst, "codigo_material", "") or "—",
        "ncm": getattr(inst, "ncm", "") or "",
        "nome": getattr(inst, "nome", str(inst)),
        "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
        "detalhe": aviso or detalhe_final,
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
    det = explodir_componentes_quimico_detalhado(inst, kg_calc, kg_rec)
    if det.get("componentes_pendentes"):
        preco, un_simbolo = _obter_preco_e_unidade(inst)
        sem_preco = preco is None
        return [{
            "etapa": etapa,
            "codigo": getattr(inst, "codigo_material", "") or "—",
            "ncm": getattr(inst, "ncm", "") or "",
            "nome": getattr(inst, "nome", str(inst)),
            "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
            "detalhe": det.get("motivo_pendencia") or "Composição pendente de revisão técnica.",
            "qtd_calc_fmt": f"{fmt_num_br(kg_calc)} kg",
            "qtd_rec_fmt": f"{fmt_num_br(kg_rec)} kg",
            "preco_unitario": preco,
            "unidade_preco": un_simbolo,
            "preco_unitario_fmt": f"{fmt_moeda_br(preco)} / {un_simbolo}" if (not sem_preco and un_simbolo) else (fmt_moeda_br(preco) if not sem_preco else "—"),
            "subtotal_calc": None,
            "subtotal_rec": None,
            "subtotal_calc_fmt": "—",
            "subtotal_rec_fmt": "—",
            "sem_preco": sem_preco,
            "contabilizado": False,
            "pendente_tecnico": True,
            "situacao_tecnica": "provisorio",
        }]

    componentes = det.get("componentes") or []
    if not componentes:
        return [_montar_linha_peso(etapa, inst, kg_calc, kg_rec, detalhe)]

    # Quando há decomposição válida por componentes, precifica apenas os componentes
    # (nunca soma o pacote completo + componentes em duplicidade).
    ids = {item.get("material_id") for item in componentes if item.get("material_id")}
    materiais = {}
    if ids:
        materiais = {
            obj.pk: getattr(obj, "instancia_especifica", obj)
            for obj in Material.objects.filter(pk__in=ids)
        }

    linhas = []
    for componente in componentes:
        nome = componente.get("nome") or "Componente"
        papel = componente.get("papel") or "Componente"
        quantidade = _dec(componente.get("kg_total"))
        quantidade_margem = _dec(componente.get("kg_total_margem"))
        material_componente = materiais.get(componente.get("material_id"))
        if material_componente is None:
            material_componente = SimpleNamespace(
                id=None, pk=None, codigo_material=componente.get("codigo_material") or "",
                nome=nome, preco=None, fornecedor=None, ncm="", unidade_preco=None,
            )
        linhas.append(
            _montar_linha_peso(
                etapa=f"{etapa} — {papel}",
                material=material_componente,
                kg_calc=quantidade,
                kg_rec=quantidade_margem,
                detalhe=f"Sistema {getattr(inst, 'nome', str(inst))}",
            )
        )
    return linhas


def _converter_linha_em_pendente_tecnico(linha: dict, motivo: str) -> dict:
    copia = dict(linha)
    copia["subtotal_calc"] = None
    copia["subtotal_rec"] = None
    copia["subtotal_calc_fmt"] = "—"
    copia["subtotal_rec_fmt"] = "—"
    copia["contabilizado"] = False
    copia["pendente_tecnico"] = True
    copia["situacao_tecnica"] = "provisorio"
    if motivo:
        copia["detalhe"] = motivo
    return copia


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
    escopo = resolver_escopo_orcamento(orcamento)
    escopo_ativo = escopo["itens_set"] if escopo["modular"] else None

    def _item_no_escopo(item_id: str) -> bool:
        return escopo_ativo is None or item_id in escopo_ativo

    def _tag_item(linha: dict, item_id: str) -> dict:
        meta = ITENS_POR_ID.get(item_id, {})
        setor_id = meta.get("setor", "solda_acessorios")
        setor_meta = SETORES_POR_ID.get(setor_id, {})
        linha["item_id"] = item_id
        linha["setor_id"] = setor_id
        linha["setor_nome"] = setor_meta.get("nome", "Outros")
        linha["grupo_processo"] = meta.get("grupo_processo", "bobinagem")
        linha["etapa_fabricacao"] = meta.get("etapa_fabricacao")
        linha["etapa_nome"] = meta.get("etapa_nome")
        return linha

    itens_quantificados: list[dict] = []
    itens_complementares: list[dict] = []
    campos_ja_tratados: set[str] = set()

    if calculos and calculos.get("status") == "ok" and mat:
        cons = calculos.get("consolidado") or {}
        fundo = calculos.get("fundo")
        topo = calculos.get("topo")
        base = fundo or topo
        is_multiespira = bool(calculos.get("is_multiespira"))
        un_peca = "bobinas" if is_multiespira else "barras"

        # 1. Condutores (Cobre)
        cond_f = getattr(roebel, "fundo_condutor", None) if roebel else None
        cond_t = getattr(roebel, "topo_condutor", None) if roebel else None
        if is_multiespira:
            if _item_no_escopo("condutor_multiespira") and cond_f and base and getattr(base, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_peso(
                            "Condutor — Bobina Multiespira",
                            cond_f,
                            _dec(cons.get("peso_cobre_total_kg")),
                            _dec(cons.get("peso_cobre_total_margem_kg")),
                            f"{calculos.get('quantidade_barras_considerada', 0)} {un_peca}",
                        ),
                        "condutor_multiespira",
                    )
                )
        elif (
            _item_no_escopo("condutor_fundo")
            and _item_no_escopo("condutor_topo")
            and cond_f
            and cond_t
            and cond_f.id != cond_t.id
            and fundo
            and topo
        ):
            if getattr(fundo, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_peso(
                            "Condutor — Barra de Fundo",
                            cond_f,
                            _dec(fundo.peso_cobre_total_kg),
                            _dec(fundo.peso_cobre_total_margem_kg),
                            f"{fundo.n_barras} barras",
                        ),
                        "condutor_fundo",
                    )
                )
            if getattr(topo, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_peso(
                            "Condutor — Barra de Topo",
                            cond_t,
                            _dec(topo.peso_cobre_total_kg),
                            _dec(topo.peso_cobre_total_margem_kg),
                            f"{topo.n_barras} barras",
                        ),
                        "condutor_topo",
                    )
                )
        else:
            cond_unico = (cond_f if _item_no_escopo("condutor_fundo") else None) or (
                cond_t if _item_no_escopo("condutor_topo") else None
            )
            item_cond_id = "condutor_fundo" if (cond_f and _item_no_escopo("condutor_fundo")) else "condutor_topo"
            if cond_unico and base and getattr(base, "resultado_cobre", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_peso(
                            "Condutor (Cobre)",
                            cond_unico,
                            _dec(cons.get("peso_cobre_total_kg")),
                            _dec(cons.get("peso_cobre_total_margem_kg")),
                            f"{calculos.get('quantidade_barras_considerada', 0)} barras",
                        ),
                        item_cond_id,
                    )
                )

        # 2. Isolação Principal (Prepreg / Mica seca)
        if _item_no_escopo("isolacao_principal") and mat.isolacao_principal:
            campos_ja_tratados.add("isolacao_principal")
            res_iso_p = getattr(base, "resultado_iso_principal", {}) if base else {}
            if res_iso_p.get("calculavel"):
                partes_detalhe = []
                proc_lbl = cons.get("iso_principal_processo_label") or res_iso_p.get("processo_impregnacao_label")
                if proc_lbl:
                    partes_detalhe.append(str(proc_lbl))
                n_cam_iso = res_iso_p.get("n_camadas") or res_iso_p.get("camadas")
                if n_cam_iso:
                    partes_detalhe.append(f"{n_cam_iso} cam.")
                if cons.get("iso_principal_provisorio") or res_iso_p.get("provisorio"):
                    partes_detalhe.append("Provisório")
                partes_detalhe.append(f"Sobrep. {fmt_num_br(mat.sobreposicao_iso_principal, 0)}%")
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Isolação Principal",
                            mat.isolacao_principal,
                            _dec(cons.get("iso_principal_metros_total")),
                            _dec(cons.get("iso_principal_metros_margem")),
                            " • ".join(partes_detalhe),
                        ),
                        "isolacao_principal",
                    )
                )

        # Panqueca e isolamento entre espiras possuem resultados e materiais distintos.
        if _item_no_escopo("isolacao_panqueca") and mat.isolacao_panqueca:
            campos_ja_tratados.add("isolacao_panqueca")
            if base and getattr(base, "resultado_iso_panqueca", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Isolacao da Panqueca (etapa preliminar)",
                            mat.isolacao_panqueca,
                            _dec(cons.get("iso_panqueca_metros_total")),
                            _dec(cons.get("iso_panqueca_metros_margem")),
                            f"Sobrep. {fmt_num_br(mat.sobreposicao_iso_panqueca, 0)}%",
                        ),
                        "isolacao_panqueca",
                    )
                )

        if _item_no_escopo("isolacao_condutores") and (
            mat.isolacao_condutores
            or (
                orcamento.tipo_bobina != "multiespiras"
                and (cons.get("iso_transposicao") or {}).get("calculavel")
            )
        ):
            campos_ja_tratados.add("isolacao_condutores")
            if orcamento.tipo_bobina == "multiespiras":
                resultado_iso = getattr(base, "resultado_iso_espiras", {}) if base else {}
                if resultado_iso.get("calculavel") and mat.isolacao_condutores:
                    itens_quantificados.append(
                        _tag_item(
                            _montar_linha_fita_ou_manta(
                                "Isolação entre espiras",
                                mat.isolacao_condutores,
                                _dec(cons.get("iso_espiras_metros_total")),
                                _dec(cons.get("iso_espiras_metros_margem")),
                            ),
                            "isolacao_condutores",
                        )
                    )
            else:
                cons_iso = cons.get("iso_transposicao") or {}
                if cons_iso.get("calculavel"):
                    materiais_transp = cons_iso.get("materiais") or []
                    for mat_item in materiais_transp:
                        mat_obj = mat_item.get("material") or mat.isolacao_condutores
                        if mat_obj is None:
                            continue
                        lados_labels = mat_item.get("lados_labels") or []
                        if len(materiais_transp) > 1 and lados_labels:
                            rotulo_linha = f"Isolação da transposição ({' + '.join(lados_labels)})"
                        else:
                            rotulo_linha = "Isolação da transposição"
                        itens_quantificados.append(
                            _tag_item(
                                _montar_linha_transposicao(
                                    rotulo_linha,
                                    mat_obj,
                                    _dec(mat_item.get("metros_total")),
                                    _dec(mat_item.get("metros_total_margem")),
                                    mat_item.get("rolos_equivalentes"),
                                    mat_item.get("rolos_equivalentes_margem"),
                                    bool(mat_item.get("rolos_disponiveis")),
                                    comprimento_rolo_m=mat_item.get("comprimento_rolo_m"),
                                    detalhe=cons_iso.get("aviso") if cons_iso.get("parcial") else "",
                                ),
                                "isolacao_condutores",
                            )
                        )

        # 2c. Fita Condutiva
        if _item_no_escopo("fita_condutiva") and mat.fita_condutiva:
            campos_ja_tratados.add("fita_condutiva")
            if base and getattr(base, "resultado_fita_condutiva", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Fita Condutiva",
                            mat.fita_condutiva,
                            _dec(cons.get("fita_condutiva_metros_total")),
                            _dec(cons.get("fita_condutiva_metros_margem")),
                        ),
                        "fita_condutiva",
                    )
                )

        # 3. Fita Semicondutiva
        if _item_no_escopo("fita_semicondutiva") and mat.fita_semicondutiva:
            campos_ja_tratados.add("fita_semicondutiva")
            if base and getattr(base, "resultado_fita_semicondutiva", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Fita Semicondutiva",
                            mat.fita_semicondutiva,
                            _dec(cons.get("semicondutiva_metros_total")),
                            _dec(cons.get("semicondutiva_metros_margem")),
                            f"Sobrep. {fmt_num_br(mat.sobreposicao_semicondutiva, 0)}%",
                        ),
                        "fita_semicondutiva",
                    )
                )

        # 4. Cadarço / Fita de Fibra de Vidro ou Fita de Acabamento
        mat_vidro = (
            mat.cadarco_fibra_vidro
            if (_item_no_escopo("cadarco_fibra_vidro") and mat.cadarco_fibra_vidro)
            else (mat.fita_acabamento if (_item_no_escopo("fita_acabamento") and mat.fita_acabamento) else None)
        )
        campo_vidro = "cadarco_fibra_vidro" if (mat_vidro and mat_vidro == mat.cadarco_fibra_vidro) else "fita_acabamento"
        if mat_vidro:
            campos_ja_tratados.add(campo_vidro)
            if base and getattr(base, "resultado_fita_fibra_vidro", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Cadarço / Fita Fibra de Vidro" if campo_vidro == "cadarco_fibra_vidro" else "Fita de Acabamento",
                            mat_vidro,
                            _dec(cons.get("fibra_vidro_metros_total")),
                            _dec(cons.get("fibra_vidro_metros_margem")),
                            f"Cabeceiras • Sobrep. {fmt_num_br(mat.sobreposicao_fibra_vidro, 0)}%",
                        ),
                        campo_vidro,
                    )
                )

        # 5. Isolação Antiaderente (Teflon / Armalon)
        if _item_no_escopo("isolacao_antiaderente") and mat.isolacao_antiaderente:
            campos_ja_tratados.add("isolacao_antiaderente")
            if base and getattr(base, "resultado_armalon", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Isolação Antiaderente (Desmolde)",
                            mat.isolacao_antiaderente,
                            _dec(cons.get("armalon_metros_total")),
                            _dec(cons.get("armalon_metros_margem")),
                            rolos_calc_override=(
                                int(cons.get("armalon_rolos_total"))
                                if int(cons.get("armalon_rolos_total") or 0) > 0 else None
                            ),
                            rolos_rec_override=(
                                int(cons.get("armalon_rolos_margem"))
                                if int(cons.get("armalon_rolos_margem") or 0) > 0 else None
                            ),
                        ),
                        "isolacao_antiaderente",
                    )
                )

        # 5b. Armalon sem adesivo para protecao de forma na cura dos condutores.
        if _item_no_escopo("protecao_forma_sem_adesivo") and mat.protecao_forma_sem_adesivo:
            campos_ja_tratados.add("protecao_forma_sem_adesivo")
            if base and getattr(base, "resultado_protecao_forma_sem_adesivo", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Armalon sem adesivo (proteção de forma)",
                            mat.protecao_forma_sem_adesivo,
                            _dec(cons.get("protecao_forma_sem_adesivo_metros_total")),
                            _dec(cons.get("protecao_forma_sem_adesivo_metros_margem")),
                            rolos_calc_override=(int(cons.get("protecao_forma_sem_adesivo_rolos_total") or 0) or None),
                            rolos_rec_override=(int(cons.get("protecao_forma_sem_adesivo_rolos_margem") or 0) or None),
                        ),
                        "protecao_forma_sem_adesivo",
                    )
                )

        # 6. Tubo Termorretrátil
        if _item_no_escopo("termorretratil") and mat.termorretratil:
            campos_ja_tratados.add("termorretratil")
            if base and getattr(base, "resultado_termoretratil", {}).get("calculavel"):
                itens_quantificados.append(
                    _tag_item(
                        _montar_linha_fita_ou_manta(
                            "Tubo Termorretrátil",
                            mat.termorretratil,
                            _dec(cons.get("termoretratil_metros_total")),
                            _dec(cons.get("termoretratil_metros_margem")),
                        ),
                        "termorretratil",
                    )
                )

        def _adicionar_linhas_quimico(
            etapa: str,
            item_id: str,
            material_obj,
            kg_calc: Decimal,
            kg_rec: Decimal,
            resultado_tec: dict | None = None,
            verificar_revestimento: bool = False,
        ) -> None:
            res_dict = resultado_tec if isinstance(resultado_tec, dict) else {}
            motivo_bloqueio = ""
            if res_dict.get("provisorio") or res_dict.get("componentes_pendentes"):
                motivo_bloqueio = (
                    res_dict.get("motivo_tecnico")
                    or "Quantitativo provisório ou composição pendente — custo não fechado."
                )
            elif verificar_revestimento and isinstance(material_obj, ResinaVerniz):
                chk_rev = verificar_parametros_consumo_revestimento(material_obj)
                if not chk_rev.get("valido_para_compra"):
                    motivo_bloqueio = chk_rev.get("motivo") or "Parâmetros de compra/conversão do revestimento pendentes."

            linhas_q = _montar_linhas_sistema_quimico(etapa, material_obj, kg_calc, kg_rec)
            for linha_q in linhas_q:
                if linha_q.get("pendente_tecnico") or motivo_bloqueio:
                    itens_complementares.append(
                        _tag_item(
                            _converter_linha_em_pendente_tecnico(linha_q, motivo_bloqueio or linha_q.get("detalhe", "")),
                            item_id,
                        )
                    )
                else:
                    itens_quantificados.append(_tag_item(linha_q, item_id))

        # 7. Verniz Condutivo
        if _item_no_escopo("verniz_condutivo") and mat.verniz_condutivo:
            campos_ja_tratados.add("verniz_condutivo")
            res_verniz = getattr(base, "resultado_verniz_condutivo", {}) if base else {}
            if res_verniz.get("calculavel"):
                _adicionar_linhas_quimico(
                    "Verniz Condutivo",
                    "verniz_condutivo",
                    mat.verniz_condutivo,
                    _dec(cons.get("verniz_condutivo_kg_total")),
                    _dec(cons.get("verniz_condutivo_kg_margem")),
                    resultado_tec=res_verniz,
                    verificar_revestimento=True,
                )

        # 8. Consolidação de Condutores
        if _item_no_escopo("consolidacao_condutores") and mat.consolidacao_condutores:
            campos_ja_tratados.add("consolidacao_condutores")
            res_cons = getattr(base, "resultado_resina_consolidacao", {}) if base else {}
            if res_cons.get("calculavel"):
                _adicionar_linhas_quimico(
                    "Consolidação de Condutores",
                    "consolidacao_condutores",
                    mat.consolidacao_condutores,
                    _dec(cons.get("resina_consolidacao_kg_total")),
                    _dec(cons.get("resina_consolidacao_kg_margem")),
                    resultado_tec=res_cons,
                )

        # 9. Resina de Impregnação
        processo_impregnacao_ativo = str(
            ((calculos or {}).get("impregnacao") or {}).get("processo_efetivo") or ""
        )
        if processo_impregnacao_ativo == "resin_rich":
            # Resin Rich omite resina de impregnação separada sem apagar o registro salvo nem tocar consolidação
            campos_ja_tratados.add("resina_impregnacao")
        elif _item_no_escopo("resina_impregnacao") and mat.resina_impregnacao:
            res_cy = getattr(base, "resultado_resina_cy", {}) if base else {}
            if res_cy.get("calculavel") and not res_cy.get("omitido_por_processo"):
                campos_ja_tratados.add("resina_impregnacao")
                _adicionar_linhas_quimico(
                    "Resina de Impregnação",
                    "resina_impregnacao",
                    mat.resina_impregnacao,
                    _dec(cons.get("resina_cy_kg_total")),
                    _dec(cons.get("resina_cy_kg_margem")),
                    resultado_tec=res_cy,
                )
            elif not res_cy.get("quantidade_pendente"):
                campos_ja_tratados.add("resina_impregnacao")

        # 10. Resina / Tinta de Acabamento
        if _item_no_escopo("resina_acabamento") and mat.resina_acabamento:
            campos_ja_tratados.add("resina_acabamento")
            res_f = getattr(base, "resultado_resina_f", {}) if base else {}
            if res_f.get("calculavel"):
                _adicionar_linhas_quimico(
                    "Resina de acabamento",
                    "resina_acabamento",
                    mat.resina_acabamento,
                    _dec(cons.get("resina_f_kg_total")),
                    _dec(cons.get("resina_f_kg_margem")),
                    resultado_tec=res_f,
                )

        # Tinta de acabamento (calculo separado da resina de acabamento).
        if _item_no_escopo("tinta_acabamento") and mat.tinta_acabamento:
            campos_ja_tratados.add("tinta_acabamento")
            res_tinta = getattr(base, "resultado_tinta", {}) if base else {}
            if res_tinta.get("calculavel"):
                _adicionar_linhas_quimico(
                    "Tinta",
                    "tinta_acabamento",
                    mat.tinta_acabamento,
                    _dec(cons.get("tinta_kg_total")),
                    _dec(cons.get("tinta_kg_margem")),
                    resultado_tec=res_tinta,
                )

        # 11. Massa Condutiva
        if _item_no_escopo("massa_condutiva") and mat.massa_condutiva:
            campos_ja_tratados.add("massa_condutiva")
            res_massa = getattr(base, "resultado_massa_condutiva", {}) if base else {}
            if res_massa.get("calculavel"):
                _adicionar_linhas_quimico(
                    "Massa Condutiva",
                    "massa_condutiva",
                    mat.massa_condutiva,
                    _dec(cons.get("massa_condutiva_total_kg")),
                    _dec(cons.get("massa_condutiva_total_margem")),
                    resultado_tec=res_massa,
                )

        # 12. Vareta de Solda / Brasagem
        if _item_no_escopo("material_solda") and mat.material_solda:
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
                        _tag_item(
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
                            },
                            "material_solda",
                        )
                    )
                else:
                    itens_quantificados.append(
                        _tag_item(
                            _montar_linha_peso(
                                "Vareta de Solda / Brasagem",
                                inst_solda,
                                _dec(cons.get("silfoscoper_kg_total")),
                                _dec(cons.get("silfoscoper_kg_margem")),
                                f"{cons.get('silfoscoper_varetas_margem', 0)} varetas (c/ seg.)",
                            ),
                            "material_solda",
                        )
                    )

    # Demais materiais selecionados no orçamento (sem quantitativo geométrico automático)
    rotulo_iso_cond = (
        "Isolação entre espiras"
        if getattr(orcamento, "tipo_bobina", "") == "multiespiras"
        else "Isolação da transposição"
    )
    rotulos_campos = [
        ("isolacao_panqueca", "Isolação de Panqueca"),
        ("isolacao_condutores", rotulo_iso_cond),
        ("isolacao_entre_colunas", "Isolação entre colunas (Roebel)"),
        ("isolacao_principal", "Isolação Principal"),
        ("isolacao_antiaderente", "Armalon adesivado"),
        ("protecao_forma_sem_adesivo", "Armalon sem adesivo (proteção de forma)"),
        ("consolidacao_condutores", "Resina para consolidação"),
        ("resina_impregnacao", "Resina de Impregnação"),
        ("resina_acabamento", "Resina de acabamento"),
        ("tinta_acabamento", "Tinta"),
        ("massa_enchimento", "Massa de Enchimento"),
        ("massa_condutiva", "Massa Condutiva"),
        ("verniz_condutivo", "Verniz Condutivo"),
        ("fita_condutiva", "Fita Condutiva"),
        ("verniz_semicondutivo", "Verniz Semicondutivo"),
        ("fita_semicondutiva", "Fita Semicondutiva"),
        ("fita_sacrificio", "Fita de Sacrifício"),
        ("cadarco_fibra_vidro", "Cadarço de fibra de vidro / Fita de acabamento"),
        ("fita_acabamento", "Fita de Acabamento"),
        ("termorretratil", "Tubo Termorretrátil"),
        ("material_solda", "Vareta de Solda / Brasagem"),
        ("lamina_solda", "Lâmina Silfoscoper"),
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
        # Mesmo se o status do compilador não for "ok", Resin Rich não gera linha de resina de impregnação
        if str(((calculos or {}).get("impregnacao") or {}).get("processo_efetivo") or "") == "resin_rich":
            campos_ja_tratados.add("resina_impregnacao")
        elif getattr(orcamento, "processo_impregnacao", "") == "resin_rich":
            campos_ja_tratados.add("resina_impregnacao")

        itens_manuais = getattr(mat, "itens_manuais", None) or {}
        coef_seg = _dec(getattr(mat, "coeficiente_seguranca_bobinas", None), "1")
        if coef_seg < Decimal("1"):
            coef_seg = Decimal("1")

        for campo, rotulo in rotulos_campos:
            if campo in campos_ja_tratados:
                continue
            if not _item_no_escopo(campo):
                continue
            obj_mat = getattr(mat, campo, None)
            if not obj_mat:
                continue
            inst = getattr(obj_mat, "instancia_especifica", obj_mat)
            preco, un_simbolo = _obter_preco_e_unidade(inst)
            sem_preco = preco is None

            # Verifica se há quantidade manual informada para o item extensível
            manual_cfg = itens_manuais.get(campo) if isinstance(itens_manuais, dict) else None
            qtd_manual = _dec((manual_cfg or {}).get("quantidade") if isinstance(manual_cfg, dict) else manual_cfg, "0")
            obs_manual = ((manual_cfg or {}).get("observacao") or "").strip() if isinstance(manual_cfg, dict) else ""

            if qtd_manual > 0:
                qtd_rec = qtd_manual * coef_seg
                un_lbl = un_simbolo or "un"
                sub_c = (qtd_manual * preco) if not sem_preco else None
                sub_r = (qtd_rec * preco) if not sem_preco else None
                itens_quantificados.append(
                    _tag_item(
                        {
                            "etapa": rotulo,
                            "codigo": getattr(inst, "codigo_material", "") or "—",
                            "ncm": getattr(inst, "ncm", "") or "",
                            "nome": getattr(inst, "nome", str(inst)),
                            "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
                            "detalhe": obs_manual or "Quantitativo manual",
                            "qtd_calc_fmt": f"{fmt_num_br(qtd_manual, 2)} {un_lbl}",
                            "qtd_rec_fmt": f"{fmt_num_br(qtd_rec, 2)} {un_lbl}",
                            "preco_unitario": preco,
                            "unidade_preco": un_simbolo,
                            "preco_unitario_fmt": f"{fmt_moeda_br(preco)} / {un_simbolo}" if (not sem_preco and un_simbolo) else (fmt_moeda_br(preco) if not sem_preco else "—"),
                            "subtotal_calc": sub_c,
                            "subtotal_rec": sub_r,
                            "subtotal_calc_fmt": fmt_moeda_br(sub_c),
                            "subtotal_rec_fmt": fmt_moeda_br(sub_r),
                            "sem_preco": sem_preco,
                            "contabilizado": sub_r is not None,
                        },
                        campo,
                    )
                )
            else:
                itens_complementares.append(
                    _tag_item(
                        {
                            "etapa": rotulo,
                            "codigo": getattr(inst, "codigo_material", "") or "—",
                            "ncm": getattr(inst, "ncm", "") or "",
                            "nome": getattr(inst, "nome", str(inst)),
                            "fornecedor": getattr(getattr(inst, "fornecedor", None), "nome", "") or "—",
                            "detalhe": obs_manual or "Quantitativo sob medição / projeto",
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
                        },
                        campo,
                    )
                )

    # Ferramentas automáticas da Etapa 1 (Fita crepe em todos os tipos; Escova rotativa exclusiva de Roebel em unidades)
    insumos_corte = (calculos or {}).get("insumos_corte_condutores") or {}
    is_multiespira_ins = bool((calculos or {}).get("is_multiespira"))
    if isinstance(insumos_corte, dict):
        fita_crepe = insumos_corte.get("fita_crepe")
        if _item_no_escopo("fita_crepe") and isinstance(fita_crepe, dict):
            if fita_crepe.get("calculavel") and fita_crepe.get("quantidade") is not None:
                qtd_rolos = int(fita_crepe["quantidade"])
                if qtd_rolos > 0:
                    qtd_pecas_fita = int(fita_crepe.get("quantidade_pecas") or 0)
                    base_plur = "bobinas" if fita_crepe.get("base_tipo") == "bobinas" else "barras"
                    cap_fita = int(fita_crepe.get("capacidade") or 0)
                    qtd_fmt = f"{qtd_rolos} {'rolo' if qtd_rolos == 1 else 'rolos'}"
                    itens_complementares.append(_tag_item({
                        "etapa": "Etapa 1 — ferramenta",
                        "codigo": "—", "ncm": "", "nome": "Fita crepe", "fornecedor": "—",
                        "detalhe": f"Lote consolidado: {qtd_pecas_fita} {base_plur} ({cap_fita} {base_plur}/rolo, sem margem adicional).",
                        "qtd_calc_fmt": qtd_fmt, "qtd_rec_fmt": qtd_fmt,
                        "preco_unitario": None, "unidade_preco": "rolo", "preco_unitario_fmt": "—",
                        "subtotal_calc": None, "subtotal_rec": None,
                        "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                        "sem_preco": True, "contabilizado": False,
                    }, "fita_crepe"))
            elif fita_crepe.get("motivo_indisponivel"):
                itens_complementares.append(_tag_item({
                    "etapa": "Etapa 1 — ferramenta",
                    "codigo": "—", "ncm": "", "nome": "Fita crepe", "fornecedor": "—",
                    "detalhe": str(fita_crepe["motivo_indisponivel"]),
                    "qtd_calc_fmt": "—", "qtd_rec_fmt": "Indisponível",
                    "preco_unitario": None, "unidade_preco": "rolo", "preco_unitario_fmt": "—",
                    "subtotal_calc": None, "subtotal_rec": None,
                    "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                    "sem_preco": True, "contabilizado": False,
                }, "fita_crepe"))

        escova_rot = insumos_corte.get("escova_rotativa")
        if not is_multiespira_ins and _item_no_escopo("escova_rotativa") and isinstance(escova_rot, dict):
            if escova_rot.get("calculavel") and escova_rot.get("quantidade") is not None:
                qtd_un = int(escova_rot["quantidade"])
                if qtd_un > 0:
                    total_cond = int(escova_rot.get("total_condutores") or 0)
                    cap_esc = int(escova_rot.get("capacidade") or 300)
                    un_por_par = int(escova_rot.get("unidades_por_par") or 2)
                    pares = int(escova_rot.get("pares") if escova_rot.get("pares") is not None else (qtd_un // un_por_par))
                    qtd_fmt = f"{qtd_un} un."
                    itens_complementares.append(_tag_item({
                        "etapa": "Etapa 1 — ferramenta",
                        "codigo": "—", "ncm": "", "nome": "Escova rotativa", "fornecedor": "—",
                        "detalhe": (
                            f"Lote consolidado: {total_cond} condutores físicos "
                            f"({pares} {'par' if pares == 1 else 'pares'} × {un_por_par} un./par; "
                            f"{cap_esc} condutores/par, sem margem adicional)."
                        ),
                        "qtd_calc_fmt": qtd_fmt, "qtd_rec_fmt": qtd_fmt,
                        "preco_unitario": None, "unidade_preco": "un.", "preco_unitario_fmt": "—",
                        "subtotal_calc": None, "subtotal_rec": None,
                        "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                        "sem_preco": True, "contabilizado": False,
                    }, "escova_rotativa"))
            elif escova_rot.get("motivo_indisponivel"):
                itens_complementares.append(_tag_item({
                    "etapa": "Etapa 1 — ferramenta",
                    "codigo": "—", "ncm": "", "nome": "Escova rotativa", "fornecedor": "—",
                    "detalhe": str(escova_rot["motivo_indisponivel"]),
                    "qtd_calc_fmt": "—", "qtd_rec_fmt": "Indisponível",
                    "preco_unitario": None, "unidade_preco": "un.", "preco_unitario_fmt": "—",
                    "subtotal_calc": None, "subtotal_rec": None,
                    "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                    "sem_preco": True, "contabilizado": False,
                }, "escova_rotativa"))

    # Ferramentas ficam no resumo operacional e nao entram na soma de materiais.
    if mat:
        from maquinas.prontuario.fabricacao import calcular_fixacoes_cura_condutores_roebel

        ferramentas = getattr(mat, "ferramentas_fabricacao", None) or {}
        qtd_pecas = int((calculos or {}).get("quantidade_barras_considerada") or getattr(orcamento, "quantidade_barras", 0) or 0)
        is_multiespira_ferr = bool((calculos or {}).get("is_multiespira"))
        multiplicador_lixa = 2 if is_multiespira_ferr else 1
        automaticas: list[tuple[str, str, int, str, int, str]] = [
            (
                "ferr_etiquetas",
                "Etiquetas",
                qtd_pecas,
                "etiquetas_qtd_manual",
                3,
                f"Automático: {qtd_pecas}; quantidade manual substitui o automático quando preenchida.",
            ),
            (
                "ferr_acab_condutores",
                "Lixas (acabamento dos condutores)",
                qtd_pecas * multiplicador_lixa,
                "acab_cond_lixas_qtd_manual",
                5,
                f"Automático: {qtd_pecas * multiplicador_lixa}; quantidade manual substitui o automático quando preenchida.",
            ),
        ]
        if not is_multiespira_ferr:
            fix_roebel = calcular_fixacoes_cura_condutores_roebel(qtd_pecas)
            automaticas.extend([
                (
                    "ferr_cura_condutores",
                    'Barra roscada 1"',
                    fix_roebel["barra_roscada_1"],
                    "cura_cond_barra_roscada_qtd",
                    4,
                    (
                        f'Automático: {fix_roebel["barra_roscada_1"]} un. '
                        f'({fix_roebel["lotes"]} lote(s) de {fix_roebel["tamanho_lote"]} barras); '
                        'quantidade manual substitui o automático quando preenchida.'
                    ),
                ),
                (
                    "ferr_cura_condutores",
                    'Porca 1"',
                    fix_roebel["porca_1"],
                    "cura_cond_porca_qtd",
                    4,
                    (
                        f'Automático: {fix_roebel["porca_1"]} un. '
                        f'({fix_roebel["lotes"]} lote(s) de {fix_roebel["tamanho_lote"]} barras); '
                        'quantidade manual substitui o automático quando preenchida.'
                    ),
                ),
            ])
        for item_id, rotulo, qtd_auto, campo_manual, etapa, detalhe_auto in automaticas:
            if not _item_no_escopo(item_id):
                continue
            qtd = ferramentas.get(campo_manual)
            qtd = int(qtd) if qtd not in (None, "") else qtd_auto
            itens_complementares.append(_tag_item({
                "etapa": f"Etapa {etapa} — ferramenta",
                "codigo": "—", "ncm": "", "nome": rotulo, "fornecedor": "—",
                "detalhe": detalhe_auto,
                "qtd_calc_fmt": f"{qtd} un.", "qtd_rec_fmt": f"{qtd} un.",
                "preco_unitario": None, "unidade_preco": "un.", "preco_unitario_fmt": "—",
                "subtotal_calc": None, "subtotal_rec": None,
                "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                "sem_preco": True, "contabilizado": False,
            }, item_id))

        campos_cura_cond_manuais = [("cura_cond_pote_plastico_qtd", "Pote plástico", 4)]
        if is_multiespira_ferr:
            campos_cura_cond_manuais.extend([
                ("cura_cond_barra_roscada_qtd", "Barra roscada", 4),
                ("cura_cond_porca_qtd", "Porca", 4),
            ])
        campos_cura_cond_manuais.append(("cura_cond_formas_qtd", "Formas", 4))

        for item_id, campos in {
            "ferr_cura_condutores": campos_cura_cond_manuais,
            "ferr_acab_condutores": [("acab_cond_gabarito_qtd", "Gabarito pós-cura de condutores", 5)],
            "ferr_conf_cura_cond": [("conf_cura_cond_gabarito_qtd", "Gabarito de conferência pós-cura de condutores", 6)],
            "ferr_conf_cura_iso": [("conf_cura_iso_gabarito_qtd", "Gabarito de conferência pós-cura de isolação", 11)],
            "ferr_acab_iso_lixa": [("acab_iso_lixa_qtd", "Lixa de acabamento pós-cura da isolação", 12)],
        }.items():
            if not _item_no_escopo(item_id):
                continue
            for campo, rotulo, etapa in campos:
                qtd = ferramentas.get(campo)
                if qtd in (None, "", 0, "0"):
                    continue
                itens_complementares.append(_tag_item({
                    "etapa": f"Etapa {etapa} — ferramenta", "codigo": "—", "ncm": "",
                    "nome": rotulo, "fornecedor": "—", "detalhe": "Quantidade manual; referência operacional, sem preço cadastrado.",
                    "qtd_calc_fmt": f"{qtd} un.", "qtd_rec_fmt": f"{qtd} un.",
                    "preco_unitario": None, "unidade_preco": "un.", "preco_unitario_fmt": "—",
                    "subtotal_calc": None, "subtotal_rec": None,
                    "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                    "sem_preco": True, "contabilizado": False,
                }, item_id))

        if _item_no_escopo("ferr_fixacoes_cura_iso"):
            for fixacao in ferramentas.get("fixacoes_cura_isolacao", []):
                tipo = "Barra roscada" if fixacao.get("tipo") == "barra_roscada" else "Porca"
                comprimento = fixacao.get("comprimento_mm")
                dimensao = f"{fixacao.get('tamanho')}" + (f" × {fmt_num_br(_dec(comprimento))} mm" if comprimento else "")
                qtd = int(fixacao.get("quantidade") or 0)
                if qtd <= 0:
                    continue
                itens_complementares.append(_tag_item({
                    "etapa": "Etapa 10 — fixação da cura da isolação", "codigo": "—", "ncm": "",
                    "nome": tipo, "fornecedor": "—", "detalhe": dimensao,
                    "qtd_calc_fmt": f"{qtd} un.", "qtd_rec_fmt": f"{qtd} un.",
                    "preco_unitario": None, "unidade_preco": "un.", "preco_unitario_fmt": "—",
                    "subtotal_calc": None, "subtotal_rec": None,
                    "subtotal_calc_fmt": "—", "subtotal_rec_fmt": "—",
                    "sem_preco": True, "contabilizado": False,
                }, "ferr_fixacoes_cura_iso"))

    total_calc = sum(
        (item["subtotal_calc"] for item in itens_quantificados if item["subtotal_calc"] is not None),
        Decimal("0"),
    )
    total_rec = sum(
        (item["subtotal_rec"] for item in itens_quantificados if item["subtotal_rec"] is not None),
        Decimal("0"),
    )

    # Agrupamento por setor com subtotais
    setores_resumo: list[dict] = []
    todos_itens = itens_quantificados + itens_complementares
    for setor_def in SETORES_CATALOGO:
        sid = setor_def["id"]
        itens_q_setor = [i for i in itens_quantificados if i.get("setor_id") == sid]
        itens_c_setor = [i for i in itens_complementares if i.get("setor_id") == sid]
        if not itens_q_setor and not itens_c_setor:
            continue
        sub_c = sum((i["subtotal_calc"] for i in itens_q_setor if i["subtotal_calc"] is not None), Decimal("0"))
        sub_r = sum((i["subtotal_rec"] for i in itens_q_setor if i["subtotal_rec"] is not None), Decimal("0"))
        setores_resumo.append(
            {
                "id": sid,
                "nome": setor_def["nome"],
                "itens_quantificados": itens_q_setor,
                "itens_complementares": itens_c_setor,
                "subtotal_calc": sub_c,
                "subtotal_rec": sub_r,
                "subtotal_calc_fmt": fmt_moeda_br(sub_c) if itens_q_setor else "—",
                "subtotal_rec_fmt": fmt_moeda_br(sub_r) if itens_q_setor else "—",
            }
        )

    qtd_barras = int(
        (calculos or {}).get("quantidade_barras_considerada")
        or getattr(orcamento, "quantidade_barras", 0)
        or 0
    )
    custo_por_barra = (total_rec / Decimal(qtd_barras)) if qtd_barras > 0 and total_rec > 0 else None

    qtd_sem_preco = sum(1 for i in todos_itens if i["sem_preco"])
    qtd_precificados = sum(1 for i in todos_itens if not i["sem_preco"])
    qtd_pendentes_tecnicos = sum(1 for i in todos_itens if i.get("pendente_tecnico"))

    return {
        "itens_quantificados": itens_quantificados,
        "itens_complementares": itens_complementares,
        "setores_resumo": setores_resumo,
        "escopo_modular": escopo["modular"],
        "escopo_setores": escopo["setores"],
        "escopo_itens": escopo["itens"],
        "total_itens": len(todos_itens),
        "qtd_precificados": qtd_precificados,
        "qtd_sem_preco": qtd_sem_preco,
        "qtd_pendentes_tecnicos": qtd_pendentes_tecnicos,
        "subtotal_parcial": qtd_pendentes_tecnicos > 0,
        "tem_sem_preco": qtd_sem_preco > 0,
        "total_calculado": total_calc,
        "total_calculado_fmt": fmt_moeda_br(total_calc) if itens_quantificados else "—",
        "total_recomendado": total_rec,
        "total_recomendado_fmt": fmt_moeda_br(total_rec) if itens_quantificados else "—",
        "custo_por_barra_fmt": fmt_moeda_br(custo_por_barra) if custo_por_barra is not None else "—",
        "quantidade_barras": qtd_barras,
    }
