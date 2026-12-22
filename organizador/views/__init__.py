from .os import lista_os_view, detalhe_os_view, cadastrar_os, editar_os, excluir_os
from .estrutura import cadastrar_conjunto, editar_conjunto, excluir_conjunto, cadastrar_subconjunto, editar_subconjunto, excluir_subconjunto, cadastrar_subconjunto_os, cadastrar_item, cadastrar_item_os, editar_item, excluir_item
from .documentos import cadastrar_documento, cadastrar_documento_os, editar_documento, excluir_documento, gerenciar_documento_arquivos, extrair_lista_material_pdf_view
from .bom import salvar_lista_material_pdf_view, buscar_materiais_catalogo_view, criar_material_rapido_view
from .arquivos import abrir_arquivo_cad, baixar_instalador_solidworks, selecionar_arquivo_cad, explorar_pasta_cad, baixar_atalho_cad, baixar_arquivo_adicional, remover_arquivo_adicional, desanexar_arquivo_editavel, desanexar_arquivo_pdf, visualizar_pdf, baixar_arquivo
from .relatorios import exportar_relatorio_excel, exportar_relatorio_pdf
from .lotes import upload_lote_view, baixar_lote_zip_view, atualizar_documentos_lote_view, baixar_modelo_excel_view, importar_excel_view
from .processos import (
    obter_processos_entidade_view,
    salvar_config_rota_entidade_view,
    criar_etapa_rota_entidade_view,
    atualizar_etapa_rota_entidade_view,
    remover_etapa_rota_entidade_view,
    reordenar_etapas_rota_entidade_view,
    aplicar_modelo_rota_entidade_view,
    obter_processos_item_view,
    salvar_config_rota_item_view,
    criar_etapa_rota_view,
    atualizar_etapa_rota_view,
    remover_etapa_rota_view,
    reordenar_etapas_rota_view,
    aplicar_modelo_rota_view,
    criar_modelo_rota_view,
    criar_processo_catalogo_view,
)
