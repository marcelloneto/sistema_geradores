from decimal import Decimal
import math
from calculos.calculos.roebel_ondulada import BarraRoebelOndulada
from calculos.calculos.bobina_multiespira import BobinaMultiespira
from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem
from calculos.services.parametros_service import obter_parametro_calculo


class CompiladorCalculos:
    """
    Motor unificado de compilação de cálculos de engenharia.
    Aceita tanto um `Orcamento` quanto uma `Maquina` (cadastrada via `operacao`/`maquinas`),
    além de `overrides` opcionais de materiais ou parâmetros (usados nos filtros interativos).
    """

    def __init__(self, orcamento=None, maquina=None, overrides: dict | None = None, escopo_itens=None):
        if not orcamento and not maquina:
            raise ValueError("Informe `orcamento` ou `maquina` para o CompiladorCalculos.")

        self.orcamento = orcamento
        self.maquina = maquina
        self.overrides = overrides or {}
        self.fonte = "orcamento" if orcamento is not None else "maquina"
        if escopo_itens is not None:
            self.escopo_itens: set[str] | None = set(escopo_itens)
        elif orcamento is not None and getattr(orcamento, "escopo_itens", None):
            self.escopo_itens = set(orcamento.escopo_itens)
        else:
            self.escopo_itens = None

    def _item_ativo(self, item_id: str) -> bool:
        if self.escopo_itens is None:
            return True
        return item_id in self.escopo_itens

    def _filtrar_pendencias_por_escopo(self, pendencias: list[dict]) -> list[dict]:
        if self.escopo_itens is None:
            return pendencias
        mapa_item_pendencia = {
            "Isolacao da Panqueca (etapa preliminar)": ("isolacao_panqueca",),
            "Isolacao entre espiras": ("isolacao_condutores",),
            "Peso do Cobre": ("condutor_fundo", "condutor_topo", "condutor_multiespira"),
            "Condutores": ("condutor_fundo", "condutor_topo", "condutor_multiespira"),
            "Isolação Condutores (Transposição)": ("isolacao_condutores",),
            "Isolação de Espiras": ("isolacao_panqueca",),
            "Isolação Entre Espiras / Panqueca": ("isolacao_panqueca",),
            "Isolação Principal": ("isolacao_principal",),
            "Isolação Principal (Mica / Prepreg)": ("isolacao_principal",),
            "Parede de Isolação": ("isolacao_principal", "fita_semicondutiva", "cadarco_fibra_vidro", "fita_acabamento"),
            "Fita Condutiva": ("fita_condutiva",),
            "Fita Semicondutiva": ("fita_semicondutiva",),
            "Fita Fibra de Vidro": ("cadarco_fibra_vidro", "fita_acabamento"),
            "Fita / Cadarço de Fibra de Vidro": ("cadarco_fibra_vidro", "fita_acabamento"),
            "Armalon Adesivado": ("isolacao_antiaderente",),
            "Isolação Antiaderente (Armalon)": ("isolacao_antiaderente",),
            "Tubo Termorretrátil": ("termorretratil",),
            "Verniz Condutivo": ("verniz_condutivo",),
            "Consolidação (Iso 3004)": ("consolidacao_condutores",),
            "Consolidação de Condutores (Iso 3004 A/B)": ("consolidacao_condutores",),
            "Resina CY (Impregnação)": ("resina_impregnacao",),
            "Resina de Impregnação (CY)": ("resina_impregnacao",),
            "Resina F (Acabamento)": ("resina_acabamento",),
            "Resina / Tinta de Acabamento (F)": ("resina_acabamento",),
            "Massa Condutiva": ("massa_condutiva",),
            "Silfoscoper (Solda)": ("material_solda",),
            "Vareta de Solda / Brasagem": ("material_solda",),
        }
        precisa_geometria = bool(
            self.escopo_itens
            & {
                "isolacao_principal",
                "isolacao_panqueca",
                "fita_condutiva",
                "fita_semicondutiva",
                "cadarco_fibra_vidro",
                "fita_acabamento",
            }
        )
        filtradas = []
        for p in pendencias:
            nome = p.get("item", "")
            if nome in ("Geometria da Barra", "Geometria da Barra / Isolação", "Geometria da Bobina", "Geometria da Bobina / Isolação"):
                if precisa_geometria:
                    filtradas.append(p)
                continue
            chaves = mapa_item_pendencia.get(nome)
            if chaves is None or any(k in self.escopo_itens for k in chaves):
                filtradas.append(p)
        return filtradas

    def executar(self) -> dict | None:
        if self.fonte == "orcamento":
            tipo_bobina = self.orcamento.tipo_bobina
            tipo_bobinado = self.orcamento.tipo_bobinado
        else:
            estator = getattr(self.maquina, "dados_estator", None)
            tipo_bobina = getattr(estator, "tipo_bobina", "") if estator else ""
            tipo_bobinado = getattr(estator, "tipo_bobinado", "") if estator else ""

        if tipo_bobina == "barra_roebel":
            if tipo_bobinado == "cavalete":
                return {
                    "status": "incompleto",
                    "mensagem": "Cavalete e uma construcao exclusiva de bobinas Multiespiras.",
                    "pendencias": [],
                }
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

            cond_fundo = (ov.get("condutor_fundo") or roebel.fundo_condutor) if self._item_ativo("condutor_fundo") else None
            cond_topo = (ov.get("condutor_topo") or roebel.topo_condutor) if self._item_ativo("condutor_topo") else None

            n_cond_fundo = roebel.fundo_num_condutores or 0
            n_cond_topo = roebel.topo_num_condutores or 0
            modo_sem_condutor = False

            # Modo sem condutor (ex.: reisolação/acabamento): usa seção manual do feixe se informada
            if not cond_fundo and not cond_topo and self.escopo_itens is not None:
                feixe_l = Decimal(str(getattr(roebel, "feixe_largura_mm", None) or 0))
                feixe_a = Decimal(str(getattr(roebel, "feixe_altura_mm", None) or 0))
                if feixe_l > 0 and feixe_a > 0:
                    cond_fundo = {
                        "nome": "Feixe manual (sem cobre)",
                        "forma": "retangular",
                        "largura_mm": feixe_l / Decimal("2"),
                        "altura_mm": feixe_a,
                        "largura_isolacao_mm": feixe_l / Decimal("2"),
                        "altura_isolacao_mm": feixe_a,
                    }
                    n_cond_fundo = 2
                    modo_sem_condutor = True
                else:
                    # Mesmo sem geometria de feixe, permite calcular itens químicos / solda por quantidade de barras
                    cond_fundo = {"nome": "Referência sem cobre", "forma": "retangular"}
                    modo_sem_condutor = True

            if cond_fundo and cond_topo:
                qtd_fundo = qtd_total // 2
                qtd_topo = qtd_total - qtd_fundo
            elif cond_fundo:
                qtd_fundo, qtd_topo = qtd_total, 0
            else:
                qtd_fundo, qtd_topo = 0, qtd_total

            ranhura_b = roebel.ranhura_b
            folga_val = ov.get("folga_ranhura_mm") if "folga_ranhura_mm" in ov else (roebel.folga_ranhura or Decimal("0"))
            # Se usuário informou espessura_isolacao diretamente e não informou ranhura_b, calcula ranhura_b equivalente
            if getattr(roebel, "tipo_parametro_ranhura", "folga") == "isolacao" and getattr(roebel, "espessura_isolacao", None):
                esp_iso = Decimal(str(roebel.espessura_isolacao))
                folga_val = Decimal("0")
                if not ranhura_b and cond_fundo:
                    b_cond = Decimal(str(cond_fundo.get("largura_isolacao_mm", 0) if isinstance(cond_fundo, dict) else (getattr(cond_fundo, "largura_isolacao_mm", 0) or 0)))
                    if b_cond > 0:
                        iso_colunas = Decimal(str(getattr(getattr(mat, "isolacao_entre_colunas", None), "espessura_mm", 0) or 0))
                        ranhura_b = (Decimal("2") * b_cond) + iso_colunas + (Decimal("2") * esp_iso)

            return {
                "qtd_total": qtd_total,
                "qtd_fundo": qtd_fundo,
                "qtd_topo": qtd_topo,
                "n_cond_fundo": n_cond_fundo,
                "n_cond_topo": n_cond_topo,
                "cond_fundo": cond_fundo,
                "cond_topo": cond_topo,
                "modo_sem_condutor": modo_sem_condutor,
                "croqui_fundo": {
                    "A": roebel.fundo_a, "B": roebel.fundo_b,
                    "C": roebel.fundo_c, "D": roebel.fundo_d, "L": roebel.fundo_l,
                },
                "croqui_topo": {
                    "A": roebel.topo_a, "B": roebel.topo_b,
                    "C": roebel.topo_c, "D": roebel.topo_d, "L": roebel.topo_l,
                },
                "ranhura": {
                    "ranhura_a": roebel.ranhura_a, "ranhura_b": ranhura_b,
                    "ranhura_c": roebel.ranhura_c, "ranhura_d": roebel.ranhura_d,
                },
                "folga_ranhura_mm": folga_val,
                "tipo_construcao_roebel": getattr(self.orcamento, "tipo_construcao_roebel", "simples"),
                "materiais": mat,
                "materiais_topo": mat,
                "materiais_fundo": mat,
                "eletrica": {},
            }

        # --- FONTE: MÁQUINA REGISTRADA ---
        estator = getattr(self.maquina, "dados_estator", None)
        geom = getattr(self.maquina, "dados_geometricos", None)
        bobina = getattr(self.maquina, "dados_bobina", None)
        mat_topo = self._obter_materiais_maquina("topo")
        mat_fundo = self._obter_materiais_maquina("fundo") or mat_topo
        if mat_topo is None:
            mat_topo = mat_fundo
        mat = mat_topo or mat_fundo

        if not estator or not geom or not mat:
            return None

        barras_iguais_estator = bool(getattr(estator, "barras_topo_fundo_iguais", True))
        barras_iguais_bobina = bool(getattr(bobina, "barras_topo_fundo_iguais", True)) if bobina else True

        sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
        # Na máquina, `numero_bobinas` costuma representar os pares/bobinas (2 barras por bobina) ou barras diretas
        if estator.numero_barras_fundo or estator.numero_barras_topo:
            n_fundo_base = int(estator.numero_barras_fundo or 0)
            n_topo_base = n_fundo_base if barras_iguais_estator else int(estator.numero_barras_topo or 0)
            qtd_fundo = n_fundo_base + (sobressalente // 2)
            qtd_topo = n_topo_base + (sobressalente - (sobressalente // 2))
            qtd_total = qtd_fundo + qtd_topo
        else:
            n_bobinas = int(estator.numero_bobinas or 0)
            qtd_total = (n_bobinas * 2) + sobressalente
            qtd_fundo = qtd_total // 2
            qtd_topo = qtd_total - qtd_fundo

        cond_fundo = ov.get("condutor_fundo") or getattr(mat_fundo, "condutor", None)
        cond_topo = (
            ov.get("condutor_topo")
            or getattr(mat_topo, "condutor", None)
            or getattr(mat_topo, "condutor_topo", None)
            or cond_fundo
        )

        # Fallback para cotas legadas (croqui_j, croqui_k, croqui_l, croqui_ponta) caso fundo_a..l estejam vazios
        croqui_fundo = {
            "A": getattr(bobina, "fundo_a", None) or getattr(bobina, "croqui_j", 0),
            "B": getattr(bobina, "fundo_b", None) or getattr(bobina, "croqui_l", 0),
            "C": getattr(bobina, "fundo_c", None) or getattr(bobina, "croqui_ponta", 0),
            "D": getattr(bobina, "fundo_d", None) or getattr(bobina, "croqui_ponta", 0),
            "L": getattr(bobina, "fundo_l", None) or getattr(bobina, "croqui_k", 0),
        }
        if barras_iguais_bobina:
            croqui_topo = dict(croqui_fundo)
        else:
            croqui_topo = {
                "A": getattr(bobina, "topo_a", None) or croqui_fundo["A"],
                "B": getattr(bobina, "topo_b", None) or croqui_fundo["B"],
                "C": getattr(bobina, "topo_c", None) or croqui_fundo["C"],
                "D": getattr(bobina, "topo_d", None) or croqui_fundo["D"],
                "L": getattr(bobina, "topo_l", None) or croqui_fundo["L"],
            }

        n_cond_fundo = estator.condutores_barra_fundo or estator.numero_condutores_por_espira or 0
        n_cond_topo = (
            n_cond_fundo
            if barras_iguais_estator
            else (estator.condutores_barra_topo or estator.numero_condutores_por_espira or 0)
        )

        return {
            "qtd_total": qtd_total,
            "qtd_fundo": qtd_fundo,
            "qtd_topo": qtd_topo,
            "n_cond_fundo": n_cond_fundo,
            "n_cond_topo": n_cond_topo,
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
            "tipo_construcao_roebel": getattr(estator, "tipo_construcao_roebel", "simples"),
            "materiais": mat,
            "materiais_topo": mat_topo,
            "materiais_fundo": mat_fundo,
            "eletrica": {
                "tensao_v": self.maquina.tensao_v,
                "corrente_a": self.maquina.corrente_a,
                "numero_paralelos": estator.numero_paralelos or 1,
            },
        }

    def _obter_materiais_maquina(self, posicao: str):
        """Retorna o MateriaisBobinagemRoebel da posição solicitada com suporte a override em memória."""
        override_por_pos = getattr(self.maquina, "_materiais_bobinagem_overrides", None)
        if isinstance(override_por_pos, dict) and posicao in override_por_pos:
            return override_por_pos[posicao]
        override_unico = getattr(self.maquina, "_dados_bobinagem_roebel_override", None)
        if override_unico is not None and getattr(override_unico, "posicao", None) == posicao:
            return override_unico
        reg = self.maquina.materiais_bobinagem.filter(posicao=posicao).first()
        if reg is not None:
            return reg
        return getattr(self.maquina, "dados_bobinagem_roebel", None)

    def _montar_parametros_roebel(self, ctx: dict, mat=None) -> dict:
        mat = mat or ctx["materiais"]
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

        mat = ctx.get(f"materiais_{lado}") or ctx["materiais"]
        ov = self.overrides

        if self.fonte == "orcamento":
            geo_roebel = self.orcamento.dados_roebel
            tipo_construcao = getattr(
                geo_roebel, f"{lado}_tipo_construcao_roebel", None
            ) or getattr(self.orcamento, "tipo_construcao_roebel", "simples")
            comprimento_transposicao = getattr(
                geo_roebel, f"{lado}_comprimento_transposicao_mm", 40
            )
            n_transposicao = getattr(geo_roebel, f"{lado}_n_transposicao", None)
        else:
            tipo_construcao = getattr(mat, "tipo_construcao_roebel", None) or ctx.get("tipo_construcao_roebel", "simples")
            comprimento_transposicao = getattr(mat, "comprimento_transposicao_mm", 40)
            n_transposicao = getattr(mat, "n_transposicao", None)

        fita_vidro_ou_acab = None
        if self._item_ativo("cadarco_fibra_vidro") and getattr(mat, "cadarco_fibra_vidro", None):
            fita_vidro_ou_acab = getattr(mat, "cadarco_fibra_vidro", None)
        elif self._item_ativo("fita_acabamento") and getattr(mat, "fita_acabamento", None):
            fita_vidro_ou_acab = getattr(mat, "fita_acabamento", None)

        return BarraRoebelOndulada(
            dados_estator={
                "numero_barras": qtd,
                "numero_condutores_barra": ctx[f"n_cond_{lado}"],
            },
            dados_geometricos=ctx["ranhura"],
            dados_croqui=ctx[f"croqui_{lado}"],
            condutor=condutor,
            iso_condutores=(ov.get("iso_condutores") if "iso_condutores" in ov else getattr(mat, "isolacao_condutores", None)) if self._item_ativo("isolacao_condutores") else None,
            iso_principal=(ov.get("iso_principal") if "iso_principal" in ov else getattr(mat, "isolacao_principal", None)) if self._item_ativo("isolacao_principal") else None,
            isolacao_entre_colunas=getattr(mat, "isolacao_entre_colunas", None) if self._item_ativo("isolacao_entre_colunas") else None,
            tipo_construcao=tipo_construcao,
            comprimento_transposicao_mm=comprimento_transposicao,
            n_transposicao=n_transposicao,
            consolidacao_condutores=getattr(mat, "consolidacao_condutores", None) if self._item_ativo("consolidacao_condutores") else None,
            fita_semicondutiva=(ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None)) if self._item_ativo("fita_semicondutiva") else None,
            fita_fibra_vidro=ov.get("fita_fibra_vidro") if "fita_fibra_vidro" in ov else fita_vidro_ou_acab,
            armalon_adesivado=getattr(mat, "isolacao_antiaderente", None) if self._item_ativo("isolacao_antiaderente") else None,
            termoretratil=getattr(mat, "termorretratil", None) if self._item_ativo("termorretratil") else None,
            verniz_condutivo=(ov.get("verniz_condutivo") if "verniz_condutivo" in ov else getattr(mat, "verniz_condutivo", None)) if self._item_ativo("verniz_condutivo") else None,
            resina_cy=getattr(mat, "resina_impregnacao", None) if self._item_ativo("resina_impregnacao") else None,
            resina_f=getattr(mat, "resina_acabamento", None) if self._item_ativo("resina_acabamento") else None,
            silfoscoper=getattr(mat, "material_solda", None) if self._item_ativo("material_solda") else None,
            massa_condutiva=getattr(mat, "massa_condutiva", None) if self._item_ativo("massa_condutiva") else None,
            parametros=self._montar_parametros_roebel(ctx, mat=mat),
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

        if not res_fundo and not res_topo and (self._item_ativo("condutor_fundo") or self._item_ativo("condutor_topo")):
            pendencias.append({
                "lado": "Geral",
                "item": "Condutores",
                "motivo": "Nenhum condutor selecionado para Barra de Fundo ou Barra de Topo.",
                "tipo": "erro",
            })

        pendencias = self._filtrar_pendencias_por_escopo(pendencias)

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

        resultado = {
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
        resultado["visualizacao"] = construir_visualizacao_bobinagem(resultado)
        return resultado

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
            "iso_panqueca_metros_total": soma_attr("resultado_iso_panqueca.metros_total"),
            "iso_panqueca_metros_margem": soma_attr("resultado_iso_panqueca.metros_total_margem"),
            "iso_panqueca_rolos_total": int(soma_attr("resultado_iso_panqueca.rolos_total_margem")),
            "iso_transposicao_metros_total": soma_attr("resultado_iso_transposicao.metros_total"),
            "iso_transposicao_metros_margem": soma_attr("resultado_iso_transposicao.metros_total_margem"),
            "iso_transposicao_rolos_total": int(soma_attr("resultado_iso_transposicao.rolos_total_margem")),
            "fita_condutiva_metros_total": soma_attr("resultado_fita_condutiva.metros_total"),
            "fita_condutiva_metros_margem": soma_attr("resultado_fita_condutiva.metros_total_margem"),
            "fita_condutiva_rolos_total": int(soma_attr("resultado_fita_condutiva.rolos_total_margem")),
        }

    def _compilar_multiespira(self, rotulo_tipo: str = "Bobina Multiespira") -> dict:
        ov = self.overrides

        if self.fonte == "orcamento":
            roebel = getattr(self.orcamento, "dados_roebel", None)
            mat = getattr(self.orcamento, "materiais_roebel", None)
            if not roebel or not mat:
                return {"status": "incompleto", "mensagem": "Dados geométricos ou materiais não preenchidos."}

            qtd_base = int(self.orcamento.quantidade_barras or 0)
            sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
            qtd_total = qtd_base + sobressalente

            n_espiras = int(getattr(roebel, "numero_espiras", None) or getattr(roebel, "fundo_num_espiras", None) or 1)
            n_cond_espira = int(
                getattr(roebel, "condutores_por_espira", None)
                or getattr(roebel, "fundo_condutores_por_espira", None)
                or getattr(roebel, "fundo_num_condutores", None)
                or 0
            )
            condutor = (ov.get("condutor_fundo") or roebel.fundo_condutor) if self._item_ativo("condutor_multiespira") else None
            if not condutor and self.escopo_itens is not None:
                feixe_l = Decimal(str(getattr(roebel, "feixe_largura_mm", None) or 0))
                feixe_a = Decimal(str(getattr(roebel, "feixe_altura_mm", None) or 0))
                if feixe_l > 0 and feixe_a > 0:
                    condutor = {
                        "nome": "Feixe manual (sem cobre)",
                        "forma": "retangular",
                        "largura_mm": feixe_l,
                        "altura_mm": feixe_a,
                        "largura_isolacao_mm": feixe_l,
                        "altura_isolacao_mm": feixe_a,
                    }
                    n_cond_espira = 1
                    n_espiras = 1
                else:
                    condutor = {"nome": "Referência sem cobre", "forma": "retangular"}

            ranhura_b = roebel.ranhura_b
            folga_padrao = obter_parametro_calculo("folga_ranhura_padrao_mm", Decimal("0"))
            folga_mm = (
                ov.get("folga_ranhura_mm")
                if "folga_ranhura_mm" in ov
                else (roebel.folga_ranhura if roebel.folga_ranhura is not None else folga_padrao)
            )
            if getattr(roebel, "tipo_parametro_ranhura", "folga") == "isolacao" and getattr(roebel, "espessura_isolacao", None):
                esp_iso = Decimal(str(roebel.espessura_isolacao))
                folga_mm = Decimal("0")
                if not ranhura_b and condutor:
                    b_cond = Decimal(str(condutor.get("largura_isolacao_mm", 0) if isinstance(condutor, dict) else (getattr(condutor, "largura_isolacao_mm", 0) or 0)))
                    if b_cond > 0:
                        ranhura_b = b_cond + (Decimal("2") * esp_iso)

            dados_estator_dict = {
                "numero_bobinas": qtd_total,
                "numero_condutores_por_espira": n_cond_espira,
                "numero_espiras_por_bobina": n_espiras,
            }
            dados_geom_dict = {
                "ranhura_a": roebel.ranhura_a,
                "ranhura_b": ranhura_b,
                "ranhura_c": roebel.ranhura_c,
                "ranhura_d": roebel.ranhura_d,
            }
            dados_croqui_dict = {
                "croqui_j": roebel.croqui_j if roebel.croqui_j is not None else (roebel.fundo_a or 0),
                "croqui_k": roebel.croqui_k if roebel.croqui_k is not None else (roebel.fundo_l or 0),
                "croqui_l": roebel.croqui_l if roebel.croqui_l is not None else (roebel.fundo_b or 0),
                "croqui_ponta": roebel.croqui_ponta if roebel.croqui_ponta is not None else (roebel.fundo_c or 0),
            }
            ctx_eletrica = {"eletrica": {}}
        else:
            estator = getattr(self.maquina, "dados_estator", None)
            geom = getattr(self.maquina, "dados_geometricos", None)
            bobina = getattr(self.maquina, "dados_bobina", None)
            mat = self._obter_materiais_maquina("unica")

            if not estator:
                return {"status": "incompleto", "mensagem": "Dados do estator não preenchidos na máquina."}

            sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
            qtd_total = int(estator.numero_bobinas or 0) + sobressalente
            condutor = ov.get("condutor_fundo") or getattr(mat, "condutor", None)
            folga_padrao = obter_parametro_calculo("folga_ranhura_padrao_mm", Decimal("0"))
            folga_mm = (
                ov.get("folga_ranhura_mm")
                if "folga_ranhura_mm" in ov
                else (getattr(geom, "folga_ranhura", None) or folga_padrao)
            )
            dados_estator_dict = {
                "numero_bobinas": qtd_total,
                "numero_condutores_por_espira": estator.numero_condutores_por_espira or 0,
                "numero_espiras_por_bobina": estator.numero_espiras_por_bobina or 1,
            }
            dados_geom_dict = {
                "ranhura_a": getattr(geom, "ranhura_a", None),
                "ranhura_b": getattr(geom, "ranhura_b", None),
                "ranhura_c": getattr(geom, "ranhura_c", None),
                "ranhura_d": getattr(geom, "ranhura_d", None),
            }
            dados_croqui_dict = {
                "croqui_j": getattr(bobina, "croqui_j", 0),
                "croqui_k": getattr(bobina, "croqui_k", 0),
                "croqui_l": getattr(bobina, "croqui_l", 0),
                "croqui_ponta": getattr(bobina, "croqui_ponta", 0),
            }
            ctx_eletrica = {
                "eletrica": {
                    "tensao_v": self.maquina.tensao_v,
                    "corrente_a": self.maquina.corrente_a,
                    "numero_paralelos": estator.numero_paralelos or 1,
                }
            }

        iso_espiras = (
            ov.get("iso_condutores") if "iso_condutores" in ov else getattr(mat, "isolacao_condutores", None)
        ) if self._item_ativo("isolacao_condutores") else None
        iso_panqueca = (
            ov.get("iso_panqueca") if "iso_panqueca" in ov else getattr(mat, "isolacao_panqueca", None)
        ) if self._item_ativo("isolacao_panqueca") else None
        iso_principal = (ov.get("iso_principal") if "iso_principal" in ov else getattr(mat, "isolacao_principal", None)) if self._item_ativo("isolacao_principal") else None
        fita_semicondutiva = (
            ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None)
        ) if self._item_ativo("fita_semicondutiva") else None
        fita_condutiva = (ov.get("fita_condutiva") or getattr(mat, "fita_condutiva", None)) if self._item_ativo("fita_condutiva") else None

        fita_vidro_ou_acab = None
        if self._item_ativo("cadarco_fibra_vidro") and getattr(mat, "cadarco_fibra_vidro", None):
            fita_vidro_ou_acab = getattr(mat, "cadarco_fibra_vidro", None)
        elif self._item_ativo("fita_acabamento") and getattr(mat, "fita_acabamento", None):
            fita_vidro_ou_acab = getattr(mat, "fita_acabamento", None)
        fita_fibra_vidro = ov.get("fita_fibra_vidro") if "fita_fibra_vidro" in ov else fita_vidro_ou_acab

        verniz_condutivo = (
            ov.get("verniz_condutivo") if "verniz_condutivo" in ov else getattr(mat, "verniz_condutivo", None)
        ) if self._item_ativo("verniz_condutivo") else None

        coef_padrao = obter_parametro_calculo("coeficiente_seguranca_padrao", Decimal("1.00"))
        coef = Decimal(
            str(ov.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", None) or coef_padrao)
        )
        margem_pct = max(Decimal("0"), (coef - Decimal("1")) * Decimal("100"))

        parametros = {
            "folga_ranhura_mm": folga_mm,
            "margem_seguranca_pct": margem_pct,
            "sobreposicao_iso_panqueca_pct": ov.get("sobreposicao_iso_panqueca_pct")
            or getattr(mat, "sobreposicao_iso_panqueca", Decimal("50")),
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
            dados_estator=dados_estator_dict,
            dados_geometricos=dados_geom_dict,
            dados_croqui=dados_croqui_dict,
            condutor=condutor,
            iso_espiras=iso_espiras,
            iso_panqueca=iso_panqueca,
            iso_principal=iso_principal,
            consolidacao_condutores=getattr(mat, "consolidacao_condutores", None) if self._item_ativo("consolidacao_condutores") else None,
            fita_condutiva=fita_condutiva,
            fita_semicondutiva=fita_semicondutiva,
            fita_fibra_vidro=fita_fibra_vidro,
            armalon_adesivado=getattr(mat, "isolacao_antiaderente", None) if self._item_ativo("isolacao_antiaderente") else None,
            termoretratil=getattr(mat, "termorretratil", None) if self._item_ativo("termorretratil") else None,
            verniz_condutivo=verniz_condutivo,
            verniz_semicondutivo=getattr(mat, "verniz_semicondutivo", None) if self._item_ativo("verniz_semicondutivo") else None,
            resina_cy=getattr(mat, "resina_impregnacao", None) if self._item_ativo("resina_impregnacao") else None,
            resina_f=getattr(mat, "resina_acabamento", None) if self._item_ativo("resina_acabamento") else None,
            massa_enchimento=getattr(mat, "massa_enchimento", None) if self._item_ativo("massa_enchimento") else None,
            massa_condutiva=getattr(mat, "massa_condutiva", None) if self._item_ativo("massa_condutiva") else None,
            silfoscoper=getattr(mat, "material_solda", None) if self._item_ativo("material_solda") else None,
            parametros=parametros,
        )

        pendencias = self._filtrar_pendencias_por_escopo(
            [{**p, "lado": "Bobina Multiespira"} for p in calc.pendencias]
        )

        resultado = {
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
        resultado["visualizacao"] = construir_visualizacao_bobinagem(resultado)
        return resultado


# Alias de retrocompatibilidade para o app orcamento
CompiladorCalculosOrcamento = CompiladorCalculos