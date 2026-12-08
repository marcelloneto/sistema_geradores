"""Modelo de Programação e Alocação de Etapas no PCP."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from .funcionarios import Funcionario
from .recursos import RecursoProdutivo
from .setores import SetorProdutivo


class PrioridadePCP(models.TextChoices):
    BAIXA = "baixa", "Baixa"
    NORMAL = "normal", "Normal"
    ALTA = "alta", "Alta"
    URGENTE = "urgente", "Urgente"


class SituacaoExecucaoPCP(models.TextChoices):
    AGUARDANDO_FILA = "aguardando_fila", "Aguardando fila"
    PROGRAMADA = "programada", "Programada"
    EM_EXECUCAO = "em_execucao", "Em execução"
    PAUSADA = "pausada", "Pausada"
    BLOQUEADA = "bloqueada", "Bloqueada"
    AGUARDANDO_TERCEIRO = "aguardando_terceiro", "Em terceiros"
    CONCLUIDA = "concluida", "Concluída"


class ProgramacaoEtapaPCP(models.Model):
    """
    Alocação e controle operacional no PCP para uma `EtapaRotaItem` prevista
    pela Engenharia, mantendo desacoplamento total entre previsão técnica e
    programação/execução de fábrica.
    """

    etapa_rota = models.OneToOneField(
        "organizador.EtapaRotaItem",
        on_delete=models.CASCADE,
        related_name="programacao_pcp",
        verbose_name="Etapa da Rota (Engenharia)",
    )
    setor = models.ForeignKey(
        SetorProdutivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes",
        verbose_name="Setor Alocado",
    )
    recurso = models.ForeignKey(
        RecursoProdutivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes",
        verbose_name="Máquina / Recurso Alocado",
    )
    prioridade = models.CharField(
        "Prioridade",
        max_length=15,
        choices=PrioridadePCP.choices,
        default=PrioridadePCP.NORMAL,
        db_index=True,
    )
    ordem_fila = models.PositiveIntegerField(
        "Ordem na Fila",
        default=100,
        help_text="Posição relativa na fila da máquina ou setor (menor número executa antes).",
    )
    data_inicio_prevista = models.DateField("Início Previsto (PCP)", null=True, blank=True)
    data_fim_prevista = models.DateField("Fim Previsto (PCP)", null=True, blank=True)
    situacao_execucao = models.CharField(
        "Situação no PCP",
        max_length=25,
        choices=SituacaoExecucaoPCP.choices,
        default=SituacaoExecucaoPCP.AGUARDANDO_FILA,
        db_index=True,
    )
    motivo_bloqueio_ou_pausa = models.CharField(
        "Motivo de Pausa / Bloqueio",
        max_length=255,
        blank=True,
    )
    fornecedor_terceiro = models.ForeignKey(
        "cadastros.Fornecedor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes_pcp",
        verbose_name="Fornecedor Terceirizado",
    )
    responsavel_operador = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes_pcp_operadas",
        verbose_name="Usuário Operador (auditoria)",
    )
    funcionario_responsavel = models.ForeignKey(
        Funcionario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes_pcp",
        verbose_name="Funcionário Responsável",
    )
    quantidade_planejada = models.PositiveIntegerField(
        "Quantidade Planejada (PCP)",
        null=True,
        blank=True,
        help_text="Quando vazio, herda a quantidade de referência da Engenharia.",
    )
    observacoes = models.TextField("Observações do PCP", blank=True)
    atualizado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programacoes_pcp_atualizadas",
        verbose_name="Atualizado por",
    )
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem_fila", "id"]
        verbose_name = "Programação de Etapa (PCP)"
        verbose_name_plural = "Programações de Etapas (PCP)"

    def clean(self):
        super().clean()
        if self.recurso_id and not self.setor_id:
            self.setor_id = self.recurso.setor_id
        elif self.recurso_id and self.setor_id and self.recurso.setor_id != self.setor_id:
            raise ValidationError(
                {"recurso": "A máquina/recurso selecionado pertence a outro setor produtivo."}
            )
        if self.quantidade_planejada is not None and self.quantidade_planejada < 1:
            raise ValidationError(
                {"quantidade_planejada": "A quantidade planejada deve ser maior ou igual a 1."}
            )
        if (
            self.data_inicio_prevista
            and self.data_fim_prevista
            and self.data_fim_prevista < self.data_inicio_prevista
        ):
            raise ValidationError(
                {"data_fim_prevista": "A data de fim prevista não pode ser anterior à data de início prevista."}
            )

    def save(self, *args, **kwargs):
        if self.recurso_id and not self.setor_id:
            self.setor_id = self.recurso.setor_id
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        destino = self.recurso.nome if self.recurso_id else (self.setor.nome if self.setor_id else "Sem alocação")
        return f"PCP #{self.pk} — {self.etapa_rota} [{destino}]"
