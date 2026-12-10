from __future__ import annotations

from django.conf import settings
from django.db import models

from fotos.constants import ETAPAS


class FotoOS(models.Model):
    class OrigemData(models.TextChoices):
        EXIF = "exif", "EXIF da câmera"
        UPLOAD = "upload", "Data do envio"
        MANUAL = "manual", "Data informada"

    servico = models.ForeignKey(
        "fotos.ServicoFotosOS",
        on_delete=models.CASCADE,
        related_name="fotos",
        verbose_name="Serviço",
    )
    nome_arquivo = models.CharField(max_length=255)
    nome_original = models.CharField(max_length=255, blank=True)
    tipo_midia = models.CharField(
        "Tipo de mídia",
        max_length=10,
        choices=[("imagem", "Imagem"), ("video", "Vídeo")],
        default="imagem",
        db_index=True,
    )
    caminho_arquivo = models.CharField(max_length=600)
    caminho_thumb = models.CharField(max_length=600, blank=True)
    hash_sha256 = models.CharField(max_length=64, db_index=True, blank=True)
    data_referencia = models.DateField(db_index=True)
    sequencial_dia = models.PositiveIntegerField()
    data_captura_exif = models.DateTimeField(null=True, blank=True)
    origem_data = models.CharField(
        max_length=12,
        choices=OrigemData.choices,
        default=OrigemData.UPLOAD,
    )
    largura_px = models.PositiveIntegerField(null=True, blank=True)
    altura_px = models.PositiveIntegerField(null=True, blank=True)
    tamanho_bytes = models.PositiveIntegerField(null=True, blank=True)
    fotografo_usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fotos_registradas",
    )
    fotografo_funcionario = models.ForeignKey(
        "pcp.Funcionario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fotos_registradas",
    )
    fotografo_nome = models.CharField("Quem tirou a foto", max_length=150, blank=True)
    enviado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fotos_enviadas",
    )
    legenda = models.CharField("Legenda / Descrição", max_length=300, blank=True)
    etapa = models.CharField(max_length=20, choices=ETAPAS, blank=True, default="")
    destaque_relatorio = models.BooleanField("Destaque para relatório", default=False, db_index=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data_referencia", "-sequencial_dia", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=("servico", "nome_arquivo"),
                name="uniq_foto_os_servico_nome",
            ),
            models.UniqueConstraint(
                fields=("servico", "hash_sha256"),
                condition=~models.Q(hash_sha256=""),
                name="uniq_foto_os_servico_hash",
            ),
        ]
        indexes = [
            models.Index(fields=("servico", "data_referencia", "sequencial_dia")),
            models.Index(fields=("servico", "etapa", "destaque_relatorio")),
        ]
        verbose_name = "Foto da Ordem de Serviço"
        verbose_name_plural = "Fotos das Ordens de Serviço"

    def __str__(self):
        return self.nome_arquivo