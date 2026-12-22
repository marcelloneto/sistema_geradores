from decimal import Decimal, InvalidOperation
from calculos.calculos.compilador import CompiladorCalculos
from calculos.calculos.rolos_fita import POLITICA_ROLOS_PERDA_FIXA
from materiais.models import Condutor, Fita, Isolacao, MaterialSolda, ResinaVerniz, Termorretratil
from materiais.services.finalidades_service import (
    descrever_incompatibilidade,
    filtrar_materiais_por_campo,
    filtrar_materiais_por_finalidade,
    material_compativel_com_campo,
    material_compativel_com_finalidades,
    obter_finalidades_efetivas,
)
from operacao.services.ordem_service import OrdemService


class CalculosMaquinaService:
    """
    Service central do app `calculos`.
    Coordena a OS selecionada, simulações temporárias na sessão e formatação
    dos resultados do `CompiladorCalculos` para os templates em grade de 3 colunas.
    """

    def __init__(self, request, secao: str):
        self.request = request
        self.secao = secao
        self.ordem_service = OrdemService("calculos")
        self.ordens = self.ordem_service.listar_ordens()
        self.ordem_selecionada = self.ordem_service.obter_ordem_selecionada(request)
        self.maquina = getattr(self.ordem_selecionada, "maquina", None)

        self._sincronizar_sessao()

    def _sincronizar_sessao(self):
        sim = self.request.session.setdefault("simulacao_calculos", {})
        os_num = getattr(self.ordem_selecionada, "numero", None)
        if sim.get("os_numero") != os_num:
            self.request.session["simulacao_calculos"] = {"os_numero": os_num}
            self.request.session.modified = True

    def processar_post(self):
        if self.request.method != "POST":
            return
        sim = self.request.session.setdefault("simulacao_calculos", {})
        for chave, valor in self.request.POST.items():
            if chave != "csrfmiddlewaretoken":
                sim[chave] = valor
        self.request.session.modified = True

    def _obter_obj_ou_padrao(self, model_cls, chave_sessao: str, obj_padrao):
        sim = self.request.session.get("simulacao_calculos", {})
        if chave_sessao in sim:
            val = sim[chave_sessao]
            if val in ("", "-1", None):
                return None
            return model_cls.objects.filter(pk=val).first()
        return obj_padrao

    def _obter_materiais_por_posicao(self):
        if not self.maquina:
            return None, None, None
        estator = getattr(self.maquina, "dados_estator", None)
        eh_multiespiras = bool(estator and estator.tipo_bobina == "multiespiras")
        qs = self.maquina.materiais_bobinagem.all()
        if eh_multiespiras:
            mat_unica = qs.filter(posicao="unica").first() or getattr(self.maquina, "dados_bobinagem_roebel", None)
            return mat_unica, mat_unica, mat_unica
        mat_topo = qs.filter(posicao="topo").first() or getattr(self.maquina, "dados_bobinagem_roebel", None)
        mat_fundo = qs.filter(posicao="fundo").first() or mat_topo
        return mat_topo, mat_fundo, (mat_topo or mat_fundo)

    def eh_multiespiras(self) -> bool:
        if not self.maquina:
            return False
        estator = getattr(self.maquina, "dados_estator", None)
        return bool(estator and estator.tipo_bobina == "multiespiras")

    def obter_definicao_lote_maquina(self) -> dict | None:
        if not self.maquina:
            return None
        estator = getattr(self.maquina, "dados_estator", None)
        if not estator:
            return None
        if estator.tipo_bobina == "barra_roebel":
            return {"tipo": "roebel"}
        if estator.tipo_bobina == "multiespiras":
            if getattr(estator, "possui_varios_tamanhos_bobina", False):
                ids = list(estator.variacoes_bobinas.values_list("id", flat=True))
                return {"tipo": "variacoes", "ids": ids}
            return {"tipo": "bobinas"}
        return None

    @staticmethod
    def _parse_int_lote(valor) -> int | None:
        if isinstance(valor, bool) or not isinstance(valor, int):
            return None
        if valor < 0 or valor > 1_000_000:
            return None
        return valor

    def validar_lote(self, lote_raw) -> tuple[dict | None, dict[str, str]]:
        """Valida a estrutura JSON de `lote` contra a máquina selecionada."""
        if lote_raw is None:
            return None, {}
        definicao = self.obter_definicao_lote_maquina()
        if not definicao:
            return None, {"lote": "A OS selecionada não possui máquina com dados do estator válidos."}
        if not isinstance(lote_raw, dict):
            return None, {"lote": "Formato inválido para a quantidade do lote."}

        tipo_esperado = definicao["tipo"]
        tipo_enviado = lote_raw.get("tipo")
        if tipo_enviado != tipo_esperado:
            return None, {"lote": f"Tipo de lote incompatível com a máquina selecionada (esperado '{tipo_esperado}')."}

        if tipo_esperado == "bobinas":
            if "quantidade" not in lote_raw:
                return None, {"lote.quantidade": "Informe a quantidade de bobinas."}
            qtd = self._parse_int_lote(lote_raw.get("quantidade"))
            if qtd is None or qtd < 1:
                return None, {"lote.quantidade": "Informe um número inteiro maior ou igual a 1 para bobinas."}
            return {"tipo": "bobinas", "quantidade": qtd}, {}

        if tipo_esperado == "roebel":
            erros: dict[str, str] = {}
            if "fundo" not in lote_raw:
                erros["lote.fundo"] = "Informe a quantidade de barras de fundo."
            if "topo" not in lote_raw:
                erros["lote.topo"] = "Informe a quantidade de barras de topo."
            fundo = self._parse_int_lote(lote_raw.get("fundo")) if "fundo" in lote_raw else None
            topo = self._parse_int_lote(lote_raw.get("topo")) if "topo" in lote_raw else None
            if "fundo" in lote_raw and fundo is None:
                erros["lote.fundo"] = "Barras de fundo deve ser um inteiro maior ou igual a zero."
            if "topo" in lote_raw and topo is None:
                erros["lote.topo"] = "Barras de topo deve ser um inteiro maior ou igual a zero."
            if not erros and (fundo + topo) <= 0:
                erros["lote"] = "Informe pelo menos uma barra entre fundo e topo."
            if erros:
                return None, erros
            return {"tipo": "roebel", "fundo": fundo, "topo": topo}, {}

        # tipo_esperado == "variacoes"
        ids_maquina = list(definicao.get("ids") or [])
        if not ids_maquina:
            return None, {"lote": "A máquina não possui variações de bobina cadastradas."}
        grupos_raw = lote_raw.get("grupos")
        if not isinstance(grupos_raw, list) or not grupos_raw:
            return None, {"lote.grupos": "Informe as quantidades de todas as variações da máquina."}

        erros_g: dict[str, str] = {}
        ids_vistos: set[int] = set()
        grupos_norm: list[dict[str, int]] = []
        set_maquina = set(ids_maquina)

        for indice, item in enumerate(grupos_raw):
            if not isinstance(item, dict):
                erros_g[f"lote.grupos.{indice}"] = "Cada variação deve informar id e quantidade."
                continue
            if "id" not in item or "quantidade" not in item:
                erros_g[f"lote.grupos.{indice}"] = "Informe id e quantidade para cada variação."
                continue
            gid = self._parse_int_lote(item.get("id"))
            gqtd = self._parse_int_lote(item.get("quantidade"))
            if gid is None or gid <= 0:
                erros_g[f"lote.grupos.{indice}"] = "ID da variação inválido."
                continue
            if gid not in set_maquina:
                erros_g[f"lote.grupos.{gid}"] = f"A variação {gid} não pertence à máquina desta OS."
                continue
            if gid in ids_vistos:
                erros_g[f"lote.grupos.{gid}"] = f"A variação {gid} foi informada mais de uma vez."
                continue
            if gqtd is None:
                erros_g[f"lote.grupos.{gid}"] = "A quantidade da variação deve ser um inteiro maior ou igual a zero."
                continue
            ids_vistos.add(gid)
            grupos_norm.append({"id": gid, "quantidade": gqtd})

        faltantes = set_maquina - ids_vistos
        if faltantes:
            erros_g["lote.grupos"] = "Envie todas as variações cadastradas na máquina, inclusive as zeradas."

        if not erros_g and sum(g["quantidade"] for g in grupos_norm) <= 0:
            erros_g["lote"] = "Informe quantidade maior que zero em pelo menos um tamanho de bobina."

        if erros_g:
            return None, erros_g

        ordem_ids = {gid: pos for pos, gid in enumerate(ids_maquina)}
        grupos_norm.sort(key=lambda g: ordem_ids.get(g["id"], 0))
        return {"tipo": "variacoes", "grupos": grupos_norm}, {}

    def _spec_isolacao_secundaria(self) -> tuple[str, frozenset[str], str]:
        """
        Retorna (chave_sessao, finalidades_aceitas, nome_campo_tecnico) conforme
        o tipo de bobina da máquina carregada:
        - Multiespiras: panqueca / entre_espiras
        - Roebel: condutores
        """
        if self.eh_multiespiras():
            return ("iso_panqueca_id", frozenset({"panqueca", "entre_espiras"}), "isolacao_panqueca")
        return ("iso_condutores_id", frozenset({"condutores"}), "isolacao_condutores")

    def validar_dados_simulacao(self, dados: dict) -> dict[str, str]:
        """
        Valida IDs de isolação enviados por POST antes de gravar ou usar na sessão.
        Rejeita IDs inexistentes, inválidos ou incompatíveis com a finalidade do campo.
        """
        erros: dict[str, str] = {}
        chave_sec, fins_sec, campo_sec = self._spec_isolacao_secundaria()

        verificacoes_iso = [
            ("iso_principal_id", frozenset({"principal"}), "isolacao_principal"),
            (chave_sec, fins_sec, campo_sec),
            ("armalon_adesivado_id", frozenset({"desmolde"}), "isolacao_antiaderente"),
            ("protecao_forma_sem_adesivo_id", frozenset({"desmolde"}), "protecao_forma_sem_adesivo"),
        ]
        if self.eh_multiespiras():
            verificacoes_iso.append(
                ("iso_espiras_id", frozenset({"entre_espiras", "condutores"}), "isolacao_condutores")
            )

        for chave_post, fins_aceitas, campo_tecnico in verificacoes_iso:
            if chave_post not in dados:
                continue
            val = dados.get(chave_post)
            if val in ("", "-1", None):
                continue
            try:
                pk = int(str(val).strip())
            except (TypeError, ValueError):
                erros[chave_post] = f"ID inválido para {campo_tecnico}."
                continue
            iso = Isolacao.objects.filter(pk=pk).first()
            if iso is None:
                erros[chave_post] = f"Isolação (ID {pk}) não encontrada para {campo_tecnico}."
                continue
            if not material_compativel_com_finalidades(iso, fins_aceitas, modelo_esperado="Isolacao"):
                erros[chave_post] = descrever_incompatibilidade(iso, campo_tecnico)
            elif chave_post == "protecao_forma_sem_adesivo_id" and getattr(iso, "adesivado", False):
                erros[chave_post] = "Armalon sem adesivo: selecione um material sem adesivo."

        verificacoes_fita = [
            ("fita_condutiva_id", frozenset({"condutiva"}), "fita_condutiva"),
            ("fita_semicondutiva_id", frozenset({"semicondutiva"}), "fita_semicondutiva"),
            ("fita_fibra_vidro_id", frozenset({"cadarco", "acabamento"}), "cadarco_fibra_vidro"),
        ]
        for chave_post, fins_aceitas, campo_tecnico in verificacoes_fita:
            if chave_post not in dados:
                continue
            val = dados.get(chave_post)
            if val in ("", "-1", None):
                continue
            try:
                pk = int(str(val).strip())
            except (TypeError, ValueError):
                erros[chave_post] = f"ID inválido para {campo_tecnico}."
                continue
            fita = Fita.objects.filter(pk=pk).first()
            if fita is None:
                erros[chave_post] = f"Fita (ID {pk}) não encontrada para {campo_tecnico}."
                continue
            if not material_compativel_com_finalidades(fita, fins_aceitas, modelo_esperado="Fita"):
                erros[chave_post] = descrever_incompatibilidade(fita, campo_tecnico)

        if "lote" in dados:
            _, erros_lote = self.validar_lote(dados.get("lote"))
            erros.update(erros_lote)

        return erros

    def _obter_isolacao_validada(
        self,
        chave_sessao: str,
        obj_padrao,
        fins_aceitas: frozenset[str],
        campo_tecnico: str,
        selecoes_legadas: dict,
    ):
        """
        Resolve o objeto de isolação da sessão ou do cadastro da máquina,
        validando sua finalidade. Seleções antigas incompatíveis NÃO são
        aceitas como válidas no cálculo e são sinalizadas em `selecoes_legadas`.
        """
        sim = self.request.session.get("simulacao_calculos", {})
        if chave_sessao in sim:
            val = sim[chave_sessao]
            if val in ("", "-1", None):
                return None
            try:
                pk = int(str(val).strip())
            except (TypeError, ValueError):
                return None
            obj = Isolacao.objects.filter(pk=pk).first()
        else:
            obj = obj_padrao

        if obj is None:
            return None

        if not material_compativel_com_finalidades(obj, fins_aceitas, modelo_esperado="Isolacao"):
            selecoes_legadas[chave_sessao] = {
                "id": obj.id,
                "codigo": getattr(obj, "codigo_material", "") or "",
                "nome": obj.nome,
                "finalidades": sorted(obter_finalidades_efetivas(obj)),
                "mensagem": descrever_incompatibilidade(obj, campo_tecnico),
            }
            return None

        return obj

    def _montar_overrides(self) -> tuple[dict, dict]:
        if not self.maquina:
            return {}, {}

        mat_topo, mat_fundo, mat = self._obter_materiais_por_posicao()
        geom = getattr(self.maquina, "dados_geometricos", None)
        sim = self.request.session.get("simulacao_calculos", {})
        cond_fundo = self._obter_obj_ou_padrao(Condutor, "condutor_fundo_id", getattr(mat_fundo, "condutor", None))
        cond_topo = self._obter_obj_ou_padrao(
            Condutor,
            "condutor_topo_id",
            getattr(mat_topo, "condutor", None) or getattr(mat_topo, "condutor_topo", None) or cond_fundo,
        )

        selecoes_legadas: dict = {}
        iso_principal = self._obter_isolacao_validada(
            "iso_principal_id",
            getattr(mat, "isolacao_principal", None),
            frozenset({"principal"}),
            "isolacao_principal",
            selecoes_legadas,
        )
        if self.eh_multiespiras():
            iso_panqueca = self._obter_isolacao_validada(
                "iso_panqueca_id",
                getattr(mat, "isolacao_panqueca", None),
                frozenset({"panqueca", "entre_espiras"}),
                "isolacao_panqueca",
                selecoes_legadas,
            )
            iso_espiras = self._obter_isolacao_validada(
                "iso_espiras_id",
                getattr(mat, "isolacao_condutores", None),
                frozenset({"entre_espiras", "condutores"}),
                "isolacao_condutores",
                selecoes_legadas,
            )
            iso_condutores = None
        else:
            if "iso_condutores_id" in sim:
                iso_condutores = self._obter_isolacao_validada(
                    "iso_condutores_id",
                    getattr(mat, "isolacao_condutores", None),
                    frozenset({"condutores"}),
                    "isolacao_condutores",
                    selecoes_legadas,
                )
                definir_override_iso_condutores = True
            else:
                mat_topo_iso = getattr(mat_topo, "isolacao_condutores", None) if mat_topo is not None else None
                mat_fundo_iso = getattr(mat_fundo, "isolacao_condutores", None) if mat_fundo is not None else None
                if (
                    mat_topo_iso is not None
                    and mat_fundo_iso is not None
                    and getattr(mat_topo_iso, "pk", None) != getattr(mat_fundo_iso, "pk", None)
                ):
                    iso_condutores = self._obter_isolacao_validada(
                        "iso_condutores_id",
                        mat_topo_iso,
                        frozenset({"condutores"}),
                        "isolacao_condutores",
                        selecoes_legadas,
                    )
                    # Preserva materiais distintos de fundo e topo quando não há simulação ativa
                    definir_override_iso_condutores = False
                else:
                    iso_condutores = self._obter_isolacao_validada(
                        "iso_condutores_id",
                        getattr(mat, "isolacao_condutores", None),
                        frozenset({"condutores"}),
                        "isolacao_condutores",
                        selecoes_legadas,
                    )
                    definir_override_iso_condutores = True
            iso_panqueca = None
            iso_espiras = None

        armalon_adesivado = self._obter_isolacao_validada(
            "armalon_adesivado_id",
            getattr(mat, "isolacao_antiaderente", None),
            frozenset({"desmolde"}),
            "isolacao_antiaderente",
            selecoes_legadas,
        )
        protecao_sem_adesivo = self._obter_isolacao_validada(
            "protecao_forma_sem_adesivo_id",
            getattr(mat, "protecao_forma_sem_adesivo", None),
            frozenset({"desmolde"}),
            "protecao_forma_sem_adesivo",
            selecoes_legadas,
        )

        overrides = {
            "condutor_fundo": cond_fundo,
            "condutor_topo": cond_topo,
            "iso_panqueca": iso_panqueca,
            "iso_espiras": iso_espiras,
            **({"iso_condutores": iso_condutores} if (self.eh_multiespiras() or definir_override_iso_condutores) else {}),
            "iso_principal": iso_principal,
            "armalon_adesivado": armalon_adesivado,
            "protecao_forma_sem_adesivo": protecao_sem_adesivo,
            "fita_condutiva": self._obter_obj_ou_padrao(Fita, "fita_condutiva_id", getattr(mat, "fita_condutiva", None)),
            "fita_semicondutiva": self._obter_obj_ou_padrao(Fita, "fita_semicondutiva_id", getattr(mat, "fita_semicondutiva", None)),
            "fita_fibra_vidro": self._obter_obj_ou_padrao(
                Fita,
                "fita_fibra_vidro_id",
                getattr(mat, "cadarco_fibra_vidro", None) or getattr(mat, "fita_acabamento", None),
            ),
            "verniz_condutivo": self._obter_obj_ou_padrao(ResinaVerniz, "verniz_condutivo_id", getattr(mat, "verniz_condutivo", None)),
            "consolidacao_condutores": self._obter_obj_ou_padrao(ResinaVerniz, "consolidacao_condutores_id", getattr(mat, "consolidacao_condutores", None)),
            "resina_cy": self._obter_obj_ou_padrao(ResinaVerniz, "resina_cy_id", getattr(mat, "resina_impregnacao", None)),
            "resina_f": self._obter_obj_ou_padrao(ResinaVerniz, "resina_f_id", getattr(mat, "resina_acabamento", None)),
            "tinta_acabamento": self._obter_obj_ou_padrao(ResinaVerniz, "tinta_acabamento_id", getattr(mat, "tinta_acabamento", None)),
            "massa_condutiva": self._obter_obj_ou_padrao(ResinaVerniz, "massa_condutiva_id", getattr(mat, "massa_condutiva", None)),
            "termoretratil": self._obter_obj_ou_padrao(Termorretratil, "termoretratil_id", getattr(mat, "termorretratil", None)),
            "silfoscoper": self._obter_obj_ou_padrao(MaterialSolda, "silfoscoper_id", getattr(mat, "material_solda", None)),
        }

        folga_sim = self._parse_decimal(sim.get("folga_ranhura_mm"))
        if folga_sim is not None:
            overrides["folga_ranhura_mm"] = folga_sim
        elif geom and geom.folga_ranhura is not None:
            overrides["folga_ranhura_mm"] = geom.folga_ranhura

        for chave_param in (
            "coeficiente_seguranca",
            "sobreposicao_iso_principal_pct",
            "sobreposicao_iso_panqueca_pct",
            "sobreposicao_semicondutiva_pct",
            "comprimento_semicondutiva_cabeceira_mm",
            "sobreposicao_fibra_vidro_pct",
        ):
            val_param = self._parse_decimal(sim.get(chave_param))
            if val_param is not None:
                overrides[chave_param] = val_param

        return overrides, selecoes_legadas

    def compilar(self, overrides: dict | None = None) -> dict | None:
        if not self.maquina:
            return None
        if overrides is None:
            overrides, _ = self._montar_overrides()
        sim = self.request.session.get("simulacao_calculos", {})
        lote_sessao = sim.get("lote") if isinstance(sim.get("lote"), dict) else None
        return CompiladorCalculos(
            maquina=self.maquina,
            overrides=overrides,
            politica_rolos_fita=POLITICA_ROLOS_PERDA_FIXA,
            lote=lote_sessao,
        ).executar()

    def contexto_base(self) -> dict:
        overrides, selecoes_legadas = self._montar_overrides()
        calculos = self.compilar(overrides=overrides)
        _, _, mat = self._obter_materiais_por_posicao()

        isolacoes_ativas = list(Isolacao.objects.filter(ativo=True).order_by("nome"))
        fitas_ativas = list(Fita.objects.filter(ativo=True).order_by("nome"))
        opcoes_isolacao_principal = filtrar_materiais_por_campo(
            isolacoes_ativas, "isolacao_principal"
        )
        _, fins_sec, _ = self._spec_isolacao_secundaria()
        opcoes_isolacao_secundaria = filtrar_materiais_por_finalidade(
            isolacoes_ativas, fins_sec, modelo_esperado="Isolacao"
        )
        opcoes_isolacao_espiras = filtrar_materiais_por_finalidade(
            isolacoes_ativas, frozenset({"entre_espiras", "condutores"}), modelo_esperado="Isolacao"
        )
        opcoes_armalon_adesivado = filtrar_materiais_por_campo(
            isolacoes_ativas, "isolacao_antiaderente"
        )
        opcoes_armalon_sem_adesivo = [
            iso
            for iso in filtrar_materiais_por_campo(isolacoes_ativas, "protecao_forma_sem_adesivo")
            if not getattr(iso, "adesivado", False)
        ]
        opcoes_fita_condutiva = filtrar_materiais_por_campo(fitas_ativas, "fita_condutiva")
        opcoes_fita_semicondutiva = filtrar_materiais_por_campo(fitas_ativas, "fita_semicondutiva")
        opcoes_fita_fibra_vidro = filtrar_materiais_por_campo(fitas_ativas, "cadarco_fibra_vidro")

        sim_sessao = self.request.session.get("simulacao_calculos", {})
        tem_simulacao_ativa = any(k != "os_numero" for k in sim_sessao.keys())
        estator = getattr(self.maquina, "dados_estator", None) if self.maquina else None
        barras_iguais_estator = bool(getattr(estator, "barras_topo_fundo_iguais", True))

        return {
            "ordens": self.ordens,
            "ordem_selecionada": self.ordem_selecionada,
            "maquina": self.maquina,
            "secao": self.secao,
            "calculos": calculos,
            "overrides": overrides,
            "selecoes_legadas": selecoes_legadas,
            "eh_multiespiras": self.eh_multiespiras(),
            "tem_simulacao_ativa": tem_simulacao_ativa,
            "barras_iguais_estator": barras_iguais_estator,
            "coeficiente_seguranca": overrides.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.10")),
            "folga_ran": overrides.get("folga_ranhura_mm", Decimal("0")),
            "sobreposicao": overrides.get("sobreposicao_iso_principal_pct") or getattr(mat, "sobreposicao_iso_principal", Decimal("50")),
            "sobreposicao_panqueca": overrides.get("sobreposicao_iso_panqueca_pct") or getattr(mat, "sobreposicao_iso_panqueca", Decimal("50")),
            "sobreposicao_semicondutiva": overrides.get("sobreposicao_semicondutiva_pct") or getattr(mat, "sobreposicao_semicondutiva", Decimal("50")),
            "comp_semicondutiva_cab": overrides.get("comprimento_semicondutiva_cabeceira_mm") or getattr(mat, "comprimento_semicondutiva_cabeceira_mm", Decimal("200")),
            "sobreposicao_fibra_vidro": overrides.get("sobreposicao_fibra_vidro_pct") or getattr(mat, "sobreposicao_fibra_vidro", Decimal("30")),
            # Catálogos para os selects de simulação (filtrados por finalidade)
            "opcoes_condutor": Condutor.objects.filter(ativo=True).order_by("nome"),
            "opcoes_isolacao_principal": opcoes_isolacao_principal,
            "opcoes_isolacao_secundaria": opcoes_isolacao_secundaria,
            "opcoes_isolacao_espiras": opcoes_isolacao_espiras,
            "opcoes_armalon_adesivado": opcoes_armalon_adesivado,
            "opcoes_armalon_sem_adesivo": opcoes_armalon_sem_adesivo,
            "opcoes_fita_condutiva": opcoes_fita_condutiva,
            "opcoes_fita_semicondutiva": opcoes_fita_semicondutiva,
            "opcoes_fita_fibra_vidro": opcoes_fita_fibra_vidro,
            "opcoes_vernizes": ResinaVerniz.objects.filter(ativo=True).exclude(
                sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA
            ).order_by("nome"),
            "opcoes_termoretratil": Termorretratil.objects.filter(ativo=True).order_by("nome"),
            "opcoes_solda": MaterialSolda.objects.filter(ativo=True).order_by("nome"),
        }

    @staticmethod
    def _parse_decimal(valor, default=None):
        if valor is None:
            return default
        texto = str(valor).strip().replace(",", ".")
        if texto == "":
            return default
        try:
            return Decimal(texto)
        except InvalidOperation:
            return default