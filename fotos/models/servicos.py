from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from fotos.constants import normalizar_nome_servico


class ServicoFotosOS(models.Model):
    ordem_servico = models.ForeignKey(
        "cadastros.OrdemServico",
        on_delete=models.PROTECT,
        related_name="servicos_fotos",
        verbose_name="Ordem de Serviço",
    )
    nome = models.CharField("Nome do serviço", max_length=150)
    nome_pasta = models.CharField("Nome da pasta", max_length=160)
    nome_normalizado = models.CharField(max_length=160, db_index=True)
    descricao = models.TextField("Descrição / Observações", blank=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="servicos_fotos_criados",
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome_normalizado", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=("ordem_servico", "nome_normalizado"),
                name="uniq_servico_fotos_os_nome_norm",
            )
        ]
        indexes = [models.Index(fields=("ordem_servico", "criado_em"))]
        verbose_name = "Serviço fotográfico da OS"
        verbose_name_plural = "Serviços fotográficos das OSs"

    def clean(self):
        super().clean()
        self.nome = (self.nome or "").strip()
        self.nome_normalizado = normalizar_nome_servico(self.nome)
        if not self.nome:
            raise ValidationError({"nome": "Informe o nome do serviço."})

    def save(self, *args, **kwargs):
        self.nome = (self.nome or "").strip()
        self.nome_normalizado = normalizar_nome_servico(self.nome)
        super().save(*args, **kwargs)

    @property
    def primeira_alteracao_em(self):
        primeira_foto = self.fotos.order_by("criado_em").values_list("criado_em", flat=True).first()
        return min(self.criado_em, primeira_foto) if primeira_foto else self.criado_em

    @property
    def ultima_alteracao_em(self):
        ultima_foto = self.fotos.order_by("-atualizado_em").values_list("atualizado_em", flat=True).first()
        return max(self.atualizado_em, ultima_foto) if ultima_foto else self.atualizado_em

    def __str__(self):
        return f"{self.ordem_servico} — {self.nome}"