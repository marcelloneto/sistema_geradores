from decimal import Decimal
from django.db import models

from ..base import ClasseTermica, Material


class Condutor(Material):
    TIPO_FIXO = Material.TipoMaterial.CONDUTOR

    class MaterialCondutor(models.TextChoices):
        COBRE = "cobre", "Cobre Eletrolítico"
        ALUMINIO = "aluminio", "Alumínio"

    class Forma(models.TextChoices):
        RETANGULAR = "retangular", "Retangular"
        QUADRADO = "quadrado", "Quadrado"
        REDONDO = "redondo", "Redondo"

    class CategoriaIsolacao(models.TextChoices):
        NU = "nu", "Nu (Sem isolação)"
        ESMALTADO = "esmaltado", "Esmaltado"
        ESMALTADO_VIDRO = "esmaltado_vidro", "Esmalte + Fibra de Vidro"
        FIBRA_VIDRO = "fibra_vidro", "Fibra de Vidro (Daglas / Poliglas / Coralglas)"
        FILME_POLIIMIDA = "poliimida", "Filme Poliimida (Kapton)"
        POLIIMIDA_ARAMIDA = "poliimida_aramida", "Poliimida + Aramida (Kapton + Nomex)"
        MICA = "mica", "Fita de Mica"
        PAPEL_ARAMIDA = "aramida", "Papel Aramida (Nomex)"

    material_condutor = models.CharField(
        "Metal base",
        max_length=20,
        choices=MaterialCondutor.choices,
        default=MaterialCondutor.COBRE,
        db_index=True,
    )
    forma = models.CharField(
        "Forma",
        max_length=20,
        choices=Forma.choices,
        default=Forma.RETANGULAR,
        db_index=True,
    )
    categoria_isolacao = models.CharField(
        "Categoria de isolação",
        max_length=40,
        default=CategoriaIsolacao.FIBRA_VIDRO,
        db_index=True,
    )

    def get_categoria_isolacao_display(self) -> str:
        from materiais.services.config_service import obter_label_opcao_tecnica

        return obter_label_opcao_tecnica(
            "categoria_isolacao_condutor",
            self.categoria_isolacao,
            fallback=list(self.CategoriaIsolacao.choices),
        )

    tipo_isolacao = models.CharField(
        "Especificação da isolação",
        max_length=100,
        blank=True,
        help_text="Ex.: Coralglas, Coraltherm HG, Poliglas ER1, Grau 2",
    )
    largura_mm = models.DecimalField(
        "Largura cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    altura_mm = models.DecimalField(
        "Altura cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    lado_mm = models.DecimalField(
        "Lado cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    diametro_mm = models.DecimalField(
        "Diâmetro cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    largura_isolacao_mm = models.DecimalField(
        "Largura com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    altura_isolacao_mm = models.DecimalField(
        "Altura com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    lado_isolacao_mm = models.DecimalField(
        "Lado com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    diametro_isolacao_mm = models.DecimalField(
        "Diâmetro com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("8960.00"),
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Condutor"
        verbose_name_plural = "Condutores"

    def clean(self):
        super().clean()
        if self.forma == self.Forma.REDONDO:
            self.largura_mm = None
            self.altura_mm = None
            self.largura_isolacao_mm = None
            self.altura_isolacao_mm = None
            self.lado_mm = None
            self.lado_isolacao_mm = None
        elif self.forma == self.Forma.QUADRADO:
            self.largura_mm = None
            self.altura_mm = None
            self.largura_isolacao_mm = None
            self.altura_isolacao_mm = None
            self.diametro_mm = None
            self.diametro_isolacao_mm = None
        else:
            self.diametro_mm = None
            self.diametro_isolacao_mm = None
            self.lado_mm = None
            self.lado_isolacao_mm = None
