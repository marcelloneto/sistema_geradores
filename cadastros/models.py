from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .services.dados_nominais import validar_numero_elementos
from .services.processo_impregnacao import ProcessoImpregnacao


class Fornecedor(models.Model):
    nome = models.CharField("Nome", max_length=150, unique=True)

    razao_social = models.CharField(
        "Razão Social",
        max_length=200,
        blank=True
    )

    cnpj = models.CharField(
        "CNPJ",
        max_length=20,
        blank=True
    )

    email = models.EmailField(
        "E-mail",
        max_length=150,
        blank=True
    )

    telefone = models.CharField(
        "Telefone",
        max_length=50,
        blank=True
    )

    site = models.URLField(
        "Site",
        max_length=200,
        blank=True
    )

    observacoes = models.TextField(
        "Observações",
        blank=True
    )

    identificador = models.CharField(
        "Identificador",
        max_length=4,
        blank=True
    )

    ativo = models.BooleanField(
        "Ativo",
        default=True
    )

    data_registro = models.DateTimeField(
        "Data de Registro",
        auto_now_add=True
    )

    data_atualizacao = models.DateTimeField(
        "Última Atualização",
        auto_now=True
    )

    class Meta:
        verbose_name = "Fornecedor"
        verbose_name_plural = "Fornecedores"

    def __str__(self):
        return self.nome


class Cliente(models.Model):
    nome = models.CharField(max_length=150, unique=True)
    localizacao = models.CharField(max_length=200, blank=True)

    meio_contato_1 = models.CharField(max_length=50, blank=True)
    contato_1 = models.CharField(max_length=150, blank=True)

    meio_contato_2 = models.CharField(max_length=50, blank=True)
    contato_2 = models.CharField(max_length=150, blank=True)

    data_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"


class UnidadeMedida(models.Model):
    nome = models.CharField("Nome", max_length=50)

    simbolo = models.CharField(
        "Símbolo",
        max_length=20,
        unique=True
    )

    fator_base = models.DecimalField(
        "Fator para unidade base",
        max_digits=20,
        decimal_places=10,
        default=1
    )

    ativa = models.BooleanField("Ativa", default=True)

    class Meta:
        verbose_name = "Unidade"
        verbose_name_plural = "Unidades"

    def __str__(self):
        return self.simbolo


class Usinas(models.Model):
    class TipoUsina(models.TextChoices):
        UHE = "UHE", "UHE - Usina Hidrelétrica"
        PCH = "PCH", "PCH - Pequena Central Hidrelétrica"
        CGH = "CGH", "CGH - Central Geradora Hidrelétrica"
        UTE = "UTE", "UTE - Usina Termelétrica"
        IND = "IND", "IND - Planta Fabril / Instalação Industrial"
        OUTRO = "OUTRO", "Outro / Instalação Especial"

    nome = models.CharField("Nome", max_length=150, unique=True)
    codigo_ceg = models.CharField("Código CEG (ANEEL)", max_length=30, blank=True)
    tipo = models.CharField(
        "Tipo de Instalação",
        max_length=10,
        choices=TipoUsina.choices,
        default=TipoUsina.UHE,
        blank=True
    )
    localizacao = models.CharField("Localização / Município", max_length=200, blank=True)
    estado = models.CharField("UF", max_length=2, blank=True)
    n_maquinas = models.PositiveIntegerField("Nº de unidades geradoras", null=True, blank=True)
    operadora = models.ForeignKey("Cliente", on_delete=models.PROTECT, null=True, blank=True)
    potencia_total = models.DecimalField("Potência total (kVA)", max_digits=12, decimal_places=2, null=True, blank=True)
    capacidade_ponte_rolante_t = models.DecimalField(
        "Capacidade ponte rolante (t)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True
    )
    observacoes = models.TextField("Observações", blank=True)
    data_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome

    class Meta:
        verbose_name = "Usina / Instalação"
        verbose_name_plural = "Usinas e Instalações"


class UnidadeGeradora(models.Model):
    class TipoTurbina(models.TextChoices):
        FRANCIS = "francis", "Francis"
        KAPLAN = "kaplan", "Kaplan"
        PELTON = "pelton", "Pelton"
        BULBO = "bulbo", "Bulbo"
        VAPOR = "vapor", "Turbina a Vapor"
        GAS = "gas", "Turbina a Gás"
        DIESEL = "diesel", "Motor Diesel (Motogerador)"
        MOTOR_GAS = "motor_gas", "Motor a Gás / Biogás"
        OUTRO = "outro", "Outro"

    class StatusOperacional(models.TextChoices):
        OPERACAO = "operacao", "Em operação"
        MANUTENCAO = "manutencao", "Em manutenção"
        PARADA = "parada", "Parada"
        DESATIVADA = "desativada", "Desativada"

    usina = models.ForeignKey(
        Usinas,
        on_delete=models.CASCADE,
        related_name="unidades_geradoras"
    )
    nome = models.CharField("Identificação (ex: UG-01)", max_length=50)
    potencia_kva = models.DecimalField("Potência (kVA)", max_digits=12, decimal_places=2, null=True, blank=True)
    tensao_kv = models.DecimalField("Tensão nominal (kV)", max_digits=8, decimal_places=2, null=True, blank=True)
    fabricante = models.CharField("Fabricante do gerador", max_length=100, blank=True)
    tipo_turbina = models.CharField(
        "Tipo de turbina",
        max_length=20,
        choices=TipoTurbina.choices,
        blank=True
    )
    ano_operacao = models.PositiveIntegerField("Ano de entrada em operação", null=True, blank=True)
    status = models.CharField(
        "Status",
        max_length=20,
        choices=StatusOperacional.choices,
        default=StatusOperacional.OPERACAO
    )
    observacoes = models.TextField("Observações", blank=True)

    class Meta:
        verbose_name = "Unidade Geradora"
        verbose_name_plural = "Unidades Geradoras"
        unique_together = ("usina", "nome")
        ordering = ("usina", "nome")

    def __str__(self):
        return self.nome


class TipoPlanta(models.TextChoices):
    USINA = "usina", "Usina de Geração (UHE / PCH / CGH / UTE)"
    PLANTA_FABRIL = "planta_fabril", "Planta Fabril / Industrial"
    OUTROS = "outros", "Outra Instalação"


