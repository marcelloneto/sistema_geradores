"""Modelos de Setores Produtivos do módulo PCP."""

from __future__ import annotations

import re
import unicodedata

from django.core.exceptions import ValidationError
from django.db import models


def slugificar_codigo_pcp(texto: str) -> str:
    norm = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", norm.strip().lower()).strip("_")
    return slug[:50]


class SetorProdutivo(models.Model):
    """Setor produtivo da fábrica (ex.: Usinagem, Caldeiraria e Soldagem, Bobinagem)."""

    codigo = models.CharField("Código", max_length=50, unique=True)
    nome = models.CharField("Nome do Setor", max_length=120, unique=True)
    cor_badge = models.CharField(
        "Cor de Destaque",
        max_length=20,
        default="blue",
        help_text="Identificador visual (ex.: blue, amber, emerald, violet, cyan, rose, slate, indigo, orange).",
    )
    descricao = models.TextField("Descrição", blank=True)
    processos_padrao = models.ManyToManyField(
        "organizador.ProcessoFabricacao",
        blank=True,
        related_name="setores_pcp_padrao",
        verbose_name="Processos Padrão do Setor",
    )
    ordem = models.PositiveSmallIntegerField("Ordem de Exibição", default=50)
    ativo = models.BooleanField("Ativo", default=True, db_index=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Setor Produtivo"
        verbose_name_plural = "Setores Produtivos"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome do setor produtivo."})
        if not (self.codigo or "").strip():
            self.codigo = slugificar_codigo_pcp(self.nome)
        else:
            self.codigo = slugificar_codigo_pcp(self.codigo)
        if not self.codigo:
            raise ValidationError({"codigo": "Informe um código válido para o setor."})

    def save(self, *args, **kwargs):
        self.nome = (self.nome or "").strip()
        if not (self.codigo or "").strip() and self.nome:
            self.codigo = slugificar_codigo_pcp(self.nome)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome
