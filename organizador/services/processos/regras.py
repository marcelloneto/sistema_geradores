"""
Regras de negócio de tempo, formatação, transições permitidas de status
e cálculo do resumo consolidado da rota de fabricação.
"""

from __future__ import annotations

from typing import Any

from organizador.models import (
    BaseTempoProcesso,
    EtapaRotaItem,
    ModoFornecimentoItem,
    RotaProcessoItem,
    StatusEtapaProcesso,
    TRANSICOES_STATUS_ETAPA,
    TipoExecucaoProcesso,
)


def formatar_minutos_legivel(minutos: int | None) -> str:
    """Formata tempo em minutos de forma consistente (ex.: '45 min', '150 min (2h 30min)')."""
    if minutos is None:
        return "0 min"
    total = max(0, int(minutos))
    if total < 60:
        return f"{total} min"
    horas, resto = divmod(total, 60)
    if resto == 0:
        return f"{total} min ({horas}h)"
    return f"{total} min ({horas}h {resto}min)"


def formatar_dias_uteis(dias: int | None) -> str:
    n = int(dias or 0)
    if n <= 0:
        return "0 dias"
    if n == 1:
        return "1 dia útil"
    return f"{n} dias úteis"


def calcular_tempo_etapa_para_quantidade(
    tempo_estimado_min: int | None,
    base_tempo: str,
    quantidade_referencia: int,
    status: str = StatusEtapaProcesso.PREVISTA,
) -> int:
    if status == StatusEtapaProcesso.DISPENSADA or not tempo_estimado_min:
        return 0
    qtd = max(1, int(quantidade_referencia or 1))
    if base_tempo == BaseTempoProcesso.LOTE:
        return int(tempo_estimado_min)
    return int(tempo_estimado_min) * qtd


def _transicoes_permitidas_para_etapa(etapa: EtapaRotaItem) -> list[dict[str, str]]:
    permitidos = TRANSICOES_STATUS_ETAPA.get(etapa.status, {etapa.status})
    opcoes = []
    for valor, label in StatusEtapaProcesso.choices:
        if valor not in permitidos:
            continue
        if valor == StatusEtapaProcesso.DISPENSADA and not etapa.opcional:
            continue
        opcoes.append({"value": valor, "label": label})
    return opcoes


