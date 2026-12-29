from datetime import timedelta
from decimal import Decimal
from django.db import models
from django.utils import timezone
from cadastros.models import Cliente, Maquina, TipoAcionamento, TipoPlanta, Usinas
from cadastros.services.processo_impregnacao import ProcessoImpregnacao
from materiais.models import (
    Condutor,
    Fita,
    Isolacao,
    Material,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)


def validade_padrao():
    return timezone.localdate() + timedelta(days=30)


class Orcamento(models.Model):
    class TipoBobina(models.TextChoices):
        BARRA_ROEBEL = "barra_roebel", "Barra Roebel"
        MULTIESPIRAS = "multiespiras", "Bobina Multiespira"

    class TipoBobinado(models.TextChoices):
        IMBRICADO = "imbricado", "Imbricado"
        ONDULADO = "ondulado", "Ondulado"
        CAVALETE = "cavalete", "Cavalete"

    class TipoConstrucaoRoebel(models.TextChoices):
        SIMPLES = "simples", "Simples"
        DUPLA = "dupla", "Dupla"

    class Status(models.TextChoices):
        ATIVO = "ativo", "Ativo"
        APROVADO = "aprovado", "Aprovado"
        REPROVADO = "reprovado", "Reprovado"
        VENCIDO = "vencido", "Vencido"

    TipoPlanta = TipoPlanta
    TipoAcionamento = TipoAcionamento

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="orcamentos",
        verbose_name="Cliente"
    )

    maquina = models.ForeignKey(
        Maquina,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orcamentos",
        verbose_name="M?quina associada",
    )

    tipo_planta = models.CharField(
        "Tipo de planta",
        max_length=20,
        choices=TipoPlanta.choices,
        default=TipoPlanta.USINA,
    )

    usina = models.ForeignKey(
        Usinas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="orcamentos",
        verbose_name="Usina",
    )

    unidade_fabril = models.CharField(
        "Unidade / Planta",
        max_length=150,
        null=True,
        blank=True,
    )

    tag_equipamento = models.CharField(
        "TAG / Equipamento",
        max_length=120,
        null=True,
        blank=True,
    )

    tipo_acionamento = models.CharField(
        "Tipo de acionamento",
        max_length=30,
        choices=TipoAcionamento.choices,
        null=True,
        blank=True,
    )

    quantidade_barras = models.PositiveIntegerField(
        "Quantidade de barras / bobinas",
        default=1
    )

    tipo_bobina = models.CharField(
        "Tipo de bobina",
        max_length=20,
        choices=TipoBobina.choices
    )

    tipo_bobinado = models.CharField(
        "Tipo de bobinado",
        max_length=20,
        choices=TipoBobinado.choices,
        blank=True
    )

    tipo_construcao_roebel = models.CharField(
        "Constru\u00e7\u00e3o da Barra Roebel",
        max_length=10,
        choices=TipoConstrucaoRoebel.choices,
        default=TipoConstrucaoRoebel.SIMPLES,
    )

    status = models.CharField(
        "Status",
        max_length=20,
        choices=Status.choices,
        default=Status.ATIVO
    )

    data_criacao = models.DateTimeField("Data de criação", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)
    data_validade = models.DateField("Validade", default=validade_padrao)

    observacoes = models.TextField("Observações", blank=True)

    tensao_nominal_v = models.DecimalField(
        "Tensão nominal (V)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    processo_impregnacao = models.CharField(
        "Processo de impregnação",
        max_length=20,
        choices=ProcessoImpregnacao.choices,
        blank=True,
        default="",
        db_index=True,
    )

    escopo_setores = models.JSONField(
        "Setores selecionados no escopo",
        default=list,
        blank=True,
    )
    escopo_itens = models.JSONField(
        "Itens selecionados no escopo",
        default=list,
        blank=True,
    )

    class Meta:
        verbose_name = "Orçamento"
        verbose_name_plural = "Orçamentos"
        ordering = ("-data_criacao",)

    @property
    def esta_vencido(self):
        return self.status == self.Status.VENCIDO or (
            self.status == self.Status.ATIVO and self.data_validade < timezone.localdate()
        )

    def __str__(self):
        return f"ORC-{self.id:04d} | {self.cliente.nome}"


