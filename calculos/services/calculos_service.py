from decimal import Decimal, InvalidOperation
from calculos.calculos.compilador import CompiladorCalculos
from materiais.models import Condutor, Fita, Isolacao, MaterialSolda, ResinaVerniz, Termorretratil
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

    def _montar_overrides(self) -> dict:
        if not self.maquina:
            return {}

        mat_topo, mat_fundo, mat = self._obter_materiais_por_posicao()
        geom = getattr(self.maquina, "dados_geometricos", None)
        sim = self.request.session.get("simulacao_calculos", {})
        cond_fundo = self._obter_obj_ou_padrao(Condutor, "condutor_fundo_id", getattr(mat_fundo, "condutor", None))
        cond_topo = self._obter_obj_ou_padrao(
            Condutor,
            "condutor_topo_id",
            getattr(mat_topo, "condutor", None) or getattr(mat_topo, "condutor_topo", None) or cond_fundo,
        )

        overrides = {
            "condutor_fundo": cond_fundo,
            "condutor_topo": cond_topo,
            "iso_panqueca": self._obter_obj_ou_padrao(Isolacao, "iso_panqueca_id", getattr(mat, "isolacao_panqueca", None)),
            "iso_condutores": self._obter_obj_ou_padrao(Isolacao, "iso_condutores_id", getattr(mat, "isolacao_condutores", None)),
            "iso_principal": self._obter_obj_ou_padrao(Isolacao, "iso_principal_id", getattr(mat, "isolacao_principal", None)),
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

        return overrides

    def compilar(self) -> dict | None:
        if not self.maquina:
            return None
        overrides = self._montar_overrides()
        return CompiladorCalculos(maquina=self.maquina, overrides=overrides).executar()

    def contexto_base(self) -> dict:
        calculos = self.compilar()
        overrides = self._montar_overrides()
        _, _, mat = self._obter_materiais_por_posicao()

        return {
            "ordens": self.ordens,
            "ordem_selecionada": self.ordem_selecionada,
            "maquina": self.maquina,
            "secao": self.secao,
            "calculos": calculos,
            "overrides": overrides,
            "coeficiente_seguranca": overrides.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.10")),
            "folga_ran": overrides.get("folga_ranhura_mm", Decimal("0")),
            "sobreposicao": overrides.get("sobreposicao_iso_principal_pct") or getattr(mat, "sobreposicao_iso_principal", Decimal("50")),
            # Catálogos para os selects de simulação
            "opcoes_condutor": Condutor.objects.filter(ativo=True).order_by("nome"),
            "opcoes_isolacao": Isolacao.objects.filter(ativo=True).order_by("nome"),
            "opcoes_fitas": Fita.objects.filter(ativo=True).order_by("nome"),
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