def calcular_resumo_rota(
    rota: RotaProcessoItem | None,
    etapas: list[EtapaRotaItem],
) -> dict[str, Any]:
    modo = rota.modo_fornecimento if rota else ModoFornecimentoItem.COM_PROCESSOS
    qtd = rota.quantidade_referencia if rota else 1

    if modo == ModoFornecimentoItem.COMPRADO_PRONTO:
        return {
            "modo_fornecimento": modo,
            "modo_fornecimento_display": dict(ModoFornecimentoItem.choices)[modo],
            "quantidade_referencia": qtd,
            "total_etapas": len(etapas),
            "etapas_ativas": 0,
            "etapas_obrigatorias": 0,
            "etapas_opcionais": 0,
            "etapas_concluidas": 0,
            "etapas_dispensadas": 0,
            "tempo_unitario_base_min": 0,
            "tempo_lote_fixo_min": 0,
            "tempo_total_obrigatorias_min": 0,
            "tempo_total_opcionais_min": 0,
            "tempo_total_estimado_min": 0,
            "tempo_interno_min": 0,
            "tempo_terceiros_min": 0,
            "prazo_terceiros_dias": 0,
            "tempo_total_formatado": "0 min",
            "tempo_interno_formatado": "0 min",
            "tempo_terceiros_formatado": "0 dias",
            "prazo_terceiros_formatado": "0 dias",
            "estado_rota": "comprado_pronto",
            "estado_rota_label": "Comprado pronto (sem etapas)",
            "pendente": False,
        }

    etapas_ativas = [e for e in etapas if e.status != StatusEtapaProcesso.DISPENSADA]
    etapas_obrigatorias = [e for e in etapas_ativas if not e.opcional]
    etapas_opcionais = [e for e in etapas_ativas if e.opcional]
    etapas_concluidas = [e for e in etapas_ativas if e.status == StatusEtapaProcesso.CONCLUIDA]
    etapas_dispensadas = [e for e in etapas if e.status == StatusEtapaProcesso.DISPENSADA]

    tempo_unitario_base = sum(
        (e.tempo_estimado_min or 0)
        for e in etapas_ativas
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA and e.base_tempo == BaseTempoProcesso.UNIDADE
    )
    tempo_lote_fixo = sum(
        (e.tempo_estimado_min or 0)
        for e in etapas_ativas
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA and e.base_tempo == BaseTempoProcesso.LOTE
    )
    tempo_obrig = sum(
        calcular_tempo_etapa_para_quantidade(e.tempo_estimado_min, e.base_tempo, qtd, e.status)
        for e in etapas_obrigatorias
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA
    )
    tempo_opc = sum(
        calcular_tempo_etapa_para_quantidade(e.tempo_estimado_min, e.base_tempo, qtd, e.status)
        for e in etapas_opcionais
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA
    )
    tempo_total = tempo_obrig + tempo_opc
    tempo_interno = tempo_total
    tempo_terceiros = 0
    prazo_terceiros_dias = sum(
        (e.prazo_estimado_dias or 0)
        for e in etapas_ativas
        if e.tipo_execucao == TipoExecucaoProcesso.TERCEIROS
    )
    prazo_terceiros_fmt = formatar_dias_uteis(prazo_terceiros_dias)
    if tempo_interno > 0 and prazo_terceiros_dias > 0:
        tempo_total_fmt = f"{formatar_minutos_legivel(tempo_interno)} + {prazo_terceiros_fmt}"
    elif prazo_terceiros_dias > 0:
        tempo_total_fmt = prazo_terceiros_fmt
    else:
        tempo_total_fmt = formatar_minutos_legivel(tempo_interno)

    if not etapas:
        estado_rota = "sem_etapas"
        estado_label = "Sem etapas cadastradas"
        pendente = True
    elif etapas_ativas and len(etapas_concluidas) == len(etapas_ativas):
        estado_rota = "concluida"
        estado_label = "Etapas concluídas"
        pendente = False
    elif any(e.status == StatusEtapaProcesso.EM_ANDAMENTO for e in etapas_ativas) or etapas_concluidas:
        estado_rota = "em_andamento"
        estado_label = "Em andamento"
        pendente = False
    else:
        estado_rota = "prevista"
        estado_label = "Rota prevista"
        pendente = False

    return {
        "modo_fornecimento": modo,
        "modo_fornecimento_display": dict(ModoFornecimentoItem.choices)[modo],
        "quantidade_referencia": qtd,
        "total_etapas": len(etapas),
        "etapas_ativas": len(etapas_ativas),
        "etapas_obrigatorias": len(etapas_obrigatorias),
        "etapas_opcionais": len(etapas_opcionais),
        "etapas_concluidas": len(etapas_concluidas),
        "etapas_dispensadas": len(etapas_dispensadas),
        "tempo_unitario_base_min": tempo_unitario_base,
        "tempo_lote_fixo_min": tempo_lote_fixo,
        "tempo_total_obrigatorias_min": tempo_obrig,
        "tempo_total_opcionais_min": tempo_opc,
        "tempo_total_estimado_min": tempo_total,
        "tempo_interno_min": tempo_interno,
        "tempo_terceiros_min": tempo_terceiros,
        "prazo_terceiros_dias": prazo_terceiros_dias,
        "tempo_total_formatado": tempo_total_fmt,
        "tempo_interno_formatado": formatar_minutos_legivel(tempo_interno),
        "tempo_terceiros_formatado": prazo_terceiros_fmt,
        "prazo_terceiros_formatado": prazo_terceiros_fmt,
        "estado_rota": estado_rota,
        "estado_rota_label": estado_label,
        "pendente": pendente,
    }
