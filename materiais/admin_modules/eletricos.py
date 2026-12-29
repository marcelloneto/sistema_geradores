from django.contrib import admin

from ..models import (
    AptidaoTecnicaMaterial,
    Calco,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)
from .base import (
    BaseMaterialAdmin,
    FinalidadeJsonListFilter,
    PrecoFornecedorMaterialInline,
)


@admin.register(Condutor)
class CondutorAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "material_condutor",
        "forma",
        "categoria_isolacao",
        "largura_mm",
        "altura_mm",
        "diametro_mm",
        "tipo_isolacao",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "material_condutor",
        "forma",
        "categoria_isolacao",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Características Determinantes",
            {
                "fields": (
                    ("material_condutor", "forma", "classe_termica"),
                    ("categoria_isolacao", "tipo_isolacao"),
                )
            },
        ),
        (
            "Dimensões e Densidade",
            {
                "fields": (
                    ("largura_mm", "altura_mm", "lado_mm", "diametro_mm"),
                    ("largura_isolacao_mm", "altura_isolacao_mm", "lado_isolacao_mm", "diametro_isolacao_mm"),
                    "densidade_kg_m3",
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


class AptidaoTecnicaMaterialInline(admin.TabularInline):
    model = AptidaoTecnicaMaterial
    fk_name = "material"
    extra = 0
    fields = ("aplicacao", "processo", "decisao", "revisao_ficha", "evidencia", "responsavel", "data_decisao")


@admin.register(Isolacao)
class IsolacaoAdmin(BaseMaterialAdmin):
    inlines = (AptidaoTecnicaMaterialInline, PrecoFornecedorMaterialInline)
    list_display = (
        "codigo_material",
        "nome",
        "categoria",
        "tipo_fita_isolante",
        "finalidades_texto",
        "substrato",
        "adesivado",
        "tipo_adesivo",
        "espessura_mm",
        "largura_mm",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "categoria",
        "tipo_fita_isolante",
        FinalidadeJsonListFilter,
        "substrato",
        "adesivado",
        "tipo_adesivo",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Isolação / Manta",
            {
                "fields": (
                    ("categoria", "tipo_fita_isolante", "substrato", "classe_termica"),
                    "finalidades",
                    ("adesivado", "tipo_adesivo"),
                    ("espessura_mm", "largura_mm", "comprimento_rolo_m", "metros_por_kg"),
                    "tensao_maxima_kv",
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Fita)
class FitaAdmin(BaseMaterialAdmin):
    inlines = (AptidaoTecnicaMaterialInline, PrecoFornecedorMaterialInline)
    list_display = (
        "codigo_material",
        "nome",
        "categoria",
        "tipo_fita_isolante",
        "finalidades_texto",
        "substrato",
        "adesivada",
        "tipo_adesivo",
        "espessura_mm",
        "largura_mm",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "categoria",
        "tipo_fita_isolante",
        FinalidadeJsonListFilter,
        "substrato",
        "adesivada",
        "tipo_adesivo",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Fita / Cadarço",
            {
                "fields": (
                    ("categoria", "tipo_fita_isolante", "substrato", "classe_termica"),
                    "finalidades",
                    ("adesivada", "tipo_adesivo", "material_base"),
                    ("espessura_mm", "largura_mm", "comprimento_rolo_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Termorretratil)
class TermorretratilAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "propriedade_eletrica",
        "material_polimero",
        "razao_contracao",
        "diametro_fornecido_mm",
        "diametro_contraido_mm",
        "comprimento_rolo_m",
        "cor",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "propriedade_eletrica",
        "material_polimero",
        "parede_dupla_adesiva",
        "razao_contracao",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Características Determinantes",
            {
                "fields": (
                    ("propriedade_eletrica", "material_polimero", "classe_termica"),
                    ("parede_dupla_adesiva", "razao_contracao", "cor"),
                )
            },
        ),
        (
            "Dimensões e Processo Térmico",
            {
                "fields": (
                    ("diametro_fornecido_mm", "diametro_contraido_mm", "espessura_parede_contraida_mm"),
                    ("comprimento_rolo_m",),
                    ("temperatura_contracao_c", "tensao_isolacao_kv"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


class ComponenteMisturaInline(admin.TabularInline):
    model = ComponenteMistura
    fk_name = "sistema"
    extra = 1
    autocomplete_fields = ("componente",)
    fields = ("papel", "componente", "proporcao", "tipo_proporcao")


@admin.register(ResinaVerniz)
class ResinaVernizAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "categoria_quimica",
        "finalidades_texto",
        "sistema_componentes",
        "requer_mistura",
        "cor",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "categoria_quimica",
        FinalidadeJsonListFilter,
        "sistema_componentes",
        "requer_mistura",
        "base_quimica",
        "modo_cura",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    readonly_fields = ("tipo_material", "requer_mistura", "data_registro", "data_atualizacao")
    inlines = (AptidaoTecnicaMaterialInline, ComponenteMisturaInline, PrecoFornecedorMaterialInline)
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Classificação e Sistema de Aplicação",
            {
                "fields": (
                    ("categoria_quimica", "finalidades", "classe_termica"),
                    ("sistema_componentes", "requer_mistura"),
                    ("base_quimica", "modo_cura", "quantidade_embalagem", "cor"),
                )
            },
        ),
        (
            "Parâmetros de Processo, Cura e Rendimento",
            {
                "fields": (
                    ("proporcao_mistura", "pot_life_min"),
                    ("temperatura_cura_c", "tempo_cura_min"),
                    ("rendimento_kg_m", "rendimento_kg_m2", "densidade_kg_m3"),
                    "resistividade_eletrica",
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(MaterialSolda)
class MaterialSoldaAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "familia_liga",
        "norma_aws",
        "teor_prata_pct",
        "temperatura_trabalho_c",
        "requer_fluxo",
        "espessura_mm",
        "largura_mm",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("familia_liga", "formato", "requer_fluxo", "ativo", "precos_fornecedores__fornecedor")
    search_fields = (
        "codigo_material",
        "nome",
        "norma_aws",
        "descricao",
        "precos_fornecedores__referencia_fornecedor",
        "precos_fornecedores__fornecedor__nome",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Composição Química e Norma",
            {
                "fields": (
                    ("familia_liga", "norma_aws", "formato"),
                    ("teor_prata_pct", "teor_fosforo_pct", "teor_cobre_pct"),
                )
            },
        ),
        (
            "Parâmetros Térmicos e Dimensionais",
            {
                "fields": (
                    ("temperatura_solidus_c", "temperatura_liquidus_c", "temperatura_trabalho_c"),
                    ("requer_fluxo", "fluxo_recomendado"),
                    ("espessura_mm", "largura_mm", "comprimento_mm"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(CordaoPavio)
class CordaoPavioAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "tipo",
        "propriedade_eletrica",
        "material_base",
        "impregnado",
        "diametro_mm",
        "classe_termica",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "tipo",
        "propriedade_eletrica",
        "impregnado",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações",
            {
                "fields": (
                    ("tipo", "propriedade_eletrica", "classe_termica"),
                    ("material_base", "impregnado"),
                    ("diametro_mm", "comprimento_rolo_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Calco)
class CalcoAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "tipo_calco",
        "propriedade_eletrica",
        "material_base",
        "compressivel",
        "espessura_mm",
        "largura_mm",
        "comprimento_mm",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "tipo_calco",
        "propriedade_eletrica",
        "compressivel",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações do Calço",
            {
                "fields": (
                    ("tipo_calco", "propriedade_eletrica", "classe_termica"),
                    ("material_base", "compressivel"),
                    ("espessura_mm", "largura_mm", "comprimento_mm"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Cunha)
class CunhaAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "tipo_cunha",
        "material_base",
        "desenho_referencia",
        "espessura_mm",
        "largura_mm",
        "comprimento_mm",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("tipo_cunha", "classe_termica", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações da Cunha",
            {
                "fields": (
                    ("tipo_cunha", "material_base", "classe_termica"),
                    "desenho_referencia",
                    ("espessura_mm", "largura_mm", "comprimento_mm"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(SensorTemperatura)
class SensorTemperaturaAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "tipo_sensor",
        "configuracao",
        "numero_fios",
        "isolacao_cabo",
        "espessura_mm",
        "largura_mm",
        "comprimento_mm",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = (
        "tipo_sensor",
        "configuracao",
        "numero_fios",
        "classe_termica",
        "ativo",
        "precos_fornecedores__fornecedor",
    )
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        (
            "Especificações do Sensor",
            {
                "fields": (
                    ("tipo_sensor", "configuracao", "numero_fios"),
                    ("isolacao_cabo", "classe_termica"),
                    ("espessura_mm", "largura_mm", "comprimento_mm", "comprimento_cabo_m"),
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(MaterialAuxiliar)
class MaterialAuxiliarAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "subtipo",
        "material_base",
        "especificacao_dimensional",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("subtipo", "ativo", "precos_fornecedores__fornecedor")
    fieldsets = (
        ("Identificação", {"fields": (("codigo_material", "ncm", "grupo_material"), "nome", "descricao")}),
        ("Classificação", {"fields": (("subtipo", "material_base"), "especificacao_dimensional")}),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )
