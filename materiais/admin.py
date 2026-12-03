from django.contrib import admin
from django.db.models import Prefetch
from .models import (
    BarraChata,
    BitolaComercial,
    Calco,
    Cantoneira,
    Chapa,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Fixador,
    Isolacao,
    LigaMetalicaConfig,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    NormaTecnica,
    OpcaoTecnicaMaterial,
    PrecoFornecedorMaterial,
    RegraCodificacaoMaterial,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
    TransmissaoMovimentacao,
    TuboPerfil,
)


class FinalidadeJsonListFilter(admin.SimpleListFilter):
    """Filtro lateral do Django Admin compatível com o JSONField `finalidades`."""
    title = "Finalidade / Aplicação"
    parameter_name = "finalidade"

    def lookups(self, request, model_admin):
        choices_cls = getattr(model_admin.model, "FINALIDADES_CHOICES", None)
        return choices_cls.choices if choices_cls else ()

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(finalidades__contains=[self.value()])
        return queryset


class PrecoFornecedorMaterialInline(admin.TabularInline):
    model = PrecoFornecedorMaterial
    fk_name = "material"
    extra = 1
    fields = (
        "fornecedor",
        "referencia_fornecedor",
        "preco_unitario",
        "unidade_preco",
        "data_cotacao",
        "prioridade",
        "preferencial",
        "ativo",
        "observacao",
    )


class BaseMaterialAdmin(admin.ModelAdmin):
    list_filter = ("ativo", "grupo_material", "precos_fornecedores__fornecedor")
    search_fields = (
        "codigo_material",
        "ncm",
        "nome",
        "descricao",
        "precos_fornecedores__referencia_fornecedor",
        "precos_fornecedores__fornecedor__nome",
    )
    list_editable = ("ativo",)
    readonly_fields = ("tipo_material", "data_registro", "data_atualizacao")
    ordering = ("nome",)
    inlines = (PrecoFornecedorMaterialInline,)

    fieldsets_comerciais = (
        "Controle",
        {
            "fields": ("ativo",),
        },
    )

    fieldsets_auditoria = (
        "Controle do Sistema",
        {
            "classes": ("collapse",),
            "fields": (("tipo_material", "data_registro", "data_atualizacao"),),
        },
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related(
            Prefetch(
                "precos_fornecedores",
                queryset=PrecoFornecedorMaterial.objects.select_related(
                    "fornecedor", "unidade_preco"
                ).order_by("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id"),
            )
        )

    @admin.display(description="Fornecedor Principal")
    def fornecedor_principal_col(self, obj):
        forn = obj.fornecedor_principal
        return forn.nome if forn else "—"

    @admin.display(description="Preço Principal")
    def preco_vigente_col(self, obj):
        cot = obj.cotacao_principal
        if not cot or cot.preco_unitario is None:
            return "—"
        valor = f"{cot.preco_unitario:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
        un = f" / {cot.unidade_preco.simbolo}" if cot.unidade_preco else ""
        return f"R$ {valor}{un}"

    @admin.display(description="Fornecedores")
    def qtd_fornecedores_col(self, obj):
        qtd_forn = obj.total_fornecedores_ativos
        qtd_cot = obj.total_cotacoes_ativas
        if qtd_forn > 0:
            return f"{qtd_forn}"
        if qtd_cot > 0:
            return f"{qtd_cot} cot."
        return "0"


@admin.register(Material)
class MaterialGeralAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "ncm",
        "nome",
        "tipo_material",
        "grupo_material",
        "fornecedor_principal_col",
        "preco_vigente_col",
        "qtd_fornecedores_col",
        "ativo",
    )
    list_filter = ("tipo_material", "grupo_material", "ativo", "precos_fornecedores__fornecedor")
    ordering = ("tipo_material", "nome")


@admin.register(PrecoFornecedorMaterial)
class PrecoFornecedorMaterialAdmin(admin.ModelAdmin):
    list_display = (
        "material",
        "fornecedor",
        "referencia_fornecedor",
        "preco_unitario",
        "unidade_preco",
        "data_cotacao",
        "prioridade",
        "preferencial",
        "ativo",
    )
    list_filter = ("ativo", "preferencial", "fornecedor", "unidade_preco")
    search_fields = (
        "material__codigo_material",
        "material__nome",
        "fornecedor__nome",
        "referencia_fornecedor",
        "observacao",
    )
    list_editable = ("prioridade", "preferencial", "ativo")
    autocomplete_fields = ("material",)
    ordering = ("material__nome", "-preferencial", "prioridade", "-data_cotacao")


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


@admin.register(Isolacao)
class IsolacaoAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "categoria",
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
                    ("categoria", "substrato", "classe_termica"),
                    "finalidades",
                    ("adesivado", "tipo_adesivo"),
                    ("espessura_mm", "largura_mm", "comprimento_rolo_m"),
                    "tensao_maxima_kv",
                )
            },
        ),
        BaseMaterialAdmin.fieldsets_comerciais,
        BaseMaterialAdmin.fieldsets_auditoria,
    )


@admin.register(Fita)
class FitaAdmin(BaseMaterialAdmin):
    list_display = (
        "codigo_material",
        "nome",
        "categoria",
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
                    ("categoria", "substrato", "classe_termica"),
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
    inlines = (ComponenteMisturaInline, PrecoFornecedorMaterialInline)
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


# ---------------------------------------------------------------------------
# Tabelas de Configuração Técnica
# ---------------------------------------------------------------------------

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
