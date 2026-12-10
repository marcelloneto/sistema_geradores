from django.contrib import admin

from fotos.models import FotoOS, ServicoFotosOS


class FotoOSInline(admin.TabularInline):
    model = FotoOS
    extra = 0
    fields = ("nome_arquivo", "data_referencia", "etapa", "destaque_relatorio", "fotografo_nome")
    readonly_fields = fields
    can_delete = False


@admin.register(ServicoFotosOS)
class ServicoFotosOSAdmin(admin.ModelAdmin):
    list_display = ("nome", "ordem_servico", "criado_em", "atualizado_em")
    list_filter = ("criado_em",)
    search_fields = ("nome", "ordem_servico__numero", "ordem_servico__nome", "ordem_servico__cliente__nome")
    readonly_fields = ("nome_pasta", "nome_normalizado", "criado_em", "atualizado_em")
    inlines = (FotoOSInline,)


@admin.register(FotoOS)
class FotoOSAdmin(admin.ModelAdmin):
    list_display = ("nome_arquivo", "servico", "data_referencia", "etapa", "fotografo_nome", "destaque_relatorio")
    list_filter = ("etapa", "destaque_relatorio", "origem_data")
    search_fields = ("nome_arquivo", "nome_original", "legenda", "fotografo_nome", "servico__nome", "servico__ordem_servico__numero")
    readonly_fields = tuple(field.name for field in FotoOS._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False