class DadosGeometricosRoebel(models.Model):
    class TipoParametroRanhura(models.TextChoices):
        FOLGA = "folga", "Folga na ranhura"
        ISOLACAO = "isolacao", "Espessura da isolação"

    orcamento = models.OneToOneField(
        Orcamento,
        on_delete=models.CASCADE,
        related_name="dados_roebel"
    )

    # --- BARRA DE FUNDO ---
    fundo_a = models.DecimalField("Fundo - Cabeceira superior A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_b = models.DecimalField("Fundo - Cabeceira inferior B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_c = models.DecimalField("Fundo - Ponta exposta inferior C (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_d = models.DecimalField("Fundo - Ponta exposta superior D (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_l = models.DecimalField("Fundo - Comprimento parte reta L (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    fundo_tipo_construcao_roebel = models.CharField(
        "Fundo - Constru\u00e7\u00e3o Roebel", max_length=10,
        choices=Orcamento.TipoConstrucaoRoebel.choices,
        default=Orcamento.TipoConstrucaoRoebel.SIMPLES,
    )
    fundo_comprimento_transposicao_mm = models.DecimalField(
        "Fundo - Comprimento por transposi\u00e7\u00e3o (mm)", max_digits=7, decimal_places=2, default=Decimal("40.00")
    )
    fundo_n_transposicao = models.PositiveIntegerField("Fundo - N\u00ba de transposi\u00e7\u00f5es", null=True, blank=True)
    fundo_num_condutores = models.PositiveIntegerField("Fundo - N\u00ba de condutores", null=True, blank=True)
    fundo_num_espiras = models.PositiveIntegerField("Fundo - Nº de espiras", null=True, blank=True)
    fundo_condutores_por_espira = models.PositiveIntegerField("Fundo - Nº de condutores por espira", null=True, blank=True)

    fundo_condutor = models.ForeignKey(
        Condutor,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Condutor - Barra de Fundo"
    )

    # --- BARRA DE TOPO ---
    topo_a = models.DecimalField("Topo - Cabeceira superior A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_b = models.DecimalField("Topo - Cabeceira inferior B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_c = models.DecimalField("Topo - Ponta exposta inferior C (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_d = models.DecimalField("Topo - Ponta exposta superior D (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_l = models.DecimalField("Topo - Comprimento parte reta L (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    topo_tipo_construcao_roebel = models.CharField(
        "Topo - Constru\u00e7\u00e3o Roebel", max_length=10,
        choices=Orcamento.TipoConstrucaoRoebel.choices,
        default=Orcamento.TipoConstrucaoRoebel.SIMPLES,
    )
    topo_comprimento_transposicao_mm = models.DecimalField(
        "Topo - Comprimento por transposi\u00e7\u00e3o (mm)", max_digits=7, decimal_places=2, default=Decimal("40.00")
    )
    topo_n_transposicao = models.PositiveIntegerField("Topo - N\u00ba de transposi\u00e7\u00f5es", null=True, blank=True)
    topo_num_condutores = models.PositiveIntegerField("Topo - N\u00ba de condutores", null=True, blank=True)
    topo_num_espiras = models.PositiveIntegerField("Topo - Nº de espiras", null=True, blank=True)
    topo_condutores_por_espira = models.PositiveIntegerField("Topo - Nº de condutores por espira", null=True, blank=True)

    topo_condutor = models.ForeignKey(
        Condutor,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Condutor - Barra de Topo"
    )

    tipo_canal = models.CharField(
        "Configuracao do canal", max_length=10,
        choices=[("cheia", "Ranhura cheia - uma perna"), ("duplo", "Canal duplo - duas pernas")],
        default="duplo",
    )

    # --- MEDIDAS DA RANHURA (mm) ---
    ranhura_a = models.DecimalField("Ranhura - altura total A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_b = models.DecimalField("Ranhura - largura B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_c = models.DecimalField("Ranhura - altura útil C (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_d = models.DecimalField("Ranhura - altura abertura D (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    tipo_parametro_ranhura = models.CharField(
        "Parâmetro adicional da ranhura",
        max_length=20,
        choices=TipoParametroRanhura.choices,
        default=TipoParametroRanhura.FOLGA
    )
    folga_ranhura = models.DecimalField("Folga na ranhura (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    espessura_isolacao = models.DecimalField("Espessura da isolação (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    # --- CROQUI BOBINA MULTIESPIRA (mm) ---
    croqui_j = models.DecimalField("Multiespira - Cabeceira lado ligação J (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_k = models.DecimalField("Multiespira - Parte reta K (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_l = models.DecimalField("Multiespira - Cabeceira lado oposto L (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_ponta = models.DecimalField("Multiespira - Pontas (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    passo = models.CharField("Passo", max_length=30, blank=True)
    numero_espiras = models.PositiveIntegerField("Multiespira - Nº de espiras por bobina", null=True, blank=True)
    condutores_por_espira = models.PositiveIntegerField("Multiespira - Numero de condutores por espira", null=True, blank=True)
    possui_varios_tamanhos_bobina = models.BooleanField("Possui varios tamanhos de bobina?", default=False)

    # --- SEÇÃO MANUAL DO FEIXE (MODO SEM CONDUTOR / REISOLAÇÃO) ---
    feixe_largura_mm = models.DecimalField("Largura do feixe nu (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    feixe_altura_mm = models.DecimalField("Altura do feixe nu (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "Dados Geométricos Roebel"
        verbose_name_plural = "Dados Geométricos Roebel"

    def __str__(self):
        return f"Geometria Roebel - {self.orcamento}"


class BobinaVariacaoOrcamento(models.Model):
    dados_roebel = models.ForeignKey(DadosGeometricosRoebel, on_delete=models.CASCADE, related_name="variacoes_bobinas")
    ordem = models.PositiveSmallIntegerField("Ordem", default=1)
    passo = models.CharField("Passo", max_length=30, blank=True)
    quantidade = models.PositiveIntegerField("Quantidade de bobinas", default=1)
    parte_reta_mm = models.DecimalField("Parte reta (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    cabeceira_a_mm = models.DecimalField("Cabeceira A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    cabeceira_b_mm = models.DecimalField("Cabeceira B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    raio_cabeceira_mm = models.DecimalField("Raio da cabeceira (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    ponta_mm = models.DecimalField("Pontas (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ("ordem", "id")
        constraints = [models.UniqueConstraint(fields=("dados_roebel", "ordem"), name="uniq_variacao_bobina_orcamento_ordem")]

    def __str__(self):
        return f"Bobina {self.ordem} - {self.dados_roebel.orcamento}"


class MateriaisOrcamentoRoebel(models.Model):
    orcamento = models.OneToOneField(
        Orcamento,
        on_delete=models.CASCADE,
        related_name="materiais_roebel"
    )

    # --- ISOLAMENTO ---
    isolacao_panqueca = models.ForeignKey(Isolacao, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    isolacao_condutores = models.ForeignKey(Isolacao, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    isolacao_entre_colunas = models.ForeignKey(
        Isolacao, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Isola\u00e7\u00e3o entre colunas (Roebel)",
    )
    isolacao_principal = models.ForeignKey(Isolacao, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    isolacao_antiaderente = models.ForeignKey(
        Isolacao,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Armalon adesivado"
    )

    protecao_forma_sem_adesivo = models.ForeignKey(
        Isolacao, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Armalon sem adesivo (prote\u00e7\u00e3o de forma)",
    )

    # --- CONSOLIDAÇÃO, RESINAS E MASSAS ---
    consolidacao_condutores = models.ForeignKey(ResinaVerniz, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    resina_impregnacao = models.ForeignKey(
        ResinaVerniz,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Resina de Impregnação (ex.: Resina CY)"
    )
    resina_acabamento = models.ForeignKey(
        ResinaVerniz,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Resina / Tinta de Acabamento (ex.: Resina F)"
    )
    tinta_acabamento = models.ForeignKey(
        ResinaVerniz, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Tinta",
    )
    massa_enchimento = models.ForeignKey(ResinaVerniz, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    massa_condutiva = models.ForeignKey(
        ResinaVerniz,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Massa Condutiva"
    )

    # --- SISTEMAS CONDUTIVO E SEMICONDUTIVO ---
    verniz_condutivo = models.ForeignKey(ResinaVerniz, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    fita_condutiva = models.ForeignKey(Fita, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    verniz_semicondutivo = models.ForeignKey(ResinaVerniz, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    fita_semicondutiva = models.ForeignKey(Fita, on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    # --- ACABAMENTO, PROTEÇÃO E AMARRAÇÃO ---
    fita_sacrificio = models.ForeignKey(Fita, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    cadarco_fibra_vidro = models.ForeignKey(Fita, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    fita_acabamento = models.ForeignKey(Fita, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    termorretratil = models.ForeignKey(
        Termorretratil,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Tubo Termorretrátil"
    )
    pavio_central = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    aros_amarracao = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    # --- SOLDA / BRASAGEM E COMPONENTES MECÂNICOS ---
    material_solda = models.ForeignKey(
        MaterialSolda,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Vareta de Solda / Brasagem"
    )
    lamina_solda = models.ForeignKey(
        MaterialSolda, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="L\u00e2mina Silfoscoper",
    )
    calcos_radiais = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    calcos_tangenciais = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    conexoes = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    barramentos_ligacao = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    cunhagem = models.ForeignKey(Material, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    sensor = models.ForeignKey(SensorTemperatura, on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    # --- PARÂMETROS DE APLICAÇÃO E CÁLCULO ---
    sobreposicao_iso_panqueca = models.DecimalField(
        "Sobreposi\u00e7\u00e3o Isola\u00e7\u00e3o da Panqueca (%)", max_digits=5, decimal_places=2, default=Decimal("50.00")
    )
    sobreposicao_iso_principal = models.DecimalField("Sobreposi\u00e7\u00e3o Isola\u00e7\u00e3o Principal (%)", max_digits=5, decimal_places=2, default=Decimal("50.00"))
    sobreposicao_semicondutiva = models.DecimalField("Sobreposição Fita Semicondutiva (%)", max_digits=5, decimal_places=2, default=Decimal("50.00"))
    comprimento_semicondutiva_cabeceira_mm = models.DecimalField("Comp. Semicondutiva por Cabeceira (mm)", max_digits=7, decimal_places=2, default=Decimal("200.00"))
    sobreposicao_fibra_vidro = models.DecimalField("Sobreposição Fibra de Vidro (%)", max_digits=5, decimal_places=2, default=Decimal("30.00"))

    sobressalente_bobinas = models.DecimalField("Sobressalente de bobinas", max_digits=6, decimal_places=2, default=0)
    coeficiente_seguranca_bobinas = models.DecimalField("Coeficiente de segurança", max_digits=6, decimal_places=2, default=1)

    # Quantidades manuais para acessórios / itens extensíveis:
    # ex.: {"sensor": {"quantidade": "6", "observacao": ""}, ...}
    itens_manuais = models.JSONField(
        "Quantidades manuais de acessórios",
        default=dict,
        blank=True,
    )

    # Schema: campos de ferramentas por etapa e lista fixacoes_cura_isolacao
    # com objetos {tipo, tamanho, comprimento_mm, quantidade, ordem}.
    ferramentas_fabricacao = models.JSONField("Ferramentas de fabrica\u00e7\u00e3o", default=dict, blank=True)

    class Meta:
        verbose_name = "Materiais Orçamento Roebel"
        verbose_name_plural = "Materiais Orçamento Roebel"

    def __str__(self):
        return f"Materiais Roebel - {self.orcamento}"