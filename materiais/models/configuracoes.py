from decimal import Decimal
from django.db import models


class NormaTecnica(models.Model):
    """
    Tabela configurável de normas técnicas (DIN, ISO, ABNT, ASTM, SAE).
    Usada na leitura de Listas de Materiais (BOM), classificação automática
    e geração de códigos internos sem necessidade de alterar código-fonte.
    """

    class Orgao(models.TextChoices):
        DIN = "DIN", "DIN"
        ISO = "ISO", "ISO"
        ABNT = "ABNT", "ABNT / NBR"
        ASTM = "ASTM", "ASTM"
        SAE = "SAE", "SAE / AISI"
        ANSI = "ANSI", "ANSI / ASME"
        OUTRO = "OUTRO", "Outro"

    class CategoriaLM(models.TextChoices):
        FIXADOR = "fixador", "Fixadores"
        TRANSMISSAO = "transmissao", "Transmissão e Movimentação"
        ESTRUTURAL = "estrutural", "Estruturais (Chapas / Barras / Perfis)"
        MATERIA_PRIMA = "materia_prima", "Matérias-primas"
        GERAL = "geral", "Geral"

    codigo = models.CharField(
        "Código da Norma",
        max_length=40,
        unique=True,
        help_text="Ex.: DIN 912, DIN 471, ISO 4762, DIN 933, ASTM A36",
    )
    orgao = models.CharField(
        "Órgão / Padrão",
        max_length=15,
        choices=Orgao.choices,
        default=Orgao.DIN,
        db_index=True,
    )
    categoria_lm = models.CharField(
        "Categoria na Lista de Materiais",
        max_length=20,
        choices=CategoriaLM.choices,
        default=CategoriaLM.FIXADOR,
        db_index=True,
    )
    tipo_fixador_padrao = models.CharField(
        "Tipo de Fixador Padrão",
        max_length=30,
        blank=True,
        help_text="Código do tipo de fixador associado (ex.: parafuso_allen, arruela_lisa, porca, pino_chaveta).",
    )
    prefixo_codigo = models.CharField(
        "Sub-prefixo no Código Interno",
        max_length=20,
        blank=True,
        help_text="Ex.: PA, PS, PASC, AR, ARP, PC, AE, CHV (usado em FIX-<SUB>-...).",
    )
    sufixo_codigo = models.CharField(
        "Sufixo no Código Interno",
        max_length=20,
        blank=True,
        help_text="Opcional. Ex.: -CON para parafusos cabeça cônica (ISO 10642).",
    )
    palavras_chave = models.CharField(
        "Palavras-chave / Sinônimos (CSV)",
        max_length=255,
        blank=True,
        help_text="Termos separados por vírgula que reforçam o reconhecimento no PDF (ex.: SEM CABECA,916).",
    )
    descricao = models.CharField("Descrição", max_length=255, blank=True)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["orgao", "codigo"]
        verbose_name = "Configuração — Norma Técnica"
        verbose_name_plural = "Configurações — Normas Técnicas"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = " ".join(self.codigo.strip().upper().split())
        if self.prefixo_codigo:
            self.prefixo_codigo = self.prefixo_codigo.strip().upper()
        if self.sufixo_codigo:
            self.sufixo_codigo = self.sufixo_codigo.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.codigo} — {self.descricao}" if self.descricao else self.codigo


class LigaMetalicaConfig(models.Model):
    """
    Tabela configurável de ligas metálicas com densidade (kg/m³),
    sigla para codificação interna e sinônimos reconhecidos nos PDFs.
    """

    codigo = models.CharField(
        "Código da Liga",
        max_length=40,
        unique=True,
        help_text="Chave padrão usada no catálogo (ex.: AISI 1020, ASTM A36, AISI 304, ALUMINIO).",
    )
    nome = models.CharField(
        "Nome de Exibição",
        max_length=120,
        help_text="Ex.: Aço Carbono AISI 1020",
    )
    sigla_codigo = models.CharField(
        "Sigla no Código Interno",
        max_length=16,
        help_text="Ex.: 1020, A36, 1045, 304, ALU, CU (usada em CH-1020-3/8).",
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=8,
        decimal_places=2,
        default=Decimal("7850.00"),
    )
    aliases = models.CharField(
        "Sinônimos de Leitura PDF (CSV)",
        max_length=255,
        blank=True,
        help_text="Termos separados por vírgula para normalizar a coluna MATERIAL dos desenhos (ex.: 1020,SAE 1020,AISI 1020).",
    )
    ordem = models.PositiveSmallIntegerField("Ordem", default=50)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Configuração — Liga Metálica"
        verbose_name_plural = "Configurações — Ligas Metálicas"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        if self.sigla_codigo:
            self.sigla_codigo = self.sigla_codigo.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.sigla_codigo} — {self.densidade_kg_m3} kg/m³)"


