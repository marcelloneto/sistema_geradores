"""Pacote modular de serviços de processos e rotas de fabricação."""

from .comum import (
    ALVOS_VALIDOS,
    PRIORIDADE_STATUS_CONSOLIDACAO,
    obter_ou_criar_rota_entidade,
    obter_ou_criar_rota_item,
    obter_rota_existente,
    resolver_entidade_alvo,
    usuario_pode_gerenciar_catalogo,
)
from .modelos import (
    aplicar_modelo_rota_a_entidade,
    criar_modelo_rota,
    criar_processo_catalogo,
)
from .regras import (
    calcular_resumo_rota,
    calcular_tempo_etapa_para_quantidade,
    formatar_dias_uteis,
    formatar_minutos_legivel,
)
from .rotas import (
    adicionar_etapa_rota_entidade,
    atualizar_configuracao_rota_entidade,
    atualizar_etapa_rota_entidade,
    consolidar_rotas_conflitantes,
    remover_etapa_rota_entidade,
    reordenar_etapas_rota_entidade,
)
from .serializacao import (
    obter_contexto_processos_entidade,
    obter_contexto_processos_item,
    obter_urls_processos_entidade,
    serializar_etapa_modelo,
    serializar_etapa_rota,
    serializar_modelo_rota,
    serializar_processo_catalogo,
    serializar_resumo_arvore_para_rota,
)

__all__ = [
    "ALVOS_VALIDOS",
    "PRIORIDADE_STATUS_CONSOLIDACAO",
    "adicionar_etapa_rota_entidade",
    "aplicar_modelo_rota_a_entidade",
    "atualizar_configuracao_rota_entidade",
    "atualizar_etapa_rota_entidade",
    "calcular_resumo_rota",
    "calcular_tempo_etapa_para_quantidade",
    "consolidar_rotas_conflitantes",
    "criar_modelo_rota",
    "criar_processo_catalogo",
    "formatar_dias_uteis",
    "formatar_minutos_legivel",
    "obter_contexto_processos_entidade",
    "obter_contexto_processos_item",
    "obter_ou_criar_rota_entidade",
    "obter_ou_criar_rota_item",
    "obter_rota_existente",
    "obter_urls_processos_entidade",
    "remover_etapa_rota_entidade",
    "reordenar_etapas_rota_entidade",
    "resolver_entidade_alvo",
    "serializar_etapa_modelo",
    "serializar_etapa_rota",
    "serializar_modelo_rota",
    "serializar_processo_catalogo",
    "serializar_resumo_arvore_para_rota",
    "usuario_pode_gerenciar_catalogo",
]
