from .api_fotos import api_acao_lote_fotos, api_foto, api_sincronizar_servico, api_upload_fotos
from .api_galeria import api_galeria_os, api_os, api_servico, api_servico_fotos
from .arquivos import arquivo_foto, zip_os_view, zip_servico_view
from .paginas import galeria_os, lista_os

__all__ = [
    "api_acao_lote_fotos",
    "api_foto",
    "api_galeria_os",
    "api_os",
    "api_servico",
    "api_servico_fotos",
    "api_sincronizar_servico",
    "api_upload_fotos",
    "arquivo_foto",
    "galeria_os",
    "lista_os",
    "zip_os_view",
    "zip_servico_view",
]