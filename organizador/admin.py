from django.contrib import admin
from .models import (
    ArquivoAdicionalDocumento,
    Conjunto,
    DocumentoItem,
    ExtensaoTipoDocumentoConfig,
    FinalidadeAdendoConfig,
    HistoricoDocumento,
    Item,
    ItemListaMaterialDocumento,
    OrdemServico,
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
