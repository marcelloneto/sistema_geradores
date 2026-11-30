from django.contrib import admin
from .models import (
    Conjunto,
    DocumentoItem,
    HistoricoDocumento,
    Item,
    OrdemServico,
    Subconjunto,
)

admin.site.register(OrdemServico)
admin.site.register(Conjunto)
admin.site.register(Subconjunto)
admin.site.register(Item)
admin.site.register(DocumentoItem)
admin.site.register(HistoricoDocumento)
