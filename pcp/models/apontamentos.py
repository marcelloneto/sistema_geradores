"""Modelo de Apontamento Real de Execução no Chão de Fábrica (PCP)."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .funcionarios import Funcionario
from .programacao import ProgramacaoEtapaPCP
from .recursos import RecursoProdutivo


class TipoEventoApontamento(models.TextChoices):
    PRODUCAO = "producao", "Produção"
    SETUP = "setup", "Setup / Preparação"
    RETRABALHO = "retrabalho", "Retrabalho"


class ApontamentoExecucao(models.Model):
    """Registro real de início e fim de execução de uma etapa em uma máquina/recurso."""

    programacao = models.ForeignKey(
        ProgramacaoEtapaPCP,
        on_delete=models.CASCADE,
        related_name="apontamentos",
        verbose_name="Programação PCP",
    )
    recurso = models.ForeignKey(
        RecursoProdutivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="apontamentos",
        verbose_name="Máquina / Recurso",
    )
    operador = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="apontamentos_pcp",
        verbose_name="Usuário Lançador",
    )
    funcionario = models.ForeignKey(
        Funcionario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="apontamentos_pcp",
        verbose_name="Funcionário Executante",
    )
    quantidade_meta_execucao = models.PositiveIntegerField(
        "Qtd. Meta desta Execução",
        null=True,
        blank=True,
        help_text="Quantidade planejada para ser fabricada nesta sequência/batelada.",
    )
    quantidade_produzida = models.PositiveIntegerField(
        "Qtd. Produzida (Boas)",
        default=0,
    )
    quantidade_refugo = models.PositiveIntegerField(
        "Qtd. Refugo",
        default=0,
    )
    tipo_evento = models.CharField(
        "Tipo de Evento",
        max_length=20,
        choices=TipoEventoApontamento.choices,
        default=TipoEventoApontamento.PRODUCAO,
    )
    inicio_em = models.DateTimeField("Início em", default=timezone.now, db_index=True)
    fim_em = models.DateTimeField("Fim em", null=True, blank=True, db_index=True)
    duracao_real_min = models.PositiveIntegerField(
        "Duração Real (min)",
        null=True,
        blank=True,
        help_text="Calculada automaticamente ao encerrar o apontamento.",
    )
    observacao = models.TextField("Observação", blank=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["-inicio_em", "-id"]
        verbose_name = "Apontamento de Execução"
        verbose_name_plural = "Apontamentos de Execução"

    def clean(self):
        super().clean()
        if self.fim_em and self.inicio_em and self.fim_em < self.inicio_em:
            raise ValidationError({"fim_em": "A data/hora de término não pode ser anterior ao início."})
        if self.quantidade_meta_execucao is not None and self.quantidade_meta_execucao < 1:
            raise ValidationError(
                {"quantidade_meta_execucao": "A quantidade meta da execução deve ser maior ou igual a 1."}
            )

    def calcular_duracao_minutos(self, referencia=None) -> int:
        fim = self.fim_em or referencia or timezone.now()
        segundos = max(0.0, (fim - self.inicio_em).total_seconds())
        if segundos == 0:
            return 0
        return max(1, int(round(segundos / 60.0)))

    def save(self, *args, **kwargs):
        if self.fim_em and self.duracao_real_min is None:
            self.duracao_real_min = self.calcular_duracao_minutos(self.fim_em)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        estado = "Em andamento" if not self.fim_em else f"{self.duracao_real_min or 0} min"
        return f"{self.get_tipo_evento_display()} — {self.programacao} ({estado})"
