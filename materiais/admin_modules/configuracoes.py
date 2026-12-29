from django.contrib import admin

from ..models import (
    AptidaoTecnicaMaterial,
    BitolaComercial,
    FamiliaMaterial,
    LigaMetalicaConfig,
    NormaTecnica,
    OpcaoTecnicaMaterial,
    RegraCodificacaoMaterial,
)


@admin.register(AptidaoTecnicaMaterial)
class AptidaoTecnicaMaterialAdmin(admin.ModelAdmin):
    list_display = (
        "material",
        "aplicacao",
        "processo",
        "decisao",
        "revisao_ficha",
        "responsavel",
        "data_decisao",
        "data_atualizacao",
    )
    list_filter = ("aplicacao", "processo", "decisao")
    search_fields = (
        "material__codigo_material",
        "material__nome",
        "evidencia",
        "revisao_ficha",
        "responsavel",
    )
    autocomplete_fields = ("material",)
    ordering = ("aplicacao", "processo", "material__nome")


@admin.register(FamiliaMaterial)
class FamiliaMaterialAdmin(admin.ModelAdmin):
    list_display = ("nome", "identificador", "fabricante", "ativo", "data_atualizacao")
    list_filter = ("ativo",)
    list_editable = ("ativo",)
    search_fields = ("nome", "identificador", "fabricante", "descricao")
    ordering = ("nome",)


@admin.register(NormaTecnica)
class NormaTecnicaAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "orgao",
        "categoria_lm",
        "tipo_fixador_padrao",
        "prefixo_codigo",
        "sufixo_codigo",
        "descricao",
        "ativo",
    )
    list_filter = ("orgao", "categoria_lm", "ativo")
    list_editable = ("categoria_lm", "prefixo_codigo", "ativo")
    search_fields = ("codigo", "descricao", "palavras_chave", "tipo_fixador_padrao")
    ordering = ("orgao", "codigo")


@admin.register(LigaMetalicaConfig)
class LigaMetalicaConfigAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "nome",
        "sigla_codigo",
        "densidade_kg_m3",
        "aliases",
        "ordem",
        "ativo",
    )
    list_filter = ("ativo",)
    list_editable = ("sigla_codigo", "densidade_kg_m3", "ordem", "ativo")
    search_fields = ("codigo", "nome", "sigla_codigo", "aliases")
    ordering = ("ordem", "nome")


@admin.register(BitolaComercial)
class BitolaComercialAdmin(admin.ModelAdmin):
    list_display = (
        "rotulo",
        "tipo_material",
        "formato",
        "tipo_abas",
        "espessura_mm",
        "largura_mm",
        "aba_b_mm",
        "altura_mm",
        "diametro_externo_mm",
        "ativo",
    )
    list_filter = ("tipo_material", "formato", "tipo_abas", "ativo")
    list_editable = ("ativo",)
    search_fields = ("rotulo", "formato")
    ordering = ("tipo_material", "formato", "tipo_abas", "largura_mm", "espessura_mm", "rotulo")


@admin.register(RegraCodificacaoMaterial)
class RegraCodificacaoMaterialAdmin(admin.ModelAdmin):
    list_display = (
        "prefixo",
        "tipo_material",
        "subtipo",
        "categoria_lm",
        "sufixo",
        "prioridade",
        "palavras_chave",
        "ativo",
    )
    list_filter = ("tipo_material", "categoria_lm", "ativo")
    list_editable = ("prioridade", "ativo")
    search_fields = ("prefixo", "subtipo", "palavras_chave", "descricao")
    ordering = ("prioridade", "tipo_material", "prefixo")


@admin.register(OpcaoTecnicaMaterial)
class OpcaoTecnicaMaterialAdmin(admin.ModelAdmin):
    list_display = ("nome", "grupo", "codigo", "ordem", "ativo")
    list_filter = ("grupo", "ativo")
    list_editable = ("ordem", "ativo")
    search_fields = ("codigo", "nome")
    ordering = ("grupo", "ordem", "nome")
