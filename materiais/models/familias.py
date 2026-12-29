"""Modelo opcional de agrupamento por modelo/família de variantes de material."""

from django.db import models
from django.utils.text import slugify


class FamiliaMaterial(models.Model):
    """
    Agrupa variantes do mesmo modelo de material (ex.: Fita de Mica 1230G em várias
    espessuras/larguras) sem substituir os registros individuais nem alterar a FK
    para os modelos concretos.
    """

    nome = models.CharField("Nome do modelo / família", max_length=150)
    identificador = models.CharField(
        "Identificador estável",
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Código estável único do modelo (ex.: MICA-1230G, NOMEX-410).",
    )
    fabricante = models.CharField(
        "Fabricante / Marca (opcional)",
        max_length=120,
        blank=True,
    )
    descricao = models.TextField("Observações", blank=True)
    ativo = models.BooleanField("Ativo", default=True)
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Modelo / Família de Material"
        verbose_name_plural = "Modelos / Famílias de Materiais"
        ordering = ("nome",)
        indexes = [
            models.Index(fields=["nome"]),
            models.Index(fields=["ativo"]),
        ]

    def __str__(self) -> str:
        if self.fabricante:
            return f"{self.nome} ({self.fabricante})"
        return self.nome

    def clean(self):
        if self.nome:
            self.nome = self.nome.strip()
        if self.fabricante:
            self.fabricante = self.fabricante.strip()
        if self.identificador:
            self.identificador = self.identificador.strip().upper()
        elif self.nome:
            self.identificador = slugify(self.nome).upper()[:100]

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
