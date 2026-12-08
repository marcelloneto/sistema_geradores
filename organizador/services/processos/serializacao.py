"""
Serializadores de processos do catálogo, modelos reutilizáveis, etapas,
rotas, resumo para árvore e contexto completo da aba/modal de Processos.
"""

from __future__ import annotations

from typing import Any

from django.urls import reverse

from organizador.models import (
    BaseTempoProcesso,
    CategoriaProcesso,
    EtapaModeloRota,
    EtapaRotaItem,
    Item,
    ModeloRotaProcesso,
    ModoFornecimentoItem,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    TipoAplicacaoModeloRota,
    TipoExecucaoProcesso,
    TipoItemProjetoProcesso,
)

from .comum import (
    _inferir_tipo_item_projeto,
    obter_rota_existente,
    usuario_pode_gerenciar_catalogo,
)
from .regras import (
    _transicoes_permitidas_para_etapa,
    calcular_resumo_rota,
    calcular_tempo_etapa_para_quantidade,
    formatar_dias_uteis,
    formatar_minutos_legivel,
)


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
