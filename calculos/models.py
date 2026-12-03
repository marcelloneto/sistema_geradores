from decimal import Decimal
from django.db import models


class ParametroCalculo(models.Model):
    """
    Tabela configurável de parâmetros padrão do motor de cálculos de engenharia
    (densidades padrão, folgas, coeficientes de segurança e sobreposições de fitas).
    """

    class Grupo(models.TextChoices):
        GERAL = "geral", "Geral / Segurança"
        CONDUTOR = "condutor", "Condutor / Metal"
        ISOLACAO = "isolacao", "Isolação / Sobreposições"
        ROEBEL = "roebel", "Barra Roebel"
        MULTIESPIRA = "multiespira", "Bobina Multiespira"

    chave = models.CharField(
        "Chave Técnica",
        max_length=60,
        unique=True,
        help_text="Identificador usado pelo motor de cálculo (ex.: densidade_cobre_padrao_kg_m3).",
    )
    grupo = models.CharField(
        "Grupo",
        max_length=20,
        choices=Grupo.choices,
        default=Grupo.GERAL,
        db_index=True,
    )
    nome = models.CharField("Nome do Parâmetro", max_length=120)
    valor = models.DecimalField(
        "Valor Padrão",
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    unidade = models.CharField(
        "Unidade",
        max_length=25,
        blank=True,
        help_text="Ex.: kg/m³, %, mm, fator",
    )
    descricao = models.CharField("Descrição / Uso", max_length=255, blank=True)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["grupo", "nome"]
        verbose_name = "Configuração — Parâmetro de Cálculo"
        verbose_name_plural = "Configurações — Parâmetros de Cálculo"

    def save(self, *args, **kwargs):
        if self.chave:
            self.chave = self.chave.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        un = f" {self.unidade}" if self.unidade else ""
        return f"{self.nome}: {self.valor}{un}"