class BitolaComercial(models.Model):
    """
    Tabela configurável de bitolas comerciais (conversão mm ↔ polegadas / rótulo comercial)
    para chapas, barras chatas, cantoneiras e perfis.
    """

    class TipoEstrutural(models.TextChoices):
        CHAPA = "chapa", "Chapa Metálica"
        BARRA_CHATA = "barra_chata", "Barra Chata"
        CANTONEIRA = "cantoneira", "Cantoneira"
        TUBO_PERFIL = "tubo_perfil", "Tubo / Perfil / Barra"

    tipo_material = models.CharField(
        "Tipo Estrutural",
        max_length=20,
        choices=TipoEstrutural.choices,
        default=TipoEstrutural.CHAPA,
        db_index=True,
    )
    rotulo = models.CharField(
        "Bitola Comercial",
        max_length=100,
        help_text='Ex.: 3,18 mm (1/8"), 12,70 mm (1/2") × 3,18 mm (1/8")',
    )
    formato = models.CharField(
        "Formato (Tubo / Perfil)",
        max_length=30,
        blank=True,
        db_index=True,
        help_text="Usado em Tubo / Perfil (ex.: tubo_quadrado, tubo_redondo, barra_redonda, perfil_u).",
    )
    tipo_abas = models.CharField(
        "Tipo de Abas (Cantoneira)",
        max_length=15,
        blank=True,
        db_index=True,
        help_text="Usado em Cantoneira: 'iguais' ou 'desiguais'.",
    )
    espessura_mm = models.DecimalField(
        "Espessura / Parede (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    largura_mm = models.DecimalField(
        "Largura / Aba A (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Barra Chata (largura), Cantoneira (Aba A) ou Perfil (largura).",
    )
    aba_b_mm = models.DecimalField(
        "Aba B (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Cantoneira de abas desiguais.",
    )
    altura_mm = models.DecimalField(
        "Altura / Lado (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Tubo Quadrado/Retangular, Barra Quadrada ou Perfil U/I.",
    )
    diametro_externo_mm = models.DecimalField(
        "Diâmetro Externo (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Tubo Redondo ou Barra Redonda / Tarugo.",
    )
    tolerancia_mm = models.DecimalField(
        "Tolerância de Casamento (mm)",
        max_digits=5,
        decimal_places=3,
        default=Decimal("0.200"),
        help_text="Diferença máxima em mm aceita ao casar uma medida extraída do PDF.",
    )
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["tipo_material", "formato", "tipo_abas", "largura_mm", "altura_mm", "diametro_externo_mm", "espessura_mm", "rotulo"]
        unique_together = [("tipo_material", "rotulo")]
        verbose_name = "Configuração — Bitola Comercial"
        verbose_name_plural = "Configurações — Bitolas Comerciais"

    def __str__(self):
        return f"{self.get_tipo_material_display()} — {self.rotulo}"


