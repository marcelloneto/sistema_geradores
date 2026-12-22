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
    path('os/<int:os_id>/subconjunto/novo/', views.cadastrar_subconjunto_os, name='cadastrar_subconjunto_os'),
    path('conjunto/<int:conjunto_id>/subconjunto/novo/', views.cadastrar_subconjunto, name='cadastrar_subconjunto'),
    path('subconjunto/<int:pk>/editar/', views.editar_subconjunto, name='editar_subconjunto'),
    path('subconjunto/<int:pk>/excluir/', views.excluir_subconjunto, name='excluir_subconjunto'),

    # Item
    path('os/<int:os_id>/item/novo/', views.cadastrar_item_os, name='cadastrar_item_os'),
    path('subconjunto/<int:subconjunto_id>/item/novo/', views.cadastrar_item, name='cadastrar_item'),
    path('item/<int:pk>/editar/', views.editar_item, name='editar_item'),
    path('item/<int:pk>/excluir/', views.excluir_item, name='excluir_item'),

    # Documento (Informações básicas / Hierarquia)
    path('os/<int:os_id>/documento/novo/', views.cadastrar_documento_os, name='cadastrar_documento_os'),
    path('item/<int:item_id>/documento/novo/', views.cadastrar_documento, name='cadastrar_documento'),
    path('documento/<int:pk>/editar/', views.editar_documento, name='editar_documento'),
    path('documento/<int:pk>/excluir/', views.excluir_documento, name='excluir_documento'),

    # Janela Separada para Status, Caminhos, Revisão e Histórico
    path('documento/<int:pk>/gerenciar/', views.gerenciar_documento_arquivos, name='gerenciar_documento_arquivos'),

    path('documento/<int:pk>/visualizar-pdf/', views.visualizar_pdf, name='visualizar_pdf'),
    path('documento/<int:pk>/baixar/<str:tipo>/', views.baixar_arquivo, name='baixar_arquivo'),
    path('documento/<int:pk>/abrir-cad/<str:tipo>/', views.abrir_arquivo_cad, name='abrir_arquivo_cad'),
    path('documento/<int:pk>/atalho-cad/<str:tipo>/', views.baixar_atalho_cad, name='baixar_atalho_cad'),
    path('documento/<int:pk>/selecionar-cad/<str:tipo>/', views.selecionar_arquivo_cad, name='selecionar_arquivo_cad'),
    path('explorar-pasta-cad/', views.explorar_pasta_cad, name='explorar_pasta_cad'),
    path('baixar-instalador-solidworks/', views.baixar_instalador_solidworks, name='baixar_instalador_solidworks'),
    path('documento/<int:pk>/adicional/<int:adicional_id>/baixar/', views.baixar_arquivo_adicional, name='baixar_arquivo_adicional'),
    path('documento/<int:pk>/adicional/<int:adicional_id>/remover/', views.remover_arquivo_adicional, name='remover_arquivo_adicional'),
    path('documento/<int:pk>/editavel/desanexar/', views.desanexar_arquivo_editavel, name='desanexar_arquivo_editavel'),
    path('documento/<int:pk>/pdf/desanexar/', views.desanexar_arquivo_pdf, name='desanexar_arquivo_pdf'),
    path('documento/<int:pk>/extrair-lm-pdf/', views.extrair_lista_material_pdf_view, name='extrair_lm_pdf'),
    path('documento/<int:pk>/salvar-lm-pdf/', views.salvar_lista_material_pdf_view, name='salvar_lm_pdf'),
    path('buscar-materiais-catalogo/', views.buscar_materiais_catalogo_view, name='buscar_materiais_catalogo'),
    path('criar-material-rapido/', views.criar_material_rapido_view, name='criar_material_rapido'),

    # Previsão de Processos de Fabricação (vinculada a Conjunto/Componente, Subconjunto ou Item)
    path('processos/modelos/novo/', views.criar_modelo_rota_view, name='criar_modelo_rota'),
    path('processos/catalogo/novo/', views.criar_processo_catalogo_view, name='criar_processo_catalogo'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/', views.obter_processos_entidade_view, name='obter_processos_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/config/', views.salvar_config_rota_entidade_view, name='salvar_config_rota_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/etapas/nova/', views.criar_etapa_rota_entidade_view, name='criar_etapa_rota_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/etapas/<int:etapa_id>/atualizar/', views.atualizar_etapa_rota_entidade_view, name='atualizar_etapa_rota_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/etapas/<int:etapa_id>/remover/', views.remover_etapa_rota_entidade_view, name='remover_etapa_rota_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/etapas/reordenar/', views.reordenar_etapas_rota_entidade_view, name='reordenar_etapas_rota_entidade'),
    path('processos/<str:alvo_tipo>/<int:alvo_id>/aplicar-modelo/', views.aplicar_modelo_rota_entidade_view, name='aplicar_modelo_rota_entidade'),
    # Rotas diretas de compatibilidade para Item
    path('item/<int:item_id>/processos/', views.obter_processos_item_view, name='obter_processos_item'),
    path('item/<int:item_id>/processos/config/', views.salvar_config_rota_item_view, name='salvar_config_rota_item'),
    path('item/<int:item_id>/processos/etapas/nova/', views.criar_etapa_rota_view, name='criar_etapa_rota'),
    path('item/<int:item_id>/processos/etapas/<int:etapa_id>/atualizar/', views.atualizar_etapa_rota_view, name='atualizar_etapa_rota'),
    path('item/<int:item_id>/processos/etapas/<int:etapa_id>/remover/', views.remover_etapa_rota_view, name='remover_etapa_rota'),
    path('item/<int:item_id>/processos/etapas/reordenar/', views.reordenar_etapas_rota_view, name='reordenar_etapas_rota'),
    path('item/<int:item_id>/processos/aplicar-modelo/', views.aplicar_modelo_rota_view, name='aplicar_modelo_rota'),
]
