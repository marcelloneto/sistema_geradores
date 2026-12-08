"""
Modelos de previsão de processos de fabricação vinculados às entidades da
estrutura do projeto (`Conjunto`, `Subconjunto` ou `Item`), separados do
catálogo de processos e dos modelos reutilizáveis de rota.

Escopo estritamente voltado à previsão de fabricação (sem datas planejadas ou
realizadas, calendário, agendamento ou controle de prazos).
"""

from __future__ import annotations

import re
import unicodedata

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models


def _slugificar_codigo_processo(texto: str) -> str:
    norm = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", norm.strip().lower()).strip("_")
    return slug[:50]


class CategoriaProcesso(models.TextChoices):
    USINAGEM = "usinagem", "Usinagem"
    CALDEIRARIA_CONFORMACAO = "caldeiraria_conformacao", "Corte, Dobra e Conformação"
    SOLDAGEM = "soldagem", "Soldagem"
    MONTAGEM = "montagem", "Montagem Mecânica"
    BOBINAGEM_ELETRICA = "bobinagem_eletrica", "Bobinagem, Isolamento e Impregnação"
    BALANCEAMENTO = "balanceamento", "Balanceamento"
    ACABAMENTO_SUPERFICIAL = "acabamento_superficial", "Pintura, Acabamento e Tratamentos"
    INSPECAO_ENSAIOS = "inspecao_ensaios", "Inspeções e Testes"
    OUTRO = "outro", "Outros Processos"


class TipoExecucaoProcesso(models.TextChoices):
    INTERNA = "interna", "Interna"
    TERCEIROS = "terceiros", "Terceiros"


class BaseTempoProcesso(models.TextChoices):
    UNIDADE = "unidade", "Por unidade do item"
    LOTE = "lote", "Por lote"


class TipoItemProjetoProcesso(models.TextChoices):
    PECA = "peca", "Peça"
    MONTAGEM = "montagem", "Montagem"


class TipoAplicacaoModeloRota(models.TextChoices):
    PECA = "peca", "Peça"
    MONTAGEM = "montagem", "Montagem"
    AMBOS = "ambos", "Peça ou Montagem"


class ModoFornecimentoItem(models.TextChoices):
    COM_PROCESSOS = "com_processos", "Requer processos de fabricação"
    COMPRADO_PRONTO = "comprado_pronto", "Comprado pronto"


class StatusEtapaProcesso(models.TextChoices):
    PREVISTA = "prevista", "Prevista"
    EM_ANDAMENTO = "em_andamento", "Em andamento"
    CONCLUIDA = "concluida", "Concluída"
    DISPENSADA = "dispensada", "Dispensada (não aplicável)"


TRANSICOES_STATUS_ETAPA: dict[str, set[str]] = {
    StatusEtapaProcesso.PREVISTA: {
        StatusEtapaProcesso.PREVISTA,
        StatusEtapaProcesso.EM_ANDAMENTO,
        StatusEtapaProcesso.CONCLUIDA,
        StatusEtapaProcesso.DISPENSADA,
    },
    StatusEtapaProcesso.EM_ANDAMENTO: {
        StatusEtapaProcesso.EM_ANDAMENTO,
        StatusEtapaProcesso.PREVISTA,
        StatusEtapaProcesso.CONCLUIDA,
    },
    StatusEtapaProcesso.CONCLUIDA: {
        StatusEtapaProcesso.CONCLUIDA,
        StatusEtapaProcesso.EM_ANDAMENTO,
    },
    StatusEtapaProcesso.DISPENSADA: {
        StatusEtapaProcesso.DISPENSADA,
        StatusEtapaProcesso.PREVISTA,
    },
}


