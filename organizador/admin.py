from django.contrib import admin
from .models import (
    ArquivoAdicionalDocumento,
    Conjunto,
    DocumentoItem,
    EtapaModeloRota,
    EtapaRotaItem,
    ExtensaoTipoDocumentoConfig,
    FinalidadeAdendoConfig,
    HistoricoDocumento,
    Item,
    ItemListaMaterialDocumento,
    ModeloRotaProcesso,
    OrdemServico,
    ProcessoFabricacao,
    RotaProcessoItem,
    Subconjunto,
)

admin.site.register(OrdemServico)
admin.site.register(Conjunto)
admin.site.register(Subconjunto)
admin.site.register(Item)
admin.site.register(DocumentoItem)
admin.site.register(ArquivoAdicionalDocumento)
admin.site.register(ItemListaMaterialDocumento)
admin.site.register(HistoricoDocumento)


@admin.register(FinalidadeAdendoConfig)
class FinalidadeAdendoConfigAdmin(admin.ModelAdmin):
    list_display = ("nome", "codigo", "nome_pasta", "ordem", "ativo")
    list_filter = ("ativo",)
    list_editable = ("nome_pasta", "ordem", "ativo")
    search_fields = ("codigo", "nome", "nome_pasta")
    ordering = ("ordem", "nome")


@admin.register(ExtensaoTipoDocumentoConfig)
class ExtensaoTipoDocumentoConfigAdmin(admin.ModelAdmin):
    list_display = ("tipo_documento", "extensoes_csv", "ativo")
    list_filter = ("ativo",)
    list_editable = ("extensoes_csv", "ativo")
    search_fields = ("tipo_documento", "extensoes_csv")
    ordering = ("tipo_documento",)


@admin.register(ProcessoFabricacao)
class ProcessoFabricacaoAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "codigo",
        "categoria",
        "execucao_padrao",
        "tempo_padrao_min",
        "prazo_padrao_dias",
        "base_tempo_padrao",
        "ordem",
        "ativo",
    )
    list_filter = ("categoria", "execucao_padrao", "base_tempo_padrao", "ativo")
    list_editable = ("execucao_padrao", "tempo_padrao_min", "prazo_padrao_dias", "ordem", "ativo")
    search_fields = ("codigo", "nome", "descricao_padrao")
    ordering = ("ordem", "nome")


class EtapaModeloRotaInline(admin.TabularInline):
    model = EtapaModeloRota
    extra = 1
    fields = (
        "ordem",
        "processo_catalogo",
        "nome",
        "descricao",
        "tempo_estimado_min",
        "prazo_estimado_dias",
        "base_tempo",
        "tipo_execucao",
        "opcional",
    )
    ordering = ("ordem", "id")


@admin.register(ModeloRotaProcesso)
class ModeloRotaProcessoAdmin(admin.ModelAdmin):
    list_display = ("nome", "tipo_aplicacao", "ativo", "criado_por", "atualizado_em")
    list_filter = ("tipo_aplicacao", "ativo")
    list_editable = ("ativo",)
    search_fields = ("nome", "descricao")
    inlines = [EtapaModeloRotaInline]


class EtapaRotaItemInline(admin.TabularInline):
    model = EtapaRotaItem
    extra = 0
    fields = (
        "ordem",
        "processo_catalogo",
        "nome",
        "tempo_estimado_min",
        "prazo_estimado_dias",
        "base_tempo",
        "tipo_execucao",
        "opcional",
        "status",
    )
    ordering = ("ordem", "id")


@admin.register(RotaProcessoItem)
class RotaProcessoItemAdmin(admin.ModelAdmin):
    list_display = (
        "alvo_obj",
        "ordem_servico",
        "conjunto",
        "subconjunto",
        "item",
        "tipo_item_projeto",
        "modo_fornecimento",
        "quantidade_referencia",
        "modelo_origem_nome",
        "atualizado_em",
    )
    list_filter = ("modo_fornecimento", "tipo_item_projeto")
    search_fields = (
        "conjunto__titulo_1",
        "conjunto__acronimo_vv",
        "subconjunto__titulo_2",
        "subconjunto__acronimo_uu",
        "item__titulo_3",
        "item__acronimo_tt",
        "ordem_servico__ordem_cadastros__numero",
    )
    inlines = [EtapaRotaItemInline]
