from decimal import Decimal
import math
from cadastros.services.processo_impregnacao import resolver_politica_impregnacao
from cadastros.services.sobressalentes import distribuir_sobressalentes_roebel
from calculos.calculos.roebel_ondulada import BarraRoebelOndulada
from calculos.calculos.bobina_multiespira import BobinaMultiespira
from calculos.calculos.insumos_corte_condutores import (
    calcular_insumos_corte_bobinas,
    calcular_insumos_corte_roebel,
)
from calculos.calculos.isolacao_entre_colunas import (
    calcular_isolacao_entre_colunas,
    consolidar_isolacao_entre_colunas,
)
from calculos.calculos.isolacao_transposicao import consolidar_isolacao_transposicao
from calculos.calculos.memoria_calculo import anexar_memorias_calculo
from calculos.calculos.rolos_fita import (
    POLITICA_ROLOS_PADRAO,
    POLITICA_ROLOS_PERDA_FIXA,
    consolidar_rolos_fitas,
)
from calculos.calculos.variacoes_bobina import preparar_variacoes_bobina
from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem
from calculos.services.parametros_service import obter_parametro_calculo


def _formatar_unidade(qtd: int, singular: str, plural: str) -> str:
    return f"{qtd} {singular if qtd == 1 else plural}"


def _descrever_padrao_lote(qtd_base: int, sobressalentes: int, qtd_total: int, singular: str, plural: str) -> str:
    if sobressalentes > 0:
        sobr_txt = _formatar_unidade(sobressalentes, "sobressalente", "sobressalentes")
        return f"{_formatar_unidade(qtd_base, singular, plural)} + {sobr_txt} = {_formatar_unidade(qtd_total, singular, plural)}"
    return _formatar_unidade(qtd_total, singular, plural)


def _inteiro_estrito_lote(valor) -> int | None:
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    if valor < 0 or valor > 1_000_000:
        return None
    return valor


