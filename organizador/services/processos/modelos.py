"""
Criação e aplicação de modelos reutilizáveis de rota e cadastro de novos
processos no catálogo global.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from organizador.models import (
    BaseTempoProcesso,
    CategoriaProcesso,
    EtapaModeloRota,
    EtapaRotaItem,
    ModeloRotaProcesso,
    ModoFornecimentoItem,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    TipoAplicacaoModeloRota,
    TipoExecucaoProcesso,
    _slugificar_codigo_processo,
)

from .comum import (
    ALVOS_VALIDOS,
    _parse_bool,
    _parse_int_positivo,
    obter_ou_criar_rota_entidade,
    usuario_pode_gerenciar_catalogo,
)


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
