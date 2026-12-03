from decimal import Decimal
import math
from calculos.calculos.roebel_ondulada import BarraRoebelOndulada
from calculos.calculos.bobina_multiespira import BobinaMultiespira
from calculos.services.parametros_service import obter_parametro_calculo


class CompiladorCalculos:
    """
    Motor unificado de compilação de cálculos de engenharia.
    Aceita tanto um `Orcamento` quanto uma `Maquina` (cadastrada via `operacao`/`maquinas`),
    além de `overrides` opcionais de materiais ou parâmetros (usados nos filtros interativos).
    """

    def __init__(self, orcamento=None, maquina=None, overrides: dict | None = None):
        if not orcamento and not maquina:
            raise ValueError("Informe `orcamento` ou `maquina` para o CompiladorCalculos.")

        self.orcamento = orcamento
        self.maquina = maquina
        self.overrides = overrides or {}
        self.fonte = "orcamento" if orcamento is not None else "maquina"

    def executar(self) -> dict | None:
        if self.fonte == "orcamento":
            tipo_bobina = self.orcamento.tipo_bobina
            tipo_bobinado = self.orcamento.tipo_bobinado
        else:
            estator = getattr(self.maquina, "dados_estator", None)
            tipo_bobina = getattr(estator, "tipo_bobina", "") if estator else ""
            tipo_bobinado = getattr(estator, "tipo_bobinado", "") if estator else ""

        if tipo_bobina == "barra_roebel":
            rotulo = (
                "Barra Roebel Imbricada"
                if tipo_bobinado == "imbricado"
                else "Barra Roebel Ondulada"
            )
            return self._compilar_roebel_ondulada(rotulo_tipo=rotulo)

        if tipo_bobina == "multiespiras":
            rotulo_map = {
                "imbricado": "Bobina Multiespira (Imbricado)",
                "ondulado": "Bobina Multiespira (Ondulado)",
                "cavalete": "Bobina Multiespira (Cavalete)",
            }
            return self._compilar_multiespira(rotulo_tipo=rotulo_map.get(tipo_bobinado, "Bobina Multiespira"))

        return {
            "status": "incompleto",
            "mensagem": "Tipo de bobina não definido no cadastro da máquina/orçamento.",
        }

    # ==========================================================================
    # EXTRAÇÃO NORMALIZADA (ORÇAMENTO vs. MÁQUINA)
    # ==========================================================================
    def _extrair_contexto_roebel(self) -> dict | None:
        ov = self.overrides

        if self.fonte == "orcamento":
            roebel = getattr(self.orcamento, "dados_roebel", None)
            mat = getattr(self.orcamento, "materiais_roebel", None)
            if not roebel or not mat:
                return None

            qtd_base = int(self.orcamento.quantidade_barras or 0)
            sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
            qtd_total = qtd_base + sobressalente

            cond_fundo = ov.get("condutor_fundo") or roebel.fundo_condutor
            cond_topo = ov.get("condutor_topo") or roebel.topo_condutor

            if cond_fundo and cond_topo:
                qtd_fundo = qtd_total // 2
                qtd_topo = qtd_total - qtd_fundo
            elif cond_fundo:
                qtd_fundo, qtd_topo = qtd_total, 0
            else:
                qtd_fundo, qtd_topo = 0, qtd_total

            return {
                "qtd_total": qtd_total,
                "qtd_fundo": qtd_fundo,
                "qtd_topo": qtd_topo,
                "n_cond_fundo": roebel.fundo_num_condutores or 0,
                "n_cond_topo": roebel.topo_num_condutores or 0,
                "cond_fundo": cond_fundo,
                "cond_topo": cond_topo,
                "croqui_fundo": {
                    "A": roebel.fundo_a, "B": roebel.fundo_b,
                    "C": roebel.fundo_c, "D": roebel.fundo_d, "L": roebel.fundo_l,
                },
                "croqui_topo": {
                    "A": roebel.topo_a, "B": roebel.topo_b,
                    "C": roebel.topo_c, "D": roebel.topo_d, "L": roebel.topo_l,
                },
                "ranhura": {
                    "ranhura_a": roebel.ranhura_a, "ranhura_b": roebel.ranhura_b,
                    "ranhura_c": roebel.ranhura_c, "ranhura_d": roebel.ranhura_d,
                },
                "folga_ranhura_mm": ov.get("folga_ranhura_mm") if "folga_ranhura_mm" in ov else (roebel.folga_ranhura or Decimal("0")),
                "materiais": mat,
                "eletrica": {},
            }

        # --- FONTE: MÁQUINA REGISTRADA ---
        estator = getattr(self.maquina, "dados_estator", None)
        geom = getattr(self.maquina, "dados_geometricos", None)
        bobina = getattr(self.maquina, "dados_bobina", None)
        mat = getattr(self.maquina, "dados_bobinagem_roebel", None)

        if not estator or not geom or not mat:
            return None

        sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
        # Na máquina, `numero_bobinas` costuma representar os pares/bobinas (2 barras por bobina) ou barras diretas
        if estator.numero_barras_fundo or estator.numero_barras_topo:
            qtd_fundo = int(estator.numero_barras_fundo or 0) + (sobressalente // 2)
            qtd_topo = int(estator.numero_barras_topo or 0) + (sobressalente - (sobressalente // 2))
            qtd_total = qtd_fundo + qtd_topo
        else:
            n_bobinas = int(estator.numero_bobinas or 0)
            qtd_total = (n_bobinas * 2) + sobressalente
            qtd_fundo = qtd_total // 2
            qtd_topo = qtd_total - qtd_fundo

        cond_fundo = ov.get("condutor_fundo") or mat.condutor
        cond_topo = ov.get("condutor_topo") or getattr(mat, "condutor_topo", None) or cond_fundo

        # Fallback para cotas legadas (croqui_j, croqui_k, croqui_l, croqui_ponta) caso fundo_a..l estejam vazios
        croqui_fundo = {
            "A": getattr(bobina, "fundo_a", None) or getattr(bobina, "croqui_j", 0),
            "B": getattr(bobina, "fundo_b", None) or getattr(bobina, "croqui_l", 0),
            "C": getattr(bobina, "fundo_c", None) or getattr(bobina, "croqui_ponta", 0),
            "D": getattr(bobina, "fundo_d", None) or getattr(bobina, "croqui_ponta", 0),
            "L": getattr(bobina, "fundo_l", None) or getattr(bobina, "croqui_k", 0),
        }
        croqui_topo = {
            "A": getattr(bobina, "topo_a", None) or croqui_fundo["A"],
            "B": getattr(bobina, "topo_b", None) or croqui_fundo["B"],
            "C": getattr(bobina, "topo_c", None) or croqui_fundo["C"],
            "D": getattr(bobina, "topo_d", None) or croqui_fundo["D"],
            "L": getattr(bobina, "topo_l", None) or croqui_fundo["L"],
        }

        return {
            "qtd_total": qtd_total,
            "qtd_fundo": qtd_fundo,
            "qtd_topo": qtd_topo,
            "n_cond_fundo": estator.condutores_barra_fundo or estator.numero_condutores_por_espira or 0,
            "n_cond_topo": estator.condutores_barra_topo or estator.numero_condutores_por_espira or 0,
            "cond_fundo": cond_fundo,
            "cond_topo": cond_topo,
            "croqui_fundo": croqui_fundo,
            "croqui_topo": croqui_topo,
            "ranhura": {
                "ranhura_a": geom.ranhura_a,
                "ranhura_b": geom.ranhura_b,
                "ranhura_c": geom.ranhura_c,
                "ranhura_d": geom.ranhura_d,
            },
            "folga_ranhura_mm": ov.get("folga_ranhura_mm") if "folga_ranhura_mm" in ov else (geom.folga_ranhura or Decimal("0")),
            "materiais": mat,
            "eletrica": {
                "tensao_v": self.maquina.tensao_v,
                "corrente_a": self.maquina.corrente_a,
                "numero_paralelos": estator.numero_paralelos or 1,
            },
        }

    def _montar_parametros_roebel(self, ctx: dict) -> dict:
        mat = ctx["materiais"]
        ov = self.overrides

        coef_padrao = obter_parametro_calculo("coeficiente_seguranca_padrao", Decimal("1.00"))
        coef = Decimal(str(ov.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", None) or coef_padrao))
        margem_pct = max(Decimal("0"), (coef - Decimal("1")) * Decimal("100"))

        return {
            "folga_ranhura_mm": ctx["folga_ranhura_mm"],
            "margem_seguranca_pct": margem_pct,
            "sobreposicao_iso_principal_pct": ov.get("sobreposicao_iso_principal_pct") or getattr(mat, "sobreposicao_iso_principal", obter_parametro_calculo("sobreposicao_iso_principal_pct", Decimal("50"))),
            "sobreposicao_semicondutiva_pct": ov.get("sobreposicao_semicondutiva_pct") or getattr(mat, "sobreposicao_semicondutiva", obter_parametro_calculo("sobreposicao_semicondutiva_roebel_pct", Decimal("50"))),
            "comprimento_semicondutiva_cabeceira_mm": ov.get("comprimento_semicondutiva_cabeceira_mm") or getattr(mat, "comprimento_semicondutiva_cabeceira_mm", obter_parametro_calculo("comprimento_semicondutiva_cabeceira_mm", Decimal("200"))),
            "sobreposicao_fibra_vidro_pct": ov.get("sobreposicao_fibra_vidro_pct") or getattr(mat, "sobreposicao_fibra_vidro", obter_parametro_calculo("sobreposicao_fibra_vidro_pct", Decimal("30"))),
        }

    def _instanciar_lado(self, ctx: dict, lado: str) -> BarraRoebelOndulada | None:
        qtd = ctx[f"qtd_{lado}"]
        condutor = ctx[f"cond_{lado}"]
        if not condutor or qtd <= 0:
            return None

        mat = ctx["materiais"]
        ov = self.overrides

        return BarraRoebelOndulada(
            dados_estator={
                "numero_barras": qtd,
                "numero_condutores_barra": ctx[f"n_cond_{lado}"],
            },
            dados_geometricos=ctx["ranhura"],
            dados_croqui=ctx[f"croqui_{lado}"],
            condutor=condutor,
            iso_condutores=ov.get("iso_condutores") if "iso_condutores" in ov else getattr(mat, "isolacao_condutores", None),
            iso_principal=ov.get("iso_principal") if "iso_principal" in ov else getattr(mat, "isolacao_principal", None),
            consolidacao_condutores=getattr(mat, "consolidacao_condutores", None),
            fita_semicondutiva=ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None),
            fita_fibra_vidro=ov.get("fita_fibra_vidro") if "fita_fibra_vidro" in ov else (getattr(mat, "cadarco_fibra_vidro", None) or getattr(mat, "fita_acabamento", None)),
            armalon_adesivado=getattr(mat, "isolacao_antiaderente", None),
            termoretratil=getattr(mat, "termorretratil", None),
            verniz_condutivo=ov.get("verniz_condutivo") if "verniz_condutivo" in ov else getattr(mat, "verniz_condutivo", None),
            resina_cy=getattr(mat, "resina_impregnacao", None),
            resina_f=getattr(mat, "resina_acabamento", None),
            silfoscoper=getattr(mat, "material_solda", None),
            massa_condutiva=getattr(mat, "massa_condutiva", None),
            parametros=self._montar_parametros_roebel(ctx),
        )

    def _calcular_indicadores_eletricos(self, ctx: dict, lado_ref: BarraRoebelOndulada | None) -> dict:
        """Calcula Densidade de Corrente (A/mm²) e Campo Elétrico (kV/mm) quando dados da máquina existem."""
        el = ctx.get("eletrica") or {}
        tensao_v = Decimal(str(el.get("tensao_v") or 0))
        corrente_a = Decimal(str(el.get("corrente_a") or 0))
        n_paralelos = int(el.get("numero_paralelos") or 1)

        densidade = Decimal("0")
        campo_eletrico = Decimal("0")

        if lado_ref and lado_ref.area_total_cobre_barra_mm2 > 0 and corrente_a > 0 and n_paralelos > 0:
            densidade = corrente_a / (Decimal(n_paralelos) * lado_ref.area_total_cobre_barra_mm2)

        if lado_ref and lado_ref.parede_isolacao_mm > 0 and tensao_v > 0:
            campo_eletrico = (tensao_v / Decimal(str(1000 * math.sqrt(3)))) / lado_ref.parede_isolacao_mm

        return {
            "densidade_corrente_a_mm2": densidade,
            "campo_eletrico_kv_mm": campo_eletrico,
        }

    def _compilar_roebel_ondulada(self, rotulo_tipo: str = "Barra Roebel Ondulada") -> dict:
        ctx = self._extrair_contexto_roebel()
        if not ctx:
            return {"status": "incompleto", "mensagem": "Dados geométricos ou materiais não preenchidos."}

        res_fundo = self._instanciar_lado(ctx, "fundo")
        res_topo = self._instanciar_lado(ctx, "topo")

        pendencias = []
        if res_fundo:
            for p in res_fundo.pendencias:
                pendencias.append({**p, "lado": "Barra de Fundo"})
        if res_topo:
            for p in res_topo.pendencias:
                pendencias.append({**p, "lado": "Barra de Topo"})

        if not res_fundo and not res_topo:
            pendencias.append({
                "lado": "Geral",
                "item": "Condutores",
                "motivo": "Nenhum condutor selecionado para Barra de Fundo ou Barra de Topo.",
                "tipo": "erro",
            })

        lado_ref = res_fundo or res_topo
        eletrica = self._calcular_indicadores_eletricos(ctx, lado_ref)

        barras_iguais = True
        if res_fundo and res_topo:
            barras_iguais = (
                getattr(res_fundo.condutor, "id", None) == getattr(res_topo.condutor, "id", None)
                and res_fundo.n_condutores == res_topo.n_condutores
                and res_fundo.comprimento_total_cobre_mm == res_topo.comprimento_total_cobre_mm
                and res_fundo.comprimento_isolado_mm == res_topo.comprimento_isolado_mm
                and res_fundo.largura_feixe_mm == res_topo.largura_feixe_mm
                and res_fundo.altura_feixe_reta_mm == res_topo.altura_feixe_reta_mm
            )

        return {
            "status": "ok",
            "tipo": rotulo_tipo,
            "quantidade_barras_considerada": ctx["qtd_total"],
            "barras_iguais": barras_iguais,
            "fundo": res_fundo,
            "topo": res_topo,
            "eletrica": eletrica,
            "consolidado": self._consolidar_fundo_topo(res_fundo, res_topo),
            "pendencias": pendencias,
            "tem_pendencias": len(pendencias) > 0,
        }

    @staticmethod
    def _consolidar_fundo_topo(fundo: BarraRoebelOndulada | None, topo: BarraRoebelOndulada | None) -> dict:
        lados = [x for x in (fundo, topo) if x is not None]
        if not lados:
            return {}

        def soma_attr(attr_path: str) -> Decimal:
            total = Decimal("0")
            for lado in lados:
                obj = lado
                for part in attr_path.split("."):
                    obj = obj.get(part) if isinstance(obj, dict) else getattr(obj, part, None)
                    if obj is None:
                        break
                if obj is not None:
                    total += Decimal(str(obj))
            return total

        def soma_componentes(attr_resultado: str) -> list[dict]:
            agrupado = {}
            for lado in lados:
                res = getattr(lado, attr_resultado, {}) or {}
                for comp in res.get("componentes", []):
                    chave = (comp.get("papel"), comp.get("codigo_material"), comp.get("nome"))
                    if chave not in agrupado:
                        agrupado[chave] = {
                            "papel": comp.get("papel"),
                            "codigo_material": comp.get("codigo_material"),
                            "nome": comp.get("nome"),
                            "proporcao": comp.get("proporcao"),
                            "kg_total": Decimal("0"),
                            "kg_total_margem": Decimal("0"),
                        }
                    agrupado[chave]["kg_total"] += Decimal(str(comp.get("kg_total", 0)))
                    agrupado[chave]["kg_total_margem"] += Decimal(str(comp.get("kg_total_margem", 0)))
            return list(agrupado.values())

        def ceil_div(num: Decimal, den: Decimal) -> int:
            if den <= 0 or num <= 0:
                return 0
            return int((num / den).to_integral_value(rounding="ROUND_CEILING"))

        base = lados[0]
        emb_kg = Decimal(str(base.resultado_iso_3004.get("embalagem_kg", 0) or 0))
        iso3004_kg = soma_attr("resultado_iso_3004.kg_total")
        iso3004_kg_margem = soma_attr("resultado_iso_3004.kg_total_margem")

        return {
            "peso_cobre_total_kg": soma_attr("peso_cobre_total_kg"),
            "peso_cobre_total_margem_kg": soma_attr("peso_cobre_total_margem_kg"),
            "iso_principal_metros_total": soma_attr("resultado_iso_principal.metros_total"),
            "iso_principal_metros_margem": soma_attr("resultado_iso_principal.metros_total_margem"),
            "iso_principal_rolos_total": int(soma_attr("resultado_iso_principal.rolos_total_margem")),
            "semicondutiva_metros_total": soma_attr("resultado_fita_semicondutiva.metros_total"),
            "semicondutiva_metros_margem": soma_attr("resultado_fita_semicondutiva.metros_total_margem"),
            "semicondutiva_rolos_total": int(soma_attr("resultado_fita_semicondutiva.rolos_total_margem")),
            "fibra_vidro_metros_total": soma_attr("resultado_fita_fibra_vidro.metros_total"),
            "fibra_vidro_metros_margem": soma_attr("resultado_fita_fibra_vidro.metros_total_margem"),
            "fibra_vidro_rolos_total": int(soma_attr("resultado_fita_fibra_vidro.rolos_total_margem")),
            "armalon_metros_total": soma_attr("resultado_armalon.metros_total"),
            "armalon_metros_margem": soma_attr("resultado_armalon.metros_total_margem"),
            "termoretratil_metros_total": soma_attr("resultado_termoretratil.metros_total"),
            "termoretratil_metros_margem": soma_attr("resultado_termoretratil.metros_total_margem"),
            "verniz_condutivo_kg_total": soma_attr("resultado_verniz_condutivo.kg_total"),
            "verniz_condutivo_kg_margem": soma_attr("resultado_verniz_condutivo.kg_total_margem"),
            "iso_3004_kg_total": iso3004_kg,
            "iso_3004_kg_margem": iso3004_kg_margem,
            "iso_3004_embalagens_total": ceil_div(iso3004_kg, emb_kg),
            "iso_3004_embalagens_margem": ceil_div(iso3004_kg_margem, emb_kg),
            "iso_3004_componentes": soma_componentes("resultado_iso_3004"),
            "resina_cy_kg_total": soma_attr("resultado_resina_cy.kg_total"),
            "resina_cy_kg_margem": soma_attr("resultado_resina_cy.kg_total_margem"),
            "resina_cy_componentes": soma_componentes("resultado_resina_cy"),
            "resina_f_kg_total": soma_attr("resultado_resina_f.kg_total"),
            "resina_f_kg_margem": soma_attr("resultado_resina_f.kg_total_margem"),
            "resina_f_componentes": soma_componentes("resultado_resina_f"),
            "massa_condutiva_comp_a_kg": soma_attr("resultado_massa_condutiva.comp_a_kg_total"),
            "massa_condutiva_comp_b_kg": soma_attr("resultado_massa_condutiva.comp_b_kg_total"),
            "massa_condutiva_total_kg": soma_attr("resultado_massa_condutiva.total_kg"),
            "massa_condutiva_total_margem": soma_attr("resultado_massa_condutiva.total_kg_margem"),
            "massa_condutiva_componentes": soma_componentes("resultado_massa_condutiva"),
            "silfoscoper_varetas_total": int(soma_attr("resultado_silfoscoper.varetas_total")),
            "silfoscoper_varetas_margem": int(soma_attr("resultado_silfoscoper.varetas_total_margem")),
            "silfoscoper_kg_total": soma_attr("resultado_silfoscoper.kg_total"),
            "silfoscoper_kg_margem": soma_attr("resultado_silfoscoper.kg_total_margem"),
            "iso_espiras_metros_total": soma_attr("resultado_iso_espiras.metros_total"),
            "iso_espiras_metros_margem": soma_attr("resultado_iso_espiras.metros_total_margem"),
            "iso_espiras_rolos_total": int(soma_attr("resultado_iso_espiras.rolos_total_margem")),
            "fita_condutiva_metros_total": soma_attr("resultado_fita_condutiva.metros_total"),
            "fita_condutiva_metros_margem": soma_attr("resultado_fita_condutiva.metros_total_margem"),
            "fita_condutiva_rolos_total": int(soma_attr("resultado_fita_condutiva.rolos_total_margem")),
        }

    def _compilar_multiespira(self, rotulo_tipo: str = "Bobina Multiespira") -> dict:
        if self.fonte != "maquina":
            return {
                "status": "pendente",
                "tipo": rotulo_tipo,
                "mensagem": f"Cálculo de {rotulo_tipo} para Orçamento aguardando formulário específico.",
            }

        estator = getattr(self.maquina, "dados_estator", None)
        geom = getattr(self.maquina, "dados_geometricos", None)
        bobina = getattr(self.maquina, "dados_bobina", None)
        mat = getattr(self.maquina, "dados_bobinagem_roebel", None)

        if not estator:
            return {"status": "incompleto", "mensagem": "Dados do estator não preenchidos na máquina."}

        ov = self.overrides
        sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
        qtd_total = int(estator.numero_bobinas or 0) + sobressalente

        condutor = ov.get("condutor_fundo") or getattr(mat, "condutor", None)
        iso_espiras = (
            ov.get("iso_panqueca")
            or getattr(mat, "isolacao_panqueca", None)
            or ov.get("iso_condutores")
            or getattr(mat, "isolacao_condutores", None)
        )
        iso_principal = ov.get("iso_principal") if "iso_principal" in ov else getattr(mat, "isolacao_principal", None)
        fita_semicondutiva = (
            ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None)
        )
        fita_condutiva = ov.get("fita_condutiva") or getattr(mat, "fita_condutiva", None)
        fita_fibra_vidro = (
            ov.get("fita_fibra_vidro")
            if "fita_fibra_vidro" in ov
            else (getattr(mat, "cadarco_fibra_vidro", None) or getattr(mat, "fita_acabamento", None))
        )
        verniz_condutivo = (
            ov.get("verniz_condutivo") if "verniz_condutivo" in ov else getattr(mat, "verniz_condutivo", None)
        )

        folga_padrao = obter_parametro_calculo("folga_ranhura_padrao_mm", Decimal("0"))
        folga_mm = (
            ov.get("folga_ranhura_mm")
            if "folga_ranhura_mm" in ov
            else (getattr(geom, "folga_ranhura", None) or folga_padrao)
        )
        coef_padrao = obter_parametro_calculo("coeficiente_seguranca_padrao", Decimal("1.00"))
        coef = Decimal(
            str(ov.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", None) or coef_padrao)
        )
        margem_pct = max(Decimal("0"), (coef - Decimal("1")) * Decimal("100"))

        parametros = {
            "folga_ranhura_mm": folga_mm,
            "margem_seguranca_pct": margem_pct,
            "sobreposicao_iso_principal_pct": ov.get("sobreposicao_iso_principal_pct")
            or getattr(mat, "sobreposicao_iso_principal", obter_parametro_calculo("sobreposicao_iso_principal_pct", Decimal("50"))),
            "sobreposicao_semicondutiva_pct": ov.get("sobreposicao_semicondutiva_pct")
            or getattr(mat, "sobreposicao_semicondutiva", obter_parametro_calculo("sobreposicao_semicondutiva_multiespira_pct", Decimal("30"))),
            "comprimento_semicondutiva_cabeceira_mm": ov.get("comprimento_semicondutiva_cabeceira_mm")
            or getattr(mat, "comprimento_semicondutiva_cabeceira_mm", obter_parametro_calculo("comprimento_semicondutiva_cabeceira_mm", Decimal("200"))),
            "sobreposicao_fibra_vidro_pct": ov.get("sobreposicao_fibra_vidro_pct")
            or getattr(mat, "sobreposicao_fibra_vidro", obter_parametro_calculo("sobreposicao_fibra_vidro_pct", Decimal("30"))),
        }

        calc = BobinaMultiespira(
            dados_estator={
                "numero_bobinas": qtd_total,
                "numero_condutores_por_espira": estator.numero_condutores_por_espira or 0,
                "numero_espiras_por_bobina": estator.numero_espiras_por_bobina or 1,
            },
            dados_geometricos={
                "ranhura_a": getattr(geom, "ranhura_a", None),
                "ranhura_b": getattr(geom, "ranhura_b", None),
                "ranhura_c": getattr(geom, "ranhura_c", None),
                "ranhura_d": getattr(geom, "ranhura_d", None),
            },
            dados_croqui={
                "croqui_j": getattr(bobina, "croqui_j", 0),
                "croqui_k": getattr(bobina, "croqui_k", 0),
                "croqui_l": getattr(bobina, "croqui_l", 0),
                "croqui_ponta": getattr(bobina, "croqui_ponta", 0),
            },
            condutor=condutor,
            iso_espiras=iso_espiras,
            iso_principal=iso_principal,
            consolidacao_condutores=getattr(mat, "consolidacao_condutores", None),
            fita_condutiva=getattr(mat, "fita_condutiva", None),
            fita_semicondutiva=fita_semicondutiva,
            fita_fibra_vidro=fita_fibra_vidro,
            armalon_adesivado=getattr(mat, "isolacao_antiaderente", None),
            termoretratil=getattr(mat, "termorretratil", None),
            verniz_condutivo=verniz_condutivo,
            verniz_semicondutivo=getattr(mat, "verniz_semicondutivo", None),
            resina_cy=getattr(mat, "resina_impregnacao", None),
            resina_f=getattr(mat, "resina_acabamento", None),
            massa_enchimento=getattr(mat, "massa_enchimento", None),
            massa_condutiva=getattr(mat, "massa_condutiva", None),
            silfoscoper=getattr(mat, "material_solda", None),
            parametros=parametros,
        )

        pendencias = [{**p, "lado": "Bobina Multiespira"} for p in calc.pendencias]
        ctx_eletrica = {
            "eletrica": {
                "tensao_v": self.maquina.tensao_v,
                "corrente_a": self.maquina.corrente_a,
                "numero_paralelos": estator.numero_paralelos or 1,
            }
        }

        return {
            "status": "ok",
            "tipo": rotulo_tipo,
            "is_multiespira": True,
            "quantidade_barras_considerada": qtd_total,
            "barras_iguais": True,
            "fundo": calc,
            "topo": None,
            "eletrica": self._calcular_indicadores_eletricos(ctx_eletrica, calc),
            "consolidado": self._consolidar_fundo_topo(calc, None),
            "pendencias": pendencias,
            "tem_pendencias": len(pendencias) > 0,
        }


# Alias de retrocompatibilidade para o app orcamento
CompiladorCalculosOrcamento = CompiladorCalculos