class CompiladorCalculos:
    """
    Motor unificado de compilação de cálculos de engenharia.
    Aceita tanto um `Orcamento` quanto uma `Maquina` (cadastrada via `operacao`/`maquinas`),
    além de `overrides` opcionais de materiais ou parâmetros (usados nos filtros interativos).
    """

    def __init__(
        self,
        orcamento=None,
        maquina=None,
        overrides: dict | None = None,
        escopo_itens=None,
        politica_rolos_fita: str = POLITICA_ROLOS_PADRAO,
        lote: dict | None = None,
    ):
        if not orcamento and not maquina:
            raise ValueError("Informe `orcamento` ou `maquina` para o CompiladorCalculos.")

        self.orcamento = orcamento
        self.maquina = maquina
        self.overrides = overrides or {}
        self.fonte = "orcamento" if orcamento is not None else "maquina"
        self.politica_rolos_fita = str(politica_rolos_fita or POLITICA_ROLOS_PADRAO)
        self.lote_solicitado = lote if isinstance(lote, dict) else None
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
            "Isolação da transposição": ("isolacao_condutores",),
            "Isolação entre colunas": ("isolacao_entre_colunas",),
            "Isolação de Espiras": ("isolacao_panqueca",),
            "Isolação Entre Espiras / Panqueca": ("isolacao_panqueca",),
            "Isolação Principal": ("isolacao_principal",),
            "Isolação Principal — Parte reta": ("isolacao_principal",),
            "Isolação Principal — Cabeceiras": ("isolacao_principal",),
            "Isolação Principal (Mica / Prepreg)": ("isolacao_principal",),
            "Parede de Isolação": ("isolacao_principal", "fita_semicondutiva", "cadarco_fibra_vidro", "fita_acabamento"),
            "Fita Condutiva": ("fita_condutiva",),
            "Fita Semicondutiva": ("fita_semicondutiva",),
            "Fita Fibra de Vidro": ("cadarco_fibra_vidro", "fita_acabamento"),
            "Fita / Cadarço de Fibra de Vidro": ("cadarco_fibra_vidro", "fita_acabamento"),
            "Armalon Adesivado": ("isolacao_antiaderente",),
            "Isolação Antiaderente (Armalon)": ("isolacao_antiaderente",),
            "Tubo Termorretrátil": ("termorretratil",),
            "Tinta": ("tinta_acabamento",),
            "Protecao de forma sem adesivo": ("protecao_forma_sem_adesivo",),
            "Prote\u00e7\u00e3o de forma sem adesivo": ("protecao_forma_sem_adesivo",),
            "Resina para consolida\u00e7\u00e3o": ("consolidacao_condutores",),
            "Verniz Condutivo": ("verniz_condutivo",),
            "Resina CY (Impregnação)": ("resina_impregnacao",),
            "Resina de Impregnação (CY)": ("resina_impregnacao",),
            "Resina de Impregnação": ("resina_impregnacao",),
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

            n_cond_fundo_real = roebel.fundo_num_condutores or 0
            n_cond_topo_real = roebel.topo_num_condutores or 0
            n_cond_fundo = n_cond_fundo_real
            n_cond_topo = n_cond_topo_real
            modo_sem_condutor = False
            feixe_altura_manual_mm = None

            # Modo sem condutor (ex.: reisolação/acabamento): usa seção manual do feixe se informada
            if not cond_fundo and not cond_topo and self.escopo_itens is not None:
                feixe_l = Decimal(str(getattr(roebel, "feixe_largura_mm", None) or 0))
                feixe_a = Decimal(str(getattr(roebel, "feixe_altura_mm", None) or 0))
                if feixe_a > 0:
                    feixe_altura_manual_mm = feixe_a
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
                "n_cond_fundo_real": n_cond_fundo_real,
                "n_cond_topo_real": n_cond_topo_real,
                "cond_fundo": cond_fundo,
                "cond_topo": cond_topo,
                "modo_sem_condutor": modo_sem_condutor,
                "feixe_altura_manual_mm": feixe_altura_manual_mm,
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
                "eletrica": {
                    "tensao_v": (
                        ov.get("tensao_nominal_v")
                        if "tensao_nominal_v" in ov
                        else (
                            getattr(self.orcamento, "tensao_nominal_v", None)
                            if getattr(self.orcamento, "tensao_nominal_v", None) is not None
                            else getattr(getattr(self.orcamento, "maquina", None), "tensao_v", None)
                        )
                    ),
                },
                "politica_impregnacao": resolver_politica_impregnacao(
                    ov.get("tensao_nominal_v")
                    if "tensao_nominal_v" in ov
                    else (
                        getattr(self.orcamento, "tensao_nominal_v", None)
                        if getattr(self.orcamento, "tensao_nominal_v", None) is not None
                        else getattr(getattr(self.orcamento, "maquina", None), "tensao_v", None)
                    ),
                    processo_salvo=(
                        ov.get("processo_impregnacao")
                        if "processo_impregnacao" in ov
                        else getattr(self.orcamento, "processo_impregnacao", "")
                    ),
                ),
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

        sob_fundo, sob_topo = distribuir_sobressalentes_roebel(mat_topo, mat_fundo)
        sobressalente = sob_fundo + sob_topo
        # Na máquina, `numero_bobinas` costuma representar pares (2 barras por bobina).
        if estator.numero_barras_fundo or estator.numero_barras_topo:
            n_fundo_base = int(estator.numero_barras_fundo or 0)
            n_topo_base = n_fundo_base if barras_iguais_estator else int(estator.numero_barras_topo or 0)
        else:
            n_fundo_base = n_topo_base = int(estator.numero_bobinas or 0)

        qtd_fundo_padrao = n_fundo_base + sob_fundo
        qtd_topo_padrao = n_topo_base + sob_topo
        qtd_padrao_base = n_fundo_base + n_topo_base
        qtd_padrao_total = qtd_fundo_padrao + qtd_topo_padrao

        qtd_fundo = qtd_fundo_padrao
        qtd_topo = qtd_topo_padrao
        qtd_total = qtd_padrao_total
        lote_modo = "maquina"
        lote_invalido = False
        lote_mensagem_invalido = None

        if self.lote_solicitado is not None:
            if self.lote_solicitado.get("tipo") == "roebel":
                f_sim = _inteiro_estrito_lote(self.lote_solicitado.get("fundo"))
                t_sim = _inteiro_estrito_lote(self.lote_solicitado.get("topo"))
                if f_sim is not None and t_sim is not None and (f_sim + t_sim) > 0:
                    qtd_fundo = f_sim
                    qtd_topo = t_sim
                    qtd_total = f_sim + t_sim
                    lote_modo = "simulado"
                else:
                    lote_invalido = True
                    lote_mensagem_invalido = (
                        "O lote salvo na sessão possui quantidades inválidas para barras Roebel. "
                        "Aplique uma nova quantidade ou volte ao padrão da máquina."
                    )
            else:
                lote_invalido = True
                lote_mensagem_invalido = (
                    "O lote salvo na sessão não corresponde ao tipo atual da máquina (Roebel). "
                    "Aplique uma nova quantidade ou volte ao padrão da máquina."
                )

        lote_info = {
            "modo": lote_modo,
            "tipo": "roebel",
            "unidade_singular": "barra",
            "unidade_plural": "barras",
            "quantidade_padrao_base": qtd_padrao_base,
            "sobressalentes_padrao": sobressalente,
            "quantidade_padrao_total": qtd_padrao_total,
            "quantidade_aplicada": qtd_total,
            "descricao_padrao": _descrever_padrao_lote(
                qtd_padrao_base, sobressalente, qtd_padrao_total, "barra", "barras"
            ),
            "invalido": lote_invalido,
            "mensagem_invalido": lote_mensagem_invalido,
            "lados": {
                "fundo": {
                    "padrao_base": n_fundo_base,
                    "sobressalentes_padrao": sob_fundo,
                    "padrao_total": qtd_fundo_padrao,
                    "aplicada": qtd_fundo,
                },
                "topo": {
                    "padrao_base": n_topo_base,
                    "sobressalentes_padrao": sob_topo,
                    "padrao_total": qtd_topo_padrao,
                    "aplicada": qtd_topo,
                },
            },
        }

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
            "lote": lote_info,
            "eletrica": {
                "tensao_v": ov.get("tensao_v") if "tensao_v" in ov else self.maquina.tensao_v,
                "corrente_a": self.maquina.corrente_a,
                "numero_paralelos": estator.numero_paralelos or 1,
            },
            "politica_impregnacao": resolver_politica_impregnacao(
                ov.get("tensao_v") if "tensao_v" in ov else self.maquina.tensao_v,
                processo_salvo=(
                    ov.get("processo_impregnacao")
                    if "processo_impregnacao" in ov
                    else getattr(estator, "processo_impregnacao", "")
                ),
            ),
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
            "politica_rolos_fita": self.politica_rolos_fita,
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
                geo_roebel, f"{lado}_comprimento_transposicao_mm", None
            )
            n_transposicao = getattr(geo_roebel, f"{lado}_n_transposicao", None)
        else:
            tipo_construcao = getattr(mat, "tipo_construcao_roebel", None) or ctx.get("tipo_construcao_roebel", "simples")
            comprimento_transposicao = getattr(mat, "comprimento_transposicao_mm", None)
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
            iso_principal_cabeceira=getattr(mat, "isolacao_principal_cabeceira", None) if self._item_ativo("isolacao_principal") else None,
            isolacao_entre_colunas=getattr(mat, "isolacao_entre_colunas", None) if self._item_ativo("isolacao_entre_colunas") else None,
            tipo_construcao=tipo_construcao,
            comprimento_transposicao_mm=comprimento_transposicao,
            n_transposicao=n_transposicao,
            consolidacao_condutores=(ov.get("consolidacao_condutores") if "consolidacao_condutores" in ov else getattr(mat, "consolidacao_condutores", None)) if self._item_ativo("consolidacao_condutores") else None,
            fita_condutiva=(ov.get("fita_condutiva") if "fita_condutiva" in ov else getattr(mat, "fita_condutiva", None)) if self._item_ativo("fita_condutiva") else None,
            fita_semicondutiva=(ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None)) if self._item_ativo("fita_semicondutiva") else None,
            fita_fibra_vidro=ov.get("fita_fibra_vidro") if "fita_fibra_vidro" in ov else fita_vidro_ou_acab,
            armalon_adesivado=(ov.get("armalon_adesivado") if "armalon_adesivado" in ov else getattr(mat, "isolacao_antiaderente", None)) if self._item_ativo("isolacao_antiaderente") else None,
            protecao_forma_sem_adesivo=(ov.get("protecao_forma_sem_adesivo") if "protecao_forma_sem_adesivo" in ov else getattr(mat, "protecao_forma_sem_adesivo", None)) if self._item_ativo("protecao_forma_sem_adesivo") else None,
            tinta_acabamento=(ov.get("tinta_acabamento") if "tinta_acabamento" in ov else getattr(mat, "tinta_acabamento", None)) if self._item_ativo("tinta_acabamento") else None,
            lamina_solda=getattr(mat, "lamina_solda", None) if self._item_ativo("lamina_solda") else None,
            termoretratil=(ov.get("termoretratil") if "termoretratil" in ov else getattr(mat, "termorretratil", None)) if self._item_ativo("termorretratil") else None,
            verniz_condutivo=(ov.get("verniz_condutivo") if "verniz_condutivo" in ov else getattr(mat, "verniz_condutivo", None)) if self._item_ativo("verniz_condutivo") else None,
            resina_cy=(ov.get("resina_cy") if "resina_cy" in ov else getattr(mat, "resina_impregnacao", None)) if self._item_ativo("resina_impregnacao") else None,
            resina_f=(ov.get("resina_f") if "resina_f" in ov else getattr(mat, "resina_acabamento", None)) if self._item_ativo("resina_acabamento") else None,
            silfoscoper=(ov.get("silfoscoper") if "silfoscoper" in ov else getattr(mat, "material_solda", None)) if self._item_ativo("material_solda") else None,
            massa_condutiva=(ov.get("massa_condutiva") if "massa_condutiva" in ov else getattr(mat, "massa_condutiva", None)) if self._item_ativo("massa_condutiva") else None,
            parametros=self._montar_parametros_roebel(ctx, mat=mat),
            altura_feixe_entre_colunas_mm=(
                ctx.get("feixe_altura_manual_mm")
                if ctx.get("modo_sem_condutor") and ctx.get("feixe_altura_manual_mm") is not None
                else None
            ),
            fonte_altura_entre_colunas=(
                "feixe_manual_orcamento"
                if ctx.get("modo_sem_condutor") and ctx.get("feixe_altura_manual_mm") is not None
                else "geometria_roebel"
            ),
            politica_impregnacao=ctx.get("politica_impregnacao"),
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

        lados_entre_colunas_extra: list[tuple[str, dict]] = []
        if self._item_ativo("isolacao_entre_colunas"):
            for lado_chave, rotulo_lado, res_lado in (
                ("fundo", "Barra de Fundo", res_fundo),
                ("topo", "Barra de Topo", res_topo),
            ):
                if res_lado is not None:
                    continue
                qtd_lado = int(ctx.get(f"qtd_{lado_chave}") or 0)
                if qtd_lado <= 0:
                    continue
                mat_lado = ctx.get(f"materiais_{lado_chave}") or ctx["materiais"]
                iso_col = getattr(mat_lado, "isolacao_entre_colunas", None)
                if iso_col is None:
                    continue
                croqui_l = ctx.get(f"croqui_{lado_chave}") or {}
                res_indisp = calcular_isolacao_entre_colunas(
                    material=iso_col,
                    altura_feixe_reta_mm=None,
                    comprimento_parte_reta_mm=croqui_l.get("L"),
                    n_barras=qtd_lado,
                    motivo_altura_indisponivel=(
                        "Condutor não selecionado para calcular a altura interna do feixe."
                    ),
                )
                lados_entre_colunas_extra.append((rotulo_lado, res_indisp))
                for p in res_indisp.get("pendencias") or []:
                    pendencias.append({**p, "lado": rotulo_lado})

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

        consolidado = self._consolidar_fundo_topo(
            res_fundo,
            res_topo,
            politica_rolos_fita=self.politica_rolos_fita,
            lados_entre_colunas_extra=lados_entre_colunas_extra,
        )

        resultado = {
            "status": "ok",
            "tipo": rotulo_tipo,
            "politica_rolos_fita": self.politica_rolos_fita,
            "impregnacao": ctx.get("politica_impregnacao"),
            "quantidade_barras_considerada": ctx["qtd_total"],
            "barras_iguais": barras_iguais,
            "fundo": res_fundo,
            "topo": res_topo,
            "eletrica": eletrica,
            "consolidado": consolidado,
            "pendencias": pendencias,
            "tem_pendencias": len(pendencias) > 0,
        }
        if ctx.get("lote"):
            resultado["lote"] = ctx["lote"]
        resultado["insumos_corte_condutores"] = calcular_insumos_corte_roebel(
            ctx.get("qtd_fundo"),
            ctx.get("qtd_topo"),
            ctx.get("n_cond_fundo_real", ctx.get("n_cond_fundo")),
            ctx.get("n_cond_topo_real", ctx.get("n_cond_topo")),
        )
        resultado["visualizacao"] = construir_visualizacao_bobinagem(resultado)
        return anexar_memorias_calculo(resultado)

    @staticmethod
    def _consolidar_fundo_topo(
        fundo: BarraRoebelOndulada | list | tuple | None,
        topo: BarraRoebelOndulada | None = None,
        *,
        politica_rolos_fita: str = POLITICA_ROLOS_PADRAO,
        is_multiespira: bool = False,
        lados_entre_colunas_extra: list[tuple[str, dict]] | None = None,
    ) -> dict:
        if isinstance(fundo, (list, tuple)):
            lados = [x for x in fundo if x is not None]
        else:
            lados = [x for x in (fundo, topo) if x is not None]
        if not lados:
            if lados_entre_colunas_extra and not is_multiespira:
                iso_col_cons = consolidar_isolacao_entre_colunas(lados_entre_colunas_extra)
                return {
                    "iso_entre_colunas": iso_col_cons,
                    "iso_entre_colunas_metros_total": iso_col_cons["metros_total"],
                    "iso_entre_colunas_metros_margem": iso_col_cons["metros_total_margem"],
                    "iso_entre_colunas_unidade_principal": "m",
                }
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
                        emb_kg = comp.get("embalagem_kg")
                        emb_dec = Decimal(str(emb_kg)) if emb_kg not in (None, "") else None
                        agrupado[chave] = {
                            "material_id": comp.get("material_id"),
                            "papel": comp.get("papel"),
                            "codigo_material": comp.get("codigo_material"),
                            "nome": comp.get("nome"),
                            "partes_peso": comp.get("partes_peso"),
                            "proporcao": comp.get("proporcao"),
                            "percentual": comp.get("percentual"),
                            "embalagem_kg": emb_dec,
                            "kg_total": Decimal("0"),
                            "kg_total_margem": Decimal("0"),
                            "embalagens_total": None,
                            "embalagens_total_margem": None,
                        }
                    agrupado[chave]["kg_total"] += Decimal(str(comp.get("kg_total", 0)))
                    agrupado[chave]["kg_total_margem"] += Decimal(str(comp.get("kg_total_margem", 0)))
            for item in agrupado.values():
                emb_dec = item.get("embalagem_kg")
                if emb_dec and emb_dec > 0:
                    item["embalagens_total"] = ceil_div(item["kg_total"], emb_dec)
                    item["embalagens_total_margem"] = ceil_div(item["kg_total_margem"], emb_dec)
            return list(agrupado.values())

        def ceil_div(num: Decimal, den: Decimal) -> int:
            if den <= 0 or num <= 0:
                return 0
            return int((num / den).to_integral_value(rounding="ROUND_CEILING"))

        base = lados[0]
        emb_kg = Decimal(str(base.resultado_resina_consolidacao.get("embalagem_kg", 0) or 0))
        resina_consolidacao_kg = soma_attr("resultado_resina_consolidacao.kg_total")
        resina_consolidacao_kg_margem = soma_attr("resultado_resina_consolidacao.kg_total_margem")

        emb_tinta_kg = Decimal(str((getattr(base, "resultado_tinta", {}) or {}).get("embalagem_kg", 0) or 0))
        tinta_kg = soma_attr("resultado_tinta.kg_total")
        tinta_kg_margem = soma_attr("resultado_tinta.kg_total_margem")

        def chave_material(material):
            if isinstance(material, dict):
                material_id = material.get("pk") or material.get("id")
            else:
                material_id = getattr(material, "pk", None) or getattr(material, "id", None)
            return ("id", material_id) if material_id is not None else ("obj", id(material))

        def consolidar_rolos_margem(attr_resultado: str) -> int:
            resultados = [
                getattr(lado, attr_resultado, {}) or {}
                for lado in lados
                if (getattr(lado, attr_resultado, {}) or {}).get("calculavel")
            ]
            if not resultados:
                return 0
            materiais = {chave_material(item.get("material")) for item in resultados}
            comprimento_rolo = Decimal("0")
            for item in resultados:
                comprimento_rolo = Decimal(str(
                    item.get("comprimento_rolo_m")
                    or (item.get("base_calculo") or {}).get("comprimento_rolo_m")
                    or 0
                ))
                if comprimento_rolo > 0:
                    break
            if len(materiais) == 1 and comprimento_rolo > 0:
                metros = sum((Decimal(str(item.get("metros_total_margem", 0) or 0)) for item in resultados), Decimal("0"))
                return ceil_div(metros, comprimento_rolo)
            return sum(int(item.get("rolos_total_margem", 0) or 0) for item in resultados)

        fitas_detalhes: dict[str, dict] = {}
        usar_perda_fixa = politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA

        def consolidar_massa_isolacao(
            attr_resultado: str,
        ) -> tuple[Decimal | None, Decimal | None, Decimal | None, str]:
            resultados = [
                getattr(lado, attr_resultado, {}) or {}
                for lado in lados
                if (getattr(lado, attr_resultado, {}) or {}).get("calculavel")
            ]
            if not resultados:
                return None, None, None, "m"
            if not all(
                r.get("unidade_principal") == "kg" and r.get("kg_total") is not None
                for r in resultados
            ):
                return None, None, None, "m"
            kg_total = sum(
                (Decimal(str(r.get("kg_total") or 0)) for r in resultados),
                Decimal("0"),
            )
            kg_margem = sum(
                (Decimal(str(r.get("kg_total_margem") if r.get("kg_total_margem") is not None else r.get("kg_total") or 0)) for r in resultados),
                Decimal("0"),
            )
            rendimentos = {
                Decimal(str(r["metros_por_kg"]))
                for r in resultados
                if r.get("metros_por_kg") not in (None, "")
            }
            metros_por_kg = next(iter(rendimentos)) if len(rendimentos) == 1 else None
            return kg_total, kg_margem, metros_por_kg, "kg"

        def consolidar_fita_linear(config_id: str, attr_resultado: str) -> int:
            if not usar_perda_fixa:
                return consolidar_rolos_margem(attr_resultado)
            resultados = [
                getattr(lado, attr_resultado, {}) or {}
                for lado in lados
                if (getattr(lado, attr_resultado, {}) or {}).get("calculavel")
            ]
            detalhe = consolidar_rolos_fitas(resultados)
            kg_t, kg_m, m_kg, un_p = consolidar_massa_isolacao(attr_resultado)
            if un_p == "kg" and kg_t is not None:
                detalhe["unidade_principal"] = "kg"
                detalhe["kg_total"] = kg_t
                detalhe["kg_total_margem"] = kg_m
                detalhe["metros_por_kg"] = m_kg
            fitas_detalhes[config_id] = detalhe
            return int(detalhe.get("rolos_total_margem") or 0)

        def consolidar_manta(attr_resultado: str) -> tuple[int, int, int, int | None]:
            resultados = [
                getattr(lado, attr_resultado, {}) or {}
                for lado in lados
                if (getattr(lado, attr_resultado, {}) or {}).get("calculavel")
            ]
            chaves = [chave_material(r.get("material")) for r in resultados]
            mesmo_material = bool(chaves) and len(set(chaves)) == 1
            fracao_total = sum(
                (Decimal(str(r.get("fracao_rolos_total", 0) or 0)) for r in resultados),
                Decimal("0"),
            )
            fracao_margem = sum(
                (Decimal(str(r.get("fracao_rolos_margem", 0) or 0)) for r in resultados),
                Decimal("0"),
            )
            if mesmo_material:
                rolos_total = ceil_div(fracao_total, Decimal("1"))
                rolos_margem = ceil_div(fracao_margem, Decimal("1"))
            else:
                rolos_total = sum(int(r.get("rolos_total", 0) or 0) for r in resultados)
                rolos_margem = sum(int(r.get("rolos_total_margem", 0) or 0) for r in resultados)
            tiras_total = sum(int(r.get("tiras_total_cada_lado", 0) or 0) for r in resultados)
            pecas = {int(r.get("pecas_por_rolo", 0) or 0) for r in resultados}
            pecas_rolo = (
                next(iter(pecas))
                if mesmo_material and len(pecas) == 1 and next(iter(pecas)) > 0
                else None
            )
            return rolos_total, rolos_margem, tiras_total, pecas_rolo

        armalon_rolos_total, armalon_rolos_margem, armalon_tiras_total, armalon_pecas_por_rolo = consolidar_manta("resultado_armalon")
        prot_rolos_total, prot_rolos_margem, prot_tiras_total, prot_pecas_por_rolo = consolidar_manta("resultado_protecao_forma_sem_adesivo")
        iso_princ_kg, iso_princ_kg_m, iso_princ_mkg, iso_princ_un = consolidar_massa_isolacao("resultado_iso_principal")
        iso_cab_kg, iso_cab_kg_m, iso_cab_mkg, iso_cab_un = consolidar_massa_isolacao("resultado_iso_principal_cabeceira")
        iso_panq_kg, iso_panq_kg_m, iso_panq_mkg, iso_panq_un = consolidar_massa_isolacao("resultado_iso_panqueca")
        iso_esp_kg, iso_esp_kg_m, iso_esp_mkg, iso_esp_un = consolidar_massa_isolacao("resultado_iso_espiras")
        armalon_kg, armalon_kg_m, armalon_mkg, armalon_un = consolidar_massa_isolacao("resultado_armalon")
        prot_kg, prot_kg_m, prot_mkg, prot_un = consolidar_massa_isolacao("resultado_protecao_forma_sem_adesivo")

        consolidado = {
            "politica_rolos_fita": politica_rolos_fita,
            "peso_cobre_total_kg": soma_attr("peso_cobre_total_kg"),
            "peso_cobre_total_margem_kg": soma_attr("peso_cobre_total_margem_kg"),
            "iso_principal_metros_total": soma_attr("resultado_iso_principal.metros_total"),
            "iso_principal_metros_margem": soma_attr("resultado_iso_principal.metros_total_margem"),
            "iso_principal_rolos_total": consolidar_fita_linear("iso_principal", "resultado_iso_principal"),
            "iso_principal_kg_total": iso_princ_kg,
            "iso_principal_kg_margem": iso_princ_kg_m,
            "iso_principal_metros_por_kg": iso_princ_mkg,
            "iso_principal_unidade_principal": iso_princ_un,
            "iso_principal_cabeceira_metros_total": soma_attr("resultado_iso_principal_cabeceira.metros_total"),
            "iso_principal_cabeceira_metros_margem": soma_attr("resultado_iso_principal_cabeceira.metros_total_margem"),
            "iso_principal_cabeceira_rolos_total": consolidar_fita_linear("iso_principal_cabeceira", "resultado_iso_principal_cabeceira"),
            "iso_principal_cabeceira_kg_total": iso_cab_kg,
            "iso_principal_cabeceira_kg_margem": iso_cab_kg_m,
            "iso_principal_cabeceira_metros_por_kg": iso_cab_mkg,
            "iso_principal_cabeceira_unidade_principal": iso_cab_un,
            "semicondutiva_metros_total": soma_attr("resultado_fita_semicondutiva.metros_total"),
            "semicondutiva_metros_margem": soma_attr("resultado_fita_semicondutiva.metros_total_margem"),
            "semicondutiva_rolos_total": consolidar_fita_linear("fita_semicondutiva", "resultado_fita_semicondutiva"),
            "fibra_vidro_metros_total": soma_attr("resultado_fita_fibra_vidro.metros_total"),
            "fibra_vidro_metros_margem": soma_attr("resultado_fita_fibra_vidro.metros_total_margem"),
            "fibra_vidro_rolos_total": consolidar_fita_linear("fita_fibra_vidro", "resultado_fita_fibra_vidro"),
            "armalon_metros_total": soma_attr("resultado_armalon.metros_total"),
            "armalon_metros_margem": soma_attr("resultado_armalon.metros_total_margem"),
            "armalon_rolos_total": armalon_rolos_total,
            "armalon_rolos_margem": armalon_rolos_margem,
            "armalon_tiras_total_cada_lado": armalon_tiras_total,
            "armalon_pecas_por_rolo": armalon_pecas_por_rolo,
            "armalon_kg_total": armalon_kg,
            "armalon_kg_margem": armalon_kg_m,
            "armalon_metros_por_kg": armalon_mkg,
            "armalon_unidade_principal": armalon_un,
            "protecao_forma_sem_adesivo_metros_total": soma_attr("resultado_protecao_forma_sem_adesivo.metros_total"),
            "protecao_forma_sem_adesivo_metros_margem": soma_attr("resultado_protecao_forma_sem_adesivo.metros_total_margem"),
            "protecao_forma_sem_adesivo_rolos_total": prot_rolos_total,
            "protecao_forma_sem_adesivo_rolos_margem": prot_rolos_margem,
            "protecao_forma_sem_adesivo_tiras_total_cada_lado": prot_tiras_total,
            "protecao_forma_sem_adesivo_pecas_por_rolo": prot_pecas_por_rolo,
            "protecao_forma_sem_adesivo_kg_total": prot_kg,
            "protecao_forma_sem_adesivo_kg_margem": prot_kg_m,
            "protecao_forma_sem_adesivo_metros_por_kg": prot_mkg,
            "protecao_forma_sem_adesivo_unidade_principal": prot_un,
            "termoretratil_metros_total": soma_attr("resultado_termoretratil.metros_total"),
            "termoretratil_metros_margem": soma_attr("resultado_termoretratil.metros_total_margem"),
            "termoretratil_rolos_total": consolidar_rolos_margem("resultado_termoretratil"),
            "verniz_condutivo_kg_total": soma_attr("resultado_verniz_condutivo.kg_total"),
            "verniz_condutivo_kg_margem": soma_attr("resultado_verniz_condutivo.kg_total_margem"),
            "verniz_condutivo_componentes": soma_componentes("resultado_verniz_condutivo"),
            "resina_consolidacao_kg_total": resina_consolidacao_kg,
            "resina_consolidacao_kg_margem": resina_consolidacao_kg_margem,
            "resina_consolidacao_embalagens_total": ceil_div(resina_consolidacao_kg, emb_kg),
            "resina_consolidacao_embalagens_margem": ceil_div(resina_consolidacao_kg_margem, emb_kg),
            "resina_consolidacao_componentes": soma_componentes("resultado_resina_consolidacao"),
            "resina_cy_kg_total": soma_attr("resultado_resina_cy.kg_total"),
            "resina_cy_kg_margem": soma_attr("resultado_resina_cy.kg_total_margem"),
            "resina_cy_componentes": soma_componentes("resultado_resina_cy"),
            "resina_f_kg_total": soma_attr("resultado_resina_f.kg_total"),
            "resina_f_kg_margem": soma_attr("resultado_resina_f.kg_total_margem"),
            "resina_f_componentes": soma_componentes("resultado_resina_f"),
            "tinta_kg_total": tinta_kg,
            "tinta_kg_margem": tinta_kg_margem,
            "tinta_embalagens_total": ceil_div(tinta_kg, emb_tinta_kg),
            "tinta_embalagens_margem": ceil_div(tinta_kg_margem, emb_tinta_kg),
            "tinta_componentes": soma_componentes("resultado_tinta"),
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
            "iso_espiras_rolos_total": consolidar_fita_linear("iso_espiras", "resultado_iso_espiras"),
            "iso_espiras_kg_total": iso_esp_kg,
            "iso_espiras_kg_margem": iso_esp_kg_m,
            "iso_espiras_metros_por_kg": iso_esp_mkg,
            "iso_espiras_unidade_principal": iso_esp_un,
            "iso_panqueca_metros_total": soma_attr("resultado_iso_panqueca.metros_total"),
            "iso_panqueca_metros_margem": soma_attr("resultado_iso_panqueca.metros_total_margem"),
            "iso_panqueca_rolos_total": consolidar_fita_linear("iso_panqueca", "resultado_iso_panqueca"),
            "iso_panqueca_kg_total": iso_panq_kg,
            "iso_panqueca_kg_margem": iso_panq_kg_m,
            "iso_panqueca_metros_por_kg": iso_panq_mkg,
            "iso_panqueca_unidade_principal": iso_panq_un,
            "fita_condutiva_metros_total": soma_attr("resultado_fita_condutiva.metros_total"),
            "fita_condutiva_metros_margem": soma_attr("resultado_fita_condutiva.metros_total_margem"),
            "fita_condutiva_rolos_total": consolidar_fita_linear("fita_condutiva", "resultado_fita_condutiva"),
            "iso_principal_confirmado": all(
                bool((getattr(lado, "resultado_iso_principal", {}) or {}).get("confirmado"))
                for lado in lados
                if (getattr(lado, "resultado_iso_principal", {}) or {}).get("calculavel")
            ) and any(
                bool((getattr(lado, "resultado_iso_principal", {}) or {}).get("calculavel"))
                for lado in lados
            ),
            "iso_principal_provisorio": any(
                bool((getattr(lado, "resultado_iso_principal", {}) or {}).get("provisorio"))
                for lado in lados
            ),
            "iso_principal_processo": next(
                (
                    (getattr(lado, "resultado_iso_principal", {}) or {}).get("processo_impregnacao") or ""
                    for lado in lados
                    if isinstance(getattr(lado, "resultado_iso_principal", None), dict)
                ),
                "",
            ),
            "iso_principal_processo_label": next(
                (
                    (getattr(lado, "resultado_iso_principal", {}) or {}).get("processo_impregnacao_label") or ""
                    for lado in lados
                    if isinstance(getattr(lado, "resultado_iso_principal", None), dict)
                ),
                "",
            ),
            "iso_principal_compactacao_texto": next(
                (
                    (getattr(lado, "resultado_iso_principal", {}) or {}).get("compactacao_texto") or ""
                    for lado in lados
                    if isinstance(getattr(lado, "resultado_iso_principal", None), dict)
                ),
                "",
            ),
        }
        eh_roebel = (not is_multiespira) and any(
            isinstance(lado, BarraRoebelOndulada) for lado in lados
        )
        if eh_roebel:
            lados_transposicao: list[tuple[str, dict]] = []
            if isinstance(fundo, (list, tuple)):
                for idx, lado in enumerate(lados, start=1):
                    if isinstance(lado, BarraRoebelOndulada) and getattr(lado, "n_barras", 0) > 0:
                        lados_transposicao.append(
                            (f"Barra {idx}", getattr(lado, "resultado_iso_transposicao", {}) or {})
                        )
            else:
                if isinstance(fundo, BarraRoebelOndulada) and getattr(fundo, "n_barras", 0) > 0:
                    lados_transposicao.append(
                        ("Barra de Fundo", getattr(fundo, "resultado_iso_transposicao", {}) or {})
                    )
                if isinstance(topo, BarraRoebelOndulada) and getattr(topo, "n_barras", 0) > 0:
                    lados_transposicao.append(
                        ("Barra de Topo", getattr(topo, "resultado_iso_transposicao", {}) or {})
                    )
            iso_transp_cons = consolidar_isolacao_transposicao(lados_transposicao)
            consolidado["iso_transposicao"] = iso_transp_cons
            consolidado["iso_transposicao_metros_total"] = iso_transp_cons["metros_total"]
            consolidado["iso_transposicao_metros_margem"] = iso_transp_cons["metros_total_margem"]
            consolidado["iso_transposicao_rolos_total"] = iso_transp_cons["rolos_equivalentes_margem"]
            consolidado["iso_transposicao_rolos_equivalentes"] = iso_transp_cons["rolos_equivalentes"]
            consolidado["iso_transposicao_rolos_equivalentes_margem"] = iso_transp_cons["rolos_equivalentes_margem"]
            consolidado["iso_transposicao_kg_total"] = iso_transp_cons.get("kg_total")
            consolidado["iso_transposicao_kg_margem"] = iso_transp_cons.get("kg_total_margem")
            consolidado["iso_transposicao_metros_por_kg"] = iso_transp_cons.get("metros_por_kg")
            consolidado["iso_transposicao_unidade_principal"] = iso_transp_cons.get("unidade_principal", "m")

            lados_entre_colunas: list[tuple[str, dict]] = []
            if isinstance(fundo, (list, tuple)):
                for idx, lado in enumerate(lados, start=1):
                    if isinstance(lado, BarraRoebelOndulada) and getattr(lado, "n_barras", 0) > 0:
                        lados_entre_colunas.append(
                            (f"Barra {idx}", getattr(lado, "resultado_iso_entre_colunas", {}) or {})
                        )
            else:
                if isinstance(fundo, BarraRoebelOndulada) and getattr(fundo, "n_barras", 0) > 0:
                    lados_entre_colunas.append(
                        ("Barra de Fundo", getattr(fundo, "resultado_iso_entre_colunas", {}) or {})
                    )
                if isinstance(topo, BarraRoebelOndulada) and getattr(topo, "n_barras", 0) > 0:
                    lados_entre_colunas.append(
                        ("Barra de Topo", getattr(topo, "resultado_iso_entre_colunas", {}) or {})
                    )
            if lados_entre_colunas_extra:
                lados_entre_colunas.extend(lados_entre_colunas_extra)
            iso_col_cons = consolidar_isolacao_entre_colunas(lados_entre_colunas)
            consolidado["iso_entre_colunas"] = iso_col_cons
            consolidado["iso_entre_colunas_metros_total"] = iso_col_cons["metros_total"]
            consolidado["iso_entre_colunas_metros_margem"] = iso_col_cons["metros_total_margem"]
            consolidado["iso_entre_colunas_unidade_principal"] = "m"
        if usar_perda_fixa:
            consolidado["fitas"] = fitas_detalhes
        return consolidado

    def _compilar_multiespira(self, rotulo_tipo: str = "Bobina Multiespira") -> dict:
        ov = self.overrides
        variacoes_ativas = False
        variacoes_raw = []
        tipo_bobinado = "imbricado"
        tipo_canal = "duplo"

        if self.fonte == "orcamento":
            roebel = getattr(self.orcamento, "dados_roebel", None)
            mat = getattr(self.orcamento, "materiais_roebel", None)
            if not roebel or not mat:
                return {"status": "incompleto", "mensagem": "Dados geométricos ou materiais não preenchidos."}

            qtd_base = int(self.orcamento.quantidade_barras or 0)
            sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
            qtd_total = qtd_base + sobressalente
            tipo_bobinado = str(getattr(self.orcamento, "tipo_bobinado", None) or "imbricado")
            tipo_canal = str(ov.get("tipo_canal") or getattr(roebel, "tipo_canal", None) or "duplo")
            variacoes_ativas = bool(getattr(roebel, "possui_varios_tamanhos_bobina", False))
            if variacoes_ativas:
                variacoes_raw = ov.get("variacoes_bobinas")
                if variacoes_raw is None:
                    variacoes_raw = list(roebel.variacoes_bobinas.all())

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
            ctx_eletrica = {
                "eletrica": {
                    "tensao_v": (
                        ov.get("tensao_nominal_v")
                        if "tensao_nominal_v" in ov
                        else (
                            getattr(self.orcamento, "tensao_nominal_v", None)
                            if getattr(self.orcamento, "tensao_nominal_v", None) is not None
                            else getattr(getattr(self.orcamento, "maquina", None), "tensao_v", None)
                        )
                    ),
                }
            }
            politica_impregnacao = resolver_politica_impregnacao(
                ctx_eletrica["eletrica"]["tensao_v"],
                processo_salvo=(
                    ov.get("processo_impregnacao")
                    if "processo_impregnacao" in ov
                    else getattr(self.orcamento, "processo_impregnacao", "")
                ),
            )
        else:
            estator = getattr(self.maquina, "dados_estator", None)
            geom = getattr(self.maquina, "dados_geometricos", None)
            bobina = getattr(self.maquina, "dados_bobina", None)
            mat = self._obter_materiais_maquina("unica")

            if not estator:
                return {"status": "incompleto", "mensagem": "Dados do estator não preenchidos na máquina."}

            sobressalente = int(getattr(mat, "sobressalente_bobinas", 0) or 0)
            qtd_base = int(estator.numero_bobinas or 0)
            qtd_total = qtd_base + sobressalente
            tipo_bobinado = str(getattr(estator, "tipo_bobinado", None) or "imbricado")
            tipo_canal = str(ov.get("tipo_canal") or getattr(geom, "tipo_canal", None) or "duplo")
            variacoes_ativas = bool(getattr(estator, "possui_varios_tamanhos_bobina", False))
            if variacoes_ativas:
                variacoes_raw = ov.get("variacoes_bobinas")
                if variacoes_raw is None:
                    variacoes_raw = list(estator.variacoes_bobinas.all())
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
                    "tensao_v": ov.get("tensao_v") if "tensao_v" in ov else self.maquina.tensao_v,
                    "corrente_a": self.maquina.corrente_a,
                    "numero_paralelos": estator.numero_paralelos or 1,
                }
            }
            politica_impregnacao = resolver_politica_impregnacao(
                ctx_eletrica["eletrica"]["tensao_v"],
                processo_salvo=(
                    ov.get("processo_impregnacao")
                    if "processo_impregnacao" in ov
                    else getattr(estator, "processo_impregnacao", "")
                ),
            )

        iso_espiras = (
            ov.get("iso_espiras")
            if "iso_espiras" in ov
            else (ov.get("iso_condutores") if "iso_condutores" in ov else getattr(mat, "isolacao_condutores", None))
        ) if self._item_ativo("isolacao_condutores") else None
        iso_panqueca = (
            ov.get("iso_panqueca") if "iso_panqueca" in ov else getattr(mat, "isolacao_panqueca", None)
        ) if self._item_ativo("isolacao_panqueca") else None
        iso_principal = (ov.get("iso_principal") if "iso_principal" in ov else getattr(mat, "isolacao_principal", None)) if self._item_ativo("isolacao_principal") else None
        fita_semicondutiva = (
            ov.get("fita_semicondutiva") if "fita_semicondutiva" in ov else getattr(mat, "fita_semicondutiva", None)
        ) if self._item_ativo("fita_semicondutiva") else None
        fita_condutiva = (ov.get("fita_condutiva") if "fita_condutiva" in ov else getattr(mat, "fita_condutiva", None)) if self._item_ativo("fita_condutiva") else None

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
            "tipo_bobinado": tipo_bobinado,
            "tipo_canal": tipo_canal,
            "politica_rolos_fita": self.politica_rolos_fita,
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

        calc_kwargs = {
            "condutor": condutor,
            "iso_espiras": iso_espiras,
            "iso_panqueca": iso_panqueca,
            "iso_principal": iso_principal,
            "iso_principal_cabeceira": getattr(mat, "isolacao_principal_cabeceira", None) if self._item_ativo("isolacao_principal") else None,
            "consolidacao_condutores": (ov.get("consolidacao_condutores") if "consolidacao_condutores" in ov else getattr(mat, "consolidacao_condutores", None)) if self._item_ativo("consolidacao_condutores") else None,
            "fita_condutiva": fita_condutiva,
            "fita_semicondutiva": fita_semicondutiva,
            "fita_fibra_vidro": fita_fibra_vidro,
            "armalon_adesivado": (ov.get("armalon_adesivado") if "armalon_adesivado" in ov else getattr(mat, "isolacao_antiaderente", None)) if self._item_ativo("isolacao_antiaderente") else None,
            "protecao_forma_sem_adesivo": (ov.get("protecao_forma_sem_adesivo") if "protecao_forma_sem_adesivo" in ov else getattr(mat, "protecao_forma_sem_adesivo", None)) if self._item_ativo("protecao_forma_sem_adesivo") else None,
            "tinta_acabamento": (ov.get("tinta_acabamento") if "tinta_acabamento" in ov else getattr(mat, "tinta_acabamento", None)) if self._item_ativo("tinta_acabamento") else None,
            "lamina_solda": getattr(mat, "lamina_solda", None) if self._item_ativo("lamina_solda") else None,
            "termoretratil": (ov.get("termoretratil") if "termoretratil" in ov else getattr(mat, "termorretratil", None)) if self._item_ativo("termorretratil") else None,
            "verniz_condutivo": verniz_condutivo,
            "verniz_semicondutivo": getattr(mat, "verniz_semicondutivo", None) if self._item_ativo("verniz_semicondutivo") else None,
            "resina_cy": (ov.get("resina_cy") if "resina_cy" in ov else getattr(mat, "resina_impregnacao", None)) if self._item_ativo("resina_impregnacao") else None,
            "resina_f": (ov.get("resina_f") if "resina_f" in ov else getattr(mat, "resina_acabamento", None)) if self._item_ativo("resina_acabamento") else None,
            "massa_enchimento": getattr(mat, "massa_enchimento", None) if self._item_ativo("massa_enchimento") else None,
            "massa_condutiva": (ov.get("massa_condutiva") if "massa_condutiva" in ov else getattr(mat, "massa_condutiva", None)) if self._item_ativo("massa_condutiva") else None,
            "silfoscoper": (ov.get("silfoscoper") if "silfoscoper" in ov else getattr(mat, "material_solda", None)) if self._item_ativo("material_solda") else None,
            "politica_impregnacao": politica_impregnacao,
        }

        calculos_variacoes = []
        detalhes_variacoes = []
        qtd_padrao_total = qtd_total
        qtd_total_efetiva = qtd_padrao_total
        lote_modo = "maquina"
        lote_invalido = False
        lote_mensagem_invalido = None
        lote_grupos: list[dict] | None = None

        if variacoes_ativas:
            try:
                preparados = preparar_variacoes_bobina(
                    variacoes_raw,
                    total_bobinas=qtd_base,
                    sobressalentes=sobressalente,
                    tipo_bobinado=tipo_bobinado,
                    espiras_por_bobina=dados_estator_dict["numero_espiras_por_bobina"],
                )
            except ValueError as exc:
                return {
                    "status": "incompleto",
                    "tipo": rotulo_tipo,
                    "mensagem": str(exc),
                    "pendencias": [{"lado": "Geral", "item": "Tamanhos de bobina", "motivo": str(exc), "tipo": "erro"}],
                    "tem_pendencias": True,
                }

            mapa_lote_grupos: dict[int, int] | None = None
            if self.lote_solicitado is not None:
                ids_esperados = [v["id"] for v in preparados if v.get("id") is not None]
                grupos_raw = self.lote_solicitado.get("grupos") if self.lote_solicitado.get("tipo") == "variacoes" else None
                if isinstance(grupos_raw, list) and len(ids_esperados) == len(preparados) and ids_esperados:
                    mapa_temp: dict[int, int] = {}
                    valido_lote = True
                    for item_g in grupos_raw:
                        if not isinstance(item_g, dict):
                            valido_lote = False
                            break
                        gid = _inteiro_estrito_lote(item_g.get("id"))
                        gqtd = _inteiro_estrito_lote(item_g.get("quantidade"))
                        if gid is None or gqtd is None or gid in mapa_temp:
                            valido_lote = False
                            break
                        mapa_temp[gid] = gqtd
                    if (
                        valido_lote
                        and set(mapa_temp.keys()) == set(ids_esperados)
                        and sum(mapa_temp.values()) > 0
                    ):
                        mapa_lote_grupos = mapa_temp
                        lote_modo = "simulado"
                    else:
                        lote_invalido = True
                        lote_mensagem_invalido = (
                            "O lote salvo na sessão referencia tamanhos de bobina alterados ou removidos. "
                            "Aplique uma nova quantidade ou volte ao padrão da máquina."
                        )
                else:
                    lote_invalido = True
                    lote_mensagem_invalido = (
                        "O lote salvo na sessão não corresponde às variações atuais da máquina. "
                        "Aplique uma nova quantidade ou volte ao padrão da máquina."
                    )

            lote_grupos = []
            preparados_ativos = []
            for variacao in preparados:
                qtd_aplicada_grupo = (
                    mapa_lote_grupos[variacao["id"]]
                    if mapa_lote_grupos is not None
                    else variacao["quantidade_total"]
                )
                lote_grupos.append({
                    "id": variacao["id"],
                    "ordem": variacao["ordem"],
                    "nome": f"Bobina {variacao['ordem']}",
                    "passo": variacao["passo"],
                    "padrao_base": variacao["quantidade"],
                    "sobressalentes_padrao": variacao["quantidade_sobressalentes"],
                    "padrao_total": variacao["quantidade_total"],
                    "aplicada": qtd_aplicada_grupo,
                })
                if qtd_aplicada_grupo <= 0:
                    continue
                if mapa_lote_grupos is not None:
                    variacao_efetiva = {
                        **variacao,
                        "quantidade": qtd_aplicada_grupo,
                        "quantidade_sobressalentes": 0,
                        "quantidade_total": qtd_aplicada_grupo,
                    }
                else:
                    variacao_efetiva = variacao
                preparados_ativos.append(variacao_efetiva)

            qtd_total_efetiva = sum(v["quantidade_total"] for v in preparados_ativos)

            for variacao in preparados_ativos:
                croqui_variacao = {
                    "croqui_j": variacao["cabeceira_a_mm"],
                    "croqui_k": variacao["parte_reta_mm"],
                    "croqui_l": variacao["cabeceira_b_mm"],
                    "croqui_ponta": variacao["ponta_mm"],
                }
                dados_estator_variacao = {
                    **dados_estator_dict,
                    "numero_bobinas": variacao["quantidade_total"],
                }
                calculo_variacao = BobinaMultiespira(
                    dados_estator=dados_estator_variacao,
                    dados_geometricos=dados_geom_dict,
                    dados_croqui=croqui_variacao,
                    parametros=parametros,
                    **calc_kwargs,
                )
                calculos_variacoes.append(calculo_variacao)
                detalhes_variacoes.append({
                    "id": variacao["id"],
                    "ordem": variacao["ordem"],
                    "nome": f"Bobina {variacao['ordem']}",
                    "passo": variacao["passo"],
                    "quantidade": variacao["quantidade"],
                    "quantidade_sobressalentes": variacao["quantidade_sobressalentes"],
                    "quantidade_total": variacao["quantidade_total"],
                    "parte_reta_mm": variacao["parte_reta_mm"],
                    "cabeceira_a_mm": variacao["cabeceira_a_mm"],
                    "cabeceira_b_mm": None if tipo_bobinado == "cavalete" else variacao["cabeceira_b_mm"],
                    "raio_cabeceira_mm": variacao["raio_cabeceira_mm"],
                    "comprimento_espira_media_mm": calculo_variacao.comprimento_espira_media_mm,
                    "comprimento_cobre_por_bobina_mm": calculo_variacao.comprimento_total_cobre_mm,
                    "ponta_mm": variacao["ponta_mm"],
                    "peso_cobre_por_bobina_kg": calculo_variacao.resultado_cobre.get("peso_barra_kg"),
                    "peso_cobre_total_kg": calculo_variacao.peso_cobre_total_kg,
                    "peso_cobre_total_margem_kg": calculo_variacao.peso_cobre_total_margem_kg,
                })
            calc = calculos_variacoes[0]
            consolidado = self._consolidar_fundo_topo(
                calculos_variacoes,
                politica_rolos_fita=self.politica_rolos_fita,
                is_multiespira=True,
            )
            pendencias_por_variacao = [
                {**pendencia, "lado": f"Bobina {variacao['ordem']} - Passo {variacao['passo']}"}
                for variacao, calculo_variacao in zip(preparados_ativos, calculos_variacoes)
                for pendencia in calculo_variacao.pendencias
            ]
        else:
            if self.lote_solicitado is not None:
                if self.lote_solicitado.get("tipo") == "bobinas":
                    q_sim = _inteiro_estrito_lote(self.lote_solicitado.get("quantidade"))
                    if q_sim is not None and q_sim >= 1:
                        qtd_total_efetiva = q_sim
                        lote_modo = "simulado"
                    else:
                        lote_invalido = True
                        lote_mensagem_invalido = (
                            "O lote salvo na sessão possui quantidade inválida. "
                            "Aplique uma nova quantidade ou volte ao padrão da máquina."
                        )
                else:
                    lote_invalido = True
                    lote_mensagem_invalido = (
                        "O lote salvo na sessão não corresponde ao tipo atual da máquina (bobina única). "
                        "Aplique uma nova quantidade ou volte ao padrão da máquina."
                    )

            dados_estator_efetivo = {
                **dados_estator_dict,
                "numero_bobinas": qtd_total_efetiva,
            }
            calc = BobinaMultiespira(
                dados_estator=dados_estator_efetivo,
                dados_geometricos=dados_geom_dict,
                dados_croqui=dados_croqui_dict,
                parametros=parametros,
                **calc_kwargs,
            )
            calculos_variacoes = [calc]
            consolidado = self._consolidar_fundo_topo(
                calc,
                None,
                politica_rolos_fita=self.politica_rolos_fita,
                is_multiespira=True,
            )
            pendencias_por_variacao = [{**p, "lado": "Bobina Multiespira"} for p in calc.pendencias]

        lote_info = {
            "modo": lote_modo,
            "tipo": "variacoes" if variacoes_ativas else "bobinas",
            "unidade_singular": "bobina",
            "unidade_plural": "bobinas",
            "quantidade_padrao_base": qtd_base,
            "sobressalentes_padrao": sobressalente,
            "quantidade_padrao_total": qtd_padrao_total,
            "quantidade_aplicada": qtd_total_efetiva,
            "descricao_padrao": _descrever_padrao_lote(
                qtd_base, sobressalente, qtd_padrao_total, "bobina", "bobinas"
            ),
            "invalido": lote_invalido,
            "mensagem_invalido": lote_mensagem_invalido,
        }
        if variacoes_ativas and lote_grupos is not None:
            lote_info["grupos"] = lote_grupos

        pendencias = self._filtrar_pendencias_por_escopo(pendencias_por_variacao)

        resultado = {
            "status": "ok",
            "tipo": rotulo_tipo,
            "politica_rolos_fita": self.politica_rolos_fita,
            "impregnacao": politica_impregnacao,
            "is_multiespira": True,
            "quantidade_barras_considerada": qtd_total_efetiva,
            "barras_iguais": True,
            "fundo": calc,
            "topo": None,
            "eletrica": self._calcular_indicadores_eletricos(ctx_eletrica, calc),
            "consolidado": consolidado,
            "pendencias": pendencias,
            "tem_pendencias": len(pendencias) > 0,
            "lote": lote_info,
        }
        if variacoes_ativas:
            resultado["variacoes_bobinas"] = detalhes_variacoes
        resultado["insumos_corte_condutores"] = calcular_insumos_corte_bobinas(
            qtd_total_efetiva,
        )
        resultado["visualizacao"] = construir_visualizacao_bobinagem(resultado)
        anexar_memorias_calculo(
            resultado,
            calculos_variacoes=calculos_variacoes if variacoes_ativas else None,
            detalhes_variacoes=detalhes_variacoes if variacoes_ativas else None,
        )
        if variacoes_ativas and self.fonte == "maquina" and (
            tipo_bobinado == "cavalete" or self.politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA
        ):
            resultado["resultados_por_variacao"] = [
                {
                    **detalhes,
                    "dados": {
                        "n_bobinas": calculo.n_bobinas,
                        "n_barras": calculo.n_barras,
                        "comprimento_total_cobre_mm": calculo.comprimento_total_cobre_mm,
                        "largura_barra_isolada_mm": calculo.largura_barra_isolada_mm,
                        "altura_barra_isolada_reta_mm": calculo.altura_barra_isolada_reta_mm,
                        **{
                            chave: dict(consumo)
                            for chave, consumo in vars(calculo).items()
                            if chave.startswith("resultado_") and isinstance(consumo, dict)
                        },
                    },
                }
                for detalhes, calculo in zip(detalhes_variacoes, calculos_variacoes)
            ]
        return resultado


# Alias de retrocompatibilidade para o app orcamento
CompiladorCalculosOrcamento = CompiladorCalculos