def validar_transicao_status_etapa(
    status_atual: str,
    status_novo: str,
    opcional: bool = False,
) -> None:
    """Valida transição de status permitida para uma etapa de rota do projeto."""
    validos = {c[0] for c in StatusEtapaProcesso.choices}
    if status_novo not in validos:
        raise ValidationError({"status": f"Status '{status_novo}' inválido para etapa de processo."})

    if status_novo == StatusEtapaProcesso.DISPENSADA and not opcional:
        raise ValidationError(
            {"status": "Apenas etapas marcadas como opcionais podem receber o status 'Dispensada'."}
        )

    if not status_atual:
        if status_novo not in (StatusEtapaProcesso.PREVISTA, StatusEtapaProcesso.DISPENSADA):
            raise ValidationError(
                {"status": "Uma nova etapa deve iniciar como 'Prevista' (ou 'Dispensada' se for opcional)."}
            )
        return

    permitidos = TRANSICOES_STATUS_ETAPA.get(status_atual, set())
    if status_novo not in permitidos:
        labels = dict(StatusEtapaProcesso.choices)
        raise ValidationError(
            {
                "status": (
                    f"Transição de status não permitida: "
                    f"'{labels.get(status_atual, status_atual)}' → '{labels.get(status_novo, status_novo)}'."
                )
            }
        )


class ProcessoFabricacao(models.Model):
    """Catálogo configurável de processos de fabricação disponíveis para seleção."""

    codigo = models.CharField(
        "Código",
        max_length=50,
        unique=True,
        help_text="Identificador interno sem espaços (ex.: torneamento, solda_brasagem, balanceamento_rotor).",
    )
    nome = models.CharField("Nome do Processo", max_length=120, unique=True)
    categoria = models.CharField(
        "Categoria",
        max_length=30,
        choices=CategoriaProcesso.choices,
        default=CategoriaProcesso.OUTRO,
        db_index=True,
    )
    descricao_padrao = models.TextField(
        "Descrição / Instruções Padrão",
        blank=True,
        help_text="Sugestão inicial copiada ao adicionar este processo em um modelo ou rota.",
    )
    execucao_padrao = models.CharField(
        "Execução Padrão",
        max_length=20,
        choices=TipoExecucaoProcesso.choices,
        default=TipoExecucaoProcesso.INTERNA,
    )
    tempo_padrao_min = models.PositiveIntegerField(
        "Tempo Padrão Sugerido (min)",
        null=True,
        blank=True,
        help_text="Estimativa inicial opcional em minutos (execução interna).",
    )
    prazo_padrao_dias = models.PositiveIntegerField(
        "Prazo Padrão Sugerido (dias úteis)",
        null=True,
        blank=True,
        help_text="Estimativa inicial opcional em dias úteis (execução em terceiros).",
    )
    base_tempo_padrao = models.CharField(
        "Base de Tempo Padrão",
        max_length=20,
        choices=BaseTempoProcesso.choices,
        default=BaseTempoProcesso.UNIDADE,
    )
    ordem = models.PositiveSmallIntegerField("Ordem de Exibição", default=50)
    ativo = models.BooleanField("Ativo", default=True, db_index=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Catálogo — Processo de Fabricação"
        verbose_name_plural = "Catálogo — Processos de Fabricação"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome do processo de fabricação."})
        if not (self.codigo or "").strip():
            self.codigo = _slugificar_codigo_processo(self.nome)
        else:
            self.codigo = _slugificar_codigo_processo(self.codigo)
        if not self.codigo:
            raise ValidationError({"codigo": "Informe um código válido para o processo."})
        if self.tempo_padrao_min is not None and self.tempo_padrao_min < 1:
            raise ValidationError({"tempo_padrao_min": "O tempo padrão sugerido deve ser maior que zero minutos."})
        if self.prazo_padrao_dias is not None and self.prazo_padrao_dias < 1:
            raise ValidationError({"prazo_padrao_dias": "O prazo padrão sugerido deve ser maior que zero dias úteis."})

    def save(self, *args, **kwargs):
        self.nome = (self.nome or "").strip()
        if not (self.codigo or "").strip() and self.nome:
            self.codigo = _slugificar_codigo_processo(self.nome)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.get_categoria_display()})"


