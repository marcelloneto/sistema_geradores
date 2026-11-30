from django.urls import path
from . import views

app_name = 'organizador'

urlpatterns = [
    path('', views.lista_os_view, name='lista_os'),
    path('os/<int:os_id>/', views.detalhe_os_view, name='detalhe_os'),
    path('os/nova/', views.cadastrar_os, name='cadastrar_os'),
    path('os/<int:os_id>/editar/', views.editar_os, name='editar_os'),
    path('os/<int:os_id>/excluir/', views.excluir_os, name='excluir_os'),

    # Relatórios e Operações em Lote (adaptados de Organizador-de-projetos)
    path('os/<int:os_id>/exportar-excel/', views.exportar_relatorio_excel, name='exportar_relatorio_excel'),
    path('os/<int:os_id>/importar-excel/', views.importar_excel_view, name='importar_excel'),
    path('os/<int:os_id>/baixar-modelo-excel/', views.baixar_modelo_excel_view, name='baixar_modelo_excel'),
    path('os/<int:os_id>/exportar-pdf/', views.exportar_relatorio_pdf, name='exportar_relatorio_pdf'),
    path('os/<int:os_id>/upload-lote/', views.upload_lote_view, name='upload_lote'),
    path('os/<int:os_id>/baixar-zip/', views.baixar_lote_zip_view, name='baixar_lote_zip'),
    path('os/<int:os_id>/atualizar-lote/', views.atualizar_documentos_lote_view, name='atualizar_documentos_lote'),

    # Conjunto
    path('os/<int:os_id>/conjunto/novo/', views.cadastrar_conjunto, name='cadastrar_conjunto'),
    path('conjunto/<int:pk>/editar/', views.editar_conjunto, name='editar_conjunto'),
    path('conjunto/<int:pk>/excluir/', views.excluir_conjunto, name='excluir_conjunto'),

    # Subconjunto
    path('conjunto/<int:conjunto_id>/subconjunto/novo/', views.cadastrar_subconjunto, name='cadastrar_subconjunto'),
    path('subconjunto/<int:pk>/editar/', views.editar_subconjunto, name='editar_subconjunto'),
    path('subconjunto/<int:pk>/excluir/', views.excluir_subconjunto, name='excluir_subconjunto'),

    # Item
    path('subconjunto/<int:subconjunto_id>/item/novo/', views.cadastrar_item, name='cadastrar_item'),
    path('item/<int:pk>/editar/', views.editar_item, name='editar_item'),
    path('item/<int:pk>/excluir/', views.excluir_item, name='excluir_item'),

    # Documento (Informações básicas / Hierarquia)
    path('item/<int:item_id>/documento/novo/', views.cadastrar_documento, name='cadastrar_documento'),
    path('documento/<int:pk>/editar/', views.editar_documento, name='editar_documento'),
    path('documento/<int:pk>/excluir/', views.excluir_documento, name='excluir_documento'),

    # Janela Separada para Status, Caminhos, Revisão e Histórico
    path('documento/<int:pk>/gerenciar/', views.gerenciar_documento_arquivos, name='gerenciar_documento_arquivos'),

    path('documento/<int:pk>/visualizar-pdf/', views.visualizar_pdf, name='visualizar_pdf'),
    path('documento/<int:pk>/baixar/<str:tipo>/', views.baixar_arquivo, name='baixar_arquivo'),
]
