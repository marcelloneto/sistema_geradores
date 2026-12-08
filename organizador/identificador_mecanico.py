"""
Fachada de compatibilidade para o identificador de itens mecânicos da LM.

A implementação foi modularizada no pacote `organizador.identificacao`:
- `normalizacao.py`: normalização de texto/código, dimensões, roscas e especificações;
- `catalogo.py`: busca no catálogo de materiais, código interno e sugestões de cadastro;
- `documentos.py`: busca de documentos por número de peça e mapa de documentos da OS;
- `classificacao.py`: classificação do item, métricas dimensionais, resumo e identificação final.
"""

from .identificacao.catalogo import (
    _buscar_barra_chata_catalogo,
    _buscar_cantoneira_catalogo,
    _buscar_chapa_catalogo,
    _buscar_fixador_catalogo,
    _buscar_material_por_nome,
    _garantir_codigo_unico,
    sugerir_cadastro_catalogo,
    sugerir_codigo_interno,
)
from .identificacao.classificacao import (
    _montar_resumo_identificado,
    calcular_metricas_por_dimensoes,
    classificar_categoria_item,
    identificar_item_mecanico,
)
from .identificacao.documentos import (
    buscar_documento_por_numero_peca,
    construir_mapa_documentos_os,
)
from .identificacao.normalizacao import (
    ROTULOS_TIPO_MATERIAL_CATALOGO,
    TIPOS_CATALOGO_ESTRUTURAL,
    TIPOS_CATALOGO_FIXADOR,
    TIPOS_CATALOGO_MATERIA_PRIMA,
    TIPOS_CATALOGO_TRANSMISSAO,
    _extrair_rosca_e_comp_fixador,
    _extrair_variante_especificacao,
    _fmt_br,
    _normalizar_chave_nome,
    _parse_medida_mm,
    _parse_qtd_num,
    _sem_acentos,
    _slug_codigo,
    bitola_comercial_por_espessura,
    categoria_lm_para_tipo_catalogo,
    normalizar_liga_metalica,
    rotulo_tipo_material_catalogo,
    tipos_catalogo_para_categoria_lm,
)

__all__ = [
    "ROTULOS_TIPO_MATERIAL_CATALOGO",
    "TIPOS_CATALOGO_ESTRUTURAL",
    "TIPOS_CATALOGO_FIXADOR",
    "TIPOS_CATALOGO_MATERIA_PRIMA",
    "TIPOS_CATALOGO_TRANSMISSAO",
    "bitola_comercial_por_espessura",
    "buscar_documento_por_numero_peca",
    "calcular_metricas_por_dimensoes",
    "categoria_lm_para_tipo_catalogo",
    "classificar_categoria_item",
    "construir_mapa_documentos_os",
    "identificar_item_mecanico",
    "normalizar_liga_metalica",
    "rotulo_tipo_material_catalogo",
    "sugerir_cadastro_catalogo",
    "sugerir_codigo_interno",
    "tipos_catalogo_para_categoria_lm",
]
