from django.contrib import admin
from django.db.models import Prefetch

from ..models import Material, PrecoFornecedorMaterial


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
