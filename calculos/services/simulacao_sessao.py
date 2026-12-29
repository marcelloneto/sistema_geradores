CHAVE_SIMULACOES = "simulacoes_calculos_por_maquina"
_CHAVE_LEGADA = "simulacao_calculos"

CAMPOS_SIMULACAO = (
    "processo_impregnacao",
    "condutor_fundo_id",
    "condutor_topo_id",
    "iso_condutores_id",
    "iso_panqueca_id",
    "iso_espiras_id",
    "iso_principal_id",
    "armalon_adesivado_id",
    "protecao_forma_sem_adesivo_id",
    "fita_condutiva_id",
    "fita_semicondutiva_id",
    "fita_fibra_vidro_id",
    "verniz_condutivo_id",
    "consolidacao_condutores_id",
    "resina_cy_id",
    "resina_f_id",
    "tinta_acabamento_id",
    "massa_condutiva_id",
    "termoretratil_id",
    "silfoscoper_id",
    "folga_ranhura_mm",
    "coeficiente_seguranca",
    "sobreposicao_iso_principal_pct",
    "sobreposicao_iso_panqueca_pct",
    "sobreposicao_semicondutiva_pct",
    "comprimento_semicondutiva_cabeceira_mm",
    "sobreposicao_fibra_vidro_pct",
)


def chave_simulacao(os_id, maquina_id):
    return f"{os_id}:{maquina_id}"


class SimulacaoSessao:
    """Guarda os valores temporários de uma máquina no contexto da OS."""

    def __init__(self, sessao, ordem, maquina):
        self.sessao = sessao
        self.chave = chave_simulacao(ordem.pk, maquina.pk) if ordem and maquina else None
        self.numero_legado = ordem.numero if self.chave and ordem.maquina_id == maquina.pk else None

    def _legada(self):
        dados = self.sessao.get(_CHAVE_LEGADA, {})
        if isinstance(dados, dict) and self.numero_legado and dados.get("os_numero") == self.numero_legado:
            return {campo: valor for campo, valor in dados.items() if campo != "os_numero"}
        return None

    def ler(self):
        if not self.chave:
            return {}
        simulacoes = self.sessao.get(CHAVE_SIMULACOES, {})
        return simulacoes[self.chave] if self.chave in simulacoes else (self._legada() or {})

    def salvar(self, dados):
        if not self.chave:
            return
        simulacoes = self.sessao.get(CHAVE_SIMULACOES, {}).copy()
        if dados:
            simulacoes[self.chave] = dados
        else:
            simulacoes.pop(self.chave, None)
        self.sessao[CHAVE_SIMULACOES] = simulacoes
        if self._legada() is not None:
            self.sessao.pop(_CHAVE_LEGADA, None)