class ModeloRotaProcesso(models.Model):
    """Modelo reutilizável de sequência de etapas de fabricação."""

    nome = models.CharField("Nome do Modelo", max_length=150, unique=True)
    descricao = models.TextField("Descrição / Uso Recomendado", blank=True)
    tipo_aplicacao = models.CharField(
        "Aplicação Recomendada",
        max_length=20,
        choices=TipoAplicacaoModeloRota.choices,
        default=TipoAplicacaoModeloRota.AMBOS,
        db_index=True,
    )
    ativo = models.BooleanField("Ativo", default=True, db_index=True)
    criado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="modelos_rota_processo_criados",
        verbose_name="Criado por",
    )
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Modelo Reutilizável de Rota"
        verbose_name_plural = "Modelos Reutilizáveis de Rota"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome do modelo de rota."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.get_tipo_aplicacao_display()})"


class EtapaModeloRota(models.Model):
    """Etapa pertencente a um modelo reutilizável de rota (independente das rotas já aplicadas)."""

    modelo = models.ForeignKey(
        ModeloRotaProcesso,
        on_delete=models.CASCADE,
        related_name="etapas",
        verbose_name="Modelo de Rota",
    )
    processo_catalogo = models.ForeignKey(
        ProcessoFabricacao,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="etapas_modelos",
        verbose_name="Processo do Catálogo",
    )
    ordem = models.PositiveIntegerField("Ordem", default=1)
    nome = models.CharField("Nome da Etapa", max_length=150)
    descricao = models.TextField("Descrição / Instruções", blank=True)
    tempo_estimado_min = models.PositiveIntegerField(
        "Tempo Estimado (min)",
        null=True,
        blank=True,
        default=None,
    )
    prazo_estimado_dias = models.PositiveIntegerField(
        "Prazo Estimado (dias úteis)",
        null=True,
        blank=True,
        default=None,
    )
    base_tempo = models.CharField(
        "Base da Estimativa",
        max_length=20,
        choices=BaseTempoProcesso.choices,
        default=BaseTempoProcesso.UNIDADE,
    )
    tipo_execucao = models.CharField(
        "Execução",
        max_length=20,
        choices=TipoExecucaoProcesso.choices,
        default=TipoExecucaoProcesso.INTERNA,
    )
    opcional = models.BooleanField("Etapa Opcional", default=False)

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "Etapa de Modelo de Rota"
        verbose_name_plural = "Etapas de Modelos de Rota"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome and self.processo_catalogo_id:
            self.nome = self.processo_catalogo.nome
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome da etapa."})
        if self.ordem is None or self.ordem < 1:
            raise ValidationError({"ordem": "A ordem da etapa deve ser maior ou igual a 1."})
        if self.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
            if self.prazo_estimado_dias is None or self.prazo_estimado_dias < 1:
                raise ValidationError(
                    {"prazo_estimado_dias": "Para etapas em terceiros, informe o prazo estimado em dias úteis (mínimo 1)."}
                )
            self.tempo_estimado_min = None
            self.base_tempo = BaseTempoProcesso.LOTE
        else:
            if self.tempo_estimado_min is None or self.tempo_estimado_min < 1:
                raise ValidationError(
                    {"tempo_estimado_min": "Para etapas internas, o tempo estimado deve ser maior que zero minutos."}
                )
            self.prazo_estimado_dias = None
        if self.modelo_id:
            qs = EtapaModeloRota.objects.filter(modelo_id=self.modelo_id, ordem=self.ordem)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"ordem": f"Já existe uma etapa na ordem {self.ordem} neste modelo."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.modelo.nome} #{self.ordem} — {self.nome}"


