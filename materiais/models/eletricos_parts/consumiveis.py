from decimal import Decimal
from django.db import models

from ..base import ClasseTermica, Material


class MaterialSolda(Material):
    TIPO_FIXO = Material.TipoMaterial.SOLDA

    class FamiliaLiga(models.TextChoices):
        SILFOS_CU_P = "silfos_cu_p", "Silfoscoper Cobre-Fósforo (Cu-P / BCuP-2)"
        SILFOS_AG = "silfos_ag", "Silfoscoper Prata-Cobre-Fósforo (Ag-Cu-P / BCuP-3 a 5)"
        PRATA_BAG = "prata_bag", "Liga de Prata (Ag-Cu-Zn / BAg)"
        LATAO_BRONZE = "latao", "Solda Amarela / Latão / Bronze"
        ESTANHO = "estanho", "Solda Branda (Sn-Ag / Sn-Pb)"
        OUTRA = "outra", "Outra Liga"

    class FormatoVareta(models.TextChoices):
        VARETA_CHATA = "vareta_chata", "Vareta Chata / Retangular"
        VARETA_REDONDA = "vareta_redonda", "Vareta Redonda"
        FITA_LAMINA = "fita_lamina", "Fita / Lâmina de Brasagem"
        FIO_ROLO = "fio_rolo", "Fio em Rolo"
        FLUXO_PASTA = "fluxo_pasta", "Fluxo / Pasta de Brasagem"

    familia_liga = models.CharField(
        "Família da liga",
        max_length=25,
        choices=FamiliaLiga.choices,
        default=FamiliaLiga.SILFOS_AG,
        db_index=True,
    )
    norma_aws = models.CharField(
        "Classificação AWS / DIN",
        max_length=40,
        blank=True,
        db_index=True,
        help_text="Ex.: BCuP-5 (15% Ag), BCuP-3 (5% Ag), BCuP-2 (0% Ag)",
    )
    formato = models.CharField(
        "Formato",
        max_length=20,
        choices=FormatoVareta.choices,
        default=FormatoVareta.VARETA_CHATA,
        db_index=True,
    )
    teor_prata_pct = models.DecimalField(
        "Teor de Prata - Ag (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        db_index=True,
    )
    teor_fosforo_pct = models.DecimalField(
        "Teor de Fósforo - P (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    teor_cobre_pct = models.DecimalField(
        "Teor de Cobre - Cu (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    temperatura_solidus_c = models.PositiveIntegerField(
        "Temperatura Solidus (°C)",
        null=True,
        blank=True,
    )
    temperatura_liquidus_c = models.PositiveIntegerField(
        "Temperatura Liquidus (°C)",
        null=True,
        blank=True,
    )
    temperatura_trabalho_c = models.PositiveIntegerField(
        "Temperatura de trabalho (°C)",
        null=True,
        blank=True,
        db_index=True,
    )
    requer_fluxo = models.BooleanField(
        "Requer fluxo externo?",
        default=False,
        db_index=True,
        help_text="Cu-Cu com Silfoscoper é autofluxante; Cu-Latão exige fluxo",
    )
    fluxo_recomendado = models.CharField(
        "Fluxo recomendado",
        max_length=100,
        blank=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura / Diâmetro (mm)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    largura_mm = models.DecimalField(
        "Largura vareta chata (mm)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    comprimento_mm = models.DecimalField(
        "Comprimento vareta (mm)",
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Vareta de Solda / Brasagem"
        verbose_name_plural = "Varetas de Solda e Brasagem"


class CordaoPavio(Material):
    TIPO_FIXO = Material.TipoMaterial.CORDAO_PAVIO

    class TipoCordao(models.TextChoices):
        PAVIO = "pavio", "Pavio Central"
        CAMISA = "camisa", "Camisa / Espaguete Trançado"
        ARO = "aro", "Cordão para Aro de Amarração"
        BARBANTE_ROVING = "barbante_roving", "Barbante / Roving / Fio de Amarração"

    class PropriedadeEletrica(models.TextChoices):
        ISOLANTE = "isolante", "Isolante"
        SEMICONDUTIVO = "semicondutivo", "Semicondutivo"
        CONDUTIVO = "condutivo", "Condutivo"

    tipo = models.CharField(
        "Tipo",
        max_length=20,
        choices=TipoCordao.choices,
        db_index=True,
    )
    propriedade_eletrica = models.CharField(
        "Propriedade elétrica",
        max_length=20,
        choices=PropriedadeEletrica.choices,
        default=PropriedadeEletrica.ISOLANTE,
        db_index=True,
    )
    material_base = models.CharField(
        "Material base",
        max_length=100,
        default="Fibra de vidro",
        db_index=True,
    )
    impregnado = models.BooleanField(
        "Pré-impregnado / Resinável?",
        default=False,
        db_index=True,
    )
    diametro_mm = models.DecimalField(
        "Diâmetro (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    comprimento_rolo_m = models.DecimalField(
        "Comprimento do rolo (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Pavio / Camisa / Aro"
        verbose_name_plural = "Pavios, Camisas e Aros"
