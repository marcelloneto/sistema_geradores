from django.conf import settings
from django.db import models


class GeracaoCAD(models.Model):
    projeto = models.ForeignKey("organizador.OrdemServico", null=True, on_delete=models.SET_NULL)
    maquina = models.ForeignKey("cadastros.Maquina", null=True, on_delete=models.SET_NULL)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    numero_os = models.CharField(max_length=60)
    numero_serie = models.CharField(max_length=120)
    arquivo_equacoes = models.CharField(max_length=255)
    gerado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-gerado_em", "-pk")


class ConfiguracaoGerada(models.Model):
    geracao = models.ForeignKey(GeracaoCAD, on_delete=models.CASCADE, related_name="configuracoes")
    desenho = models.ForeignKey("organizador.DocumentoItem", null=True, blank=True, on_delete=models.SET_NULL)
    codigo_desenho = models.CharField(max_length=100, blank=True)
    nome_arquivo = models.CharField(max_length=180)
    arquivo_equacoes = models.CharField(max_length=255, blank=True, default="")
    configuracao = models.CharField(max_length=255)
    propriedades = models.JSONField(default=dict)
