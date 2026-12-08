"""Pacote modular de identificação e classificação de itens mecânicos da LM."""

from .catalogo import sugerir_cadastro_catalogo, sugerir_codigo_interno
from .classificacao import (
    calcular_metricas_por_dimensoes,
    classificar_categoria_item,
    identificar_item_mecanico,
)
from .documentos import buscar_documento_por_numero_peca, construir_mapa_documentos_os
from .normalizacao import (
    ROTULOS_TIPO_MATERIAL_CATALOGO,
    TIPOS_CATALOGO_ESTRUTURAL,
    TIPOS_CATALOGO_FIXADOR,
    TIPOS_CATALOGO_MATERIA_PRIMA,
    TIPOS_CATALOGO_TRANSMISSAO,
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