class RotaProcessoItem(models.Model):
    """
    Rota de previsão de fabricação pertencente a uma entidade da estrutura do projeto:
    `Conjunto` (ou Componente no Modelo 2), `Subconjunto` ou `Item` (peça ou montagem),
    sempre vinculada à OS/projeto correspondente.
    """

    conjunto = models.OneToOneField(
        "organizador.Conjunto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="rota_processos",
        verbose_name="Conjunto / Componente",
    )
    subconjunto = models.OneToOneField(
        "organizador.Subconjunto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="rota_processos",
        verbose_name="Subconjunto",
    )
    item = models.OneToOneField(
        "organizador.Item",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="rota_processos",
        verbose_name="Item do Projeto",
    )
    ordem_servico = models.ForeignKey(
        "organizador.OrdemServico",
        on_delete=models.CASCADE,
        related_name="rotas_processos",
        verbose_name="Ordem de Serviço / Projeto",
    )
    tipo_item_projeto = models.CharField(
        "Natureza do Item",
        max_length=20,
        choices=TipoItemProjetoProcesso.choices,
        default=TipoItemProjetoProcesso.PECA,
    )
    modo_fornecimento = models.CharField(
        "Modo de Fornecimento",
        max_length=20,
        choices=ModoFornecimentoItem.choices,
        default=ModoFornecimentoItem.COM_PROCESSOS,
        db_index=True,
    )
    quantidade_referencia = models.PositiveIntegerField(
        "Quantidade de Referência",
        default=1,
        help_text="Quantidade do item utilizada para totalizar etapas estimadas por unidade versus por lote.",
    )
    modelo_origem = models.ForeignKey(
        ModeloRotaProcesso,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rotas_aplicadas",
        verbose_name="Último Modelo Aplicado (referência)",
    )
    modelo_origem_nome = models.CharField(
        "Nome do Modelo Aplicado (snapshot)",
        max_length=150,
        blank=True,
    )
    observacoes = models.TextField("Observações de Fabricação", blank=True)
    atualizado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rotas_processos_atualizadas",
        verbose_name="Atualizado por",
    )
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem_servico_id", "conjunto_id", "subconjunto_id", "item_id"]
        verbose_name = "Rota de Processos do Projeto"
        verbose_name_plural = "Rotas de Processos do Projeto"
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(conjunto__isnull=False) & models.Q(subconjunto__isnull=True) & models.Q(item__isnull=True))
                    | (models.Q(conjunto__isnull=True) & models.Q(subconjunto__isnull=False) & models.Q(item__isnull=True))
                    | (models.Q(conjunto__isnull=True) & models.Q(subconjunto__isnull=True) & models.Q(item__isnull=False))
                ),
                name="ck_rota_processo_alvo_unico",
            ),
        ]

    @property
    def alvo_tipo(self) -> str:
        if self.conjunto_id:
            return "conjunto"
        if self.subconjunto_id:
            return "subconjunto"
        if self.item_id:
            return "item"
        return ""

    @property
    def alvo_obj(self):
        if self.conjunto_id:
            return self.conjunto
        if self.subconjunto_id:
            return self.subconjunto
        if self.item_id:
            return self.item
        return None

    def _os_id_do_alvo(self) -> int | None:
        if self.conjunto_id:
            return self.conjunto.os_id
        if self.subconjunto_id:
            return self.subconjunto.conjunto.os_id
        if self.item_id:
            return self.item.subconjunto.conjunto.os_id
        return None

    def clean(self):
        super().clean()
        alvos_preenchidos = sum(bool(x) for x in (self.conjunto_id, self.subconjunto_id, self.item_id))
        if alvos_preenchidos != 1:
            raise ValidationError(
                "A rota deve estar vinculada a exatamente uma entidade da estrutura do projeto "
                "(Conjunto/Componente, Subconjunto ou Item)."
            )

        os_do_alvo_id = self._os_id_do_alvo()
        if not self.ordem_servico_id:
            self.ordem_servico_id = os_do_alvo_id
        elif self.ordem_servico_id != os_do_alvo_id:
            raise ValidationError(
                {"ordem_servico": "A Ordem de Serviço informada não corresponde ao projeto da entidade selecionada."}
            )

        if self.quantidade_referencia is None or self.quantidade_referencia < 1:
            raise ValidationError(
                {"quantidade_referencia": "A quantidade de referência deve ser maior ou igual a 1."}
            )

    def save(self, *args, **kwargs):
        if not self.ordem_servico_id:
            os_alvo = self._os_id_do_alvo()
            if os_alvo:
                self.ordem_servico_id = os_alvo
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Rota {self.ordem_servico.numero_os} / {self.alvo_obj} ({self.get_modo_fornecimento_display()})"


