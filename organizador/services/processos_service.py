"""
Serviços de regra de negócio, cálculo de estimativas de tempo, serialização,
consolidação de conflitos e gerenciamento do catálogo de processos, modelos
reutilizáveis e rotas de fabricação vinculadas às entidades da estrutura do
projeto (`Conjunto`/Componente, `Subconjunto` ou `Item`).
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse

from organizador.models import (
    BaseTempoProcesso,
    CategoriaProcesso,
    Conjunto,
    EtapaModeloRota,
    EtapaRotaItem,
    Item,
    ItemListaMaterialDocumento,
    ModeloRotaProcesso,
    ModoFornecimentoItem,
    OrdemServico,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    Subconjunto,
    TRANSICOES_STATUS_ETAPA,
    TipoAplicacaoModeloRota,
    TipoExecucaoProcesso,
    TipoItemProjetoProcesso,
    _slugificar_codigo_processo,
)

ALVOS_VALIDOS = ("conjunto", "subconjunto", "item")

PRIORIDADE_STATUS_CONSOLIDACAO = {
    StatusEtapaProcesso.DISPENSADA: 0,
    StatusEtapaProcesso.PREVISTA: 1,
    StatusEtapaProcesso.EM_ANDAMENTO: 2,
    StatusEtapaProcesso.CONCLUIDA: 3,
}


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


def _parse_int_positivo(valor: Any, campo: str, obrigatorio: bool = True, minimo: int = 1) -> int | None:
    if valor in (None, ""):
        if obrigatorio:
            raise ValidationError({campo: f"O campo '{campo}' é obrigatório."})
        return None
    if isinstance(valor, bool):
        raise ValidationError({campo: f"Valor inválido para '{campo}'."})
    try:
        num = int(str(valor).strip())
    except (TypeError, ValueError):
        raise ValidationError({campo: f"Informe um número inteiro válido para '{campo}'."})
    if num < minimo:
        raise ValidationError({campo: f"O valor de '{campo}' deve ser maior ou igual a {minimo}."})
    return num


def _parse_bool(valor: Any, default: bool = False) -> bool:
    if valor is None:
        return default
    if isinstance(valor, bool):
        return valor
    txt = str(valor).strip().lower()
    if txt in ("1", "true", "sim", "yes", "on"):
        return True
    if txt in ("0", "false", "nao", "não", "no", "off", ""):
        return False
    return default


def usuario_pode_gerenciar_catalogo(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return bool(
        getattr(user, "is_staff", False)
        or getattr(user, "is_superuser", False)
        or user.has_perm("organizador.add_processofabricacao")
        or user.has_perm("organizador.change_processofabricacao")
    )


def resolver_entidade_alvo(alvo_tipo: str, alvo_id: int) -> tuple[str, Any, OrdemServico]:
    """
    Resolve `(alvo_tipo, alvo_id)` para a entidade real da estrutura do projeto
    (`Conjunto`, `Subconjunto` ou `Item`) e sua respectiva `OrdemServico`.
    """
    tipo = (alvo_tipo or "").strip().lower()
    if tipo == "conjunto":
        obj = get_object_or_404(
            Conjunto.objects.select_related("os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.os
    if tipo == "subconjunto":
        obj = get_object_or_404(
            Subconjunto.objects.select_related("conjunto__os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.conjunto.os
    if tipo == "item":
        obj = get_object_or_404(
            Item.objects.select_related("subconjunto__conjunto__os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.subconjunto.conjunto.os
    raise Http404("Entidade estrutural inválida para processos.")


def _filtro_rota_por_alvo(alvo_tipo: str, alvo_obj) -> dict[str, Any]:
    if alvo_tipo == "conjunto":
        return {"conjunto": alvo_obj}
    if alvo_tipo == "subconjunto":
        return {"subconjunto": alvo_obj}
    if alvo_tipo == "item":
        return {"item": alvo_obj}
    raise ValidationError("Tipo de entidade estrutural inválido.")


def _os_do_alvo(alvo_tipo: str, alvo_obj) -> OrdemServico:
    if alvo_tipo == "conjunto":
        return alvo_obj.os
    if alvo_tipo == "subconjunto":
        return alvo_obj.conjunto.os
    if alvo_tipo == "item":
        return alvo_obj.subconjunto.conjunto.os
    raise ValidationError("Tipo de entidade estrutural inválido.")


def _inferir_tipo_item_projeto(alvo_tipo: str, alvo_obj) -> str:
    if alvo_tipo in ("conjunto", "subconjunto"):
        return TipoItemProjetoProcesso.MONTAGEM
    tem_montagem = ItemListaMaterialDocumento.objects.filter(
        documento__item=alvo_obj,
        tipo_desenho=ItemListaMaterialDocumento.TipoDesenho.MONTAGEM,
    ).exists()
    return TipoItemProjetoProcesso.MONTAGEM if tem_montagem else TipoItemProjetoProcesso.PECA


def obter_rota_existente(alvo_tipo: str, alvo_obj) -> RotaProcessoItem | None:
    """Retorna a rota salva da entidade, ou None (nunca cria rota fictícia)."""
    return (
        RotaProcessoItem.objects.filter(**_filtro_rota_por_alvo(alvo_tipo, alvo_obj))
        .select_related("modelo_origem", "atualizado_por")
        .prefetch_related("etapas__processo_catalogo")
        .first()
    )


def obter_ou_criar_rota_entidade(alvo_tipo: str, alvo_obj, user=None) -> RotaProcessoItem:
    rota = obter_rota_existente(alvo_tipo, alvo_obj)
    if rota is not None:
        return rota
    kwargs = _filtro_rota_por_alvo(alvo_tipo, alvo_obj)
    return RotaProcessoItem.objects.create(
        **kwargs,
        ordem_servico=_os_do_alvo(alvo_tipo, alvo_obj),
        tipo_item_projeto=_inferir_tipo_item_projeto(alvo_tipo, alvo_obj),
        modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS,
        quantidade_referencia=1,
        atualizado_por=user if (user and getattr(user, "is_authenticated", False)) else None,
    )


def obter_ou_criar_rota_item(item: Item, user=None) -> RotaProcessoItem:
    return obter_ou_criar_rota_entidade("item", item, user=user)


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


def serializar_processo_catalogo(proc: ProcessoFabricacao) -> dict[str, Any]:
    return {
        "id": proc.id,
        "codigo": proc.codigo,
        "nome": proc.nome,
        "categoria": proc.categoria,
        "categoria_display": proc.get_categoria_display(),
        "descricao_padrao": proc.descricao_padrao or "",
        "execucao_padrao": proc.execucao_padrao,
        "execucao_padrao_display": proc.get_execucao_padrao_display(),
        "tempo_padrao_min": proc.tempo_padrao_min,
        "prazo_padrao_dias": proc.prazo_padrao_dias,
        "base_tempo_padrao": proc.base_tempo_padrao,
        "base_tempo_padrao_display": proc.get_base_tempo_padrao_display(),
        "ordem": proc.ordem,
        "ativo": proc.ativo,
    }


def serializar_etapa_modelo(etapa: EtapaModeloRota) -> dict[str, Any]:
    return {
        "id": etapa.id,
        "ordem": etapa.ordem,
        "processo_catalogo_id": etapa.processo_catalogo_id,
        "processo_catalogo_nome": etapa.processo_catalogo.nome if etapa.processo_catalogo else "",
        "nome": etapa.nome,
        "descricao": etapa.descricao or "",
        "tempo_estimado_min": etapa.tempo_estimado_min,
        "tempo_estimado_formatado": (
            formatar_minutos_legivel(etapa.tempo_estimado_min) if etapa.tempo_estimado_min else ""
        ),
        "prazo_estimado_dias": etapa.prazo_estimado_dias,
        "prazo_estimado_formatado": (
            formatar_dias_uteis(etapa.prazo_estimado_dias) if etapa.prazo_estimado_dias else ""
        ),
        "base_tempo": etapa.base_tempo,
        "base_tempo_display": etapa.get_base_tempo_display(),
        "tipo_execucao": etapa.tipo_execucao,
        "tipo_execucao_display": etapa.get_tipo_execucao_display(),
        "opcional": etapa.opcional,
    }


def serializar_modelo_rota(modelo: ModeloRotaProcesso) -> dict[str, Any]:
    etapas = list(modelo.etapas.select_related("processo_catalogo").all())
    tempo_unitario_min = sum(
        (e.tempo_estimado_min or 0)
        for e in etapas
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA and e.base_tempo == BaseTempoProcesso.UNIDADE
    )
    tempo_lote_min = sum(
        (e.tempo_estimado_min or 0)
        for e in etapas
        if e.tipo_execucao == TipoExecucaoProcesso.INTERNA and e.base_tempo == BaseTempoProcesso.LOTE
    )
    prazo_terceiros_dias = sum(
        (e.prazo_estimado_dias or 0)
        for e in etapas
        if e.tipo_execucao == TipoExecucaoProcesso.TERCEIROS
    )
    total_interno = tempo_unitario_min + tempo_lote_min
    if total_interno > 0 and prazo_terceiros_dias > 0:
        total_fmt = f"{formatar_minutos_legivel(total_interno)} + {formatar_dias_uteis(prazo_terceiros_dias)}"
    elif prazo_terceiros_dias > 0:
        total_fmt = formatar_dias_uteis(prazo_terceiros_dias)
    else:
        total_fmt = formatar_minutos_legivel(total_interno)
    return {
        "id": modelo.id,
        "nome": modelo.nome,
        "descricao": modelo.descricao or "",
        "tipo_aplicacao": modelo.tipo_aplicacao,
        "tipo_aplicacao_display": modelo.get_tipo_aplicacao_display(),
        "total_etapas": len(etapas),
        "tempo_unitario_ref_min": tempo_unitario_min,
        "tempo_lote_ref_min": tempo_lote_min,
        "tempo_total_ref_1un_min": total_interno,
        "prazo_terceiros_dias": prazo_terceiros_dias,
        "tempo_total_ref_1un_formatado": total_fmt,
        "etapas": [serializar_etapa_modelo(e) for e in etapas],
    }


def serializar_etapa_rota(etapa: EtapaRotaItem, quantidade_referencia: int) -> dict[str, Any]:
    eh_terceiros = etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS
    tempo_total = (
        0
        if eh_terceiros
        else calcular_tempo_etapa_para_quantidade(
            tempo_estimado_min=etapa.tempo_estimado_min,
            base_tempo=etapa.base_tempo,
            quantidade_referencia=quantidade_referencia,
            status=etapa.status,
        )
    )
    return {
        "id": etapa.id,
        "ordem": etapa.ordem,
        "processo_catalogo_id": etapa.processo_catalogo_id,
        "processo_catalogo_nome": etapa.processo_catalogo.nome if etapa.processo_catalogo else "",
        "processo_catalogo_categoria": (
            etapa.processo_catalogo.get_categoria_display() if etapa.processo_catalogo else ""
        ),
        "nome": etapa.nome,
        "descricao": etapa.descricao or "",
        "tempo_estimado_min": etapa.tempo_estimado_min,
        "tempo_estimado_formatado": (
            formatar_minutos_legivel(etapa.tempo_estimado_min) if etapa.tempo_estimado_min else ""
        ),
        "prazo_estimado_dias": etapa.prazo_estimado_dias,
        "prazo_estimado_formatado": (
            formatar_dias_uteis(etapa.prazo_estimado_dias) if etapa.prazo_estimado_dias else ""
        ),
        "base_tempo": etapa.base_tempo,
        "base_tempo_display": etapa.get_base_tempo_display(),
        "tempo_total_calculado_min": tempo_total,
        "tempo_total_calculado_formatado": (
            formatar_dias_uteis(etapa.prazo_estimado_dias)
            if eh_terceiros
            else formatar_minutos_legivel(tempo_total)
        ),
        "tipo_execucao": etapa.tipo_execucao,
        "tipo_execucao_display": etapa.get_tipo_execucao_display(),
        "opcional": etapa.opcional,
        "status": etapa.status,
        "status_display": etapa.get_status_display(),
        "transicoes_permitidas": _transicoes_permitidas_para_etapa(etapa),
    }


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


def serializar_resumo_arvore_para_rota(rota: RotaProcessoItem | None) -> dict[str, Any] | None:
    """
    Retorna resumo leve para exibição na árvore do projeto (`Conjunto`, `Subconjunto` ou `Item`).
    Quando não existe rota cadastrada, retorna `None` (sem criar rota fictícia).
    """
    if rota is None:
        return None
    etapas = list(rota.etapas.all())
    resumo = calcular_resumo_rota(rota, etapas)
    return {
        "tem_rota": True,
        "modo_fornecimento": resumo["modo_fornecimento"],
        "total_etapas": resumo["total_etapas"],
        "etapas_ativas": resumo["etapas_ativas"],
        "tempo_total_estimado_min": resumo["tempo_total_estimado_min"],
        "tempo_total_formatado": resumo["tempo_total_formatado"],
        "estado_rota": resumo["estado_rota"],
        "pendente": resumo["pendente"],
    }


def _serializar_contexto_hierarquia(alvo_tipo: str, alvo_obj) -> dict[str, Any]:
    if alvo_tipo == "conjunto":
        conj = alvo_obj
        os_obj = conj.os
        eh_m2 = conj.eh_modelo_2
        tipo_lbl = "Componente" if eh_m2 else "Conjunto"
        codigo = conj.acronimo_vv
        titulo = conj.titulo_1 or ("GERAL DO PROJETO" if codigo in ("01", "001") else "")
        caminho = [f"OS {os_obj.numero_os}", f"{tipo_lbl} {codigo}" + (f" — {titulo}" if titulo else "")]
        return {
            "alvo_tipo": "conjunto",
            "alvo_tipo_display": tipo_lbl,
            "alvo_id": conj.id,
            "codigo": codigo,
            "titulo": titulo,
            "rotulo_completo": str(conj),
            "caminho_hierarquia": caminho,
            "conjunto_id": conj.id,
            "conjunto_codigo": conj.acronimo_vv,
            "conjunto_titulo": conj.titulo_1 or "",
            "subconjunto_id": None,
            "subconjunto_codigo": "",
            "subconjunto_titulo": "",
            "item_id": None,
            "item_codigo": "",
            "item_titulo": "",
            "os_id": os_obj.id,
            "os_numero": os_obj.numero_os,
            "os_nome": os_obj.nome_os,
        }

    if alvo_tipo == "subconjunto":
        sub = alvo_obj
        conj = sub.conjunto
        os_obj = conj.os
        caminho = [
            f"OS {os_obj.numero_os}",
            f"Conjunto {conj.acronimo_vv}" + (f" — {conj.titulo_1}" if conj.titulo_1 else ""),
            f"Subconjunto {sub.acronimo_uu}" + (f" — {sub.titulo_2}" if sub.titulo_2 else ""),
        ]
        return {
            "alvo_tipo": "subconjunto",
            "alvo_tipo_display": "Subconjunto",
            "alvo_id": sub.id,
            "codigo": sub.acronimo_uu,
            "titulo": sub.titulo_2 or "",
            "rotulo_completo": str(sub),
            "caminho_hierarquia": caminho,
            "conjunto_id": conj.id,
            "conjunto_codigo": conj.acronimo_vv,
            "conjunto_titulo": conj.titulo_1 or "",
            "subconjunto_id": sub.id,
            "subconjunto_codigo": sub.acronimo_uu,
            "subconjunto_titulo": sub.titulo_2 or "",
            "item_id": None,
            "item_codigo": "",
            "item_titulo": "",
            "os_id": os_obj.id,
            "os_numero": os_obj.numero_os,
            "os_nome": os_obj.nome_os,
        }

    item = alvo_obj
    sub = item.subconjunto
    conj = sub.conjunto
    os_obj = conj.os
    eh_m2 = conj.eh_modelo_2
    caminho = [
        f"OS {os_obj.numero_os}",
        f"{'Componente' if eh_m2 else 'Conjunto'} {conj.acronimo_vv}" + (f" — {conj.titulo_1}" if conj.titulo_1 else ""),
    ]
    if not eh_m2:
        caminho.append(f"Subconjunto {sub.acronimo_uu}" + (f" — {sub.titulo_2}" if sub.titulo_2 else ""))
    caminho.append(f"Item {item.acronimo_tt}" + (f" — {item.titulo_3}" if item.titulo_3 else ""))
    return {
        "alvo_tipo": "item",
        "alvo_tipo_display": "Item",
        "alvo_id": item.id,
        "codigo": item.acronimo_tt,
        "titulo": item.titulo_3 or "",
        "rotulo_completo": str(item),
        "caminho_hierarquia": caminho,
        "conjunto_id": conj.id,
        "conjunto_codigo": conj.acronimo_vv,
        "conjunto_titulo": conj.titulo_1 or "",
        "subconjunto_id": sub.id,
        "subconjunto_codigo": sub.acronimo_uu,
        "subconjunto_titulo": sub.titulo_2 or "",
        "item_id": item.id,
        "item_codigo": item.acronimo_tt,
        "item_titulo": item.titulo_3 or "",
        "os_id": os_obj.id,
        "os_numero": os_obj.numero_os,
        "os_nome": os_obj.nome_os,
    }


def obter_urls_processos_entidade(alvo_tipo: str, alvo_id: int) -> dict[str, str]:
    base_url = reverse("organizador:obter_processos_entidade", args=[alvo_tipo, alvo_id])
    return {
        "obter": base_url,
        "config": reverse("organizador:salvar_config_rota_entidade", args=[alvo_tipo, alvo_id]),
        "etapaCriar": reverse("organizador:criar_etapa_rota_entidade", args=[alvo_tipo, alvo_id]),
        "etapaBase": f"{base_url}etapas/",
        "reordenar": reverse("organizador:reordenar_etapas_rota_entidade", args=[alvo_tipo, alvo_id]),
        "aplicarModelo": reverse("organizador:aplicar_modelo_rota_entidade", args=[alvo_tipo, alvo_id]),
        "modeloCriar": reverse("organizador:criar_modelo_rota"),
        "catalogoCriar": reverse("organizador:criar_processo_catalogo"),
    }


def obter_contexto_processos_entidade(alvo_tipo: str, alvo_obj, user=None) -> dict[str, Any]:
    """Monta payload completo da janela 'Processos' para Conjunto, Subconjunto ou Item."""
    rota = obter_rota_existente(alvo_tipo, alvo_obj)
    etapas = list(rota.etapas.all()) if rota else []
    qtd_ref = rota.quantidade_referencia if rota else 1
    resumo = calcular_resumo_rota(rota, etapas)
    entidade = _serializar_contexto_hierarquia(alvo_tipo, alvo_obj)

    catalogo = [
        serializar_processo_catalogo(p)
        for p in ProcessoFabricacao.objects.filter(ativo=True).order_by("ordem", "nome")
    ]
    modelos = [
        serializar_modelo_rota(m)
        for m in ModeloRotaProcesso.objects.filter(ativo=True)
        .prefetch_related("etapas__processo_catalogo")
        .order_by("nome")
    ]

    pode_catalogo = usuario_pode_gerenciar_catalogo(user)
    try:
        url_admin_catalogo = reverse("admin:organizador_processofabricacao_changelist") if pode_catalogo else ""
    except Exception:
        url_admin_catalogo = ""

    tipo_padrao = _inferir_tipo_item_projeto(alvo_tipo, alvo_obj)

    return {
        "entidade": entidade,
        "urls": obter_urls_processos_entidade(alvo_tipo, alvo_obj.id),
        "rota": {
            "id": rota.id if rota else None,
            "tem_rota_salva": rota is not None,
            "tipo_item_projeto": rota.tipo_item_projeto if rota else tipo_padrao,
            "tipo_item_projeto_display": (
                rota.get_tipo_item_projeto_display()
                if rota
                else dict(TipoItemProjetoProcesso.choices)[tipo_padrao]
            ),
            "modo_fornecimento": resumo["modo_fornecimento"],
            "modo_fornecimento_display": resumo["modo_fornecimento_display"],
            "quantidade_referencia": qtd_ref,
            "modelo_origem_id": rota.modelo_origem_id if rota else None,
            "modelo_origem_nome": rota.modelo_origem_nome if rota else "",
            "observacoes": rota.observacoes if rota else "",
            "etapas": [serializar_etapa_rota(e, qtd_ref) for e in etapas],
            "resumo": resumo,
        },
        "catalogo_processos": catalogo,
        "modelos_rota": modelos,
        "opcoes": {
            "categorias_processo": [{"value": k, "label": v} for k, v in CategoriaProcesso.choices],
            "tipos_execucao": [{"value": k, "label": v} for k, v in TipoExecucaoProcesso.choices],
            "bases_tempo": [{"value": k, "label": v} for k, v in BaseTempoProcesso.choices],
            "tipos_item_projeto": [{"value": k, "label": v} for k, v in TipoItemProjetoProcesso.choices],
            "tipos_aplicacao_modelo": [{"value": k, "label": v} for k, v in TipoAplicacaoModeloRota.choices],
            "modos_fornecimento": [{"value": k, "label": v} for k, v in ModoFornecimentoItem.choices],
            "status_etapa": [{"value": k, "label": v} for k, v in StatusEtapaProcesso.choices],
        },
        "permissoes": {
            "pode_gerenciar_catalogo": pode_catalogo,
            "url_admin_catalogo": url_admin_catalogo,
        },
    }


def obter_contexto_processos_item(item: Item, user=None) -> dict[str, Any]:
    return obter_contexto_processos_entidade("item", item, user=user)


@transaction.atomic
def consolidar_rotas_conflitantes(
    rota_principal: RotaProcessoItem,
    rotas_secundarias: list[RotaProcessoItem],
) -> RotaProcessoItem:
    """
    Regra explícita e sem descarte silencioso para consolidar múltiplas rotas que
    apontam para o mesmo alvo estrutural:
      1. Se alguma rota secundária estiver em 'com_processos' e possuir etapas enquanto
         a principal estiver 'comprado_pronto' sem etapas, promove para 'com_processos'.
      2. Mescla etapas de todas as rotas secundárias na rota principal em ordem
         determinística:
         - Etapas com mesma assinatura (nome normalizado, tempo_estimado_min, base_tempo,
           tipo_execucao) são unificadas mantendo o status mais avançado e combinando
           descrições distintas.
         - Etapas diferentes são anexadas à rota principal (nenhuma etapa divergente é
           descartada silenciosamente).
      3. Concatena observações distintas com ' | ', preserva maior quantidade_referencia
         e preserva modelo_origem_nome caso a principal esteja vazia.
      4. Renormaliza ordens contíguas (1..N) e remove as rotas secundárias já absorvidas.
    """
    if not rotas_secundarias:
        return rota_principal

    etapas_prim = list(rota_principal.etapas.order_by("ordem", "id"))
    assinaturas: dict[tuple, EtapaRotaItem] = {}
    for et in etapas_prim:
        chave = (
            (et.nome or "").strip().lower(),
            et.tempo_estimado_min,
            et.base_tempo,
            et.tipo_execucao,
        )
        assinaturas[chave] = et

    proxima_ordem = (etapas_prim[-1].ordem + 1) if etapas_prim else 1
    obs_partes = [rota_principal.observacoes.strip()] if (rota_principal.observacoes or "").strip() else []
    alterou_rota = False

    for sec in rotas_secundarias:
        if sec.pk == rota_principal.pk:
            continue
        etapas_sec = list(sec.etapas.order_by("ordem", "id"))
        if (
            rota_principal.modo_fornecimento == ModoFornecimentoItem.COMPRADO_PRONTO
            and sec.modo_fornecimento == ModoFornecimentoItem.COM_PROCESSOS
            and etapas_sec
        ):
            rota_principal.modo_fornecimento = ModoFornecimentoItem.COM_PROCESSOS
            alterou_rota = True

        if sec.quantidade_referencia > rota_principal.quantidade_referencia:
            rota_principal.quantidade_referencia = sec.quantidade_referencia
            alterou_rota = True

        if not rota_principal.modelo_origem_nome and sec.modelo_origem_nome:
            rota_principal.modelo_origem_nome = sec.modelo_origem_nome
            if sec.modelo_origem_id:
                rota_principal.modelo_origem_id = sec.modelo_origem_id
            alterou_rota = True

        sec_obs = (sec.observacoes or "").strip()
        if sec_obs and sec_obs not in obs_partes:
            obs_partes.append(sec_obs)
            alterou_rota = True

        for et_s in etapas_sec:
            chave = (
                (et_s.nome or "").strip().lower(),
                et_s.tempo_estimado_min,
                et_s.base_tempo,
                et_s.tipo_execucao,
            )
            existente = assinaturas.get(chave)
            if existente is not None:
                # Preserva status mais avançado e combina descrições distintas
                if PRIORIDADE_STATUS_CONSOLIDACAO.get(et_s.status, 0) > PRIORIDADE_STATUS_CONSOLIDACAO.get(
                    existente.status, 0
                ):
                    EtapaRotaItem.objects.filter(pk=existente.pk).update(status=et_s.status)
                    existente.status = et_s.status
                desc_s = (et_s.descricao or "").strip()
                desc_e = (existente.descricao or "").strip()
                if desc_s and desc_s not in desc_e:
                    nova_desc = f"{desc_e} | {desc_s}" if desc_e else desc_s
                    EtapaRotaItem.objects.filter(pk=existente.pk).update(descricao=nova_desc)
                    existente.descricao = nova_desc
                if not et_s.opcional and existente.opcional:
                    EtapaRotaItem.objects.filter(pk=existente.pk).update(opcional=False)
                    existente.opcional = False
            else:
                nova = EtapaRotaItem.objects.create(
                    rota=rota_principal,
                    processo_catalogo_id=et_s.processo_catalogo_id,
                    ordem=proxima_ordem,
                    nome=et_s.nome,
                    descricao=et_s.descricao,
                    tempo_estimado_min=et_s.tempo_estimado_min,
                    prazo_estimado_dias=et_s.prazo_estimado_dias,
                    base_tempo=et_s.base_tempo,
                    tipo_execucao=et_s.tipo_execucao,
                    opcional=et_s.opcional,
                    status=StatusEtapaProcesso.PREVISTA,
                )
                if et_s.status != StatusEtapaProcesso.PREVISTA:
                    EtapaRotaItem.objects.filter(pk=nova.pk).update(status=et_s.status)
                    nova.status = et_s.status
                assinaturas[chave] = nova
                proxima_ordem += 1

        sec.delete()

    if alterou_rota:
        rota_principal.observacoes = " | ".join(obs_partes)
        rota_principal.save()

    _renormalizar_ordens_etapas(rota_principal)
    return rota_principal


@transaction.atomic
def atualizar_configuracao_rota_entidade(
    alvo_tipo: str,
    alvo_obj,
    payload: dict[str, Any],
    user=None,
) -> RotaProcessoItem:
    os_alvo = _os_do_alvo(alvo_tipo, alvo_obj)
    if "ordem_servico_id" in payload and payload.get("ordem_servico_id") not in (None, ""):
        os_in = _parse_int_positivo(payload.get("ordem_servico_id"), "ordem_servico_id")
        if os_in != os_alvo.id:
            raise ValidationError(
                {"ordem_servico_id": "A Ordem de Serviço informada não pertence ao projeto desta entidade."}
            )

    rota = obter_ou_criar_rota_entidade(alvo_tipo, alvo_obj, user=user)

    if "modo_fornecimento" in payload:
        modo = str(payload.get("modo_fornecimento") or "").strip().lower()
        if modo not in {c[0] for c in ModoFornecimentoItem.choices}:
            raise ValidationError({"modo_fornecimento": "Modo de fornecimento inválido."})
        rota.modo_fornecimento = modo

    if "tipo_item_projeto" in payload:
        tipo_item = str(payload.get("tipo_item_projeto") or "").strip().lower()
        if tipo_item not in {c[0] for c in TipoItemProjetoProcesso.choices}:
            raise ValidationError({"tipo_item_projeto": "Tipo do item inválido (use 'peca' ou 'montagem')."})
        rota.tipo_item_projeto = tipo_item

    if "quantidade_referencia" in payload:
        rota.quantidade_referencia = _parse_int_positivo(
            payload.get("quantidade_referencia"),
            "quantidade_referencia",
            obrigatorio=True,
            minimo=1,
        )

    if "observacoes" in payload:
        rota.observacoes = str(payload.get("observacoes") or "").strip()

    if user and getattr(user, "is_authenticated", False):
        rota.atualizado_por = user

    rota.ordem_servico = os_alvo
    rota.save()
    return rota


def _renormalizar_ordens_etapas(rota: RotaProcessoItem) -> list[EtapaRotaItem]:
    etapas = list(rota.etapas.order_by("ordem", "id"))
    if not etapas:
        return []
    for idx, etapa in enumerate(etapas, start=1):
        etapa.ordem = 10000 + idx
    EtapaRotaItem.objects.bulk_update(etapas, ["ordem"])
    for idx, etapa in enumerate(etapas, start=1):
        etapa.ordem = idx
    EtapaRotaItem.objects.bulk_update(etapas, ["ordem"])
    return etapas


@transaction.atomic
def adicionar_etapa_rota_entidade(
    alvo_tipo: str,
    alvo_obj,
    payload: dict[str, Any],
    user=None,
) -> EtapaRotaItem:
    rota = obter_ou_criar_rota_entidade(alvo_tipo, alvo_obj, user=user)
    if rota.modo_fornecimento == ModoFornecimentoItem.COMPRADO_PRONTO:
        raise ValidationError(
            {
                "modo_fornecimento": (
                    "Esta entidade está marcada como 'Comprado pronto'. "
                    "Altere para 'Requer processos de fabricação' antes de adicionar etapas."
                )
            }
        )

    proc_obj = None
    raw_proc_id = payload.get("processo_catalogo_id")
    if raw_proc_id not in (None, "", "null"):
        proc_id = _parse_int_positivo(raw_proc_id, "processo_catalogo_id")
        proc_obj = ProcessoFabricacao.objects.filter(pk=proc_id, ativo=True).first()
        if proc_obj is None:
            raise ValidationError({"processo_catalogo_id": "Processo do catálogo não encontrado ou inativo."})

    nome = str(payload.get("nome") or "").strip()[:150]
    if not nome and proc_obj is not None:
        nome = proc_obj.nome
    if not nome:
        raise ValidationError({"nome": "Informe o nome da etapa ou selecione um processo do catálogo."})

    descricao = str(payload.get("descricao") or "").strip()
    if not descricao and proc_obj is not None and "descricao" not in payload:
        descricao = proc_obj.descricao_padrao or ""

    tipo_exec = str(
        payload.get("tipo_execucao")
        or (proc_obj.execucao_padrao if proc_obj else TipoExecucaoProcesso.INTERNA)
    ).strip().lower()
    if tipo_exec not in {c[0] for c in TipoExecucaoProcesso.choices}:
        raise ValidationError({"tipo_execucao": "Tipo de execução inválido (use 'interna' ou 'terceiros')."})

    if tipo_exec == TipoExecucaoProcesso.TERCEIROS:
        prazo_raw = payload.get("prazo_estimado_dias")
        if prazo_raw in (None, "") and proc_obj is not None and proc_obj.prazo_padrao_dias:
            prazo_dias = proc_obj.prazo_padrao_dias
        else:
            prazo_dias = _parse_int_positivo(
                prazo_raw,
                "prazo_estimado_dias",
                obrigatorio=True,
                minimo=1,
            )
        tempo_min = None
        base_tempo = BaseTempoProcesso.LOTE
    else:
        tempo_raw = payload.get("tempo_estimado_min")
        if tempo_raw in (None, "") and proc_obj is not None and proc_obj.tempo_padrao_min:
            tempo_min = proc_obj.tempo_padrao_min
        else:
            tempo_min = _parse_int_positivo(tempo_raw, "tempo_estimado_min", obrigatorio=True, minimo=1)
        prazo_dias = None
        base_tempo = str(
            payload.get("base_tempo")
            or (proc_obj.base_tempo_padrao if proc_obj else BaseTempoProcesso.UNIDADE)
        ).strip().lower()
        if base_tempo not in {c[0] for c in BaseTempoProcesso.choices}:
            raise ValidationError({"base_tempo": "Base de tempo inválida (use 'unidade' ou 'lote')."})

    opcional = _parse_bool(payload.get("opcional"), default=False)
    status_in = str(payload.get("status") or StatusEtapaProcesso.PREVISTA).strip().lower()

    etapas_existentes = list(rota.etapas.order_by("ordem", "id"))
    proxima_ordem = (etapas_existentes[-1].ordem + 1) if etapas_existentes else 1

    ordem_solicitada = _parse_int_positivo(payload.get("ordem"), "ordem", obrigatorio=False, minimo=1)

    etapa = EtapaRotaItem.objects.create(
        rota=rota,
        processo_catalogo=proc_obj,
        ordem=proxima_ordem,
        nome=nome,
        descricao=descricao,
        tempo_estimado_min=tempo_min,
        prazo_estimado_dias=prazo_dias,
        base_tempo=base_tempo,
        tipo_execucao=tipo_exec,
        opcional=opcional,
        status=status_in,
    )

    if ordem_solicitada is not None and ordem_solicitada <= len(etapas_existentes):
        ids_ordenados = [e.id for e in etapas_existentes]
        pos_idx = max(0, min(ordem_solicitada - 1, len(ids_ordenados)))
        ids_ordenados.insert(pos_idx, etapa.id)
        reordenar_etapas_rota_entidade(alvo_tipo, alvo_obj, ids_ordenados, user=user)
        etapa.refresh_from_db()

    if user and getattr(user, "is_authenticated", False):
        rota.atualizado_por = user
        rota.save(update_fields=["atualizado_por", "atualizado_em"])

    return etapa


@transaction.atomic
def atualizar_etapa_rota_entidade(
    alvo_tipo: str,
    alvo_obj,
    etapa_id: int,
    payload: dict[str, Any],
    user=None,
) -> EtapaRotaItem:
    filtro_rota = {f"rota__{k}": v for k, v in _filtro_rota_por_alvo(alvo_tipo, alvo_obj).items()}
    etapa = (
        EtapaRotaItem.objects.select_related("rota", "processo_catalogo")
        .filter(pk=etapa_id, **filtro_rota)
        .first()
    )
    if etapa is None:
        raise ValidationError({"etapa": "Etapa não encontrada para esta entidade do projeto."})

    if "processo_catalogo_id" in payload:
        raw_proc_id = payload.get("processo_catalogo_id")
        if raw_proc_id in (None, "", "null"):
            etapa.processo_catalogo = None
        else:
            proc_id = _parse_int_positivo(raw_proc_id, "processo_catalogo_id")
            proc_obj = ProcessoFabricacao.objects.filter(pk=proc_id).first()
            if proc_obj is None:
                raise ValidationError({"processo_catalogo_id": "Processo do catálogo não encontrado."})
            etapa.processo_catalogo = proc_obj

    if "nome" in payload:
        etapa.nome = str(payload.get("nome") or "").strip()[:150]

    if "descricao" in payload:
        etapa.descricao = str(payload.get("descricao") or "").strip()

    if "tipo_execucao" in payload:
        tipo_exec = str(payload.get("tipo_execucao") or "").strip().lower()
        if tipo_exec not in {c[0] for c in TipoExecucaoProcesso.choices}:
            raise ValidationError({"tipo_execucao": "Tipo de execução inválido (use 'interna' ou 'terceiros')."})
        etapa.tipo_execucao = tipo_exec

    if etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
        if "prazo_estimado_dias" in payload:
            etapa.prazo_estimado_dias = _parse_int_positivo(
                payload.get("prazo_estimado_dias"),
                "prazo_estimado_dias",
                obrigatorio=True,
                minimo=1,
            )
        etapa.tempo_estimado_min = None
        etapa.base_tempo = BaseTempoProcesso.LOTE
    else:
        if "tempo_estimado_min" in payload:
            etapa.tempo_estimado_min = _parse_int_positivo(
                payload.get("tempo_estimado_min"),
                "tempo_estimado_min",
                obrigatorio=True,
                minimo=1,
            )
        if "base_tempo" in payload:
            base_tempo = str(payload.get("base_tempo") or "").strip().lower()
            if base_tempo not in {c[0] for c in BaseTempoProcesso.choices}:
                raise ValidationError({"base_tempo": "Base de tempo inválida (use 'unidade' ou 'lote')."})
            etapa.base_tempo = base_tempo
        etapa.prazo_estimado_dias = None

    if "opcional" in payload:
        etapa.opcional = _parse_bool(payload.get("opcional"), default=etapa.opcional)

    if "status" in payload:
        etapa.status = str(payload.get("status") or "").strip().lower()

    etapa.save()

    # Sincroniza retorno/conclusão de status da etapa com a programação do PCP (se existir)
    if "status" in payload:
        try:
            from django.utils import timezone
            from pcp.models import ProgramacaoEtapaPCP, SituacaoExecucaoPCP

            prog = ProgramacaoEtapaPCP.objects.filter(etapa_rota=etapa).first()
            if prog is not None:
                if etapa.status != StatusEtapaProcesso.CONCLUIDA and prog.situacao_execucao == SituacaoExecucaoPCP.CONCLUIDA:
                    if etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS and not prog.recurso_id:
                        prog.situacao_execucao = SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO
                    elif prog.recurso_id or prog.setor_id:
                        prog.situacao_execucao = SituacaoExecucaoPCP.PROGRAMADA
                    else:
                        prog.situacao_execucao = SituacaoExecucaoPCP.AGUARDANDO_FILA
                    prog.motivo_bloqueio_ou_pausa = ""
                    if user and getattr(user, "is_authenticated", False):
                        prog.atualizado_por = user
                    prog.save()
                elif etapa.status == StatusEtapaProcesso.CONCLUIDA and prog.situacao_execucao != SituacaoExecucaoPCP.CONCLUIDA:
                    agora = timezone.now()
                    for ap in prog.apontamentos.filter(fim_em__isnull=True):
                        ap.fim_em = agora
                        ap.duracao_real_min = ap.calcular_duracao_minutos(agora)
                        ap.save()
                    prog.situacao_execucao = SituacaoExecucaoPCP.CONCLUIDA
                    prog.motivo_bloqueio_ou_pausa = ""
                    if user and getattr(user, "is_authenticated", False):
                        prog.atualizado_por = user
                    prog.save()
        except Exception:
            pass

    if user and getattr(user, "is_authenticated", False):
        etapa.rota.atualizado_por = user
        etapa.rota.save(update_fields=["atualizado_por", "atualizado_em"])

    return etapa


@transaction.atomic
def remover_etapa_rota_entidade(alvo_tipo: str, alvo_obj, etapa_id: int, user=None) -> None:
    filtro_rota = {f"rota__{k}": v for k, v in _filtro_rota_por_alvo(alvo_tipo, alvo_obj).items()}
    etapa = (
        EtapaRotaItem.objects.select_related("rota")
        .filter(pk=etapa_id, **filtro_rota)
        .first()
    )
    if etapa is None:
        raise ValidationError({"etapa": "Etapa não encontrada para esta entidade do projeto."})

    rota = etapa.rota
    etapa.delete()
    _renormalizar_ordens_etapas(rota)

    if user and getattr(user, "is_authenticated", False):
        rota.atualizado_por = user
        rota.save(update_fields=["atualizado_por", "atualizado_em"])


@transaction.atomic
def reordenar_etapas_rota_entidade(
    alvo_tipo: str,
    alvo_obj,
    etapa_ids: list[Any],
    user=None,
) -> list[EtapaRotaItem]:
    rota = obter_rota_existente(alvo_tipo, alvo_obj)
    if rota is None:
        raise ValidationError({"rota": "Esta entidade ainda não possui rota de processos."})

    if not isinstance(etapa_ids, list) or not etapa_ids:
        raise ValidationError({"etapa_ids": "Informe a lista ordenada de IDs das etapas."})

    ids_limpos: list[int] = []
    for raw_id in etapa_ids:
        ids_limpos.append(_parse_int_positivo(raw_id, "etapa_ids"))

    if len(set(ids_limpos)) != len(ids_limpos):
        raise ValidationError({"etapa_ids": "A lista de reordenação contém etapas duplicadas."})

    mapa_etapas = {e.id: e for e in rota.etapas.all()}
    if set(ids_limpos) != set(mapa_etapas.keys()):
        raise ValidationError(
            {"etapa_ids": "A lista de reordenação deve conter exatamente todas as etapas pertencentes a esta entidade."}
        )

    ordenadas = [mapa_etapas[eid] for eid in ids_limpos]
    for idx, etapa in enumerate(ordenadas, start=1):
        etapa.ordem = 10000 + idx
    EtapaRotaItem.objects.bulk_update(ordenadas, ["ordem"])

    for idx, etapa in enumerate(ordenadas, start=1):
        etapa.ordem = idx
    EtapaRotaItem.objects.bulk_update(ordenadas, ["ordem"])

    if user and getattr(user, "is_authenticated", False):
        rota.atualizado_por = user
        rota.save(update_fields=["atualizado_por", "atualizado_em"])

    return ordenadas


@transaction.atomic
def criar_modelo_rota(payload: dict[str, Any], user=None) -> ModeloRotaProcesso:
    nome = str(payload.get("nome") or "").strip()[:150]
    if not nome:
        raise ValidationError({"nome": "Informe o nome do modelo reutilizável de rota."})
    if ModeloRotaProcesso.objects.filter(nome__iexact=nome).exists():
        raise ValidationError({"nome": f"Já existe um modelo de rota chamado '{nome}'."})

    descricao = str(payload.get("descricao") or "").strip()
    tipo_aplicacao = str(payload.get("tipo_aplicacao") or TipoAplicacaoModeloRota.AMBOS).strip().lower()
    if tipo_aplicacao not in {c[0] for c in TipoAplicacaoModeloRota.choices}:
        raise ValidationError({"tipo_aplicacao": "Tipo de aplicação do modelo inválido."})

    etapas_origem: list[dict[str, Any]] = []
    origem_alvo_tipo = str(payload.get("origem_alvo_tipo") or "").strip().lower()
    origem_alvo_id = payload.get("origem_alvo_id")
    if origem_alvo_id in (None, "", "null") and payload.get("origem_item_id") not in (None, "", "null"):
        origem_alvo_tipo = "item"
        origem_alvo_id = payload.get("origem_item_id")

    if origem_alvo_id not in (None, "", "null"):
        alvo_tipo_res = origem_alvo_tipo or "item"
        if alvo_tipo_res not in ALVOS_VALIDOS:
            raise ValidationError({"origem_alvo_tipo": "Tipo de entidade de origem inválido."})
        alvo_id_num = _parse_int_positivo(origem_alvo_id, "origem_alvo_id")
        filtro = {f"{alvo_tipo_res}_id": alvo_id_num}
        rota_origem = RotaProcessoItem.objects.filter(**filtro).prefetch_related("etapas").first()
        if rota_origem is None or not rota_origem.etapas.exists():
            raise ValidationError(
                {"origem_alvo_id": "A entidade selecionada não possui etapas cadastradas para salvar como modelo."}
            )
        for idx, et in enumerate(rota_origem.etapas.order_by("ordem", "id"), start=1):
            etapas_origem.append(
                {
                    "ordem": idx,
                    "processo_catalogo_id": et.processo_catalogo_id,
                    "nome": et.nome,
                    "descricao": et.descricao,
                    "tempo_estimado_min": et.tempo_estimado_min,
                    "prazo_estimado_dias": et.prazo_estimado_dias,
                    "base_tempo": et.base_tempo,
                    "tipo_execucao": et.tipo_execucao,
                    "opcional": et.opcional,
                }
            )
    else:
        etapas_in = payload.get("etapas")
        if not isinstance(etapas_in, list) or not etapas_in:
            raise ValidationError({"etapas": "Informe ao menos uma etapa para criar o modelo de rota."})
        for idx, raw in enumerate(etapas_in, start=1):
            if not isinstance(raw, dict):
                raise ValidationError({"etapas": f"Etapa #{idx} em formato inválido."})
            proc_obj = None
            raw_proc = raw.get("processo_catalogo_id")
            if raw_proc not in (None, "", "null"):
                proc_id = _parse_int_positivo(raw_proc, "processo_catalogo_id")
                proc_obj = ProcessoFabricacao.objects.filter(pk=proc_id).first()
                if proc_obj is None:
                    raise ValidationError({"etapas": f"Processo do catálogo inválido na etapa #{idx}."})

            nome_et = str(raw.get("nome") or (proc_obj.nome if proc_obj else "")).strip()[:150]
            if not nome_et:
                raise ValidationError({"etapas": f"Informe o nome da etapa #{idx}."})

            tipo_exec = str(
                raw.get("tipo_execucao") or (proc_obj.execucao_padrao if proc_obj else TipoExecucaoProcesso.INTERNA)
            ).strip().lower()
            if tipo_exec not in {c[0] for c in TipoExecucaoProcesso.choices}:
                raise ValidationError({"etapas": f"Tipo de execução inválido na etapa #{idx}."})

            if tipo_exec == TipoExecucaoProcesso.TERCEIROS:
                prazo_raw = raw.get("prazo_estimado_dias")
                if prazo_raw in (None, "") and proc_obj and proc_obj.prazo_padrao_dias:
                    prazo_dias = proc_obj.prazo_padrao_dias
                else:
                    prazo_dias = _parse_int_positivo(
                        prazo_raw,
                        "prazo_estimado_dias",
                        obrigatorio=True,
                        minimo=1,
                    )
                tempo_min = None
                base_tempo = BaseTempoProcesso.LOTE
            else:
                tempo_raw = raw.get("tempo_estimado_min")
                if tempo_raw in (None, "") and proc_obj and proc_obj.tempo_padrao_min:
                    tempo_min = proc_obj.tempo_padrao_min
                else:
                    tempo_min = _parse_int_positivo(tempo_raw, "tempo_estimado_min", obrigatorio=True, minimo=1)
                prazo_dias = None
                base_tempo = str(
                    raw.get("base_tempo") or (proc_obj.base_tempo_padrao if proc_obj else BaseTempoProcesso.UNIDADE)
                ).strip().lower()
                if base_tempo not in {c[0] for c in BaseTempoProcesso.choices}:
                    raise ValidationError({"etapas": f"Base de tempo inválida na etapa #{idx}."})

            etapas_origem.append(
                {
                    "ordem": idx,
                    "processo_catalogo_id": proc_obj.id if proc_obj else None,
                    "nome": nome_et,
                    "descricao": str(
                        raw.get("descricao")
                        if "descricao" in raw
                        else (proc_obj.descricao_padrao if proc_obj else "")
                    ).strip(),
                    "tempo_estimado_min": tempo_min,
                    "prazo_estimado_dias": prazo_dias,
                    "base_tempo": base_tempo,
                    "tipo_execucao": tipo_exec,
                    "opcional": _parse_bool(raw.get("opcional"), default=False),
                }
            )

    modelo = ModeloRotaProcesso.objects.create(
        nome=nome,
        descricao=descricao,
        tipo_aplicacao=tipo_aplicacao,
        criado_por=user if (user and getattr(user, "is_authenticated", False)) else None,
    )
    for et in etapas_origem:
        EtapaModeloRota.objects.create(modelo=modelo, **et)
    return modelo


@transaction.atomic
def aplicar_modelo_rota_a_entidade(
    alvo_tipo: str,
    alvo_obj,
    modelo_id: int,
    substituir: bool = True,
    user=None,
) -> RotaProcessoItem:
    """
    Aplica um modelo reutilizável copiando suas etapas como rota independente e
    editável para a entidade estrutural selecionada (`Conjunto`, `Subconjunto` ou `Item`).
    """
    modelo = (
        ModeloRotaProcesso.objects.filter(pk=modelo_id, ativo=True)
        .prefetch_related("etapas")
        .first()
    )
    if modelo is None:
        raise ValidationError({"modelo_id": "Modelo de rota não encontrado ou inativo."})

    etapas_modelo = list(modelo.etapas.order_by("ordem", "id"))
    if not etapas_modelo:
        raise ValidationError({"modelo_id": "O modelo selecionado não possui etapas cadastradas."})

    rota = obter_ou_criar_rota_entidade(alvo_tipo, alvo_obj, user=user)
    rota.modo_fornecimento = ModoFornecimentoItem.COM_PROCESSOS
    rota.modelo_origem = modelo
    rota.modelo_origem_nome = modelo.nome
    if user and getattr(user, "is_authenticated", False):
        rota.atualizado_por = user
    rota.save()

    if substituir:
        rota.etapas.all().delete()
        proxima_ordem = 1
    else:
        existentes = list(rota.etapas.order_by("ordem", "id"))
        proxima_ordem = (existentes[-1].ordem + 1) if existentes else 1

    for offset, et_mod in enumerate(etapas_modelo):
        EtapaRotaItem.objects.create(
            rota=rota,
            processo_catalogo_id=et_mod.processo_catalogo_id,
            ordem=proxima_ordem + offset,
            nome=et_mod.nome,
            descricao=et_mod.descricao,
            tempo_estimado_min=et_mod.tempo_estimado_min,
            prazo_estimado_dias=et_mod.prazo_estimado_dias,
            base_tempo=et_mod.base_tempo,
            tipo_execucao=et_mod.tipo_execucao,
            opcional=et_mod.opcional,
            status=StatusEtapaProcesso.PREVISTA,
        )

    return rota


@transaction.atomic
def criar_processo_catalogo(payload: dict[str, Any], user=None) -> ProcessoFabricacao:
    if not usuario_pode_gerenciar_catalogo(user):
        raise PermissionDenied("Você não tem permissão para cadastrar novos processos no catálogo global.")

    nome = str(payload.get("nome") or "").strip()[:120]
    if not nome:
        raise ValidationError({"nome": "Informe o nome do processo."})
    if ProcessoFabricacao.objects.filter(nome__iexact=nome).exists():
        raise ValidationError({"nome": f"Já existe um processo chamado '{nome}' no catálogo."})

    categoria = str(payload.get("categoria") or CategoriaProcesso.OUTRO).strip().lower()
    if categoria not in {c[0] for c in CategoriaProcesso.choices}:
        raise ValidationError({"categoria": "Categoria de processo inválida."})

    execucao = str(payload.get("execucao_padrao") or TipoExecucaoProcesso.INTERNA).strip().lower()
    if execucao not in {c[0] for c in TipoExecucaoProcesso.choices}:
        raise ValidationError({"execucao_padrao": "Tipo de execução padrão inválido."})

    base_tempo = str(payload.get("base_tempo_padrao") or BaseTempoProcesso.UNIDADE).strip().lower()
    if base_tempo not in {c[0] for c in BaseTempoProcesso.choices}:
        raise ValidationError({"base_tempo_padrao": "Base de tempo padrão inválida."})

    tempo_padrao = None
    prazo_padrao = None
    if execucao == TipoExecucaoProcesso.TERCEIROS:
        prazo_padrao = _parse_int_positivo(
            payload.get("prazo_padrao_dias"),
            "prazo_padrao_dias",
            obrigatorio=False,
            minimo=1,
        )
        base_tempo = BaseTempoProcesso.LOTE
    else:
        tempo_padrao = _parse_int_positivo(
            payload.get("tempo_padrao_min"),
            "tempo_padrao_min",
            obrigatorio=False,
            minimo=1,
        )

    codigo = _slugificar_codigo_processo(str(payload.get("codigo") or "").strip() or nome)
    if not codigo:
        raise ValidationError({"codigo": "Não foi possível gerar um código válido para o processo."})
    codigo_base = codigo[:44]
    idx = 2
    while ProcessoFabricacao.objects.filter(codigo=codigo).exists():
        codigo = f"{codigo_base}_{idx}"
        idx += 1

    return ProcessoFabricacao.objects.create(
        codigo=codigo,
        nome=nome,
        categoria=categoria,
        descricao_padrao=str(payload.get("descricao_padrao") or "").strip(),
        execucao_padrao=execucao,
        tempo_padrao_min=tempo_padrao,
        prazo_padrao_dias=prazo_padrao,
        base_tempo_padrao=base_tempo,
        ordem=200,
        ativo=True,
    )
