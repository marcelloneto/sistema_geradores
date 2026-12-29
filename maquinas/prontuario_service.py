"""Fachada pública do serviço de prontuário do app ``maquinas``.

As responsabilidades estão divididas em ``maquinas.prontuario``:
- ``comuns``: formatação numérica, contexto de bobina e helpers de acesso/cópia;
- ``cabos_perifericos``: serialização, validação e persistência dos cabos periféricos;
- ``bobinagem``: overrides em memória, integração com ``CompiladorCalculos`` e métricas;
- ``serializacao``: serialização de campos, grupos, abas e payload completo do prontuário;
- ``persistencia``: gravação transacional por seção, validações e sincronizações.
"""

from .prontuario import (  # noqa: F401
    MATERIAIS_BOBINAGEM_POR_TIPO,
    _aplicar_overrides_bobinagem,
    _copiar_campos_bobinagem,
    _extrair_metricas_lado,
    _fmt_num,
    _get_contexto_bobina,
    _get_tab_instance,
    _is_positive,
    _obter_ou_criar_bobinagem,
    _salvar_cabos_perifericos,
    _serializar_aba,
    _serializar_cabos_perifericos,
    _serializar_campo,
    _serializar_grupo,
    _serializar_secoes_bobinagem,
    _validar_cabos_perifericos,
    calcular_bobinagem_dinamico,
    compactar_opcoes_payload_prontuario,
    salvar_secao_prontuario,
    serializar_prontuario_completo,
)

__all__ = [
    "MATERIAIS_BOBINAGEM_POR_TIPO",
    "_fmt_num",
    "_is_positive",
    "_obter_ou_criar_bobinagem",
    "_copiar_campos_bobinagem",
    "_get_tab_instance",
    "_get_contexto_bobina",
    "_serializar_cabos_perifericos",
    "_validar_cabos_perifericos",
    "_salvar_cabos_perifericos",
    "_serializar_campo",
    "_serializar_grupo",
    "_serializar_secoes_bobinagem",
    "_serializar_aba",
    "_aplicar_overrides_bobinagem",
    "_extrair_metricas_lado",
    "calcular_bobinagem_dinamico",
    "compactar_opcoes_payload_prontuario",
    "serializar_prontuario_completo",
    "salvar_secao_prontuario",
]