class EtapaRotaItem(models.Model):
    """Etapa independente e editável da rota de fabricação de um Item do projeto."""

    rota = models.ForeignKey(
        RotaProcessoItem,
        on_delete=models.CASCADE,
        related_name="etapas",
        verbose_name="Rota do Item",
    )
    processo_catalogo = models.ForeignKey(
        ProcessoFabricacao,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="etapas_itens",
        verbose_name="Processo do Catálogo",
    )
    ordem = models.PositiveIntegerField("Ordem", default=1)
    nome = models.CharField("Nome da Etapa", max_length=150)
    descricao = models.TextField("Descrição / Instruções", blank=True)
    tempo_estimado_min = models.PositiveIntegerField(
        "Tempo Estimado (min)",
        null=True,
        blank=True,
        default=None,
    )
    prazo_estimado_dias = models.PositiveIntegerField(
        "Prazo Estimado (dias úteis)",
        null=True,
        blank=True,
        default=None,
    )
    base_tempo = models.CharField(
        "Base da Estimativa",
        max_length=20,
        choices=BaseTempoProcesso.choices,
        default=BaseTempoProcesso.UNIDADE,
    )
    tipo_execucao = models.CharField(
        "Execução",
        max_length=20,
        choices=TipoExecucaoProcesso.choices,
        default=TipoExecucaoProcesso.INTERNA,
    )
    opcional = models.BooleanField("Etapa Opcional", default=False)
    status = models.CharField(
        "Status",
        max_length=20,
        choices=StatusEtapaProcesso.choices,
        default=StatusEtapaProcesso.PREVISTA,
        db_index=True,
    )
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "Etapa de Rota do Item"
        verbose_name_plural = "Etapas de Rotas dos Itens"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        if not self.nome and self.processo_catalogo_id:
            self.nome = self.processo_catalogo.nome
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome da etapa."})
        if self.ordem is None or self.ordem < 1:
            raise ValidationError({"ordem": "A ordem da etapa deve ser maior ou igual a 1."})
        if self.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
            if self.prazo_estimado_dias is None or self.prazo_estimado_dias < 1:
                raise ValidationError(
                    {"prazo_estimado_dias": "Para etapas em terceiros, informe o prazo estimado em dias úteis (mínimo 1)."}
                )
            self.tempo_estimado_min = None
            self.base_tempo = BaseTempoProcesso.LOTE
        else:
            if self.tempo_estimado_min is None or self.tempo_estimado_min < 1:
                raise ValidationError(
                    {"tempo_estimado_min": "Para etapas internas, o tempo estimado deve ser maior que zero minutos."}
                )
            self.prazo_estimado_dias = None

        status_anterior = ""
        if self.pk:
            status_anterior = (
                EtapaRotaItem.objects.filter(pk=self.pk).values_list("status", flat=True).first() or ""
            )
        validar_transicao_status_etapa(
            status_atual=status_anterior,
            status_novo=self.status,
            opcional=bool(self.opcional),
        )

        if self.rota_id:
            qs = EtapaRotaItem.objects.filter(rota_id=self.rota_id, ordem=self.ordem)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"ordem": f"Já existe uma etapa na ordem {self.ordem} nesta rota."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.rota.alvo_obj} #{self.ordem} — {self.nome}"
