"""Modelo relacional de aptidão técnica de materiais por aplicação e processo."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .base import Material


class AptidaoTecnicaMaterial(models.Model):
    """
    Registra a decisão técnica formal de aptidão de um item comercial (variante)
    para uma aplicação específica e, quando pertinente, um processo de impregnação.

    Apenas registros com `decisao = APTO` alimentam elegibilidade confirmada quando
    o filtro estrito do contexto estiver ativo. Ausência de registro equivale a
    revisão pendente.
    """

    class Aplicacao(models.TextChoices):
        IMPREGNACAO_PRINCIPAL = "impregnacao_principal", "Impregnação principal"
        ISOLACAO_RETA = "isolacao_reta", "Isolação principal — Parte reta"
        ISOLACAO_CABECEIRAS = "isolacao_cabeceiras", "Isolação principal — Cabeceiras"
        CONSOLIDACAO = "consolidacao", "Consolidação de condutores / barras"
        ANTICORONA_CONDUTIVA = "anticorona_condutiva", "Proteção anti-corona condutiva"
        CONTROLE_CAMPO_SEMICONDUTIVO = "controle_campo_semicondutivo", "Controle de campo / Semicondutivo"
        ACABAMENTO = "acabamento", "Acabamento / Proteção"
        # Vocabulário extensível para os próximos lotes de saneamento
        ENTRE_ESPIRAS = "entre_espiras", "Isolação entre espiras"
        TRANSPOSICAO = "transposicao", "Isolação da transposição"
        ENTRE_COLUNAS = "entre_colunas", "Isolação entre colunas"
        PANQUECA = "panqueca", "Isolação da panqueca"
        AMARRACAO_CADARCO = "amarracao_cadarco", "Amarração / Cadarço"
        SACRIFICIO = "sacrificio", "Sacrifício / Contração"
        ANTIADERENTE = "antiaderente", "Antiaderente / Desmolde"
        TERMORRETRATIL = "termorretratil", "Termorretrátil"
        AUTOFUSAO = "autofusao", "Autofusão"
        CONFORMACAO = "conformacao", "Conformação"

    class ProcessoAplicacao(models.TextChoices):
        GERAL = "geral", "Geral (independente do processo)"
        RESIN_RICH = "resin_rich", "Resin Rich"
        VPI = "vpi", "VPI"
        MANUAL = "manual", "Impregnação manual"

    class Decisao(models.TextChoices):
        APTO = "apto", "Apto"
        INAPTO = "inapto", "Inapto"
        PENDENTE = "pendente", "Pendente de revisão"

    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name="aptidoes_tecnicas",
        verbose_name="Material (variante)",
    )
    aplicacao = models.CharField(
        "Aplicação técnica",
        max_length=40,
        choices=Aplicacao.choices,
        db_index=True,
    )
    processo = models.CharField(
        "Processo aplicável",
        max_length=20,
        choices=ProcessoAplicacao.choices,
        default=ProcessoAplicacao.GERAL,
        db_index=True,
        help_text="Use 'Geral' quando a aptidão não depender do processo de impregnação.",
    )
    decisao = models.CharField(
        "Decisão técnica",
        max_length=15,
        choices=Decisao.choices,
        default=Decisao.PENDENTE,
        db_index=True,
    )
    evidencia = models.TextField(
        "Evidência / justificativa técnica",
        blank=True,
        help_text="Resumo técnico da decisão, restrições ou motivo da pendência/inaptidão.",
    )
    revisao_ficha = models.CharField(
        "Referência / revisão da ficha",
        max_length=160,
        blank=True,
        help_text="Boletim técnico, CQD/BT, catálogo ou revisão conferida.",
    )
    responsavel = models.CharField(
        "Responsável pela decisão",
        max_length=120,
        blank=True,
    )
    data_decisao = models.DateTimeField(
        "Data da decisão",
        null=True,
        blank=True,
    )
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Aptidão Técnica de Material"
        verbose_name_plural = "Aptidões Técnicas de Materiais"
        ordering = ("material_id", "aplicacao", "processo")
        constraints = [
            models.UniqueConstraint(
                fields=("material", "aplicacao", "processo"),
                name="uniq_aptidao_material_aplicacao_processo",
            )
        ]
        indexes = [
            models.Index(fields=("aplicacao", "processo", "decisao"), name="idx_aptidao_ctx_decisao"),
        ]

    def clean(self):
        super().clean()
        if not self.processo:
            self.processo = self.ProcessoAplicacao.GERAL
        if (
            self.aplicacao == self.Aplicacao.IMPREGNACAO_PRINCIPAL
            and self.processo == self.ProcessoAplicacao.RESIN_RICH
            and self.decisao == self.Decisao.APTO
        ):
            raise ValidationError(
                {
                    "decisao": (
                        "Impregnação principal não se aplica ao processo Resin Rich "
                        "(a resina já está incorporada na fita prepreg)."
                    )
                }
            )
        if self.decisao in (self.Decisao.APTO, self.Decisao.INAPTO) and self.data_decisao is None:
            self.data_decisao = timezone.now()

    def save(self, *args, **kwargs):
        if not self.processo:
            self.processo = self.ProcessoAplicacao.GERAL
        if self.decisao in (self.Decisao.APTO, self.Decisao.INAPTO) and self.data_decisao is None:
            self.data_decisao = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return (
            f"{self.material} — {self.get_aplicacao_display()} "
            f"({self.get_processo_display()}): {self.get_decisao_display()}"
        )