class RegraCodificacaoMaterial(models.Model):
    """
    Tabela configurável de regras para classificação na Lista de Materiais
    e sugestão automática de códigos internos (ex.: FIX-PS-..., TM-ROL-..., TP-MET-...).
    """

    class CategoriaLM(models.TextChoices):
        SUBMONTAGEM = "submontagem", "Submontagens"
        PECA = "peca", "Peças (Desenhos)"
        FIXADOR = "fixador", "Fixadores"
        TRANSMISSAO = "transmissao", "Transmissão e Movimentação"
        ESTRUTURAL = "estrutural", "Estruturais"
        MATERIA_PRIMA = "materia_prima", "Matérias-primas"

    tipo_material = models.CharField(
        "Tipo de Material no Catálogo",
        max_length=30,
        db_index=True,
        help_text="Ex.: fixador, transmissao_movimentacao, chapa, barra_chata, cantoneira, tubo_perfil, auxiliar",
    )
    subtipo = models.CharField(
        "Subtipo / Chave Interna",
        max_length=50,
        blank=True,
        help_text="Ex.: parafuso_sextavado, anel_elastico, rolamento, mancal, metalon, barra_redonda",
    )
    categoria_lm = models.CharField(
        "Categoria na Lista de Materiais",
        max_length=20,
        choices=CategoriaLM.choices,
        default=CategoriaLM.ESTRUTURAL,
        db_index=True,
    )
    prefixo = models.CharField(
        "Prefixo do Código",
        max_length=24,
        help_text="Ex.: FIX-PS, FIX-PA, FIX-AE, TM-ROL, TM-MNC, CH, BC, CANT, TP-MET, AUX",
    )
    sufixo = models.CharField(
        "Sufixo Opcional",
        max_length=20,
        blank=True,
        help_text="Ex.: -CON para parafusos cabeça cônica.",
    )
    palavras_chave = models.CharField(
        "Palavras-chave de Reconhecimento (CSV)",
        max_length=350,
        blank=True,
        help_text="Termos separados por vírgula (sem acento, maiúsculo) para detectar este item em PDFs.",
    )
    prioridade = models.PositiveSmallIntegerField(
        "Prioridade (menor = avaliada primeiro)",
        default=50,
    )
    descricao = models.CharField("Observação / Exemplo", max_length=200, blank=True)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["prioridade", "tipo_material", "prefixo"]
        unique_together = [("tipo_material", "subtipo", "prefixo")]
        verbose_name = "Configuração — Regra de Codificação"
        verbose_name_plural = "Configurações — Regras de Codificação"

    def save(self, *args, **kwargs):
        if self.tipo_material:
            self.tipo_material = self.tipo_material.strip().lower()
        if self.subtipo:
            self.subtipo = self.subtipo.strip().lower()
        if self.prefixo:
            self.prefixo = self.prefixo.strip().upper()
        if self.sufixo:
            self.sufixo = self.sufixo.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.prefixo} ({self.tipo_material}/{self.subtipo or 'padrao'})"


class OpcaoTecnicaMaterial(models.Model):
    """
    Tabela única parametrizável para listas de opções técnicas de materiais
    (substratos, bases químicas, finalidades, tipos de isolação, fixadores, transmissão).
    Permite cadastrar novos valores pelo Admin sem alterar código ou gerar migrations.
    """

    class Grupo(models.TextChoices):
        CATEGORIA_ISOLACAO_CONDUTOR = "categoria_isolacao_condutor", "Condutor — Tipo de Isolação"
        SUBSTRATO_ISOLACAO = "substrato_isolacao", "Isolação / Manta — Substrato"
        FINALIDADE_ISOLACAO = "finalidade_isolacao", "Isolação / Manta — Finalidades"
        SUBSTRATO_FITA = "substrato_fita", "Fita / Cadarço — Substrato"
        FINALIDADE_FITA = "finalidade_fita", "Fita / Cadarço — Finalidades"
        BASE_QUIMICA_RESINA = "base_quimica_resina", "Resina / Verniz — Base Química"
        FINALIDADE_RESINA = "finalidade_resina", "Resina / Verniz — Finalidades"
        TIPO_FIXADOR = "tipo_fixador", "Fixador — Tipo de Fixador"
        ROSCA_METRICA = "rosca_metrica", "Fixador — Rosca Métrica (ISO / DIN)"
        ROSCA_POLEGADA = "rosca_polegada", "Fixador — Rosca Polegada (UNC / UNF)"
        SUBTIPO_TRANSMISSAO = "subtipo_transmissao", "Transmissão / Movimentação — Subtipo"

    grupo = models.CharField(
        "Grupo de Opção",
        max_length=40,
        choices=Grupo.choices,
        db_index=True,
    )
    codigo = models.CharField(
        "Código",
        max_length=40,
        help_text="Identificador interno (ex.: nomex, epoxi, parafuso_allen, rolamento).",
    )
    nome = models.CharField(
        "Nome de Exibição",
        max_length=120,
    )
    ordem = models.PositiveSmallIntegerField("Ordem", default=50)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["grupo", "ordem", "nome"]
        unique_together = [("grupo", "codigo")]
        verbose_name = "Configuração — Opção Técnica de Material"
        verbose_name_plural = "Configurações — Opções Técnicas de Materiais"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = self.codigo.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_grupo_display()}] {self.nome}"


