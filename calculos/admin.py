from django.contrib import admin
from .models import ParametroCalculo


@admin.register(ParametroCalculo)
class ParametroCalculoAdmin(admin.ModelAdmin):
    list_display = ("nome", "chave", "grupo", "valor", "unidade", "ativo")
    list_filter = ("grupo", "ativo")
    list_editable = ("valor", "ativo")
    search_fields = ("chave", "nome", "descricao")
    ordering = ("grupo", "nome")
