"""Modelos de Recursos Produtivos (Máquinas, Bancadas, Boxes e Postos) do PCP."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models

from .setores import SetorProdutivo, slugificar_codigo_pcp


class TipoRecursoProdutivo(models.TextChoices):
    MAQUINA = "maquina", "Máquina"
    POSTO = "posto", "Posto / Box"
    BANCADA = "bancada", "Bancada"
    EQUIPAMENTO_LOTE = "equipamento_lote", "Equipamento (Lote)"
    CABINE = "cabine", "Cabine"
    LABORATORIO = "laboratorio", "Laboratório / Ensaios"
    TERCEIRO = "terceiro", "Serviço Externo / Terceiros"


class StatusOperacionalRecurso(models.TextChoices):
    DISPONIVEL = "disponivel", "Disponível"
    MANUTENCAO = "manutencao", "Em manutenção"
    INATIVO = "inativo", "Inativo"


class RecursoProdutivo(models.Model):
    """Máquina, bancada, box ou posto produtivo onde as etapas são executadas."""

    setor = models.ForeignKey(
        SetorProdutivo,
        on_delete=models.PROTECT,
        related_name="recursos",
        verbose_name="Setor Produtivo",
    )
    codigo = models.CharField("Código", max_length=50, unique=True)
    nome = models.CharField("Nome da Máquina / Recurso", max_length=140, unique=True)
    tipo_recurso = models.CharField(
        "Tipo de Recurso",
        max_length=25,
        choices=TipoRecursoProdutivo.choices,
        default=TipoRecursoProdutivo.MAQUINA,
        db_index=True,
    )
    capacidade_diaria_min = models.PositiveIntegerField(
        "Capacidade Diária (min)",
        default=480,
        help_text="Capacidade padrão em minutos por dia útil (ex.: 480 min = 8h/dia).",
    )
    permite_execucao_simultanea = models.BooleanField(
        "Permite Execução Simultânea",
        default=False,
        help_text="Marque para equipamentos em lote (ex.: estufa, tanque VPI, terceiros) que atendem vários itens ao mesmo tempo.",
    )
    status_operacional = models.CharField(
        "Status Operacional",
        max_length=20,
        choices=StatusOperacionalRecurso.choices,
        default=StatusOperacionalRecurso.DISPONIVEL,
        db_index=True,
    )
    processos_habilitados = models.ManyToManyField(
        "organizador.ProcessoFabricacao",
        blank=True,
        related_name="recursos_pcp_habilitados",
        verbose_name="Processos Habilitados",
    )
    observacoes = models.TextField("Observações", blank=True)
    ordem = models.PositiveSmallIntegerField("Ordem de Exibição", default=50)
    ativo = models.BooleanField("Ativo", default=True, db_index=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["setor__ordem", "ordem", "nome"]
        verbose_name = "Recurso Produtivo (Máquina / Posto)"
        verbose_name_plural = "Recursos Produtivos (Máquinas / Postos)"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome da máquina ou recurso."})
        if not (self.codigo or "").strip():
            self.codigo = slugificar_codigo_pcp(self.nome)
        else:
            self.codigo = slugificar_codigo_pcp(self.codigo)
        if not self.codigo:
            raise ValidationError({"codigo": "Informe um código válido para o recurso."})
        if self.capacidade_diaria_min is None or self.capacidade_diaria_min < 1:
            raise ValidationError(
                {"capacidade_diaria_min": "A capacidade diária deve ser maior que zero minutos."}
            )

    def save(self, *args, **kwargs):
        self.nome = (self.nome or "").strip()
        if not (self.codigo or "").strip() and self.nome:
            self.codigo = slugificar_codigo_pcp(self.nome)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.setor.nome})"
