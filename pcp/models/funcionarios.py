"""Modelo de Cadastro de Funcionários / Operadores do módulo PCP."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from .setores import SetorProdutivo


class Funcionario(models.Model):
    """Colaborador / operador de chão de fábrica vinculado às execuções do PCP."""

    nome = models.CharField("Nome Completo", max_length=150)
    cargo = models.CharField(
        "Cargo / Função",
        max_length=120,
        help_text="Ex.: Torneiro CNC, Soldador TIG/MIG, Bobinador, Montador Mecânico, Inspetor.",
    )
    setor_padrao = models.ForeignKey(
        SetorProdutivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="funcionarios",
        verbose_name="Setor Padrão",
    )
    matricula = models.CharField("Matrícula (opcional)", max_length=30, blank=True)
    usuario_sistema = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="perfis_funcionario_pcp",
        verbose_name="Usuário do Sistema (opcional)",
    )
    ativo = models.BooleanField("Ativo", default=True, db_index=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["nome", "id"]
        verbose_name = "Funcionário / Operador"
        verbose_name_plural = "Funcionários / Operadores"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        self.cargo = (self.cargo or "").strip()
        self.matricula = (self.matricula or "").strip()
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome do funcionário."})
        if not self.cargo:
            raise ValidationError({"cargo": "Informe o cargo do funcionário."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} — {self.cargo}"
