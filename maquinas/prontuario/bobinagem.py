from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import models

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosPerifericos,
    DadosGeometricosMaquina,
    Maquina,
    MateriaisBobinagemRoebel,
)
from calculos.calculos.compilador import CompiladorCalculos
from calculos.calculos.isolacao_transposicao import (
    formatar_metros_transposicao,
    formatar_rolos_transposicao,
    rotulo_rolo_exibicao,
)
from calculos.calculos.visualizacao_bobinagem import anexar_enchimento_ranhura

from .comuns import _fmt_num, _is_positive, _obter_ou_criar_bobinagem


def _aplicar_overrides_bobinagem(mat_bob: MateriaisBobinagemRoebel, overrides: dict[str, Any]) -> None:
    for campo, valor in overrides.items():
        if not hasattr(mat_bob, campo):
            continue
        try:
            model_field = MateriaisBobinagemRoebel._meta.get_field(campo)
        except Exception:
            continue
        if isinstance(model_field, models.ForeignKey):
            if valor in ("", None):
                setattr(mat_bob, f"{campo}_id", None)
                setattr(mat_bob, campo, None)
            else:
                try:
                    pk_int = int(valor)
                    rel_obj = model_field.related_model.objects.filter(pk=pk_int).first()
                    setattr(mat_bob, campo, rel_obj)
                except (TypeError, ValueError):
                    pass
        elif isinstance(model_field, models.DecimalField):
            if valor not in ("", None):
                try:
                    setattr(mat_bob, campo, Decimal(str(valor).replace(",", ".")))
                except Exception:
                    pass
        elif isinstance(model_field, models.IntegerField):
            if valor not in ("", None):
                try:
                    setattr(mat_bob, campo, int(valor))
                except (TypeError, ValueError):
                    pass


def _extrair_metricas_lado(
    mat_bob: MateriaisBobinagemRoebel,
    lado_obj: Any,
    cons: dict[str, Any],
    usar_lado_especifico: bool,
    is_multiespira: bool,
    qtd_barras: int,
) -> dict[str, dict[str, Any]]:
    unidade_peca = "bobina" if is_multiespira else "barra"
    campos: dict[str, dict[str, Any]] = {}

    def _res(attr_name: str) -> dict[str, Any]:
        if lado_obj is None:
            return {}
        return getattr(lado_obj, attr_name, None) or {}

    # 1) Condutor
    if mat_bob.condutor_id:
        if usar_lado_especifico and lado_obj is not None:
            cobre_unit = getattr(lado_obj, "peso_cobre_barra_kg", None)
            cobre_total = getattr(lado_obj, "peso_cobre_total_kg", None)
            cobre_margem = getattr(lado_obj, "peso_cobre_total_margem_kg", None)
        else:
            cobre_unit = (
                getattr(lado_obj, "peso_cobre_bobina_kg", None)
                if is_multiespira
                else getattr(lado_obj, "peso_cobre_barra_kg", None)
            )
            cobre_total = cons.get("peso_cobre_total_kg")
            cobre_margem = cons.get("peso_cobre_total_margem_kg")
            if not _is_positive(cobre_unit) and _is_positive(cobre_total) and qtd_barras > 0:
                cobre_unit = float(cobre_total) / qtd_barras

        metricas = []
        if _is_positive(cobre_unit):
            metricas.append({"label": f"Cobre / {unidade_peca}", "valor": f"{_fmt_num(cobre_unit)} kg"})
        if _is_positive(cobre_total):
            metricas.append({"label": "Cobre total", "valor": f"{_fmt_num(cobre_total)} kg"})
        if _is_positive(cobre_margem):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(cobre_margem)} kg"})

        campos["condutor"] = {
            "calculavel": bool(metricas),
            "metricas": metricas,
            "aviso": None if metricas else "Preencha nº de barras/bobinas, condutores e croqui para calcular o cobre.",
        }

    # Helper para fitas / isolações lineares
    def _add_linear(campo_nome: str, res_attr: str, cons_m: str, cons_m_mar: str, cons_rolos: str | None = None):
        if not getattr(mat_bob, f"{campo_nome}_id", None):
            return
        if usar_lado_especifico:
            r = _res(res_attr)
            m_tot = r.get("metros_total")
            m_mar = r.get("metros_total_margem")
            rolos = r.get("rolos_total_margem") if cons_rolos else None
        else:
            m_tot = cons.get(cons_m)
            m_mar = cons.get(cons_m_mar)
            rolos = cons.get(cons_rolos) if cons_rolos else None
        metricas = []
        if _is_positive(m_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(m_tot)} m"})
        if _is_positive(m_mar):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(m_mar)} m"})
        if _is_positive(rolos):
            metricas.append({"label": "Rolos", "valor": f"{int(rolos)} un."})
        campos[campo_nome] = {"calculavel": bool(metricas), "metricas": metricas}

    for campo, chave in (
        ("isolacao_principal", "iso_principal"),
        ("isolacao_principal_cabeceira", "iso_principal_cabeceira"),
    ):
        r_iso = _res(f"resultado_{chave}")
        if not r_iso:
            continue
        if usar_lado_especifico:
            m_tot = r_iso.get("metros_total")
            m_mar = r_iso.get("metros_total_margem")
            rolos = r_iso.get("rolos_total_margem")
            calc_ok = bool(r_iso.get("calculavel"))
        else:
            m_tot = cons.get(f"{chave}_metros_total")
            m_mar = cons.get(f"{chave}_metros_margem")
            rolos = cons.get(f"{chave}_rolos_total")
            calc_ok = bool(_is_positive(m_tot) or _is_positive(m_mar))
        metricas_iso = []
        proc_lbl = r_iso.get("processo_impregnacao_label")
        if proc_lbl:
            metricas_iso.append({"label": "Processo", "valor": str(proc_lbl)})
        comp_lbl = r_iso.get("compactacao_texto")
        if comp_lbl:
            metricas_iso.append({"label": "Compactação", "valor": str(comp_lbl)})
        if calc_ok:
            if r_iso.get("n_camadas"):
                metricas_iso.append({"label": "Camadas", "valor": f"{int(r_iso['n_camadas'])}"})
            if _is_positive(r_iso.get("espessura_final_estimada_mm")):
                metricas_iso.append({
                    "label": "Parede final est.",
                    "valor": f"{_fmt_num(r_iso['espessura_final_estimada_mm'])} mm",
                })
            if _is_positive(m_tot):
                metricas_iso.append({"label": "Total", "valor": f"{_fmt_num(m_tot)} m"})
            if _is_positive(m_mar):
                metricas_iso.append({"label": "Com margem", "valor": f"{_fmt_num(m_mar)} m"})
            if _is_positive(rolos):
                metricas_iso.append({"label": "Rolos", "valor": f"{int(rolos)} un."})
        aviso_iso = None
        if not calc_ok:
            aviso_iso = r_iso.get("motivo_indisponivel") or "Isolação principal sem quantitativo confirmado."
        elif r_iso.get("provisorio"):
            aviso_iso = r_iso.get("aviso_provisorio") or "Prévia provisória (defina processo e classificação da fita)."
        campos[campo] = {
            "calculavel": calc_ok,
            "confirmado": bool(r_iso.get("confirmado")),
            "provisorio": bool(r_iso.get("provisorio")),
            "metricas": metricas_iso,
            "aviso": aviso_iso,
        }
    if is_multiespira:
        _add_linear("isolacao_panqueca", "resultado_iso_panqueca", "iso_panqueca_metros_total", "iso_panqueca_metros_margem", "iso_panqueca_rolos_total")
        _add_linear("isolacao_condutores", "resultado_iso_espiras", "iso_espiras_metros_total", "iso_espiras_metros_margem", "iso_espiras_rolos_total")
    elif mat_bob.isolacao_condutores_id:
        if usar_lado_especifico:
            r_transp = _res("resultado_iso_transposicao")
            calculavel_t = bool(r_transp.get("calculavel"))
            m_tot_t = r_transp.get("metros_total")
            m_mar_t = r_transp.get("metros_total_margem")
            rolos_eq_t = r_transp.get("rolos_equivalentes")
            rolos_eq_m_t = r_transp.get("rolos_equivalentes_margem")
            rolos_disp_t = bool(r_transp.get("rolos_disponiveis"))
            aviso_t = r_transp.get("aviso") or (r_transp.get("motivo_indisponivel") if not calculavel_t else None)
            materiais_t = []
        else:
            cons_iso = cons.get("iso_transposicao") or {}
            calculavel_t = bool(cons_iso.get("calculavel"))
            m_tot_t = cons_iso.get("metros_total")
            m_mar_t = cons_iso.get("metros_total_margem")
            rolos_eq_t = cons_iso.get("rolos_equivalentes")
            rolos_eq_m_t = cons_iso.get("rolos_equivalentes_margem")
            rolos_disp_t = bool(cons_iso.get("rolos_disponiveis"))
            aviso_t = cons_iso.get("aviso") or (cons_iso.get("motivo_indisponivel") if not calculavel_t else None)
            materiais_t = cons_iso.get("materiais") or []

        metricas_t = []
        if calculavel_t:
            metricas_t.append({"label": "Metros necessários", "valor": f"{formatar_metros_transposicao(m_tot_t)} m"})
            if m_mar_t is not None and m_mar_t != m_tot_t:
                metricas_t.append({"label": "Com margem", "valor": f"{formatar_metros_transposicao(m_mar_t)} m"})
            if len(materiais_t) > 1:
                for mat_item in materiais_t:
                    nome_m = mat_item.get("material_nome") or "Material"
                    if mat_item.get("rolos_disponiveis") and mat_item.get("rolos_equivalentes_margem") is not None:
                        req_m = mat_item["rolos_equivalentes_margem"]
                        metricas_t.append({
                            "label": f"Rolos eq. ({nome_m})",
                            "valor": f"{formatar_rolos_transposicao(req_m)} {rotulo_rolo_exibicao(req_m)}",
                        })
            elif rolos_disp_t and rolos_eq_m_t is not None:
                if rolos_eq_t is not None and rolos_eq_t != rolos_eq_m_t:
                    metricas_t.append({
                        "label": "Rolos equivalentes",
                        "valor": f"{formatar_rolos_transposicao(rolos_eq_t)} {rotulo_rolo_exibicao(rolos_eq_t)}",
                    })
                    metricas_t.append({
                        "label": "Rolos eq. (c/ margem)",
                        "valor": f"{formatar_rolos_transposicao(rolos_eq_m_t)} {rotulo_rolo_exibicao(rolos_eq_m_t)}",
                    })
                else:
                    metricas_t.append({
                        "label": "Rolos equivalentes",
                        "valor": f"{formatar_rolos_transposicao(rolos_eq_m_t)} {rotulo_rolo_exibicao(rolos_eq_m_t)}",
                    })

        campos["isolacao_condutores"] = {
            "calculavel": calculavel_t,
            "metricas": metricas_t,
            "aviso": aviso_t,
        }
    if not is_multiespira and mat_bob.isolacao_entre_colunas_id:
        if usar_lado_especifico:
            r_col = _res("resultado_iso_entre_colunas")
            calculavel_c = bool(r_col.get("calculavel"))
            m_tot_c = r_col.get("metros_total")
            m_mar_c = r_col.get("metros_total_margem")
            comps_c = r_col.get("comprimentos_de_corte")
            comps_m_c = r_col.get("comprimentos_de_corte_margem")
            aviso_c = r_col.get("aviso") or (r_col.get("motivo_indisponivel") if not calculavel_c else None)
            materiais_c = []
        else:
            cons_col = cons.get("iso_entre_colunas") or {}
            calculavel_c = bool(cons_col.get("calculavel"))
            m_tot_c = cons_col.get("metros_total")
            m_mar_c = cons_col.get("metros_total_margem")
            comps_c = cons_col.get("comprimentos_de_corte")
            comps_m_c = cons_col.get("comprimentos_de_corte_margem")
            aviso_c = cons_col.get("aviso") or (cons_col.get("motivo_indisponivel") if not calculavel_c else None)
            materiais_c = cons_col.get("materiais") or []

        metricas_c = []
        if calculavel_c:
            metricas_c.append({"label": "Metros necessários", "valor": f"{formatar_metros_transposicao(m_tot_c)} m"})
            if m_mar_c is not None and m_mar_c != m_tot_c:
                metricas_c.append({"label": "Com margem", "valor": f"{formatar_metros_transposicao(m_mar_c)} m"})
            if len(materiais_c) > 1:
                for mat_item in materiais_c:
                    nome_m = mat_item.get("material_nome") or "Material"
                    if mat_item.get("calculavel"):
                        metricas_c.append({
                            "label": nome_m,
                            "valor": f"{formatar_metros_transposicao(mat_item.get('metros_total_margem'))} m",
                        })
                    else:
                        metricas_c.append({"label": nome_m, "valor": "Indisponível"})
            elif comps_m_c is not None:
                if comps_c is not None and comps_c != comps_m_c:
                    metricas_c.append({"label": "Comprimentos de corte", "valor": f"{int(comps_m_c)} (calc.: {int(comps_c)})"})
                else:
                    metricas_c.append({"label": "Comprimentos de corte", "valor": f"{int(comps_m_c)}"})

        campos["isolacao_entre_colunas"] = {
            "calculavel": calculavel_c,
            "metricas": metricas_c,
            "aviso": aviso_c,
        }
    _add_linear("fita_condutiva", "resultado_fita_condutiva", "fita_condutiva_metros_total", "fita_condutiva_metros_margem", "fita_condutiva_rolos_total")
    _add_linear("fita_semicondutiva", "resultado_fita_semicondutiva", "semicondutiva_metros_total", "semicondutiva_metros_margem", "semicondutiva_rolos_total")
    _add_linear("isolacao_antiaderente", "resultado_armalon", "armalon_metros_total", "armalon_metros_margem", "armalon_rolos_margem")
    armalon_campo = campos.get("isolacao_antiaderente")
    if armalon_campo is not None:
        armalon_resultado = _res("resultado_armalon") if usar_lado_especifico else {}
        rendimento = (
            armalon_resultado.get("pecas_por_rolo")
            if usar_lado_especifico else cons.get("armalon_pecas_por_rolo")
        )
        if _is_positive(rendimento):
            unidade_rolo = "bobinas/rolo" if is_multiespira else "barras/rolo"
            armalon_campo["metricas"].append({
                "label": "Rendimento",
                "valor": f"{int(rendimento)} {unidade_rolo}",
            })
    _add_linear("termorretratil", "resultado_termoretratil", "termorretratil_metros_total", "termorretratil_metros_margem", None)

    if mat_bob.cadarco_fibra_vidro_id or mat_bob.fita_acabamento_id:
        alvo = "cadarco_fibra_vidro" if mat_bob.cadarco_fibra_vidro_id else "fita_acabamento"
        _add_linear(alvo, "resultado_fita_fibra_vidro", "fibra_vidro_metros_total", "fibra_vidro_metros_margem", "fibra_vidro_rolos_total")

    # Resina para consolidação dos condutores
    if mat_bob.consolidacao_condutores_id:
        if usar_lado_especifico:
            r = _res("resultado_resina_consolidacao")
            kg_tot = r.get("kg_total")
            kg_mar = r.get("kg_total_margem")
            emb = r.get("embalagens_margem")
        else:
            kg_tot = cons.get("resina_consolidacao_kg_total")
            kg_mar = cons.get("resina_consolidacao_kg_margem")
            emb = cons.get("resina_consolidacao_embalagens_margem")
        metricas = []
        if _is_positive(kg_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
        if _is_positive(kg_mar):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(kg_mar)} kg"})
        if _is_positive(emb):
            metricas.append({"label": "Embalagens", "valor": f"{int(emb)} un."})
        campos["consolidacao_condutores"] = {"calculavel": bool(metricas), "metricas": metricas}

    # Resinas / Vernizes / Massas
    for campo_nome, res_attr, key_tot_r, key_mar_r, cons_tot, cons_mar in (
        ("verniz_condutivo", "resultado_verniz_condutivo", "kg_total", "kg_total_margem", "verniz_condutivo_kg_total", "verniz_condutivo_kg_margem"),
        ("resina_impregnacao", "resultado_resina_cy", "kg_total", "kg_total_margem", "resina_cy_kg_total", "resina_cy_kg_margem"),
        ("resina_acabamento", "resultado_resina_f", "kg_total", "kg_total_margem", "resina_f_kg_total", "resina_f_kg_margem"),
        ("massa_condutiva", "resultado_massa_condutiva", "total_kg", "total_kg_margem", "massa_condutiva_total_kg", "massa_condutiva_total_margem"),
    ):
        if getattr(mat_bob, f"{campo_nome}_id", None):
            if usar_lado_especifico:
                r = _res(res_attr)
                kg_tot = r.get(key_tot_r)
                kg_mar = r.get(key_mar_r)
            else:
                kg_tot = cons.get(cons_tot)
                kg_mar = cons.get(cons_mar)
            metricas = []
            if _is_positive(kg_tot):
                metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
            if _is_positive(kg_mar):
                metricas.append({"label": "Com margem", "valor": f"{_fmt_num(kg_mar)} kg"})
            campos[campo_nome] = {"calculavel": bool(metricas), "metricas": metricas}

    # Solda / Brasagem
    if mat_bob.material_solda_id:
        if usar_lado_especifico:
            r = _res("resultado_silfoscoper")
            kg_tot = r.get("kg_total")
            var_mar = r.get("varetas_total_margem")
            var_tot = r.get("varetas_total")
        else:
            kg_tot = cons.get("silfoscoper_kg_total")
            var_mar = cons.get("silfoscoper_varetas_margem")
            var_tot = cons.get("silfoscoper_varetas_total")
        metricas = []
        if _is_positive(kg_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
        if _is_positive(var_mar):
            metricas.append({"label": "Varetas (c/ margem)", "valor": f"{int(var_mar)} un."})
        elif _is_positive(var_tot):
            metricas.append({"label": "Varetas", "valor": f"{int(var_tot)} un."})
        campos["material_solda"] = {"calculavel": bool(metricas), "metricas": metricas}

    return campos


def calcular_bobinagem_dinamico(
    maquina: Maquina,
    overrides: dict[str, Any] | None = None,
    posicao: str | None = None,
) -> dict[str, Any]:
    """
    Executa CompiladorCalculos com eventuais overrides em memória (sem persistir)
    e retorna os resultados dependentes mapeados por campo de MateriaisBobinagemRoebel:
    - posicao == 'topo': usa somente os resultados de 'topo' do compilador.
    - posicao == 'fundo': usa somente os resultados de 'fundo' do compilador.
    - posicao == 'compartilhada' (barras iguais) ou 'unica' (multiespiras): usa o resultado consolidado.
    """
    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    geom, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
    bob, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)

    eh_multiespiras = estator.tipo_bobina == "multiespiras"
    if posicao is None:
        if eh_multiespiras:
            posicao = "unica"
        elif estator.barras_topo_fundo_iguais:
            posicao = "compartilhada"
        else:
            posicao = "topo"

    if posicao == "compartilhada":
        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        if overrides:
            _aplicar_overrides_bobinagem(mat_topo, overrides)
            _aplicar_overrides_bobinagem(mat_fundo, overrides)
            for pos, materiais in (("topo", mat_topo), ("fundo", mat_fundo)):
                chave = f"sobressalente_barras_{pos}"
                if chave in overrides:
                    _aplicar_overrides_bobinagem(materiais, {"sobressalente_barras": overrides[chave]})
        mat_ref = mat_topo
        maquina._materiais_bobinagem_overrides = {"topo": mat_topo, "fundo": mat_fundo}
        maquina.dados_bobinagem_roebel = mat_topo
    else:
        mat_ref = _obter_ou_criar_bobinagem(maquina, posicao)
        if overrides:
            _aplicar_overrides_bobinagem(mat_ref, overrides)
        maquina._materiais_bobinagem_overrides = {posicao: mat_ref}
        maquina.dados_bobinagem_roebel = mat_ref

    maquina.dados_estator = estator
    maquina.dados_geometricos = geom
    maquina.dados_bobina = bob

    try:
        comp = CompiladorCalculos(maquina=maquina)
        calculos = comp.executar() or {}
    except Exception as exc:
        return {"ok": False, "erro": str(exc), "posicao": posicao, "campos": {}}
    finally:
        if hasattr(maquina, "_materiais_bobinagem_overrides"):
            delattr(maquina, "_materiais_bobinagem_overrides")

    status_calc = calculos.get("status")
    fundo = calculos.get("fundo")
    topo = calculos.get("topo")
    cons = calculos.get("consolidado") or {}
    is_multiespira = bool(calculos.get("is_multiespira"))
    qtd_barras = int(calculos.get("quantidade_barras_considerada") or 0)

    usar_lado_especifico = (not is_multiespira) and posicao in ("topo", "fundo")
    if usar_lado_especifico:
        lado_obj = topo if posicao == "topo" else fundo
    else:
        lado_obj = fundo or topo

    campos: dict[str, dict[str, Any]] = {}
    if status_calc == "ok" and lado_obj is not None:
        campos = _extrair_metricas_lado(
            mat_bob=mat_ref,
            lado_obj=lado_obj,
            cons=cons,
            usar_lado_especifico=usar_lado_especifico,
            is_multiespira=is_multiespira,
            qtd_barras=qtd_barras,
        )

    visualizacao = calculos.get("visualizacao")
    perifericos = DadosPerifericos.objects.filter(maquina=maquina).first()
    visualizacao = anexar_enchimento_ranhura(visualizacao, geom, perifericos)

    return {
        "ok": status_calc == "ok",
        "erro": calculos.get("mensagem") if status_calc != "ok" else None,
        "posicao": posicao,
        "escopo": posicao if usar_lado_especifico else "consolidado",
        "tipo": calculos.get("tipo") or "",
        "quantidade_barras": qtd_barras,
        "rotulo_unidade": "bobinas" if is_multiespira else "barras",
        "campos": campos,
        "visualizacao": visualizacao,
    }
