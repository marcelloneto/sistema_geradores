"""Modelos de configuração dinâmica do Organizador (finalidades de adendos e extensões)."""

from __future__ import annotations

from django.db import models

from .base import TIPO_DOCUMENTO_CHOICES, sanitizar_segmento_pasta


class FinalidadeAdendoConfig(models.Model):
    """Tabela configurável de finalidades e pastas de adendos de documentos."""

    codigo = models.CharField(
        "Código",
        max_length=40,
        unique=True,
        help_text="Chave interna sem espaços (ex.: corte, cotacao, caldeiraria, modelo_3d).",
    )
    nome = models.CharField(
        "Nome de Exibição",
        max_length=80,
        help_text="Ex.: Caldeiraria / Dobra, Modelo 3D (STEP / IGES)",
    )
    nome_pasta = models.CharField(
        "Nome da Subpasta no Disco",
        max_length=80,
        help_text="Subpasta criada automaticamente dentro da pasta do documento (ex.: Corte, Cotação, Modelo 3D).",
    )
    ordem = models.PositiveSmallIntegerField("Ordem", default=50)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Configuração — Finalidade de Adendo"
        verbose_name_plural = "Configurações — Finalidades de Adendos"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = self.codigo.strip().lower()
        if self.nome_pasta:
            self.nome_pasta = sanitizar_segmento_pasta(self.nome_pasta, "Auxiliar")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} (pasta: {self.nome_pasta})"


class ExtensaoTipoDocumentoConfig(models.Model):
    """Tabela configurável de extensões editáveis aceitas por tipo de documento (RT, DT, CRO, etc.)."""

    tipo_documento = models.CharField(
        "Tipo de Documento",
        max_length=20,
        unique=True,
        choices=TIPO_DOCUMENTO_CHOICES,
    )
    extensoes_csv = models.CharField(
        "Extensões Permitidas (CSV)",
        max_length=255,
        help_text="Separadas por vírgula, com ponto (ex.: .docx,.doc,.xlsx).",
    )
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["tipo_documento"]
        verbose_name = "Configuração — Extensões por Tipo de Documento"
        verbose_name_plural = "Configurações — Extensões por Tipo de Documento"

    def __str__(self):
        return f"{self.tipo_documento}: {self.extensoes_csv}"