class TipoAcionamento(models.TextChoices):
    HIDROGERADOR = "hidrogerador", "Hidrogerador (Turbina Hidráulica)"
    MOTOGERADOR_DIESEL = "motogerador_diesel", "Motogerador (Diesel)"
    MOTOGERADOR_GAS = "motogerador_gas", "Motogerador (Gás / Biogás)"
    TURBOGERADOR_VAPOR = "turbogerador_vapor", "Turbogerador (Vapor / Cogeração)"
    TURBOGERADOR_GAS = "turbogerador_gas", "Turbogerador (Turbina a Gás)"
    MOTOR_SINCRONO = "motor_sincrono", "Motor / Compensador Síncrono"
    OUTRO = "outro", "Outro Acionamento"


class Maquina(models.Model):
    class Tipo(models.TextChoices):
        HORIZONTAL = "horizontal", "Horizontal"
        VERTICAL = "vertical", "Vertical"

    TipoPlanta = TipoPlanta
    TipoAcionamento = TipoAcionamento

    numero_serie = models.CharField(
        "Nº de série",
        max_length=100,
        unique=True,
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='dados_maquina'
    )

    tipo_planta = models.CharField(
        "Tipo de planta",
        max_length=20,
        choices=TipoPlanta.choices,
        default=TipoPlanta.USINA,
    )

    tipo = models.CharField(
        "Orientação construtiva",
        max_length=20,
        choices=Tipo.choices,
        default=Tipo.VERTICAL
    )

    usina = models.ForeignKey("Usinas", on_delete=models.PROTECT, null=True, blank=True, related_name="maquinas")
    unidade_geradora = models.OneToOneField(
        UnidadeGeradora,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maquina",
        verbose_name="Unidade Geradora"
    )

    unidade_fabril = models.CharField(
        "Unidade / Planta Fabril",
        max_length=150,
        null=True,
        blank=True,
    )
    tag_equipamento = models.CharField(
        "TAG / Identificação do Equipamento",
        max_length=80,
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

    potencia_kva = models.DecimalField("Potência (kVA)", max_digits=12, decimal_places=2, null=True, blank=True)
    potencia_kw = models.DecimalField("Potência (kW)", max_digits=12, decimal_places=2, null=True, blank=True)
    tensao_v = models.DecimalField("Tensão (V)", max_digits=12, decimal_places=2, null=True, blank=True)
    corrente_a = models.DecimalField("Corrente (A)", max_digits=12, decimal_places=2, null=True, blank=True)

    rotacao_rpm = models.DecimalField("Rotação (rpm)", max_digits=10, decimal_places=2, null=True, blank=True)
    numero_polos = models.PositiveIntegerField("Nº de polos", null=True, blank=True)
    fator_potencia = models.DecimalField("Fator de potência", max_digits=5, decimal_places=2, null=True, blank=True)

    excitatriz = models.CharField("Excitatriz", max_length=100, blank=True)
    tensao_excitatriz_v = models.DecimalField("Tensão da excitatriz (V)", max_digits=12, decimal_places=2, null=True, blank=True)
    corrente_excitatriz_a = models.DecimalField("Corrente da excitatriz (A)", max_digits=12, decimal_places=2, null=True, blank=True)

    frequencia_hz = models.DecimalField("Frequência (Hz)", max_digits=8, decimal_places=2, default=60)

    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Máquina"
        verbose_name_plural = "Máquinas"

    @property
    def local_instalacao(self) -> str:
        if self.tipo_planta == TipoPlanta.USINA:
            return self.usina.nome if self.usina else ""
        return self.unidade_fabril or ""

    @property
    def dados_bobinagem_roebel(self):
        override = getattr(self, "_dados_bobinagem_roebel_override", None)
        if override is not None:
            return override
        try:
            estator = self.dados_estator
            eh_multiespiras = estator.tipo_bobina == "multiespiras"
        except Exception:
            eh_multiespiras = False
        qs = self.materiais_bobinagem.all()
        preferida = "unica" if eh_multiespiras else "topo"
        reg = qs.filter(posicao=preferida).first()
        if reg is not None:
            return reg
        return qs.first()

    @dados_bobinagem_roebel.setter
    def dados_bobinagem_roebel(self, value):
        self._dados_bobinagem_roebel_override = value

    @staticmethod
    def converter_kw_para_kva(potencia_kw, fator_potencia):
        if fator_potencia is None:
            return None
        fator = Decimal(str(fator_potencia))
        if not fator.is_finite() or not 0 < fator <= 1:
            return None
        return (Decimal(str(potencia_kw)) / fator).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        if self.potencia_kw is not None:
            self.potencia_kva = self.converter_kw_para_kva(self.potencia_kw, self.fator_potencia)
            campos = kwargs.get("update_fields")
            if campos is not None and {"potencia_kw", "potencia_kva", "fator_potencia"}.intersection(campos):
                kwargs["update_fields"] = {*campos, "potencia_kva"}
        if self.tipo_planta != TipoPlanta.USINA:
            self.usina = None
            self.unidade_geradora = None
        else:
            self.unidade_fabril = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.numero_serie


class OrdemServico(models.Model):
    class TipoServico(models.TextChoices):
        REFORMA = "reforma", "Reforma / Revitalização"
        REBOBINAMENTO = "rebobinamento", "Rebobinamento"
        FABRICACAO = "fabricacao", "Fabricação de Componentes / Bobinas"
        MANUTENCAO_PREVENTIVA = "manutencao_preventiva", "Manutenção Preventiva"
        MANUTENCAO_CORRETIVA = "manutencao_corretiva", "Manutenção Corretiva"
        INSPECAO_DIAGNOSTICO = "inspecao_diagnostico", "Inspeção e Diagnóstico"
        ENSAIOS_ELETRICOS = "ensaios_eletricos", "Ensaios Elétricos / Comissionamento"
        MONTAGEM_DESMONTAGEM = "montagem_desmontagem", "Montagem / Desmontagem em Campo"
        USINAGEM_RECUPERACAO = "usinagem_recuperacao", "Usinagem / Recuperação Mecânica"
        ENGENHARIA_PROJETO = "engenharia_projeto", "Engenharia / Projeto"
        CONSULTORIA = "consultoria", "Consultoria Técnica"
        OUTRO = "outro", "Outro"

    class ComponenteMaquina(models.TextChoices):
        ESTATOR_COMPLETO = "estator_completo", "Estator Completo"
        ENROLAMENTO_ESTATOR = "enrolamento_estator", "Enrolamento do Estator (Barras / Bobinas)"
        NUCLEO_ESTATOR = "nucleo_estator", "Núcleo Magnético do Estator"
        CARCACA_ESTATOR = "carcaca_estator", "Carcaça do Estator"
        ROTOR_COMPLETO = "rotor_completo", "Rotor Completo"
        POLOS_ROTOR = "polos_rotor", "Polos / Bobinas Polares"
        COROA_ROTOR = "coroa_rotor", "Coroa / Aranha do Rotor"
        EIXO = "eixo", "Eixo"
        EXCITATRIZ = "excitatriz", "Excitatriz"
        ANEIS_COLETORES = "aneis_coletores", "Anéis Coletores / Porta-Escovas"
        MANCAL_GUIA_SUPERIOR = "mancal_guia_superior", "Mancal Guia Superior"
        MANCAL_GUIA_INFERIOR = "mancal_guia_inferior", "Mancal Guia Inferior"
        MANCAL_ESCORA = "mancal_escora", "Mancal de Escora / Combinado"
        CRUZETA_SUPERIOR = "cruzeta_superior", "Cruzeta Superior"
        CRUZETA_INFERIOR = "cruzeta_inferior", "Cruzeta Inferior"
        SISTEMA_FRENAGEM = "sistema_frenagem", "Sistema de Frenagem / Levantamento"
        TROCADORES_CALOR = "trocadores_calor", "Trocadores de Calor / Resfriamento"
        BARRAMENTOS_CABOS = "barramentos_cabos", "Barramentos / Cabos / Terminais"
        INSTRUMENTACAO_SENSORES = "instrumentacao_sensores", "Instrumentação / Sensores (RTD / PT100)"
        TURBINA = "turbina", "Turbina / Regulador"
        OUTROS = "outros", "Outros Componentes"

    TIPO_SERVICO_CHOICES = TipoServico.choices
    COMPONENTE_MAQUINA_CHOICES = ComponenteMaquina.choices
    TipoPlanta = TipoPlanta
    TipoAcionamento = TipoAcionamento

    numero = models.CharField("Número da OS", max_length=50, unique=True)
    nome = models.CharField("Nome da OS", max_length=200, default="")

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="ordens_servico"
    )

    tipo_planta = models.CharField(
        "Tipo de planta",
        max_length=20,
        choices=TipoPlanta.choices,
        default=TipoPlanta.USINA,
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

    maquina = models.ForeignKey(
        "Maquina",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ordens_servico",
        verbose_name="Máquina principal"
    )

    usinas = models.ManyToManyField(
        "Usinas",
        blank=True,
        related_name="ordens_servico",
        verbose_name="Usinas sob escopo"
    )

    maquinas = models.ManyToManyField(
        "Maquina",
        blank=True,
        related_name="ordens_servico_escopo",
        verbose_name="Máquinas sob escopo"
    )

    localizacao = models.CharField(max_length=200, blank=True)
    tipo_servico = models.CharField("Resumo do tipo de serviço", max_length=250, blank=True)
    tipos_servico = models.JSONField("Tipos de serviço", default=list, blank=True)
    componentes = models.JSONField("Componentes da máquina sob escopo", default=list, blank=True)
    data_registro = models.DateTimeField(auto_now_add=True)

    @property
    def maquinas_escopo(self) -> list:
        """Retorna lista deduplicada de todas as máquinas vinculadas (M2M + máquina principal)."""
        lista = []
        vistos = set()
        if self.pk:
            for m in self.maquinas.select_related("usina", "unidade_geradora").all():
                if m.id not in vistos:
                    vistos.add(m.id)
                    lista.append(m)
        if self.maquina_id and self.maquina_id not in vistos:
            vistos.add(self.maquina_id)
            lista.append(self.maquina)
        return lista

    @property
    def usinas_escopo(self) -> list:
        """Retorna lista deduplicada de todas as usinas sob escopo (M2M + usinas das máquinas)."""
        if self.tipo_planta != TipoPlanta.USINA:
            return []
        lista = []
        vistos = set()
        if self.pk:
            for u in self.usinas.all():
                if u.id not in vistos:
                    vistos.add(u.id)
                    lista.append(u)
        for m in self.maquinas_escopo:
            if m.usina_id and m.usina_id not in vistos:
                vistos.add(m.usina_id)
                lista.append(m.usina)
        return lista

    @property
    def tipos_servico_labels(self) -> list[str]:
        mapa = dict(self.TIPO_SERVICO_CHOICES)
        if self.tipos_servico:
            return [mapa.get(cod, str(cod)) for cod in self.tipos_servico if cod]
        if self.tipo_servico:
            return [p.strip() for p in self.tipo_servico.split(",") if p.strip()]
        return []

    @property
    def componentes_labels(self) -> list[str]:
        mapa = dict(self.COMPONENTE_MAQUINA_CHOICES)
        return [mapa.get(cod, str(cod)) for cod in (self.componentes or []) if cod]

    @property
    def potencia_total_kva(self):
        valores = [m.potencia_kva for m in self.maquinas_escopo if m.potencia_kva is not None]
        return sum(valores) if valores else None

    def __str__(self):
        return f"{self.numero} - {self.nome}" if self.nome else self.numero

    class Meta:
        verbose_name = "Ordem de Serviço"
        verbose_name_plural = "Ordens de Serviço"


class DadosEstator(models.Model):
    TIPOS_BOBINA = [
        ("barra_roebel", "Barras Roebel"),
        ("multiespiras", "Bobinas Multiespiras")
    ]

    TIPOS_CONSTRUCAO_ROEBEL = [
        ("simples", "Simples"),
        ("dupla", "Dupla"),
    ]

    TIPOS_BOBINADO = [
        ("ondulado", "Ondulado"),
        ("imbricado", "Imbricado"),
        ("cavalete", "Cavalete"),
    ]

    maquina = models.OneToOneField(
        Maquina,
        on_delete=models.CASCADE,
        related_name="dados_estator"
    )

    tipo_bobina = models.CharField("Tipo bobina", max_length=100, choices=TIPOS_BOBINA, blank=True)
    tipo_bobinado = models.CharField("Tipo bobinado", max_length=100, choices=TIPOS_BOBINADO, blank=True)
    tipo_construcao_roebel = models.CharField(
        "Constru\u00e7\u00e3o da Barra Roebel",
        max_length=10,
        choices=TIPOS_CONSTRUCAO_ROEBEL,
        default="simples",
    )
    processo_impregnacao = models.CharField(
        "Processo de impregnação",
        max_length=20,
        choices=ProcessoImpregnacao.choices,
        blank=True,
        default="",
        db_index=True,
    )
    numero_bobinas = models.PositiveIntegerField("Nº de bobinas", null=True, blank=True)
    numero_condutores_por_espira = models.PositiveIntegerField("Nº cond./espira", null=True, blank=True)
    numero_espiras_por_bobina = models.PositiveIntegerField("Numero de espiras/bobina", null=True, blank=True)
    possui_varios_tamanhos_bobina = models.BooleanField("Possui varios tamanhos de bobina?", default=False)

    numero_series = models.PositiveIntegerField("Nº séries", null=True, blank=True)
    tipo_condutor = models.CharField("Tipo condutor", max_length=100, blank=True)
    numero_elementos = models.CharField("Nº de elementos", max_length=120, blank=True, default="", validators=[validar_numero_elementos])
    numero_saidas = models.PositiveIntegerField("Nº saídas", null=True, blank=True)
    numero_paralelos = models.PositiveIntegerField("Nº paralelo", null=True, blank=True)

    tipo_ligacao = models.CharField("Tipo de ligação", max_length=20, blank=True)
    numero_sensores = models.PositiveIntegerField("Nº sensor", null=True, blank=True)
    tipo_cunha = models.CharField("Tipo de cunha", max_length=100, blank=True)

    passo = models.PositiveIntegerField("Passo", null=True, blank=True)
    tipo_sensor = models.CharField("Tipo de sensor", max_length=100, blank=True)
    local_sensor = models.CharField("Local do sensor", max_length=100, blank=True)

    peso_cobre_total = models.DecimalField("Peso cobre total", max_digits=12, decimal_places=2, null=True, blank=True)
    peso_bobina = models.DecimalField("Peso bobina", max_digits=12, decimal_places=2, null=True, blank=True)
    area_espira = models.DecimalField("Área da espira", max_digits=12, decimal_places=2, null=True, blank=True)

    comprimento_nucleo_magnetico = models.DecimalField("Comprimento do núcleo magnético", max_digits=12, decimal_places=2, null=True, blank=True)
    numero_canais_ventilacao = models.PositiveIntegerField("Nº canais de ventilação", null=True, blank=True)

    diametro_interno_nucleo = models.DecimalField("Diâmetro interno do núcleo", max_digits=12, decimal_places=2, null=True, blank=True)
    diametro_externo_nucleo = models.DecimalField("Diâmetro externo do núcleo", max_digits=12, decimal_places=2, null=True, blank=True)
    diametro_rotor = models.DecimalField("Diâmetro do rotor", max_digits=12, decimal_places=2, null=True, blank=True)
    entreferro_gerador = models.DecimalField("Entreferro do gerador", max_digits=12, decimal_places=2, null=True, blank=True)

    cor_estator = models.CharField("Cor do estator", max_length=50, blank=True)

    barras_topo_fundo_iguais = models.BooleanField(
        "Barras de fundo e topo iguais",
        default=True,
    )
    numero_barras_fundo = models.PositiveIntegerField("Nº barras de fundo", null=True, blank=True)
    numero_barras_topo = models.PositiveIntegerField("Nº barras de topo", null=True, blank=True)
    condutores_barra_fundo = models.PositiveIntegerField("Nº condutores (barra fundo)", null=True, blank=True)
    condutores_barra_topo = models.PositiveIntegerField("Nº condutores (barra topo)", null=True, blank=True)

    @property
    def eh_barra_roebel(self) -> bool:
        return self.tipo_bobina == "barra_roebel"

    def save(self, *args, **kwargs):
        tipo_anterior = None
        if self.pk:
            tipo_anterior = (
                DadosEstator.objects.filter(pk=self.pk)
                .values_list("tipo_bobina", flat=True)
                .first()
            )
        if self.tipo_bobina == "barra_roebel":
            self.numero_espiras_por_bobina = 1
        if self.barras_topo_fundo_iguais:
            if self.numero_barras_fundo is not None:
                self.numero_barras_topo = self.numero_barras_fundo
            elif self.numero_barras_topo is not None:
                self.numero_barras_fundo = self.numero_barras_topo
            if self.condutores_barra_fundo is not None:
                self.condutores_barra_topo = self.condutores_barra_fundo
            elif self.condutores_barra_topo is not None:
                self.condutores_barra_fundo = self.condutores_barra_topo
        super().save(*args, **kwargs)
        if (
            self.tipo_bobina in ("barra_roebel", "multiespiras")
            and self.tipo_bobina != tipo_anterior
        ):
            from cadastros.services.bobinagem_sync import (
                sincronizar_materiais_por_tipo_bobina,
            )

            sincronizar_materiais_por_tipo_bobina(self.maquina, self.tipo_bobina)

    def __str__(self):
        return f"Dados do Estator da máquina {self.maquina}"

    class Meta:
        verbose_name = "Dados do Estator"
        verbose_name_plural = "Dados do Estator"


class BobinaVariacaoEstator(models.Model):
    dados_estator = models.ForeignKey(DadosEstator, on_delete=models.CASCADE, related_name="variacoes_bobinas")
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
        constraints = [models.UniqueConstraint(fields=("dados_estator", "ordem"), name="uniq_variacao_bobina_estator_ordem")]

    def __str__(self):
        return f"Bobina {self.ordem} - {self.dados_estator}"


class DadosPerifericos(models.Model):
    maquina = models.OneToOneField(
        Maquina,
        on_delete=models.CASCADE,
        related_name="dados_perifericos"
    )

    aro_amarracao_ll = models.PositiveIntegerField("Aro de amarração LL", null=True, blank=True)
    aro_amarracao_lol = models.PositiveIntegerField("Aro de amarração LOL", null=True, blank=True)

    material_aro_ll = models.CharField("Material LL", max_length=150, blank=True)
    material_aro_lol = models.CharField("Material LOL", max_length=150, blank=True)

    calco_amarracao_inferior_ll = models.PositiveIntegerField("Calço amarração inferior LL", null=True, blank=True)
    obs_calco_amarracao_inferior_ll = models.CharField("Observação", max_length=150, blank=True)
    calco_amarracao_inferior_lol = models.PositiveIntegerField("Calço amarração inferior LOL", null=True, blank=True)
    obs_calco_amarracao_inferior_lol = models.CharField("Observação", max_length=150, blank=True)

    calco_amarracao_superior_ll = models.PositiveIntegerField("Calço amarração superior LL", null=True, blank=True)
    obs_calco_amarracao_superior_ll = models.CharField("Observação", max_length=150, blank=True)
    calco_amarracao_superior_lol = models.PositiveIntegerField("Calço amarração superior LOL", null=True, blank=True)
    obs_calco_amarracao_superior_lol = models.CharField("Observação", max_length=150, blank=True)

    material_calcos = models.CharField("Material dos calços", max_length=150, blank=True)
    campo_eletrico = models.DecimalField("Campo elétrico", max_digits=12, decimal_places=2, null=True, blank=True)

    densidade_corrente = models.DecimalField("Densidade de corrente", max_digits=12, decimal_places=2, null=True, blank=True)
    tensao_cabo = models.DecimalField("Tensão do cabo", max_digits=12, decimal_places=2, null=True, blank=True)

    classe_termica_cabo = models.CharField("Classe térmica do cabo", max_length=100, blank=True)

    descricao_terminal = models.CharField("Descrição do terminal", max_length=150, blank=True)

    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Dados Periféricos"
        verbose_name_plural = "Dados Periféricos"

    def __str__(self):
        return f"Periféricos - {self.maquina}"


class CaboPeriferico(models.Model):
    class Tipo(models.TextChoices):
        BARRA_TERMINAL = "barra_terminal", "Barra \u00e0 terminal"
        FORA_CARCACA = "fora_carcaca", "Cabo fora da carca\u00e7a"

    dados_perifericos = models.ForeignKey(DadosPerifericos, on_delete=models.CASCADE, related_name="cabos")
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    numero = models.PositiveIntegerField()
    descricao = models.CharField(max_length=150, blank=True)
    comprimento = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    quantidade = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ("tipo", "numero")
        constraints = [models.UniqueConstraint(fields=("dados_perifericos", "tipo", "numero"), name="uniq_cabo_periferico_numero_tipo")]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.numero} - {self.dados_perifericos}"


class CalcoRanhura(models.Model):
    class Posicao(models.TextChoices):
        FUNDO = "fundo", "Fundo"
        MEIO = "meio", "Meio"
        TOPO = "topo", "Topo"

    dados_perifericos = models.ForeignKey(
        DadosPerifericos,
        on_delete=models.CASCADE,
        related_name="calcos_ranhura",
    )
    posicao = models.CharField(max_length=10, choices=Posicao.choices)
    espessura_mm = models.DecimalField("Espessura (mm)", max_digits=8, decimal_places=3)
    quantidade = models.PositiveIntegerField(default=1)
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("posicao", "ordem", "id")

    def __str__(self):
        return f"Cal\u00e7o {self.get_posicao_display()} {self.ordem + 1} - {self.dados_perifericos}"


class DadosGeometricosMaquina(models.Model):
    class TipoCanal(models.TextChoices):
        CHEIA = "cheia", "Ranhura cheia \u2014 uma perna"
        DUPLO = "duplo", "Canal duplo \u2014 duas pernas"

    tipo_ranhura = [
        ("ranhura1", "Tipo 1"),
        ("ranhura2", "Tipo 2"),
        ("ranhura3", "Tipo 3")
    ]

    tipo_calco = [
        ("trapezoidal", "Trapezoidal"),
        ("hexagonal", "Hexagonal"),
        ("retangular", "Retangular"),
        ("oblongo", "Oblongo"),
    ]

    maquina = models.OneToOneField(
        Maquina,
        on_delete=models.CASCADE,
        related_name="dados_geometricos"
    )

    # Ranhura
    tipo_ranhura = models.CharField(max_length=50, blank=True, choices=tipo_ranhura)
    tipo_canal = models.CharField(
        "Configura\u00e7\u00e3o do canal",
        max_length=10,
        choices=TipoCanal.choices,
        default=TipoCanal.DUPLO,
    )

    ranhura_a = models.DecimalField('a', max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_b = models.DecimalField('b', max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_c = models.DecimalField('c', max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_d = models.DecimalField('d', max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_e = models.DecimalField('e', max_digits=10, decimal_places=2, null=True, blank=True)
    ranhura_f = models.DecimalField('f', max_digits=10, decimal_places=2, null=True, blank=True)
    folga_ranhura = models.DecimalField('Folga na ranhura', max_digits=10, decimal_places=2, null=True, blank=True)

    # Seção da Bobina (Fundo / Único)
    secao_bobina_iguais = models.BooleanField(
        "Seção da bobina igual (topo e fundo)",
        default=True,
    )
    bobina_e = models.DecimalField('e', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_f = models.DecimalField('f', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_g = models.DecimalField('g', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_h = models.DecimalField('h', max_digits=10, decimal_places=2, null=True, blank=True)
    sobreposicao_isolante = models.DecimalField('Sobreposição da fita Isolante', max_digits=10, decimal_places=2, null=True, blank=True)

    # Seção da Bobina (Barra de Topo)
    bobina_topo_e = models.DecimalField('e', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_topo_f = models.DecimalField('f', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_topo_g = models.DecimalField('g', max_digits=10, decimal_places=2, null=True, blank=True)
    bobina_topo_h = models.DecimalField('h', max_digits=10, decimal_places=2, null=True, blank=True)
    sobreposicao_isolante_topo = models.DecimalField('Sobreposição da fita Isolante', max_digits=10, decimal_places=2, null=True, blank=True)

    # Seção do Condutor (Fundo / Único)
    secao_condutor_iguais = models.BooleanField(
        "Seção do condutor igual (topo e fundo)",
        default=True,
    )
    condutor_e = models.DecimalField('e', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_f = models.DecimalField('f', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_E_iso = models.DecimalField('E', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_F_iso = models.DecimalField('F', max_digits=10, decimal_places=2, null=True, blank=True)

    # Seção do Condutor (Barra de Topo)
    condutor_topo_e = models.DecimalField('e', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_topo_f = models.DecimalField('f', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_topo_E_iso = models.DecimalField('E', max_digits=10, decimal_places=2, null=True, blank=True)
    condutor_topo_F_iso = models.DecimalField('F', max_digits=10, decimal_places=2, null=True, blank=True)

    # Calço
    tipo_calco = models.CharField(max_length=50, blank=True, choices=tipo_calco)

    calco_a = models.DecimalField('a', max_digits=10, decimal_places=2, null=True, blank=True)
    calco_b = models.DecimalField('b', max_digits=10, decimal_places=2, null=True, blank=True)
    calco_c = models.DecimalField('c', max_digits=10, decimal_places=2, null=True, blank=True)
    calco_d = models.DecimalField('d', max_digits=10, decimal_places=2, null=True, blank=True)

    def save(self, *args, **kwargs):
        eh_roebel = True
        try:
            estator = self.maquina.dados_estator
            eh_roebel = estator.tipo_bobina != "multiespiras"
        except Exception:
            eh_roebel = True

        if not eh_roebel or self.secao_bobina_iguais:
            self.bobina_topo_e = self.bobina_e
            self.bobina_topo_f = self.bobina_f
            self.bobina_topo_g = self.bobina_g
            self.bobina_topo_h = self.bobina_h
            self.sobreposicao_isolante_topo = self.sobreposicao_isolante

        if not eh_roebel or self.secao_condutor_iguais:
            self.condutor_topo_e = self.condutor_e
            self.condutor_topo_f = self.condutor_f
            self.condutor_topo_E_iso = self.condutor_E_iso
            self.condutor_topo_F_iso = self.condutor_F_iso

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Dados do Geometricos da máquina {self.maquina}"


class DadosConstrutivosBobina(models.Model):
    maquina = models.OneToOneField(
        Maquina,
        on_delete=models.CASCADE,
        related_name="dados_bobina"
    )

    # Croqui
    croqui_g = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_h = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_i = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_j = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_k = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_l = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    croqui_ponta = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    raio_cabeceira_cavalete_mm = models.DecimalField(
        "Raio da cabeceira (mm)", max_digits=10, decimal_places=2, null=True, blank=True
    )

    # Amarração
    amarracao_a1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amarracao_a2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    amarracao_b1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amarracao_b2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    amarracao_c1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amarracao_c2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    amarracao_d1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amarracao_d2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Configuração
    configuracao_a1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    configuracao_a2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    configuracao_b1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    configuracao_b2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    configuracao_c1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    configuracao_c2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    configuracao_d1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    configuracao_d2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Bobina montada
    montada_a = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    montada_b = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    montada_c = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    montada_d = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    montada_e1 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    montada_e2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    montada_f = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    montada_f_sem_isolacao = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # --- BARRAS ROEBEL (Fundo / Topo) ---
    barras_topo_fundo_iguais = models.BooleanField(
        "Barras de fundo e topo iguais",
        default=True,
    )

    # --- BARRA DE FUNDO (Roebel) ---
    fundo_a = models.DecimalField("Fundo - Cabeceira superior A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_b = models.DecimalField("Fundo - Cabeceira inferior B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_c = models.DecimalField("Fundo - Ponta exposta inferior C (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_d = models.DecimalField("Fundo - Ponta exposta superior D (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_l = models.DecimalField("Fundo - Comprimento parte reta L (mm)", max_digits=10, decimal_places=2, null=True, blank=True)

    # --- BARRA DE TOPO (Roebel) ---
    topo_a = models.DecimalField("Topo - Cabeceira superior A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_b = models.DecimalField("Topo - Cabeceira inferior B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_c = models.DecimalField("Topo - Ponta exposta inferior C (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_d = models.DecimalField("Topo - Ponta exposta superior D (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    topo_l = models.DecimalField("Topo - Comprimento parte reta L (mm)", max_digits=10, decimal_places=2, null=True, blank=True)
    fundo_raio_desloc_radial = models.DecimalField(
        "Raio do deslocamento radial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    fundo_raio_tangencial_ext = models.DecimalField(
        "Raio tangencial externo (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    fundo_raio_tangencial_int = models.DecimalField(
        "Raio tangencial interno (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    fundo_angulo_desloc_radial = models.DecimalField(
        "Ângulo do deslocamento radial (°)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('-360')), MaxValueValidator(Decimal('360'))],
    )
    fundo_desloc_radial = models.DecimalField(
        "Deslocamento radial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
    )
    fundo_desloc_tangencial = models.DecimalField(
        "Deslocamento tangencial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
    )
    topo_raio_desloc_radial = models.DecimalField(
        "Raio do deslocamento radial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    topo_raio_tangencial_ext = models.DecimalField(
        "Raio tangencial externo (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    topo_raio_tangencial_int = models.DecimalField(
        "Raio tangencial interno (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    topo_angulo_desloc_radial = models.DecimalField(
        "Ângulo do deslocamento radial (°)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('-360')), MaxValueValidator(Decimal('360'))],
    )
    topo_desloc_radial = models.DecimalField(
        "Deslocamento radial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
    )
    topo_desloc_tangencial = models.DecimalField(
        "Deslocamento tangencial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
    )
    comprimento_total_roebel_mm = models.DecimalField(
        "Comprimento total da barra Roebel (mm)", max_digits=10, decimal_places=2,
        null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))],
    )

    raio_desloc_radial = models.DecimalField(
        "Raio do deslocamento radial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    raio_tangencial_ext = models.DecimalField(
        "Raio tangencial externo (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    raio_tangencial_int = models.DecimalField(
        "Raio tangencial interno (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    angulo_desloc_radial = models.DecimalField(
        "Ângulo do deslocamento radial (°)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("-360")), MaxValueValidator(Decimal("360"))],
    )
    desloc_tangencial = models.DecimalField(
        "Deslocamento tangencial (mm)", max_digits=10, decimal_places=2, null=True, blank=True,
    )

    COTAS_CURVAS_ROEBEL = (
        "raio_desloc_radial", "raio_tangencial_ext", "raio_tangencial_int", "angulo_desloc_radial",
        "topo_desloc_radial", "fundo_desloc_radial", "desloc_tangencial",
    )
    COTAS_CURVAS_ROEBEL_LEGADAS = (
        "fundo_raio_desloc_radial", "fundo_raio_tangencial_ext", "fundo_raio_tangencial_int",
        "fundo_angulo_desloc_radial", "fundo_desloc_tangencial",
        "topo_raio_desloc_radial", "topo_raio_tangencial_ext", "topo_raio_tangencial_int",
        "topo_angulo_desloc_radial", "topo_desloc_tangencial",
    )

    def save(self, *args, **kwargs):
        if self.barras_topo_fundo_iguais:
            for suf in ("a", "b", "c", "d", "l"):
                val_f = getattr(self, f"fundo_{suf}")
                val_t = getattr(self, f"topo_{suf}")
                if val_f is not None:
                    setattr(self, f"topo_{suf}", val_f)
                elif val_t is not None:
                    setattr(self, f"fundo_{suf}", val_t)
        super().save(*args, **kwargs)


class MateriaisBobinagemRoebel(models.Model):
    class Posicao(models.TextChoices):
        TOPO = "topo", "Barra de Topo"
        FUNDO = "fundo", "Barra de Fundo"
        UNICA = "unica", "Única (Multiespiras)"

    class TipoProtecao(models.TextChoices):
        VERNIZ = "verniz", "Verniz"
        FITA = "fita", "Fita"

    maquina = models.ForeignKey(
        Maquina,
        on_delete=models.CASCADE,
        related_name="materiais_bobinagem",
    )
    posicao = models.CharField(
        "Posição",
        max_length=10,
        choices=Posicao.choices,
        default=Posicao.TOPO,
    )
    copiar_topo_campos = models.JSONField(
        "Campos copiados da barra de topo",
        default=dict,
        blank=True,
    )

    condutor = models.ForeignKey(
        "materiais.Condutor", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    isolacao_panqueca = models.ForeignKey(
        "materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    consolidacao_condutores = models.ForeignKey(
        "materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Resina para consolida\u00e7\u00e3o",
    )
    massa_enchimento = models.ForeignKey(
        "materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    isolacao_condutores = models.ForeignKey(
        "materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    isolacao_entre_colunas = models.ForeignKey(
        "materiais.Isolacao",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Isola\u00e7\u00e3o entre colunas (Roebel)",
    )
    isolacao_principal = models.ForeignKey(
        "materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    isolacao_principal_cabeceira = models.ForeignKey(
        "materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Isolação das cabeceiras",
    )
    fita_sacrificio = models.ForeignKey(
        "materiais.Fita", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    protecao_condutiva_tipo = models.CharField(
        "Material da proteção condutiva",
        max_length=8,
        choices=TipoProtecao.choices,
        blank=True,
        default="",
    )
    verniz_condutivo = models.ForeignKey(
        "materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    fita_condutiva = models.ForeignKey(
        "materiais.Fita", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    protecao_semicondutiva_tipo = models.CharField(
        "Material da proteção semicondutiva",
        max_length=8,
        choices=TipoProtecao.choices,
        blank=True,
        default="",
    )
    verniz_semicondutivo = models.ForeignKey(
        "materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    fita_semicondutiva = models.ForeignKey(
        "materiais.Fita", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    cadarco_fibra_vidro = models.ForeignKey(
        "materiais.Fita", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Cadar\u00e7o de fibra de vidro / Fita de acabamento",
    )
    fita_acabamento = models.ForeignKey(
        "materiais.Fita", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    calcos_radiais = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    calcos_tangenciais = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    conexoes = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    barramentos_ligacao = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    pavio_central = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    cunhagem = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    sensor = models.ForeignKey(
        "materiais.SensorTemperatura", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    aros_amarracao = models.ForeignKey(
        "materiais.Material", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    condutor_topo = models.ForeignKey(
        "materiais.Condutor",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Condutor - Barra de Topo (opcional, se diferente do Fundo)",
    )
    isolacao_antiaderente = models.ForeignKey(
        "materiais.Isolacao",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Armalon adesivado",
    )
    protecao_forma_sem_adesivo = models.ForeignKey(
        "materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Armalon sem adesivo (prote\u00e7\u00e3o de forma)",
    )
    resina_impregnacao = models.ForeignKey(
        "materiais.ResinaVerniz",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Resina de Impregnação (CY)",
    )
    resina_acabamento = models.ForeignKey(
        "materiais.ResinaVerniz",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Resina / Tinta de Acabamento (F)",
    )
    tinta_acabamento = models.ForeignKey(
        "materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="Tinta",
    )
    massa_condutiva = models.ForeignKey(
        "materiais.ResinaVerniz",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Massa Condutiva",
    )
    termorretratil = models.ForeignKey(
        "materiais.Termorretratil",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Tubo Termorretrátil",
    )
    material_solda = models.ForeignKey(
        "materiais.MaterialSolda",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Vareta de Solda / Brasagem",
    )
    lamina_solda = models.ForeignKey(
        "materiais.MaterialSolda", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name="L\u00e2mina Silfoscoper",
    )

    sobreposicao_iso_panqueca = models.DecimalField(
        "Sobreposi\u00e7\u00e3o Isol. da Panqueca (%)", max_digits=5, decimal_places=2, default=50
    )
    comprimento_transposicao_mm = models.DecimalField(
        "Comprimento por transposi\u00e7\u00e3o (mm)", max_digits=7, decimal_places=2, default=40
    )
    n_transposicao = models.PositiveIntegerField("N\u00ba de transposi\u00e7\u00f5es", null=True, blank=True)
    sobreposicao_iso_principal = models.DecimalField("Sobreposi\u00e7\u00e3o Isol. Principal (%)", max_digits=5, decimal_places=2, default=50)
    sobreposicao_semicondutiva = models.DecimalField("Sobreposição Semicondutiva (%)", max_digits=5, decimal_places=2, default=50)
    comprimento_semicondutiva_cabeceira_mm = models.DecimalField("Saída Ranhura Semicond. (mm)", max_digits=7, decimal_places=2, default=200)
    sobreposicao_fibra_vidro = models.DecimalField("Sobreposição Fibra de Vidro (%)", max_digits=5, decimal_places=2, default=30)

    sobressalente_bobinas = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    sobressalente_barras = models.PositiveIntegerField("Nº de barras sobressalentes", null=True, blank=True)
    coeficiente_seguranca_bobinas = models.DecimalField(max_digits=6, decimal_places=2, default=1)

    class Meta:
        verbose_name = "Materiais Bobinagem Roebel"
        verbose_name_plural = "Materiais Bobinagem Roebel"
        unique_together = ("maquina", "posicao")

    def __str__(self):
        return f"Materiais Bobinagem ({self.get_posicao_display()}) - {self.maquina}"


class FerramentasFabricacao(models.Model):
    """Ferramentas e quantidades auxiliares do processo de fabricacao da maquina."""

    maquina = models.OneToOneField(Maquina, on_delete=models.CASCADE, related_name="ferramentas_fabricacao")
    etiquetas_qtd_manual = models.PositiveIntegerField("Etiquetas (ajuste manual)", null=True, blank=True)
    cura_cond_pote_plastico_qtd = models.PositiveIntegerField("Pote pl\u00e1stico (qtd.)", null=True, blank=True)
    cura_cond_barra_roscada_qtd = models.PositiveIntegerField("Barra roscada (qtd.)", null=True, blank=True)
    cura_cond_porca_qtd = models.PositiveIntegerField("Porca (qtd.)", null=True, blank=True)
    cura_cond_formas_qtd = models.PositiveIntegerField("Formas (qtd.)", null=True, blank=True)
    cura_cond_observacoes = models.CharField("Observa\u00e7\u00f5es cura condutores", max_length=250, blank=True, default="")
    acab_cond_gabarito_qtd = models.PositiveIntegerField("Gabarito (qtd.)", null=True, blank=True)
    acab_cond_lixas_qtd_manual = models.PositiveIntegerField("Lixas (ajuste manual)", null=True, blank=True)
    conf_cura_cond_gabarito_qtd = models.PositiveIntegerField("Gabarito ap\u00f3s cura dos condutores (qtd.)", null=True, blank=True)
    conf_cura_iso_gabarito_qtd = models.PositiveIntegerField("Gabarito ap\u00f3s cura da isola\u00e7\u00e3o (qtd.)", null=True, blank=True)
    acab_iso_lixa_qtd = models.PositiveIntegerField("Lixa ap\u00f3s cura da isola\u00e7\u00e3o (qtd.)", null=True, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ferramentas de Fabrica\u00e7\u00e3o"
        verbose_name_plural = "Ferramentas de Fabrica\u00e7\u00e3o"

    def __str__(self):
        return f"Ferramentas de Fabrica\u00e7\u00e3o - {self.maquina}"


class FixacaoCuraIsolacao(models.Model):
    class Tipo(models.TextChoices):
        BARRA_ROSCADA = "barra_roscada", "Barra roscada"
        PORCA = "porca", "Porca"

    ferramentas = models.ForeignKey(FerramentasFabricacao, on_delete=models.CASCADE, related_name="fixacoes_cura_isolacao")
    tipo = models.CharField("Tipo", max_length=20, choices=Tipo.choices)
    tamanho = models.CharField("Tamanho / Bitola", max_length=60)
    comprimento_mm = models.DecimalField("Comprimento (mm)", max_digits=8, decimal_places=2, null=True, blank=True)
    quantidade = models.PositiveIntegerField("Quantidade")
    ordem = models.PositiveSmallIntegerField("Ordem", default=0)

    class Meta:
        ordering = ["tipo", "ordem", "id"]
        verbose_name = "Fixa\u00e7\u00e3o da cura da isola\u00e7\u00e3o"
        verbose_name_plural = "Fixa\u00e7\u00f5es da cura da isola\u00e7\u00e3o"

    def __str__(self):
        return f"{self.get_tipo_display()} {self.tamanho}"


class ResIsolamento(models.Model):
    maquina = models.OneToOneField(
        Maquina,
        on_delete=models.CASCADE,
        related_name="dados_ensaios"
    )

    tensao = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    temperatura = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    umidade = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    tempo = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø01xm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø02xm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø03xm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø04xm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    res_ohmica_t = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø01 = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø02 = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    Ø03 = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Resistência de isolamento"
        verbose_name_plural = "Resistências de isolamento"

    def __str__(self):
        return f"Resistência de Isolamento - {self.maquina}"


APPS_SISTEMA_PERMISSOES = (
    "cadastros",
    "operacao",
    "orcamento",
    "organizador",
    "materiais",
    "ensaios",
    "maquinas",
    "usinas",
    "calculos",
    "listagem",
    "fotos",
)


class PerfilUsuario(models.Model):
    class NivelAcesso(models.TextChoices):
        TOTAL = "total", "Acesso Total"
        GESTAO = "gestao", "Gestão / Coordenação"
        OPERACAO = "operacao", "Operação / Engenharia"
        LEITURA = "leitura", "Somente Leitura"

    GRUPOS_POR_NIVEL = {
        NivelAcesso.TOTAL: "Acesso Total",
        NivelAcesso.GESTAO: "Gestão / Coordenação",
        NivelAcesso.OPERACAO: "Operação / Engenharia",
        NivelAcesso.LEITURA: "Somente Leitura",
    }

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
        verbose_name="Usuário",
    )
    funcao = models.CharField("Função / Cargo", max_length=120, blank=True)
    nivel_acesso = models.CharField(
        "Nível de Acesso",
        max_length=20,
        choices=NivelAcesso.choices,
        default=NivelAcesso.OPERACAO,
    )
    ativo_responsavel = models.BooleanField(
        "Exibir como Responsável",
        default=True,
        help_text="Quando marcado, o usuário aparece como opção de responsável e criador nos módulos.",
    )
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Perfil de Usuário"
        verbose_name_plural = "Perfis de Usuários"
        ordering = ["usuario__first_name", "usuario__username"]

    def __str__(self):
        nome = self.nome_exibicao
        return f"{nome} ({self.funcao})" if self.funcao else nome

    @property
    def nome_exibicao(self) -> str:
        if not self.usuario_id:
            return ""
        return self.usuario.get_full_name().strip() or self.usuario.username

    @classmethod
    def configurar_grupos_permissao(cls) -> dict[str, Group]:
        """Garante a existência dos grupos padrão de permissão com suas permissões base."""
        grupos: dict[str, Group] = {}
        perms_sistema = Permission.objects.filter(
            content_type__app_label__in=APPS_SISTEMA_PERMISSOES
        )

        for nivel, nome_grupo in cls.GRUPOS_POR_NIVEL.items():
            grupo, _ = Group.objects.get_or_create(name=nome_grupo)
            grupos[nivel] = grupo

            if nivel == cls.NivelAcesso.TOTAL:
                grupo.permissions.set(Permission.objects.all())
            elif nivel == cls.NivelAcesso.GESTAO:
                grupo.permissions.set(perms_sistema)
            elif nivel == cls.NivelAcesso.OPERACAO:
                grupo.permissions.set(
                    perms_sistema.exclude(codename__startswith="delete_")
                )
            elif nivel == cls.NivelAcesso.LEITURA:
                grupo.permissions.set(
                    perms_sistema.filter(codename__startswith="view_")
                )

        return grupos

    def sincronizar_permissoes(self) -> None:
        """Sincroniza flags do User e vínculo de Group de acordo com o nível de acesso."""
        if not self.usuario_id:
            return
        UserModel = get_user_model()
        grupos_map = self.configurar_grupos_permissao()

        nomes_grupos_gerenciados = list(self.GRUPOS_POR_NIVEL.values())
        grupos_atuais_gerenciados = Group.objects.filter(name__in=nomes_grupos_gerenciados)
        self.usuario.groups.remove(*grupos_atuais_gerenciados)

        grupo_alvo = grupos_map.get(self.nivel_acesso)
        if grupo_alvo:
            self.usuario.groups.add(grupo_alvo)

        if self.nivel_acesso == self.NivelAcesso.TOTAL:
            UserModel.objects.filter(pk=self.usuario_id).update(
                is_staff=True,
                is_superuser=True,
            )
            self.usuario.is_staff = True
            self.usuario.is_superuser = True
        elif self.nivel_acesso == self.NivelAcesso.GESTAO:
            UserModel.objects.filter(pk=self.usuario_id).update(
                is_staff=True,
                is_superuser=False,
            )
            self.usuario.is_staff = True
            self.usuario.is_superuser = False
        else:
            UserModel.objects.filter(pk=self.usuario_id).update(
                is_staff=False,
                is_superuser=False,
            )
            self.usuario.is_staff = False
            self.usuario.is_superuser = False

    def save(self, *args, **kwargs):
        sincronizar = kwargs.pop("sincronizar_permissoes", True)
        super().save(*args, **kwargs)
        if sincronizar:
            self.sincronizar_permissoes()