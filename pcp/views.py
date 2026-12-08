"""Views HTML e API JSON do módulo PCP."""

from __future__ import annotations

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from pcp.services import (
    alocar_ou_atualizar_programacao,
    alterar_status_recurso,
    atualizar_funcionario,
    concluir_execucao,
    construir_contexto_pcp,
    criar_funcionario,
    criar_recurso_rapido,
    iniciar_execucao,
    pausar_execucao,
    reabrir_execucao,
    usuario_pode_apontar_pcp,
    usuario_pode_gerenciar_recursos_pcp,
    usuario_pode_planejar_pcp,
)


def _ler_json_body(request) -> dict:
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def _erro_validacao(exc: ValidationError) -> JsonResponse:
    if hasattr(exc, "message_dict"):
        mensagens = []
        for msgs in exc.message_dict.values():
            mensagens.extend(msgs)
        erro_texto = " ".join(mensagens) or "Dados inválidos."
        return JsonResponse(
            {"success": False, "error": erro_texto, "errors": exc.message_dict},
            status=400,
        )
    return JsonResponse({"success": False, "error": " ".join(exc.messages) or str(exc)}, status=400)


@require_GET
def painel_pcp(request):
    initial_data = construir_contexto_pcp(user=request.user)
    return render(request, "pcp/painel.html", {"initial_data": initial_data})


@require_GET
def api_painel_pcp(request):
    dados = construir_contexto_pcp(user=request.user)
    return JsonResponse({"success": True, "dados": dados})


@require_POST
def api_programar_etapa(request, etapa_id: int):
    if not usuario_pode_planejar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para programar ou alocar etapas no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        alocar_ou_atualizar_programacao(etapa_id=etapa_id, payload=payload, user=request.user)
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_iniciar_execucao(request, etapa_id: int):
    if not usuario_pode_apontar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para iniciar apontamentos no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        iniciar_execucao(
            etapa_id=etapa_id,
            recurso_id=payload.get("recurso_id") or None,
            funcionario_id=payload.get("funcionario_id") or None,
            quantidade_meta_execucao=payload.get("quantidade_meta_execucao"),
            tipo_evento=payload.get("tipo_evento") or "producao",
            observacao=payload.get("observacao") or "",
            user=request.user,
        )
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_pausar_execucao(request, etapa_id: int):
    if not usuario_pode_apontar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para pausar ou bloquear etapas no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        pausar_execucao(
            etapa_id=etapa_id,
            motivo=payload.get("motivo") or "",
            bloquear=bool(payload.get("bloquear", False)),
            quantidade_produzida=payload.get("quantidade_produzida"),
            quantidade_refugo=payload.get("quantidade_refugo"),
            user=request.user,
        )
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_concluir_execucao(request, etapa_id: int):
    if not usuario_pode_apontar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para concluir etapas no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        concluir_execucao(
            etapa_id=etapa_id,
            observacao=payload.get("observacao") or "",
            quantidade_produzida=payload.get("quantidade_produzida"),
            quantidade_refugo=payload.get("quantidade_refugo"),
            user=request.user,
        )
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_reabrir_execucao(request, etapa_id: int):
    if not usuario_pode_planejar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para reabrir etapas no PCP."},
            status=403,
        )
    try:
        reabrir_execucao(etapa_id=etapa_id, user=request.user)
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_alterar_status_recurso(request, recurso_id: int):
    if not usuario_pode_gerenciar_recursos_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para alterar o status operacional de máquinas."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        alterar_status_recurso(
            recurso_id=recurso_id,
            status_operacional=payload.get("status_operacional") or "",
            observacoes=payload.get("observacoes"),
            user=request.user,
        )
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse({"success": True, "dados": construir_contexto_pcp(user=request.user)})


@require_POST
def api_criar_recurso(request):
    if not usuario_pode_gerenciar_recursos_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para cadastrar máquinas ou recursos."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        recurso = criar_recurso_rapido(payload=payload, user=request.user)
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse(
        {
            "success": True,
            "recurso_id": recurso.id,
            "dados": construir_contexto_pcp(user=request.user),
        }
    )


@require_POST
def api_criar_funcionario(request):
    if not usuario_pode_planejar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para cadastrar funcionários no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        func = criar_funcionario(payload=payload, user=request.user)
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse(
        {
            "success": True,
            "funcionario_id": func.id,
            "dados": construir_contexto_pcp(user=request.user),
        }
    )


@require_POST
def api_atualizar_funcionario(request, funcionario_id: int):
    if not usuario_pode_planejar_pcp(request.user):
        return JsonResponse(
            {"success": False, "error": "Você não tem permissão para editar funcionários no PCP."},
            status=403,
        )
    payload = _ler_json_body(request)
    try:
        func = atualizar_funcionario(funcionario_id=funcionario_id, payload=payload, user=request.user)
    except ValidationError as exc:
        return _erro_validacao(exc)
    return JsonResponse(
        {
            "success": True,
            "funcionario_id": func.id,
            "dados": construir_contexto_pcp(user=request.user),
        }
    )
