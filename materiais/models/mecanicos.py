from decimal import Decimal
from django.db import models

from .base import (
    DENSIDADE_POR_LIGA_KG_M3,
    LigaMetalica,
    Material,
    obter_densidade_padrao_liga,
)


def _display_liga(codigo: str) -> str:
    from materiais.services.config_service import obter_nome_liga

    return obter_nome_liga(codigo)


def _display_opcao(grupo: str, codigo: str, fallback) -> str:
    from materiais.services.config_service import obter_label_opcao_tecnica

    return obter_label_opcao_tecnica(grupo, codigo, fallback=list(fallback))


class Chapa(Material):
    TIPO_FIXO = Material.TipoMaterial.CHAPA

    class Acabamento(models.TextChoices):
        LAMINADA_QUENTE = "laminada_quente", "Laminada a Quente (FQ)"
        LAMINADA_FRIO = "laminada_frio", "Laminada a Frio (FF)"
        DECAPADA = "decapada", "Decapada / Oleada"
        GALVANIZADA = "galvanizada", "Galvanizada"
        ESCOVADA = "escovada", "Escovada / Polida"
        XADREZ = "xadrez", "Xadrez / Antiderrapante"
        OUTRO = "outro", "Outro"

    liga_metalica = models.CharField(
        "Liga / Material",
        max_length=40,
        default=LigaMetalica.AISI_1020,
        db_index=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)
    bitola_comercial = models.CharField(
        "Bitola comercial",
        max_length=40,
        db_index=True,
        help_text='Ex.: 2 mm, 3 mm, 1/8", 3/16", 1/4", 3/8", 1/2", 1"',
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=3,
        db_index=True,
        help_text='Ex.: 9,525 para 3/8", 6,350 para 1/4", 3,175 para 1/8"',
    )
    largura_padrao_mm = models.DecimalField(
        "Largura comercial da chapa (mm)",
        max_digits=9,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Ex.: 1200 ou 1500 mm (opcional)",
    )
    comprimento_padrao_mm = models.DecimalField(
        "Comprimento comercial da chapa (mm)",
        max_digits=9,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Ex.: 3000 mm (opcional)",
    )
    acabamento = models.CharField(
        "Acabamento superficial",
        max_length=25,
        choices=Acabamento.choices,
        default=Acabamento.LAMINADA_QUENTE,
        db_index=True,
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    peso_especifico_kg_m2 = models.DecimalField(
        "Massa específica (kg/m²)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Calculada automaticamente se deixada em branco (espessura × densidade / 1000).",
    )

    class Meta:
        verbose_name = "Chapa Metálica"
        verbose_name_plural = "Chapas Metálicas"

    def save(self, *args, **kwargs):
        if self.densidade_kg_m3 is None:
            self.densidade_kg_m3 = obter_densidade_padrao_liga(self.liga_metalica)
        if self.peso_especifico_kg_m2 is None and self.espessura_mm and self.densidade_kg_m3:
            self.peso_especifico_kg_m2 = (
                self.espessura_mm * self.densidade_kg_m3 / Decimal("1000")
            ).quantize(Decimal("0.001"))
        super().save(*args, **kwargs)


class BarraChata(Material):
    TIPO_FIXO = Material.TipoMaterial.BARRA_CHATA

    liga_metalica = models.CharField(
        "Liga / Material",
        max_length=40,
        default=LigaMetalica.AISI_1020,
        db_index=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)
    bitola_comercial = models.CharField(
        "Bitola comercial",
        max_length=60,
        blank=True,
        db_index=True,
        help_text='Ex.: 1/4" × 2", 3/8" × 3", 6,35 × 50,8 mm',
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=3,
        db_index=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=3,
        db_index=True,
    )
    comprimento_barra_m = models.DecimalField(
        "Comprimento comercial da barra (m)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        default=Decimal("6.000"),
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    peso_linear_kg_m = models.DecimalField(
        "Peso linear (kg/m)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Calculado automaticamente se deixado em branco.",
    )

    class Meta:
        verbose_name = "Barra Chata"
        verbose_name_plural = "Barras Chatas"

    def save(self, *args, **kwargs):
        if self.densidade_kg_m3 is None:
            self.densidade_kg_m3 = obter_densidade_padrao_liga(self.liga_metalica)
        if self.peso_linear_kg_m is None and self.espessura_mm and self.largura_mm and self.densidade_kg_m3:
            self.peso_linear_kg_m = (
                self.espessura_mm * self.largura_mm * self.densidade_kg_m3 / Decimal("1000000")
            ).quantize(Decimal("0.001"))
        super().save(*args, **kwargs)


class Cantoneira(Material):
    TIPO_FIXO = Material.TipoMaterial.CANTONEIRA

    class TipoAbas(models.TextChoices):
        IGUAIS = "iguais", "Abas Iguais"
        DESIGUAIS = "desiguais", "Abas Desiguais"

    liga_metalica = models.CharField(
        "Liga / Material",
        max_length=40,
        default=LigaMetalica.ASTM_A36,
        db_index=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)
    tipo_abas = models.CharField(
        "Tipo de abas",
        max_length=15,
        choices=TipoAbas.choices,
        default=TipoAbas.IGUAIS,
        db_index=True,
    )
    bitola_comercial = models.CharField(
        "Bitola comercial",
        max_length=60,
        blank=True,
        db_index=True,
        help_text='Ex.: 1.1/2" × 3/16", 2" × 1/4", 50 × 50 × 6 mm',
    )
    aba_a_mm = models.DecimalField(
        "Aba A (mm)",
        max_digits=8,
        decimal_places=3,
        db_index=True,
    )
    aba_b_mm = models.DecimalField(
        "Aba B (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Igual à Aba A para cantoneiras de abas iguais.",
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=3,
        db_index=True,
    )
    comprimento_barra_m = models.DecimalField(
        "Comprimento comercial da barra (m)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        default=Decimal("6.000"),
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    peso_linear_kg_m = models.DecimalField(
        "Peso linear (kg/m)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Calculado automaticamente se deixado em branco.",
    )

    class Meta:
        verbose_name = "Cantoneira"
        verbose_name_plural = "Cantoneiras"

    def save(self, *args, **kwargs):
        if self.aba_b_mm is None and self.aba_a_mm is not None:
            self.aba_b_mm = self.aba_a_mm
        if self.densidade_kg_m3 is None:
            self.densidade_kg_m3 = obter_densidade_padrao_liga(self.liga_metalica)
        if (
            self.peso_linear_kg_m is None
            and self.aba_a_mm
            and self.aba_b_mm
            and self.espessura_mm
            and self.densidade_kg_m3
        ):
            area_mm2 = (self.aba_a_mm + self.aba_b_mm - self.espessura_mm) * self.espessura_mm
            if area_mm2 > 0:
                self.peso_linear_kg_m = (
                    area_mm2 * self.densidade_kg_m3 / Decimal("1000000")
                ).quantize(Decimal("0.001"))
        super().save(*args, **kwargs)


class TuboPerfil(Material):
    TIPO_FIXO = Material.TipoMaterial.TUBO_PERFIL

    class Formato(models.TextChoices):
        TUBO_REDONDO = "tubo_redondo", "Tubo Redondo"
        TUBO_QUADRADO = "tubo_quadrado", "Tubo Quadrado (Metalon)"
        TUBO_RETANGULAR = "tubo_retangular", "Tubo Retangular (Metalon)"
        BARRA_REDONDA = "barra_redonda", "Barra Redonda / Tarugo"
        BARRA_QUADRADA = "barra_quadrada", "Barra Quadrada"
        PERFIL_U = "perfil_u", "Perfil U"
        PERFIL_I = "perfil_i", "Perfil I / W / H"
        OUTRO = "outro", "Outro Perfil"

    formato = models.CharField(
        "Formato / Perfil",
        max_length=25,
        choices=Formato.choices,
        default=Formato.TUBO_REDONDO,
        db_index=True,
    )
    liga_metalica = models.CharField(
        "Liga / Material",
        max_length=40,
        default=LigaMetalica.AISI_1020,
        db_index=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)
    bitola_comercial = models.CharField(
        "Bitola / Designação comercial",
        max_length=80,
        blank=True,
        db_index=True,
        help_text='Ex.: Metalon 50×30×2,0 mm, Tubo Ø 2" Sch 40, Tarugo Ø 100 mm, Perfil U 4"',
    )
    diametro_externo_mm = models.DecimalField(
        "Diâmetro externo (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    altura_mm = models.DecimalField(
        "Altura / Lado A (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    largura_mm = models.DecimalField(
        "Largura / Lado B (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    espessura_parede_mm = models.DecimalField(
        "Espessura / Parede (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    comprimento_barra_m = models.DecimalField(
        "Comprimento comercial (m)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        default=Decimal("6.000"),
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    peso_linear_kg_m = models.DecimalField(
        "Peso linear (kg/m)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Tubo / Perfil / Barra"
        verbose_name_plural = "Tubos, Perfis e Barras"

    def save(self, *args, **kwargs):
        if self.densidade_kg_m3 is None:
            self.densidade_kg_m3 = obter_densidade_padrao_liga(self.liga_metalica)
        super().save(*args, **kwargs)


class Fixador(Material):
    TIPO_FIXO = Material.TipoMaterial.FIXADOR

    class TipoFixador(models.TextChoices):
        PARAFUSO_ALLEN = "parafuso_allen", "Parafuso Allen (Cab. Cilíndrica)"
        PARAFUSO_ALLEN_CONICO = "parafuso_allen_conico", "Parafuso Allen (Cab. Cônica)"
        PARAFUSO_SEXTAVADO = "parafuso_sextavado", "Parafuso Sextavado"
        PRISIONEIRO = "prisioneiro", "Prisioneiro / Barra Roscada"
        PORCA = "porca", "Porca"
        ARRUELA_LISA = "arruela_lisa", "Arruela Lisa"
        ARRUELA_PRESSAO = "arruela_pressao", "Arruela de Pressão"
        PINO_CHAVETA = "pino_chaveta", "Pino / Contrapino / Chaveta"
        OUTRO = "outro", "Outro Fixador"

    tipo_fixador = models.CharField(
        "Tipo de fixador",
        max_length=40,
        default=TipoFixador.PARAFUSO_ALLEN,
        db_index=True,
    )

    def get_tipo_fixador_display(self) -> str:
        return _display_opcao("tipo_fixador", self.tipo_fixador, self.TipoFixador.choices)
    norma = models.CharField(
        "Norma (ISO / DIN)",
        max_length=50,
        blank=True,
        db_index=True,
        help_text="Ex.: ISO 4762, ISO 10642, DIN 933, DIN 125",
    )
    rosca_bitola = models.CharField(
        "Rosca / Bitola",
        max_length=40,
        db_index=True,
        help_text='Ex.: M6, M8, M10, M12, M16, M20, 1/2" UNC',
    )
    comprimento_mm = models.DecimalField(
        "Comprimento (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_resistencia = models.CharField(
        "Classe de resistência",
        max_length=40,
        blank=True,
        help_text="Ex.: 8.8, 10.9, 12.9, A2-70, A4-80",
    )
    liga_metalica = models.CharField(
        "Liga / Material",
        max_length=40,
        default=LigaMetalica.LIGA_ACO,
        db_index=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)
    acabamento = models.CharField(
        "Acabamento",
        max_length=60,
        blank=True,
        help_text="Ex.: Oxidado Preto, Zincado Branco, Inox, Bicromatizado",
    )

    class Meta:
        verbose_name = "Fixador (Parafuso / Porca / Arruela)"
        verbose_name_plural = "Fixadores (Parafusos, Porcas e Arruelas)"


class TransmissaoMovimentacao(Material):
    TIPO_FIXO = Material.TipoMaterial.TRANSMISSAO_MOVIMENTACAO

    class Subtipo(models.TextChoices):
        ROLAMENTO = "rolamento", "Rolamento"
        MANCAL = "mancal", "Mancal / Caixa de Mancal"
        BUCHA_GUIA = "bucha_guia", "Bucha / Guia Linear"
        RETENTOR_VEDACAO = "retentor_vedacao", "Retentor / Vedação / O-ring"
        ENGRENAGEM = "engrenagem", "Engrenagem"
        POLIA = "polia", "Polia"
        CORREIA_CORRENTE = "correia_corrente", "Correia / Corrente"
        ACOPLAMENTO = "acoplamento", "Acoplamento"
        EIXO_COMERCIAL = "eixo_comercial", "Eixo / Componente de Transmissão"
        OUTRO = "outro", "Outro Elemento"

    subtipo = models.CharField(
        "Tipo de elemento",
        max_length=40,
        default=Subtipo.ROLAMENTO,
        db_index=True,
    )

    def get_subtipo_display(self) -> str:
        return _display_opcao("subtipo_transmissao", self.subtipo, self.Subtipo.choices)
    codigo_referencia = models.CharField(
        "Referência / Série (ex.: 6210-2RS, 22220 E)",
        max_length=80,
        blank=True,
        db_index=True,
    )
    fabricante_marca = models.CharField(
        "Fabricante / Marca (ex.: SKF, FAG, NSK)",
        max_length=80,
        blank=True,
    )
    dimensoes_especificacao = models.CharField(
        "Dimensões / Especificação",
        max_length=150,
        blank=True,
        help_text="Ex.: Ø50 × Ø90 × 20 mm, Passo 12,7 mm",
    )
    liga_metalica = models.CharField(
        "Material / Liga",
        max_length=40,
        default=LigaMetalica.LIGA_ACO,
        blank=True,
    )

    def get_liga_metalica_display(self) -> str:
        return _display_liga(self.liga_metalica)

    class Meta:
        verbose_name = "Transmissão / Movimentação"
        verbose_name_plural = "Transmissão e Movimentação"
