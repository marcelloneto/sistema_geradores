"""
Operações transacionais sobre rotas e etapas: consolidação de conflitos,
configuração da rota, adição, atualização, remoção e reordenação de etapas.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

from organizador.models import (
    BaseTempoProcesso,
    EtapaRotaItem,
    ModoFornecimentoItem,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    TipoExecucaoProcesso,
    TipoItemProjetoProcesso,
)

from .comum import (
    PRIORIDADE_STATUS_CONSOLIDACAO,
    _filtro_rota_por_alvo,
    _os_do_alvo,
    _parse_bool,
    _parse_int_positivo,
    obter_ou_criar_rota_entidade,
    obter_rota_existente,
)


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
