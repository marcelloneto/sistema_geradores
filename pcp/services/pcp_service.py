"""Serviços de domínio do módulo PCP (ocupação, backlog global, quantidades, funcionários e apontamentos)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from cadastros.models import Fornecedor
from organizador.models import (
    BaseTempoProcesso,
    EtapaRotaItem,
    ModoFornecimentoItem,
    ProcessoFabricacao,
    StatusEtapaProcesso,
    TipoExecucaoProcesso,
)
from pcp.models import (
    ApontamentoExecucao,
    Funcionario,
    PrioridadePCP,
    ProgramacaoEtapaPCP,
    RecursoProdutivo,
    SetorProdutivo,
    SituacaoExecucaoPCP,
    StatusOperacionalRecurso,
    TipoEventoApontamento,
    TipoRecursoProdutivo,
)


PRIORIDADE_PESO = {
    PrioridadePCP.URGENTE: 0,
    PrioridadePCP.ALTA: 1,
    PrioridadePCP.NORMAL: 2,
    PrioridadePCP.BAIXA: 3,
}


def usuario_pode_planejar_pcp(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    if user.has_perm("pcp.change_programacaoetapapcp") or user.has_perm("pcp.add_programacaoetapapcp"):
        return True
    return user.groups.filter(name__iexact="PCP").exists()


def usuario_pode_apontar_pcp(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if usuario_pode_planejar_pcp(user):
        return True
    if user.has_perm("pcp.add_apontamentoexecucao") or user.has_perm("pcp.change_apontamentoexecucao"):
        return True
    return user.groups.filter(name__iregex=r"^(pcp|produ[cç][aã]o|fabrica|f[aá]brica)$").exists()


def usuario_pode_gerenciar_recursos_pcp(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return user.has_perm("pcp.add_recursoprodutivo") or user.has_perm("pcp.change_recursoprodutivo")


def _nome_usuario(user) -> str:
    if not user:
        return ""
    full = (user.get_full_name() or "").strip()
    return full or user.username


def _parse_int_opcional(valor, campo: str, minimo: int = 0) -> int | None:
    if valor in (None, ""):
        return None
    try:
        num = int(valor)
    except (TypeError, ValueError) as exc:
        raise ValidationError({campo: f"Informe um número inteiro válido para '{campo}'."}) from exc
    if num < minimo:
        raise ValidationError({campo: f"O valor de '{campo}' deve ser maior ou igual a {minimo}."})
    return num


def _adicionar_dias_uteis(data_base: date, dias_uteis: int) -> date:
    """Soma N dias úteis (segunda a sexta) à data informada."""
    restantes = max(0, int(dias_uteis or 0))
    atual = data_base
    while restantes > 0:
        atual += timedelta(days=1)
        if atual.weekday() < 5:
            restantes -= 1
    return atual


def _tempo_previsto_para_quantidade(etapa: EtapaRotaItem, quantidade: int) -> int:
    if etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS or not etapa.tempo_estimado_min:
        return 0
    qtd = max(0, int(quantidade or 0))
    if etapa.base_tempo == BaseTempoProcesso.LOTE:
        return int(etapa.tempo_estimado_min or 0) if qtd > 0 else 0
    return int(etapa.tempo_estimado_min or 0) * qtd


def _descrever_alvo_rota(rota) -> tuple[str, int, str, str]:
    if rota.conjunto_id and rota.conjunto:
        c = rota.conjunto
        titulo = (c.titulo_1 or "").strip()
        label = f"{c.acronimo_vv} — {titulo}" if titulo else c.acronimo_vv
        return "conjunto", c.id, label, label
    if rota.subconjunto_id and rota.subconjunto:
        s = rota.subconjunto
        c = s.conjunto
        c_label = f"{c.acronimo_vv} {c.titulo_1 or ''}".strip()
        s_titulo = (s.titulo_2 or "").strip()
        label = f"{s.acronimo_uu} — {s_titulo}" if s_titulo else s.acronimo_uu
        caminho = f"{c_label} › {label}".strip()
        return "subconjunto", s.id, label, caminho
    if rota.item_id and rota.item:
        it = rota.item
        s = it.subconjunto
        c = s.conjunto
        c_label = f"{c.acronimo_vv} {c.titulo_1 or ''}".strip()
        s_label = f"{s.acronimo_uu} {s.titulo_2 or ''}".strip()
        it_titulo = (it.titulo_3 or "").strip()
        label = f"{it.acronimo_tt} — {it_titulo}" if it_titulo else it.acronimo_tt
        if c.eh_modelo_2 and s.acronimo_uu == "000":
            caminho = f"{c_label} › {label}".strip()
        else:
            caminho = f"{c_label} › {s_label} › {label}".strip()
        return "item", it.id, label, caminho
    return "", 0, "Item do projeto", "Item do projeto"


def _sincronizar_status_engenharia(etapa: EtapaRotaItem, status_destino: str) -> None:
    """
    Mantém sincronia única entre execução no PCP e `EtapaRotaItem.status`,
    respeitando as transições permitidas da Engenharia.
    """
    atual = etapa.status
    if atual == status_destino:
        return

    if atual == StatusEtapaProcesso.DISPENSADA and status_destino != StatusEtapaProcesso.PREVISTA:
        etapa.status = StatusEtapaProcesso.PREVISTA
        etapa.save(update_fields=["status", "atualizado_em"])

    etapa.status = status_destino
    etapa.save(update_fields=["status", "atualizado_em"])


def _parse_data_iso(valor) -> date | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError as exc:
        raise ValidationError({"data": f"Data inválida: '{valor}'. Use o formato AAAA-MM-DD."}) from exc


def _encerrar_apontamentos_abertos(
    programacao: ProgramacaoEtapaPCP,
    agora=None,
    observacao: str = "",
    quantidade_produzida: int | None = None,
    quantidade_refugo: int | None = None,
) -> int:
    agora = agora or timezone.now()
    abertos = list(programacao.apontamentos.filter(fim_em__isnull=True).order_by("-inicio_em", "-id"))
    total_encerrado = 0
    for idx, ap in enumerate(abertos):
        ap.fim_em = agora
        ap.duracao_real_min = ap.calcular_duracao_minutos(agora)
        if idx == 0:
            if quantidade_produzida is not None:
                ap.quantidade_produzida = quantidade_produzida
            if quantidade_refugo is not None:
                ap.quantidade_refugo = quantidade_refugo
        if observacao:
            ap.observacao = f"{ap.observacao}\n{observacao}".strip() if ap.observacao else observacao
        ap.save()
        total_encerrado += ap.duracao_real_min or 0
    return total_encerrado


def _obter_ou_criar_programacao(etapa: EtapaRotaItem, user=None) -> ProgramacaoEtapaPCP:
    programacao, _ = ProgramacaoEtapaPCP.objects.get_or_create(
        etapa_rota=etapa,
        defaults={
            "situacao_execucao": (
                SituacaoExecucaoPCP.CONCLUIDA
                if etapa.status == StatusEtapaProcesso.CONCLUIDA
                else (
                    SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO
                    if etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS
                    else SituacaoExecucaoPCP.AGUARDANDO_FILA
                )
            ),
            "atualizado_por": user if (user and user.is_authenticated) else None,
        },
    )
    return programacao


@transaction.atomic
def criar_funcionario(payload: dict, user=None) -> Funcionario:
    nome = (payload.get("nome") or "").strip()
    cargo = (payload.get("cargo") or "").strip()
    matricula = (payload.get("matricula") or "").strip()
    setor_id = payload.get("setor_padrao_id")
    setor = None
    if setor_id not in (None, "", 0, "0"):
        setor = SetorProdutivo.objects.filter(pk=setor_id, ativo=True).first()
        if not setor:
            raise ValidationError({"setor_padrao_id": "Setor padrão não encontrado ou inativo."})

    func = Funcionario(
        nome=nome,
        cargo=cargo,
        matricula=matricula,
        setor_padrao=setor,
        ativo=bool(payload.get("ativo", True)),
    )
    func.save()
    return func


@transaction.atomic
def atualizar_funcionario(funcionario_id: int, payload: dict, user=None) -> Funcionario:
    func = Funcionario.objects.filter(pk=funcionario_id).first()
    if not func:
        raise ValidationError({"funcionario": "Funcionário não encontrado."})

    if "nome" in payload:
        func.nome = (payload.get("nome") or "").strip()
    if "cargo" in payload:
        func.cargo = (payload.get("cargo") or "").strip()
    if "matricula" in payload:
        func.matricula = (payload.get("matricula") or "").strip()
    if "setor_padrao_id" in payload:
        setor_id = payload.get("setor_padrao_id")
        if setor_id in (None, "", 0, "0"):
            func.setor_padrao = None
        else:
            setor = SetorProdutivo.objects.filter(pk=setor_id, ativo=True).first()
            if not setor:
                raise ValidationError({"setor_padrao_id": "Setor padrão não encontrado ou inativo."})
            func.setor_padrao = setor
    if "ativo" in payload:
        func.ativo = bool(payload.get("ativo"))

    func.save()
    return func


@transaction.atomic
def alocar_ou_atualizar_programacao(etapa_id: int, payload: dict, user=None) -> ProgramacaoEtapaPCP:
    etapa = (
        EtapaRotaItem.objects.select_related("rota", "processo_catalogo")
        .filter(pk=etapa_id)
        .first()
    )
    if not etapa:
        raise ValidationError({"etapa": "Etapa de processo não encontrada."})
    if etapa.rota.modo_fornecimento != ModoFornecimentoItem.COM_PROCESSOS:
        raise ValidationError({"etapa": "Itens marcados como 'Comprado pronto' não entram na programação do PCP."})
    if etapa.status == StatusEtapaProcesso.DISPENSADA:
        raise ValidationError({"etapa": "Etapas dispensadas pela Engenharia não podem ser programadas."})

    programacao = _obter_ou_criar_programacao(etapa, user=user)

    recurso_id = payload.get("recurso_id", "__omit__")
    setor_id = payload.get("setor_id", "__omit__")

    if recurso_id != "__omit__":
        if recurso_id in (None, "", 0, "0"):
            programacao.recurso = None
        else:
            recurso = RecursoProdutivo.objects.select_related("setor").filter(pk=recurso_id, ativo=True).first()
            if not recurso:
                raise ValidationError({"recurso_id": "Máquina/recurso não encontrado ou inativo."})
            programacao.recurso = recurso
            programacao.setor = recurso.setor

    if setor_id != "__omit__":
        if setor_id in (None, "", 0, "0"):
            if not programacao.recurso_id:
                programacao.setor = None
        else:
            setor = SetorProdutivo.objects.filter(pk=setor_id, ativo=True).first()
            if not setor:
                raise ValidationError({"setor_id": "Setor produtivo não encontrado ou inativo."})
            if programacao.recurso_id and programacao.recurso.setor_id != setor.id:
                if recurso_id == "__omit__":
                    programacao.recurso = None
            programacao.setor = setor

    if "prioridade" in payload and payload["prioridade"]:
        prioridade = str(payload["prioridade"]).strip()
        if prioridade not in dict(PrioridadePCP.choices):
            raise ValidationError({"prioridade": "Prioridade inválida."})
        programacao.prioridade = prioridade

    if "ordem_fila" in payload and payload["ordem_fila"] not in (None, ""):
        programacao.ordem_fila = _parse_int_opcional(payload["ordem_fila"], "ordem_fila", minimo=1) or 100

    if "quantidade_planejada" in payload:
        programacao.quantidade_planejada = _parse_int_opcional(
            payload.get("quantidade_planejada"),
            "quantidade_planejada",
            minimo=1,
        )

    if "funcionario_responsavel_id" in payload:
        func_id = payload.get("funcionario_responsavel_id")
        if func_id in (None, "", 0, "0"):
            programacao.funcionario_responsavel = None
        else:
            func = Funcionario.objects.filter(pk=func_id, ativo=True).first()
            if not func:
                raise ValidationError({"funcionario_responsavel_id": "Funcionário não encontrado ou inativo."})
            programacao.funcionario_responsavel = func

    if "data_inicio_prevista" in payload:
        programacao.data_inicio_prevista = _parse_data_iso(payload.get("data_inicio_prevista"))

    if "data_fim_prevista" in payload:
        programacao.data_fim_prevista = _parse_data_iso(payload.get("data_fim_prevista"))

    # Sugestão automática de data de retorno para terceiros (dias úteis) quando só envio foi informado
    if (
        etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS
        and etapa.prazo_estimado_dias
        and programacao.data_inicio_prevista
        and not programacao.data_fim_prevista
    ):
        programacao.data_fim_prevista = _adicionar_dias_uteis(
            programacao.data_inicio_prevista,
            etapa.prazo_estimado_dias,
        )

    if "fornecedor_terceiro_id" in payload:
        forn_id = payload.get("fornecedor_terceiro_id")
        if forn_id in (None, "", 0, "0"):
            programacao.fornecedor_terceiro = None
        else:
            forn = Fornecedor.objects.filter(pk=forn_id).first()
            if not forn:
                raise ValidationError({"fornecedor_terceiro_id": "Fornecedor não encontrado."})
            programacao.fornecedor_terceiro = forn

    if "observacoes" in payload:
        programacao.observacoes = (payload.get("observacoes") or "").strip()

    if "motivo_bloqueio_ou_pausa" in payload:
        programacao.motivo_bloqueio_ou_pausa = (payload.get("motivo_bloqueio_ou_pausa") or "").strip()[:255]

    if "situacao_execucao" in payload and payload["situacao_execucao"]:
        sit = str(payload["situacao_execucao"]).strip()
        if sit not in dict(SituacaoExecucaoPCP.choices):
            raise ValidationError({"situacao_execucao": "Situação do PCP inválida."})
        programacao.situacao_execucao = sit
    else:
        if programacao.situacao_execucao == SituacaoExecucaoPCP.AGUARDANDO_FILA and (
            programacao.recurso_id or programacao.setor_id
        ):
            if etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
                programacao.situacao_execucao = SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO
            else:
                programacao.situacao_execucao = SituacaoExecucaoPCP.PROGRAMADA

    if user and user.is_authenticated:
        programacao.atualizado_por = user

    programacao.save()
    return programacao


@transaction.atomic
def iniciar_execucao(
    etapa_id: int,
    recurso_id: int | None = None,
    funcionario_id: int | None = None,
    quantidade_meta_execucao: int | None = None,
    tipo_evento: str = TipoEventoApontamento.PRODUCAO,
    observacao: str = "",
    user=None,
) -> tuple[ProgramacaoEtapaPCP, ApontamentoExecucao]:
    etapa = (
        EtapaRotaItem.objects.select_related("rota", "rota__ordem_servico__ordem_cadastros", "processo_catalogo")
        .filter(pk=etapa_id)
        .first()
    )
    if not etapa:
        raise ValidationError({"etapa": "Etapa de processo não encontrada."})
    if etapa.rota.modo_fornecimento != ModoFornecimentoItem.COM_PROCESSOS:
        raise ValidationError({"etapa": "Itens 'Comprado pronto' não possuem execução de fábrica."})
    if etapa.status == StatusEtapaProcesso.DISPENSADA:
        raise ValidationError({"etapa": "Não é possível iniciar uma etapa dispensada."})

    if tipo_evento not in dict(TipoEventoApontamento.choices):
        raise ValidationError({"tipo_evento": "Tipo de apontamento inválido."})

    programacao = _obter_ou_criar_programacao(etapa, user=user)

    if recurso_id:
        recurso = RecursoProdutivo.objects.select_related("setor").filter(pk=recurso_id, ativo=True).first()
        if not recurso:
            raise ValidationError({"recurso_id": "Máquina/recurso não encontrado ou inativo."})
        programacao.recurso = recurso
        programacao.setor = recurso.setor
    else:
        recurso = programacao.recurso

    if not recurso and etapa.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
        recurso = RecursoProdutivo.objects.select_related("setor").filter(
            codigo="fornecedores_externos", ativo=True
        ).first()
        if recurso:
            programacao.recurso = recurso
            programacao.setor = recurso.setor

    if not recurso and etapa.tipo_execucao != TipoExecucaoProcesso.TERCEIROS:
        raise ValidationError(
            {"recurso_id": "Selecione uma máquina ou posto de trabalho antes de iniciar a execução."}
        )

    if recurso and recurso.status_operacional != StatusOperacionalRecurso.DISPONIVEL:
        raise ValidationError(
            {
                "recurso_id": (
                    f"O recurso '{recurso.nome}' está marcado como "
                    f"'{recurso.get_status_operacional_display()}' e não pode receber novo serviço."
                )
            }
        )

    funcionario = None
    if funcionario_id not in (None, "", 0, "0"):
        funcionario = Funcionario.objects.filter(pk=funcionario_id, ativo=True).first()
        if not funcionario:
            raise ValidationError({"funcionario_id": "Funcionário selecionado não encontrado ou inativo."})
        programacao.funcionario_responsavel = funcionario
    else:
        funcionario = programacao.funcionario_responsavel

    meta_exec = _parse_int_opcional(quantidade_meta_execucao, "quantidade_meta_execucao", minimo=1)

    if recurso and not recurso.permite_execucao_simultanea:
        conflito = (
            ApontamentoExecucao.objects.select_related(
                "programacao__etapa_rota__rota__ordem_servico__ordem_cadastros",
                "programacao__etapa_rota",
            )
            .filter(recurso=recurso, fim_em__isnull=True)
            .exclude(programacao=programacao)
            .first()
        )
        if conflito:
            etapa_conf = conflito.programacao.etapa_rota
            os_num = etapa_conf.rota.ordem_servico.numero_os or f"OS #{etapa_conf.rota.ordem_servico_id}"
            raise ValidationError(
                {
                    "recurso_id": (
                        f"A máquina '{recurso.nome}' já está ocupada com a etapa "
                        f"'{etapa_conf.nome}' ({os_num}). Pause ou conclua o serviço atual antes de iniciar outro."
                    )
                }
            )

    agora = timezone.now()
    _encerrar_apontamentos_abertos(programacao, agora=agora)

    # Se meta da execução não foi informada, pré-preenche com saldo restante
    if meta_exec is None:
        qtd_planejada = programacao.quantidade_planejada or max(1, int(etapa.rota.quantidade_referencia or 1))
        ja_produzido = sum(programacao.apontamentos.values_list("quantidade_produzida", flat=True))
        meta_exec = max(1, qtd_planejada - ja_produzido)

    programacao.situacao_execucao = SituacaoExecucaoPCP.EM_EXECUCAO
    programacao.motivo_bloqueio_ou_pausa = ""
    if user and user.is_authenticated:
        programacao.responsavel_operador = user
        programacao.atualizado_por = user
    programacao.save()

    apontamento = ApontamentoExecucao.objects.create(
        programacao=programacao,
        recurso=recurso,
        operador=user if (user and user.is_authenticated) else None,
        funcionario=funcionario,
        quantidade_meta_execucao=meta_exec,
        tipo_evento=tipo_evento,
        inicio_em=agora,
        observacao=(observacao or "").strip(),
    )

    _sincronizar_status_engenharia(etapa, StatusEtapaProcesso.EM_ANDAMENTO)
    return programacao, apontamento


@transaction.atomic
def pausar_execucao(
    etapa_id: int,
    motivo: str = "",
    bloquear: bool = False,
    quantidade_produzida: int | None = None,
    quantidade_refugo: int | None = None,
    user=None,
) -> ProgramacaoEtapaPCP:
    etapa = EtapaRotaItem.objects.select_related("rota").filter(pk=etapa_id).first()
    if not etapa:
        raise ValidationError({"etapa": "Etapa de processo não encontrada."})

    programacao = _obter_ou_criar_programacao(etapa, user=user)
    motivo_limpo = (motivo or "").strip()[:255]
    if bloquear and not motivo_limpo:
        raise ValidationError({"motivo": "Informe o motivo do bloqueio (ex.: falta de material ou desenho)."})

    qtd_prod = _parse_int_opcional(quantidade_produzida, "quantidade_produzida", minimo=0)
    qtd_ref = _parse_int_opcional(quantidade_refugo, "quantidade_refugo", minimo=0)

    _encerrar_apontamentos_abertos(
        programacao,
        observacao=motivo_limpo,
        quantidade_produzida=qtd_prod,
        quantidade_refugo=qtd_ref,
    )

    programacao.situacao_execucao = (
        SituacaoExecucaoPCP.BLOQUEADA if bloquear else SituacaoExecucaoPCP.PAUSADA
    )
    programacao.motivo_bloqueio_ou_pausa = motivo_limpo
    if user and user.is_authenticated:
        programacao.atualizado_por = user
    programacao.save()
    return programacao


@transaction.atomic
def concluir_execucao(
    etapa_id: int,
    observacao: str = "",
    quantidade_produzida: int | None = None,
    quantidade_refugo: int | None = None,
    user=None,
) -> ProgramacaoEtapaPCP:
    etapa = EtapaRotaItem.objects.select_related("rota").filter(pk=etapa_id).first()
    if not etapa:
        raise ValidationError({"etapa": "Etapa de processo não encontrada."})

    programacao = _obter_ou_criar_programacao(etapa, user=user)
    obs_limpa = (observacao or "").strip()
    qtd_prod = _parse_int_opcional(quantidade_produzida, "quantidade_produzida", minimo=0)
    qtd_ref = _parse_int_opcional(quantidade_refugo, "quantidade_refugo", minimo=0)

    tem_aberto = programacao.apontamentos.filter(fim_em__isnull=True).exists()
    if tem_aberto:
        # Se não informaram quantidade_produzida ao concluir um apontamento aberto, assume o saldo restante
        if qtd_prod is None:
            qtd_plan = programacao.quantidade_planejada or max(1, int(etapa.rota.quantidade_referencia or 1))
            ja_prod = sum(
                programacao.apontamentos.filter(fim_em__isnull=False).values_list(
                    "quantidade_produzida", flat=True
                )
            )
            qtd_prod = max(0, qtd_plan - ja_prod)
        _encerrar_apontamentos_abertos(
            programacao,
            observacao=obs_limpa,
            quantidade_produzida=qtd_prod,
            quantidade_refugo=qtd_ref or 0,
        )
    elif (qtd_prod and qtd_prod > 0) or (qtd_ref and qtd_ref > 0):
        # Permite concluir diretamente uma etapa pausada/programada registrando a quantidade produzida
        agora = timezone.now()
        ApontamentoExecucao.objects.create(
            programacao=programacao,
            recurso=programacao.recurso,
            operador=user if (user and user.is_authenticated) else None,
            funcionario=programacao.funcionario_responsavel,
            quantidade_meta_execucao=qtd_prod if (qtd_prod and qtd_prod > 0) else None,
            quantidade_produzida=qtd_prod or 0,
            quantidade_refugo=qtd_ref or 0,
            tipo_evento=TipoEventoApontamento.PRODUCAO,
            inicio_em=agora,
            fim_em=agora,
            duracao_real_min=0,
            observacao=obs_limpa,
        )

    programacao.situacao_execucao = SituacaoExecucaoPCP.CONCLUIDA
    programacao.motivo_bloqueio_ou_pausa = ""
    if obs_limpa:
        programacao.observacoes = (
            f"{programacao.observacoes}\n{obs_limpa}".strip() if programacao.observacoes else obs_limpa
        )
    if user and user.is_authenticated:
        programacao.atualizado_por = user
    programacao.save()

    _sincronizar_status_engenharia(etapa, StatusEtapaProcesso.CONCLUIDA)
    return programacao


@transaction.atomic
def reabrir_execucao(etapa_id: int, user=None) -> ProgramacaoEtapaPCP:
    etapa = EtapaRotaItem.objects.select_related("rota").filter(pk=etapa_id).first()
    if not etapa:
        raise ValidationError({"etapa": "Etapa de processo não encontrada."})

    programacao = _obter_ou_criar_programacao(etapa, user=user)
    programacao.situacao_execucao = (
        SituacaoExecucaoPCP.PROGRAMADA
        if (programacao.recurso_id or programacao.setor_id)
        else SituacaoExecucaoPCP.AGUARDANDO_FILA
    )
    programacao.motivo_bloqueio_ou_pausa = ""
    if user and user.is_authenticated:
        programacao.atualizado_por = user
    programacao.save()

    if etapa.status == StatusEtapaProcesso.CONCLUIDA:
        _sincronizar_status_engenharia(etapa, StatusEtapaProcesso.EM_ANDAMENTO)
    return programacao


@transaction.atomic
def alterar_status_recurso(
    recurso_id: int,
    status_operacional: str,
    observacoes: str | None = None,
    user=None,
) -> RecursoProdutivo:
    recurso = RecursoProdutivo.objects.filter(pk=recurso_id, ativo=True).first()
    if not recurso:
        raise ValidationError({"recurso": "Máquina/recurso não encontrado."})

    if status_operacional not in dict(StatusOperacionalRecurso.choices):
        raise ValidationError({"status_operacional": "Status operacional inválido."})

    if status_operacional != StatusOperacionalRecurso.DISPONIVEL:
        if ApontamentoExecucao.objects.filter(recurso=recurso, fim_em__isnull=True).exists():
            raise ValidationError(
                {
                    "status_operacional": (
                        f"A máquina '{recurso.nome}' possui serviço em execução neste momento. "
                        "Pause ou conclua a execução antes de alterar para manutenção/inativo."
                    )
                }
            )

    recurso.status_operacional = status_operacional
    if observacoes is not None:
        recurso.observacoes = (observacoes or "").strip()
    recurso.save()
    return recurso


@transaction.atomic
def criar_recurso_rapido(payload: dict, user=None) -> RecursoProdutivo:
    setor_id = payload.get("setor_id")
    setor = SetorProdutivo.objects.filter(pk=setor_id, ativo=True).first()
    if not setor:
        raise ValidationError({"setor_id": "Selecione um setor produtivo válido."})

    nome = (payload.get("nome") or "").strip()
    if not nome:
        raise ValidationError({"nome": "Informe o nome da máquina ou posto."})

    tipo_recurso = str(payload.get("tipo_recurso") or TipoRecursoProdutivo.MAQUINA).strip()
    if tipo_recurso not in dict(TipoRecursoProdutivo.choices):
        raise ValidationError({"tipo_recurso": "Tipo de recurso inválido."})

    capacidade_diaria_min = _parse_int_opcional(
        payload.get("capacidade_diaria_min") or 480,
        "capacidade_diaria_min",
        minimo=1,
    )

    recurso = RecursoProdutivo(
        setor=setor,
        nome=nome,
        tipo_recurso=tipo_recurso,
        capacidade_diaria_min=capacidade_diaria_min or 480,
        permite_execucao_simultanea=bool(payload.get("permite_execucao_simultanea", False)),
        observacoes=(payload.get("observacoes") or "").strip(),
    )
    recurso.save()

    proc_ids = payload.get("processos_habilitados_ids") or []
    if proc_ids:
        procs = ProcessoFabricacao.objects.filter(id__in=proc_ids, ativo=True)
        recurso.processos_habilitados.set(procs)
    else:
        recurso.processos_habilitados.set(setor.processos_padrao.filter(ativo=True))

    return recurso


def construir_contexto_pcp(user=None) -> dict:
    """
    Monta o snapshot consolidado do módulo PCP:
    - Setores e máquinas com ocupação ao vivo, carga restante proporcional e segmentos visuais de fila
    - Carteira global de todas as etapas de fabricação de todas as OS com progresso de peças
    - Cadastro de funcionários com indicação de máquinas em que estão atuando agora
    """
    agora = timezone.now()

    setores_qs = (
        SetorProdutivo.objects.filter(ativo=True)
        .prefetch_related("processos_padrao")
        .order_by("ordem", "nome")
    )
    recursos_qs = (
        RecursoProdutivo.objects.filter(ativo=True, setor__ativo=True)
        .select_related("setor")
        .prefetch_related("processos_habilitados")
        .order_by("setor__ordem", "ordem", "nome")
    )
    funcionarios_qs = Funcionario.objects.select_related("setor_padrao").order_by("-ativo", "nome", "id")

    setores_lista = list(setores_qs)
    recursos_lista = list(recursos_qs)
    funcionarios_lista = list(funcionarios_qs)

    setores_por_processo: dict[int, list[int]] = defaultdict(list)
    for setor in setores_lista:
        for proc in setor.processos_padrao.all():
            setores_por_processo[proc.id].append(setor.id)

    recursos_por_processo: dict[int, list[int]] = defaultdict(list)
    for rec in recursos_lista:
        for proc in rec.processos_habilitados.all():
            recursos_por_processo[proc.id].append(rec.id)

    etapas_qs = (
        EtapaRotaItem.objects.filter(rota__modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS)
        .exclude(status=StatusEtapaProcesso.DISPENSADA)
        .select_related(
            "rota",
            "rota__ordem_servico",
            "rota__ordem_servico__ordem_cadastros",
            "rota__ordem_servico__ordem_cadastros__cliente",
            "rota__conjunto",
            "rota__subconjunto",
            "rota__subconjunto__conjunto",
            "rota__item",
            "rota__item__subconjunto",
            "rota__item__subconjunto__conjunto",
            "processo_catalogo",
            "programacao_pcp",
            "programacao_pcp__setor",
            "programacao_pcp__recurso",
            "programacao_pcp__fornecedor_terceiro",
            "programacao_pcp__responsavel_operador",
            "programacao_pcp__funcionario_responsavel",
        )
        .prefetch_related(
            "programacao_pcp__apontamentos",
            "programacao_pcp__apontamentos__operador",
            "programacao_pcp__apontamentos__funcionario",
            "programacao_pcp__apontamentos__recurso",
        )
        .order_by("rota__ordem_servico_id", "rota_id", "ordem", "id")
    )
    etapas_objs = list(etapas_qs)

    etapas_por_rota: dict[int, list[EtapaRotaItem]] = defaultdict(list)
    for et in etapas_objs:
        etapas_por_rota[et.rota_id].append(et)

    prerequisitos_pendentes_por_etapa: dict[int, list[str]] = {}
    for rota_etapas in etapas_por_rota.values():
        rota_etapas.sort(key=lambda e: (e.ordem, e.id))
        pendentes_anteriores: list[str] = []
        for et in rota_etapas:
            prerequisitos_pendentes_por_etapa[et.id] = list(pendentes_anteriores)
            concluida = et.status == StatusEtapaProcesso.CONCLUIDA
            if not concluida and not et.opcional:
                pendentes_anteriores.append(f"#{et.ordem} {et.nome}")

    apontamentos_ativos_por_recurso: dict[int, list[dict]] = defaultdict(list)
    apontamentos_ativos_por_funcionario: dict[int, list[dict]] = defaultdict(list)
    carga_em_execucao_por_recurso: dict[int, int] = defaultdict(int)
    carga_fila_por_recurso: dict[int, int] = defaultdict(int)
    fila_por_recurso: dict[int, list[tuple[int, int, int, int, dict]]] = defaultdict(list)
    pausadas_por_recurso: dict[int, int] = defaultdict(int)

    etapas_serializadas: list[dict] = []
    ordens_servico_map: dict[int, dict] = {}

    total_etapas = 0
    sem_alocacao = 0
    programadas = 0
    em_execucao = 0
    pausadas_ou_bloqueadas = 0
    em_terceiros = 0
    concluidas = 0
    tempo_previsto_total_min = 0
    tempo_previsto_pendente_min = 0
    tempo_realizado_total_min = 0

    for et in etapas_objs:
        total_etapas += 1
        rota = et.rota
        os_obj = rota.ordem_servico
        os_numero = os_obj.numero_os or f"OS #{os_obj.id}"
        os_nome = os_obj.nome_os or ""
        os_cliente = (
            os_obj.ordem_cadastros.cliente.nome
            if (os_obj.ordem_cadastros and os_obj.ordem_cadastros.cliente_id)
            else ""
        )
        if os_obj.id not in ordens_servico_map:
            ordens_servico_map[os_obj.id] = {
                "id": os_obj.id,
                "numero": os_numero,
                "nome": os_nome,
                "cliente": os_cliente,
                "url": reverse("organizador:detalhe_os", args=[os_obj.id]),
            }

        alvo_tipo, alvo_id, alvo_label, alvo_caminho = _descrever_alvo_rota(rota)

        try:
            prog = et.programacao_pcp
        except ProgramacaoEtapaPCP.DoesNotExist:
            prog = None

        qtd_referencia = max(1, int(rota.quantidade_referencia or 1))
        qtd_planejada = (prog.quantidade_planejada if (prog and prog.quantidade_planejada) else qtd_referencia)

        if prog is not None:
            situacao = prog.situacao_execucao
            if et.status == StatusEtapaProcesso.CONCLUIDA and situacao != SituacaoExecucaoPCP.CONCLUIDA:
                situacao = SituacaoExecucaoPCP.CONCLUIDA
            elif et.status != StatusEtapaProcesso.CONCLUIDA and situacao == SituacaoExecucaoPCP.CONCLUIDA:
                if et.tipo_execucao == TipoExecucaoProcesso.TERCEIROS and not prog.recurso_id:
                    situacao = SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO
                elif prog.recurso_id or prog.setor_id:
                    situacao = SituacaoExecucaoPCP.PROGRAMADA
                else:
                    situacao = SituacaoExecucaoPCP.AGUARDANDO_FILA
            situacao_display = dict(SituacaoExecucaoPCP.choices).get(situacao, situacao)
            apontamentos = list(prog.apontamentos.all())
        else:
            if et.status == StatusEtapaProcesso.CONCLUIDA:
                situacao = SituacaoExecucaoPCP.CONCLUIDA
            elif et.tipo_execucao == TipoExecucaoProcesso.TERCEIROS:
                situacao = SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO
            else:
                situacao = SituacaoExecucaoPCP.AGUARDANDO_FILA
            situacao_display = dict(SituacaoExecucaoPCP.choices).get(situacao, situacao)
            apontamentos = []

        # Apontamentos, tempo realizado e quantidades produzidas
        tempo_realizado_min = 0
        qtd_produzida_total = 0
        qtd_refugo_total = 0
        apontamento_ativo_dict = None
        ultimos_apontamentos: list[dict] = []

        for ap in apontamentos:
            qtd_produzida_total += int(ap.quantidade_produzida or 0)
            qtd_refugo_total += int(ap.quantidade_refugo or 0)
            func_nome = ap.funcionario.nome if ap.funcionario_id else ""
            func_cargo = ap.funcionario.cargo if ap.funcionario_id else ""

            if ap.fim_em is None:
                min_decorridos = ap.calcular_duracao_minutos(agora)
                tempo_realizado_min += min_decorridos
                ap_info = {
                    "id": ap.id,
                    "etapa_id": et.id,
                    "os_id": os_obj.id,
                    "os_numero": os_numero,
                    "alvo_label": alvo_label,
                    "etapa_nome": et.nome,
                    "recurso_id": ap.recurso_id,
                    "recurso_nome": ap.recurso.nome if ap.recurso_id else "",
                    "operador_nome": _nome_usuario(ap.operador),
                    "funcionario_id": ap.funcionario_id,
                    "funcionario_nome": func_nome,
                    "funcionario_cargo": func_cargo,
                    "quantidade_meta_execucao": ap.quantidade_meta_execucao,
                    "quantidade_planejada": qtd_planejada,
                    "quantidade_produzida_acumulada": qtd_produzida_total,
                    "tipo_evento": ap.tipo_evento,
                    "tipo_evento_display": ap.get_tipo_evento_display(),
                    "inicio_em": timezone.localtime(ap.inicio_em).isoformat(),
                    "minutos_decorridos": min_decorridos,
                }
                if apontamento_ativo_dict is None:
                    apontamento_ativo_dict = ap_info
                if ap.recurso_id:
                    apontamentos_ativos_por_recurso[ap.recurso_id].append(ap_info)
                if ap.funcionario_id:
                    apontamentos_ativos_por_funcionario[ap.funcionario_id].append(ap_info)
            else:
                dur = int(ap.duracao_real_min or 0)
                tempo_realizado_min += dur

            if len(ultimos_apontamentos) < 6:
                ultimos_apontamentos.append(
                    {
                        "id": ap.id,
                        "recurso_nome": ap.recurso.nome if ap.recurso_id else "",
                        "operador_nome": _nome_usuario(ap.operador),
                        "funcionario_nome": func_nome,
                        "funcionario_cargo": func_cargo,
                        "tipo_evento": ap.tipo_evento,
                        "tipo_evento_display": ap.get_tipo_evento_display(),
                        "quantidade_meta_execucao": ap.quantidade_meta_execucao,
                        "quantidade_produzida": int(ap.quantidade_produzida or 0),
                        "quantidade_refugo": int(ap.quantidade_refugo or 0),
                        "inicio_em": timezone.localtime(ap.inicio_em).strftime("%d/%m %H:%M"),
                        "fim_em": timezone.localtime(ap.fim_em).strftime("%d/%m %H:%M") if ap.fim_em else None,
                        "duracao_min": ap.duracao_real_min if ap.fim_em else ap.calcular_duracao_minutos(agora),
                        "observacao": ap.observacao,
                    }
                )

        qtd_restante = 0 if situacao == SituacaoExecucaoPCP.CONCLUIDA else max(0, qtd_planejada - qtd_produzida_total)
        percentual_qtd = (
            100.0
            if situacao == SituacaoExecucaoPCP.CONCLUIDA
            else min(100.0, round((qtd_produzida_total / qtd_planejada) * 100, 1))
            if qtd_planejada > 0
            else 0.0
        )
        tempo_medio_real_unidade = (
            round(tempo_realizado_min / qtd_produzida_total, 1) if qtd_produzida_total > 0 else None
        )

        tempo_previsto_total = _tempo_previsto_para_quantidade(et, qtd_planejada)
        if situacao == SituacaoExecucaoPCP.CONCLUIDA:
            tempo_previsto_restante = 0
        elif et.base_tempo == BaseTempoProcesso.LOTE:
            tempo_previsto_restante = tempo_previsto_total
        else:
            tempo_previsto_restante = _tempo_previsto_para_quantidade(et, max(1, qtd_restante) if qtd_restante > 0 else 0)

        tempo_previsto_total_min += tempo_previsto_total
        tempo_realizado_total_min += tempo_realizado_min

        if situacao == SituacaoExecucaoPCP.CONCLUIDA:
            concluidas += 1
        else:
            tempo_previsto_pendente_min += tempo_previsto_restante
            if situacao == SituacaoExecucaoPCP.EM_EXECUCAO:
                em_execucao += 1
            elif situacao in (SituacaoExecucaoPCP.PAUSADA, SituacaoExecucaoPCP.BLOQUEADA):
                pausadas_ou_bloqueadas += 1
            elif situacao == SituacaoExecucaoPCP.AGUARDANDO_TERCEIRO:
                em_terceiros += 1
            elif situacao == SituacaoExecucaoPCP.PROGRAMADA:
                programadas += 1
            if not prog or (not prog.recurso_id and not prog.setor_id):
                sem_alocacao += 1

        recurso_id_alocado = prog.recurso_id if prog else None
        if recurso_id_alocado and situacao != SituacaoExecucaoPCP.CONCLUIDA:
            if situacao == SituacaoExecucaoPCP.EM_EXECUCAO:
                carga_em_execucao_por_recurso[recurso_id_alocado] += tempo_previsto_restante
            else:
                carga_fila_por_recurso[recurso_id_alocado] += tempo_previsto_restante

            peso_prio = PRIORIDADE_PESO.get(prog.prioridade, 2)
            segmento_info = {
                "etapa_id": et.id,
                "os_numero": os_numero,
                "alvo_label": alvo_label,
                "etapa_nome": et.nome,
                "situacao": situacao,
                "prioridade": prog.prioridade,
                "minutos": tempo_previsto_restante,
                "quantidade_produzida": qtd_produzida_total,
                "quantidade_planejada": qtd_planejada,
                "funcionario_nome": (
                    apontamento_ativo_dict["funcionario_nome"]
                    if apontamento_ativo_dict and apontamento_ativo_dict["funcionario_nome"]
                    else (prog.funcionario_responsavel.nome if prog.funcionario_responsavel_id else "")
                ),
            }
            fila_por_recurso[recurso_id_alocado].append((prog.ordem_fila, peso_prio, et.ordem, et.id, segmento_info))
            if situacao in (SituacaoExecucaoPCP.PAUSADA, SituacaoExecucaoPCP.BLOQUEADA):
                pausadas_por_recurso[recurso_id_alocado] += 1

        pendentes_ant = prerequisitos_pendentes_por_etapa.get(et.id, [])

        etapas_serializadas.append(
            {
                "etapa_id": et.id,
                "rota_id": rota.id,
                "ordem": et.ordem,
                "nome": et.nome,
                "descricao": et.descricao,
                "processo_catalogo_id": et.processo_catalogo_id,
                "processo_catalogo_nome": et.processo_catalogo.nome if et.processo_catalogo_id else "",
                "processo_catalogo_codigo": et.processo_catalogo.codigo if et.processo_catalogo_id else "",
                "tipo_execucao": et.tipo_execucao,
                "tipo_execucao_display": et.get_tipo_execucao_display(),
                "opcional": et.opcional,
                "status_engenharia": et.status,
                "status_engenharia_display": et.get_status_display(),
                "tempo_estimado_min": et.tempo_estimado_min,
                "prazo_estimado_dias": et.prazo_estimado_dias,
                "base_tempo": et.base_tempo,
                "base_tempo_display": et.get_base_tempo_display(),
                "quantidade_referencia": qtd_referencia,
                "quantidade_planejada": qtd_planejada,
                "quantidade_produzida_total": qtd_produzida_total,
                "quantidade_refugo_total": qtd_refugo_total,
                "quantidade_restante": qtd_restante,
                "percentual_quantidade": percentual_qtd,
                "tempo_medio_real_unidade_min": tempo_medio_real_unidade,
                "tempo_previsto_total_min": tempo_previsto_total,
                "tempo_previsto_restante_min": tempo_previsto_restante,
                "tempo_realizado_min": tempo_realizado_min,
                "os_id": os_obj.id,
                "os_numero": os_numero,
                "os_nome": os_nome,
                "os_cliente": os_cliente,
                "os_url": ordens_servico_map[os_obj.id]["url"],
                "alvo_tipo": alvo_tipo,
                "alvo_id": alvo_id,
                "alvo_label": alvo_label,
                "alvo_caminho": alvo_caminho,
                "etapa_anterior_pendente": bool(pendentes_ant),
                "etapas_anteriores_pendentes": pendentes_ant,
                "setores_sugeridos_ids": setores_por_processo.get(et.processo_catalogo_id, [])
                if et.processo_catalogo_id
                else [],
                "recursos_sugeridos_ids": recursos_por_processo.get(et.processo_catalogo_id, [])
                if et.processo_catalogo_id
                else [],
                "programacao_id": prog.id if prog else None,
                "setor_id": prog.setor_id if prog else None,
                "setor_nome": prog.setor.nome if (prog and prog.setor_id) else "",
                "recurso_id": prog.recurso_id if prog else None,
                "recurso_nome": prog.recurso.nome if (prog and prog.recurso_id) else "",
                "prioridade": prog.prioridade if prog else PrioridadePCP.NORMAL,
                "prioridade_display": prog.get_prioridade_display() if prog else PrioridadePCP.NORMAL.label,
                "ordem_fila": prog.ordem_fila if prog else 100,
                "data_inicio_prevista": (
                    prog.data_inicio_prevista.isoformat() if (prog and prog.data_inicio_prevista) else None
                ),
                "data_fim_prevista": (
                    prog.data_fim_prevista.isoformat() if (prog and prog.data_fim_prevista) else None
                ),
                "situacao_execucao": situacao,
                "situacao_execucao_display": situacao_display,
                "motivo_bloqueio_ou_pausa": prog.motivo_bloqueio_ou_pausa if prog else "",
                "fornecedor_terceiro_id": prog.fornecedor_terceiro_id if prog else None,
                "fornecedor_terceiro_nome": (
                    prog.fornecedor_terceiro.nome if (prog and prog.fornecedor_terceiro_id) else ""
                ),
                "responsavel_operador_nome": _nome_usuario(prog.responsavel_operador) if prog else "",
                "funcionario_responsavel_id": prog.funcionario_responsavel_id if prog else None,
                "funcionario_responsavel_nome": (
                    prog.funcionario_responsavel.nome if (prog and prog.funcionario_responsavel_id) else ""
                ),
                "funcionario_responsavel_cargo": (
                    prog.funcionario_responsavel.cargo if (prog and prog.funcionario_responsavel_id) else ""
                ),
                "observacoes_pcp": prog.observacoes if prog else "",
                "apontamento_ativo": apontamento_ativo_dict,
                "ultimos_apontamentos": ultimos_apontamentos,
            }
        )

    recursos_por_setor: dict[int, list[dict]] = defaultdict(list)
    recursos_em_execucao = 0
    recursos_livres = 0
    recursos_manutencao = 0
    recursos_sobrecarregados = 0

    for rec in recursos_lista:
        ativos = apontamentos_ativos_por_recurso.get(rec.id, [])
        fila_ord = sorted(fila_por_recurso.get(rec.id, []), key=lambda item: (item[0], item[1], item[2], item[3]))
        fila_ids = [item[3] for item in fila_ord]
        segmentos_fila = [item[4] for item in fila_ord]
        # Coloca segmentos em_execucao primeiro na barra visual
        segmentos_fila.sort(key=lambda seg: (0 if seg["situacao"] == "em_execucao" else 1))

        carga_exec_min = carga_em_execucao_por_recurso.get(rec.id, 0)
        carga_fila_min = carga_fila_por_recurso.get(rec.id, 0)
        carga_min = carga_exec_min + carga_fila_min
        cap_semanal = rec.capacidade_diaria_min * 5
        taxa_pct = round((carga_min / cap_semanal) * 100, 1) if cap_semanal > 0 else 0.0
        sobrecarregado = taxa_pct > 100.0

        if rec.status_operacional == StatusOperacionalRecurso.MANUTENCAO:
            status_vivo = "manutencao"
            recursos_manutencao += 1
        elif rec.status_operacional == StatusOperacionalRecurso.INATIVO:
            status_vivo = "inativo"
        elif ativos:
            status_vivo = "em_execucao"
            recursos_em_execucao += 1
        elif pausadas_por_recurso.get(rec.id, 0) > 0:
            status_vivo = "pausada"
            recursos_livres += 1
        else:
            status_vivo = "livre"
            recursos_livres += 1

        if sobrecarregado:
            recursos_sobrecarregados += 1

        recursos_por_setor[rec.setor_id].append(
            {
                "id": rec.id,
                "codigo": rec.codigo,
                "nome": rec.nome,
                "setor_id": rec.setor_id,
                "setor_nome": rec.setor.nome,
                "tipo_recurso": rec.tipo_recurso,
                "tipo_recurso_display": rec.get_tipo_recurso_display(),
                "capacidade_diaria_min": rec.capacidade_diaria_min,
                "capacidade_semanal_min": cap_semanal,
                "permite_execucao_simultanea": rec.permite_execucao_simultanea,
                "status_operacional": rec.status_operacional,
                "status_operacional_display": rec.get_status_operacional_display(),
                "status_vivo": status_vivo,
                "observacoes": rec.observacoes,
                "processos_habilitados_ids": [p.id for p in rec.processos_habilitados.all()],
                "apontamentos_ativos": ativos,
                "fila_count": len(fila_ids),
                "fila_etapas_ids": fila_ids,
                "segmentos_fila": segmentos_fila,
                "carga_em_execucao_min": carga_exec_min,
                "carga_fila_min": carga_fila_min,
                "carga_programada_min": carga_min,
                "taxa_ocupacao_semanal_pct": taxa_pct,
                "sobrecarregado": sobrecarregado,
            }
        )

    setores_serializados = []
    for setor in setores_lista:
        recs = recursos_por_setor.get(setor.id, [])
        carga_exec_setor = sum(r["carga_em_execucao_min"] for r in recs)
        carga_fila_setor = sum(r["carga_fila_min"] for r in recs)
        carga_setor = carga_exec_setor + carga_fila_setor
        cap_semanal_setor = sum(
            r["capacidade_semanal_min"]
            for r in recs
            if r["status_operacional"] == StatusOperacionalRecurso.DISPONIVEL
        )
        setores_serializados.append(
            {
                "id": setor.id,
                "codigo": setor.codigo,
                "nome": setor.nome,
                "cor_badge": setor.cor_badge,
                "ordem": setor.ordem,
                "processos_padrao_ids": [p.id for p in setor.processos_padrao.all()],
                "recursos": recs,
                "total_recursos": len(recs),
                "em_execucao_count": sum(1 for r in recs if r["status_vivo"] == "em_execucao"),
                "livres_count": sum(1 for r in recs if r["status_vivo"] in ("livre", "pausada")),
                "manutencao_count": sum(1 for r in recs if r["status_vivo"] == "manutencao"),
                "carga_em_execucao_min": carga_exec_setor,
                "carga_fila_min": carga_fila_setor,
                "carga_programada_min": carga_setor,
                "capacidade_semanal_min": cap_semanal_setor,
                "taxa_ocupacao_semanal_pct": (
                    round((carga_setor / cap_semanal_setor) * 100, 1) if cap_semanal_setor > 0 else 0.0
                ),
            }
        )

    funcionarios_serializados = []
    for func in funcionarios_lista:
        ativos_func = apontamentos_ativos_por_funcionario.get(func.id, [])
        funcionarios_serializados.append(
            {
                "id": func.id,
                "nome": func.nome,
                "cargo": func.cargo,
                "matricula": func.matricula,
                "setor_padrao_id": func.setor_padrao_id,
                "setor_padrao_nome": func.setor_padrao.nome if func.setor_padrao_id else "",
                "ativo": func.ativo,
                "em_execucao_agora": ativos_func,
            }
        )

    processos_catalogo = list(
        ProcessoFabricacao.objects.filter(ativo=True)
        .order_by("ordem", "nome")
        .values("id", "codigo", "nome", "categoria")
    )
    fornecedores = list(
        Fornecedor.objects.filter(ativo=True).order_by("nome").values("id", "nome")
    )

    return {
        "gerado_em": timezone.localtime(agora).isoformat(),
        "resumo": {
            "total_etapas": total_etapas,
            "sem_alocacao": sem_alocacao,
            "programadas": programadas,
            "em_execucao": em_execucao,
            "pausadas_ou_bloqueadas": pausadas_ou_bloqueadas,
            "em_terceiros": em_terceiros,
            "concluidas": concluidas,
            "tempo_previsto_total_min": tempo_previsto_total_min,
            "tempo_previsto_pendente_min": tempo_previsto_pendente_min,
            "tempo_realizado_total_min": tempo_realizado_total_min,
            "recursos_em_execucao": recursos_em_execucao,
            "recursos_livres": recursos_livres,
            "recursos_manutencao": recursos_manutencao,
            "recursos_sobrecarregados": recursos_sobrecarregados,
            "funcionarios_ativos": sum(1 for f in funcionarios_lista if f.ativo),
        },
        "setores": setores_serializados,
        "etapas": etapas_serializadas,
        "funcionarios": funcionarios_serializados,
        "opcoes": {
            "ordens_servico": sorted(ordens_servico_map.values(), key=lambda o: o["numero"]),
            "processos_catalogo": processos_catalogo,
            "fornecedores": fornecedores,
            "prioridades": [{"value": c[0], "label": c[1]} for c in PrioridadePCP.choices],
            "situacoes": [{"value": c[0], "label": c[1]} for c in SituacaoExecucaoPCP.choices],
            "tipos_recurso": [{"value": c[0], "label": c[1]} for c in TipoRecursoProdutivo.choices],
            "status_operacionais": [{"value": c[0], "label": c[1]} for c in StatusOperacionalRecurso.choices],
            "tipos_evento": [{"value": c[0], "label": c[1]} for c in TipoEventoApontamento.choices],
        },
        "permissoes": {
            "pode_planejar": usuario_pode_planejar_pcp(user),
            "pode_apontar": usuario_pode_apontar_pcp(user),
            "pode_gerenciar_recursos": usuario_pode_gerenciar_recursos_pcp(user),
        },
        "urls": {
            "portal": reverse("portal:home"),
            "organizador": reverse("organizador:lista_os"),
            "admin_pcp": "/admin/pcp/",
            "api_painel": reverse("pcp:api_painel"),
            "api_criar_recurso": reverse("pcp:api_criar_recurso"),
            "api_criar_funcionario": reverse("pcp:api_criar_funcionario"),
        },
    }
