from django.urls import path

from fotos import views

app_name = "fotos"

urlpatterns = [
    path("", views.lista_os, name="lista_os"),
    path("os/<int:os_id>/", views.galeria_os, name="galeria_os"),
    path("api/os/", views.api_os, name="api_os"),
    path("api/os/<int:os_id>/galeria/", views.api_galeria_os, name="api_galeria_os"),
    path("api/os/<int:os_id>/servicos/", views.api_servico, name="api_servico_os"),
    path("api/servicos/<int:servico_id>/", views.api_servico, name="api_servico"),
    path("api/servicos/<int:servico_id>/fotos/", views.api_servico_fotos, name="api_servico_fotos"),
    path("api/servicos/<int:servico_id>/upload/", views.api_upload_fotos, name="api_upload"),
    path("api/servicos/<int:servico_id>/sincronizar/", views.api_sincronizar_servico, name="api_sincronizar"),
    path("api/fotos/<int:foto_id>/", views.api_foto, name="api_foto"),
    path("api/fotos/<int:foto_id>/edicao-imagem/", views.api_edicao_imagem, name="api_edicao_imagem"),
    path("api/fotos/acao-lote/", views.api_acao_lote_fotos, name="api_acao_lote"),
    path("arquivo/<int:foto_id>/thumb/", views.arquivo_foto, {"tipo": "thumb"}, name="foto_thumb"),
    path("arquivo/<int:foto_id>/original/", views.arquivo_foto, {"tipo": "original"}, name="foto_original"),
    path("servicos/<int:servico_id>/zip/", views.zip_servico_view, name="zip_servico"),
    path("os/<int:os_id>/zip/", views.zip_os_view, name="zip_os"),
    path("os/<int:os_id>/relatorio-pdf/", views.relatorio_pdf_os_view, name="relatorio_pdf_os"),
]