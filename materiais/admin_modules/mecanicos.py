from django.contrib import admin

from ..models import (
    BarraChata,
    Cantoneira,
    Chapa,
    Fixador,
    TransmissaoMovimentacao,
    TuboPerfil,
)
from .base import BaseMaterialAdmin


@admin.register(Chapa)
class ChapaAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "liga_metalica",
        "bitola_comercial",
        "espessura_mm",
        "peso_especifico_kg_m2",
        "acabamento",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("liga_metalica", "acabamento", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Chapa",
            {
                "fields": (
                    ("liga_metalica", "bitola_comercial", "espessura_mm"),
                    ("largura_padrao_mm", "comprimento_padrao_mm", "acabamento"),
                    ("densidade_kg_m3", "peso_especifico_kg_m2"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(BarraChata)
class BarraChataAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "liga_metalica",
        "bitola_comercial",
        "espessura_mm",
        "largura_mm",
        "peso_linear_kg_m",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("liga_metalica", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Barra Chata",
            {
                "fields": (
                    ("liga_metalica", "bitola_comercial"),
                    ("espessura_mm", "largura_mm", "comprimento_barra_m"),
                    ("densidade_kg_m3", "peso_linear_kg_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Cantoneira)
class CantoneiraAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "liga_metalica",
        "tipo_abas",
        "bitola_comercial",
        "aba_a_mm",
        "aba_b_mm",
        "espessura_mm",
        "peso_linear_kg_m",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("liga_metalica", "tipo_abas", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Cantoneira",
            {
                "fields": (
                    ("liga_metalica", "tipo_abas", "bitola_comercial"),
                    ("aba_a_mm", "aba_b_mm", "espessura_mm"),
                    ("comprimento_barra_m", "densidade_kg_m3", "peso_linear_kg_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(TuboPerfil)
class TuboPerfilAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "formato",
        "liga_metalica",
        "bitola_comercial",
        "diametro_externo_mm",
        "altura_mm",
        "largura_mm",
        "espessura_parede_mm",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("formato", "liga_metalica", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações do Tubo / Perfil",
            {
                "fields": (
                    ("formato", "liga_metalica", "bitola_comercial"),
                    ("diametro_externo_mm", "altura_mm", "largura_mm", "espessura_parede_mm"),
                    ("comprimento_barra_m", "densidade_kg_m3", "peso_linear_kg_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Fixador)
class FixadorAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "tipo_fixador",
        "norma",
        "rosca_bitola",
        "comprimento_mm",
        "classe_resistencia",
        "liga_metalica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("tipo_fixador", "liga_metalica", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações do Fixador",
            {
                "fields": (
                    ("tipo_fixador", "norma", "rosca_bitola"),
                    ("comprimento_mm", "classe_resistencia"),
                    ("liga_metalica", "acabamento"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(TransmissaoMovimentacao)
class TransmissaoMovimentacaoAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "subtipo",
        "codigo_referencia",
        "fabricante_marca",
        "dimensoes_especificacao",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("subtipo", "liga_metalica", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações de Transmissão / Movimentação",
            {
                "fields": (
                    ("subtipo", "codigo_referencia", "fabricante_marca"),
                    ("dimensoes_especificacao", "liga_metalica"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )
