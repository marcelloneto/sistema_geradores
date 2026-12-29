from decimal import Decimal

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views import View

from cadastros.models import Maquina
from calculos.calculos.compilador import CompiladorCalculos
from calculos.calculos.isolacao_transposicao import (
    formatar_rolos_transposicao,
    rotulo_rolo_exibicao,
)


class ListagemMateriaisMaquinaApiView(View):
    """
    Compila os cálculos de engenharia da máquina e retorna em JSON somente os materiais
    escolhidos com quantidade calculada/recomendada maior que zero.
    """

    @staticmethod
    def _to_float(val) -> float:
        if val is None or val == "":
            return 0.0
        try:
            return float(val)
        except (TypeError, ValueError):
            return 0.0

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        calculos = CompiladorCalculos(maquina=maquina).executar()

        calculos_url = reverse("maquinas:ir_calculos", args=[maquina.id])

        if not calculos or calculos.get("status") != "ok":
            return JsonResponse({
                "status": calculos.get("status") if calculos else "incompleto",
                "mensagem": (
                    calculos.get("mensagem")
                    if calculos and calculos.get("mensagem")
                    else "Dados insuficientes para calcular a listagem de materiais. Verifique Estator, Geométricos, Construtivos e Bobinagem."
                ),
                "maquina_serie": maquina.numero_serie,
                "calculos_url": calculos_url,
                "itens": [],
            })

        fundo = calculos.get("fundo")
        topo = calculos.get("topo")
        base = fundo or topo
        cons = calculos.get("consolidado") or {}
        is_multiespira = bool(calculos.get("is_multiespira"))
        mat = getattr(maquina, "dados_bobinagem_roebel", None)
        coef_seg = self._to_float(getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.00")))

        itens = []

        def adicionar_item(
            categoria: str,
            aplicacao: str,
            material,
            qtd_calc,
            qtd_rec,
            unidade: str,
            complemento: str = "",
            componentes: list | None = None,
            casas: int = 2,
        ):
            calc_val = self._to_float(qtd_calc)
            rec_val = self._to_float(qtd_rec)
            if material is None or (calc_val <= 0 and rec_val <= 0):
                return

            comps_filtrados = []
            for comp in componentes or []:
                c_calc = self._to_float(comp.get("kg_total"))
                c_rec = self._to_float(comp.get("kg_total_margem"))
                if c_calc > 0 or c_rec > 0:
                    comps_filtrados.append({
                        "papel": comp.get("papel") or "",
                        "codigo": comp.get("codigo_material") or "",
                        "nome": comp.get("nome") or "",
                        "proporcao": self._to_float(comp.get("proporcao")),
                        "qtd_calculada": round(c_calc, 2),
                        "qtd_recomendada": round(c_rec, 2),
                        "unidade": "kg",
                    })

            itens.append({
                "categoria": categoria,
                "aplicacao": aplicacao,
                "codigo": getattr(material, "codigo_material", "") or "",
                "material_nome": getattr(material, "nome", str(material)),
                "qtd_calculada": round(calc_val, casas),
                "qtd_recomendada": round(rec_val, casas),
                "unidade": unidade,
                "complemento": complemento,
                "componentes": comps_filtrados,
            })

        def _soma_campo_lados(attr_res: str, chave: str) -> float:
            total = 0.0
            for lado in (fundo, topo):
                if lado is not None:
                    res = getattr(lado, attr_res, None) or {}
                    total += self._to_float(res.get(chave))
            return total

        # 1. CONDUTORES (Cobre)
        cond_fundo = getattr(fundo, "condutor", None) if fundo else None
        cond_topo = getattr(topo, "condutor", None) if topo else None
        if (
            not is_multiespira
            and cond_fundo is not None
            and cond_topo is not None
            and getattr(cond_fundo, "pk", None) != getattr(cond_topo, "pk", None)
        ):
            adicionar_item(
                "Condutores",
                "Condutor — Barra de Fundo",
                cond_fundo,
                getattr(fundo, "peso_cobre_total_kg", 0),
                getattr(fundo, "peso_cobre_total_margem_kg", 0),
                "kg",
                f"{getattr(fundo, 'n_barras', 0)} barras",
            )
            adicionar_item(
                "Condutores",
                "Condutor — Barra de Topo",
                cond_topo,
                getattr(topo, "peso_cobre_total_kg", 0),
                getattr(topo, "peso_cobre_total_margem_kg", 0),
                "kg",
                f"{getattr(topo, 'n_barras', 0)} barras",
            )
        else:
            cond_ref = cond_fundo or cond_topo
            rotulo_qtd = "bobinas" if is_multiespira else "barras"
            adicionar_item(
                "Condutores",
                "Condutor da Bobina" if is_multiespira else "Condutor das Barras",
                cond_ref,
                cons.get("peso_cobre_total_kg"),
                cons.get("peso_cobre_total_margem_kg"),
                "kg",
                f"{calculos.get('quantidade_barras_considerada', 0)} {rotulo_qtd}",
            )

        # 2. ISOLAMENTO E FITAS
        if base:
            res_espiras = getattr(base, "resultado_iso_espiras", None) or {}
            if res_espiras.get("calculavel"):
                rolos = int(cons.get("iso_espiras_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Isolação Entre Espiras / Panqueca",
                    res_espiras.get("material"),
                    cons.get("iso_espiras_metros_total"),
                    cons.get("iso_espiras_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            if not is_multiespira:
                cons_iso = cons.get("iso_transposicao") or {}
                if cons_iso.get("calculavel"):
                    for mat_item in cons_iso.get("materiais") or []:
                        rolos_m = mat_item.get("rolos_equivalentes_margem")
                        if mat_item.get("rolos_disponiveis") and rolos_m is not None:
                            comp_txt = f"{formatar_rolos_transposicao(rolos_m)} {rotulo_rolo_exibicao(rolos_m)} eq."
                        else:
                            comp_txt = mat_item.get("aviso") or "Comprimento do rolo não cadastrado"
                        adicionar_item(
                            "Isolamento & Fitas",
                            "Isolação da transposição",
                            mat_item.get("material"),
                            mat_item.get("metros_total"),
                            mat_item.get("metros_total_margem"),
                            "m",
                            comp_txt,
                            casas=3,
                        )

                cons_col = cons.get("iso_entre_colunas") or {}
                if cons_col.get("calculavel"):
                    for mat_item in cons_col.get("materiais") or []:
                        if not mat_item.get("calculavel"):
                            continue
                        comps_m = int(mat_item.get("comprimentos_de_corte_margem") or 0)
                        comp_col_txt = f"{comps_m} compr. de corte" if comps_m > 0 else ""
                        adicionar_item(
                            "Isolamento & Fitas",
                            "Isolação entre colunas",
                            mat_item.get("material"),
                            mat_item.get("metros_total"),
                            mat_item.get("metros_total_margem"),
                            "m",
                            comp_col_txt,
                            casas=3,
                        )

            for chave in ("iso_principal", "iso_principal_cabeceira"):
                por_lado = [
                    (rotulo, getattr(lado, f"resultado_{chave}", None) or {})
                    for rotulo, lado in (("Barra de Fundo", fundo), ("Barra de Topo", topo))
                ]
                validos = [(rotulo, res) for rotulo, res in por_lado if res.get("calculavel")]
                if not validos:
                    continue

                mesmo_insumo = len({
                    (res["material"].pk, res.get("trecho_isolacao"), res.get("provisorio"))
                    for _, res in validos
                }) == 1
                linhas = validos[:1] if mesmo_insumo else validos
                for rotulo, res in linhas:
                    usar_total = mesmo_insumo
                    trecho = res.get("trecho_isolacao")
                    aplicacao = f"Isolação principal — {trecho}" if trecho else "Isolação principal"
                    if not is_multiespira and (not usar_total or len(validos) == 1):
                        aplicacao = f"{aplicacao} — {rotulo}"
                    if res.get("provisorio"):
                        aplicacao = f"{aplicacao} (quantitativo provisório)"
                    rolos = int((cons.get(f"{chave}_rolos_total") if usar_total else res.get("rolos_total_margem")) or 0)
                    adicionar_item(
                        "Isolamento & Fitas",
                        aplicacao,
                        res.get("material"),
                        cons.get(f"{chave}_metros_total") if usar_total else res.get("metros_total"),
                        cons.get(f"{chave}_metros_margem") if usar_total else res.get("metros_total_margem"),
                        "m",
                        f"{rolos} rolo(s)" if rolos > 0 else "",
                    )

            res_fita_cond = getattr(base, "resultado_fita_condutiva", None) or {}
            if res_fita_cond.get("calculavel"):
                rolos = int(cons.get("fita_condutiva_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita Condutiva (Parte Reta)",
                    res_fita_cond.get("material"),
                    cons.get("fita_condutiva_metros_total"),
                    cons.get("fita_condutiva_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_semi = getattr(base, "resultado_fita_semicondutiva", None) or {}
            if res_semi.get("calculavel"):
                rolos = int(cons.get("semicondutiva_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita Semicondutiva",
                    res_semi.get("material"),
                    cons.get("semicondutiva_metros_total"),
                    cons.get("semicondutiva_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_fibra = getattr(base, "resultado_fita_fibra_vidro", None) or {}
            if res_fibra.get("calculavel"):
                rolos = int(cons.get("fibra_vidro_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita / Cadarço Fibra de Vidro",
                    res_fibra.get("material"),
                    cons.get("fibra_vidro_metros_total"),
                    cons.get("fibra_vidro_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_armalon = getattr(base, "resultado_armalon", None) or {}
            if res_armalon.get("calculavel"):
                rolos = int(cons.get("armalon_rolos_margem") or 0)
                rendimento = int(cons.get("armalon_pecas_por_rolo") or 0)
                unidade_rendimento = "bobinas/rolo" if is_multiespira else "barras/rolo"
                complemento_armalon = f"{rolos} rolo(s)" if rolos > 0 else ""
                if rendimento > 0:
                    complemento_armalon = f"{complemento_armalon}; Rendimento: {rendimento} {unidade_rendimento}".strip("; ")
                adicionar_item(
                    "Isolamento & Fitas",
                    "Isolação Antiaderente (Armalon)",
                    res_armalon.get("material"),
                    cons.get("armalon_metros_total"),
                    cons.get("armalon_metros_margem"),
                    "m",
                    complemento_armalon,
                )

            res_termo = getattr(base, "resultado_termoretratil", None) or {}
            if res_termo.get("calculavel"):
                rolos = int(_soma_campo_lados("resultado_termoretratil", "rolos_total_margem"))
                adicionar_item(
                    "Isolamento & Fitas",
                    "Tubo Termorretrátil",
                    res_termo.get("material"),
                    cons.get("termoretratil_metros_total"),
                    cons.get("termoretratil_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            # 3. RESINAS, VERNIZES, MASSAS E SOLDA
            res_verniz = getattr(base, "resultado_verniz_condutivo", None) or {}
            if res_verniz.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Verniz Condutivo",
                    res_verniz.get("material"),
                    cons.get("verniz_condutivo_kg_total"),
                    cons.get("verniz_condutivo_kg_margem"),
                    "kg",
                )

            resina_consolidacao = getattr(base, "resultado_resina_consolidacao", None) or {}
            if resina_consolidacao.get("calculavel"):
                embs = int(cons.get("resina_consolidacao_embalagens_margem") or 0)
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Resina para consolida\u00e7\u00e3o",
                    resina_consolidacao.get("material"),
                    cons.get("resina_consolidacao_kg_total"),
                    cons.get("resina_consolidacao_kg_margem"),
                    "kg",
                    f"{embs} emb." if embs > 0 else "",
                    cons.get("resina_consolidacao_componentes"),
                )

            res_cy = getattr(base, "resultado_resina_cy", None) or {}
            if res_cy.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Resina de Impregnação (CY)",
                    res_cy.get("material"),
                    cons.get("resina_cy_kg_total"),
                    cons.get("resina_cy_kg_margem"),
                    "kg",
                    "",
                    cons.get("resina_cy_componentes"),
                )

            res_f = getattr(base, "resultado_resina_f", None) or {}
            if res_f.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Resina / Tinta de Acabamento (F)",
                    res_f.get("material"),
                    cons.get("resina_f_kg_total"),
                    cons.get("resina_f_kg_margem"),
                    "kg",
                    "",
                    cons.get("resina_f_componentes"),
                )

            res_massa = getattr(base, "resultado_massa_condutiva", None) or {}
            if res_massa.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Massa Condutiva (A/B)",
                    res_massa.get("material"),
                    cons.get("massa_condutiva_total_kg"),
                    cons.get("massa_condutiva_total_margem"),
                    "kg",
                    "",
                    cons.get("massa_condutiva_componentes"),
                )

            res_solda = getattr(base, "resultado_silfoscoper", None) or {}
            if res_solda.get("calculavel"):
                v_calc = int(cons.get("silfoscoper_varetas_total") or 0)
                v_rec = int(cons.get("silfoscoper_varetas_margem") or 0)
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Vareta de Solda / Brasagem",
                    res_solda.get("material"),
                    cons.get("silfoscoper_kg_total"),
                    cons.get("silfoscoper_kg_margem"),
                    "kg",
                    f"{v_rec} un. (calc.: {v_calc} un.)" if (v_rec > 0 or v_calc > 0) else "",
                )

        return JsonResponse({
            "status": "ok",
            "maquina_serie": maquina.numero_serie,
            "tipo": calculos.get("tipo") or "",
            "quantidade_barras": int(calculos.get("quantidade_barras_considerada") or 0),
            "rotulo_unidade": "bobinas" if is_multiespira else "barras",
            "coeficiente_seguranca": round(coef_seg, 2),
            "calculos_url": calculos_url,
            "total_itens": len(itens),
            "itens": itens,
        })
