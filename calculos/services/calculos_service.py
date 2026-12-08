from decimal import Decimal, InvalidOperation
from calculos.calculos.compilador import CompiladorCalculos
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

        verificacoes = [
            ("iso_principal_id", frozenset({"principal"}), "isolacao_principal"),
            (chave_sec, fins_sec, campo_sec),
        ]

        for chave_post, fins_aceitas, campo_tecnico in verificacoes:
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
            iso_condutores = None
        else:
            iso_condutores = self._obter_isolacao_validada(
                "iso_condutores_id",
                getattr(mat, "isolacao_condutores", None),
                frozenset({"condutores"}),
                "isolacao_condutores",
                selecoes_legadas,
            )
            iso_panqueca = None

        overrides = {
            "condutor_fundo": cond_fundo,
            "condutor_topo": cond_topo,
            "iso_panqueca": iso_panqueca,
            "iso_condutores": iso_condutores,
            "iso_principal": iso_principal,
            "fita_condutiva": self._obter_obj_ou_padrao(Fita, "fita_condutiva_id", getattr(mat, "fita_condutiva", None)),
            "fita_semicondutiva": self._obter_obj_ou_padrao(Fita, "fita_semicondutiva_id", getattr(mat, "fita_semicondutiva", None)),
            "fita_fibra_vidro": self._obter_obj_ou_padrao(
                Fita,
                "fita_fibra_vidro_id",
                getattr(mat, "cadarco_fibra_vidro", None) or getattr(mat, "fita_acabamento", None),
            ),
            "verniz_condutivo": self._obter_obj_ou_padrao(ResinaVerniz, "verniz_condutivo_id", getattr(mat, "verniz_condutivo", None)),
        }

        folga_sim = self._parse_decimal(sim.get("folga_ranhura_mm"))
        if folga_sim is not None:
            overrides["folga_ranhura_mm"] = folga_sim
        elif geom and geom.folga_ranhura is not None:
            overrides["folga_ranhura_mm"] = geom.folga_ranhura

        coef_sim = self._parse_decimal(sim.get("coeficiente_seguranca"))
        if coef_sim is not None:
            overrides["coeficiente_seguranca"] = coef_sim

        sobrep_sim = self._parse_decimal(sim.get("sobreposicao_iso_principal_pct"))
        if sobrep_sim is not None:
            overrides["sobreposicao_iso_principal_pct"] = sobrep_sim

        return overrides, selecoes_legadas

    def compilar(self, overrides: dict | None = None) -> dict | None:
        if not self.maquina:
            return None
        if overrides is None:
            overrides, _ = self._montar_overrides()
        return CompiladorCalculos(maquina=self.maquina, overrides=overrides).executar()

    def contexto_base(self) -> dict:
        overrides, selecoes_legadas = self._montar_overrides()
        calculos = self.compilar(overrides=overrides)
        _, _, mat = self._obter_materiais_por_posicao()

        isolacoes_ativas = list(Isolacao.objects.filter(ativo=True).order_by("nome"))
        opcoes_isolacao_principal = filtrar_materiais_por_campo(
            isolacoes_ativas, "isolacao_principal"
        )
        _, fins_sec, _ = self._spec_isolacao_secundaria()
        opcoes_isolacao_secundaria = filtrar_materiais_por_finalidade(
            isolacoes_ativas, fins_sec, modelo_esperado="Isolacao"
        )

        return {
            "ordens": self.ordens,
            "ordem_selecionada": self.ordem_selecionada,
            "maquina": self.maquina,
            "secao": self.secao,
            "calculos": calculos,
            "overrides": overrides,
            "selecoes_legadas": selecoes_legadas,
            "eh_multiespiras": self.eh_multiespiras(),
            "coeficiente_seguranca": overrides.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.10")),
            "folga_ran": overrides.get("folga_ranhura_mm", Decimal("0")),
            "sobreposicao": overrides.get("sobreposicao_iso_principal_pct") or getattr(mat, "sobreposicao_iso_principal", Decimal("50")),
            # Catálogos para os selects de simulação (filtrados por finalidade)
            "opcoes_condutor": Condutor.objects.filter(ativo=True).order_by("nome"),
            "opcoes_isolacao_principal": opcoes_isolacao_principal,
            "opcoes_isolacao_secundaria": opcoes_isolacao_secundaria,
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