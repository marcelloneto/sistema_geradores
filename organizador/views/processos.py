"""
Endpoints JSON para gerenciamento de Processos de Fabricação vinculados às
entidades da estrutura do projeto (`Conjunto`/Componente, `Subconjunto` ou `Item`).
"""

from __future__ import annotations

import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse

from ..services.processos_service import (
    adicionar_etapa_rota_entidade,
    aplicar_modelo_rota_a_entidade,
    atualizar_configuracao_rota_entidade,
    atualizar_etapa_rota_entidade,
    criar_modelo_rota,
    criar_processo_catalogo,
    obter_contexto_processos_entidade,
    remover_etapa_rota_entidade,
    reordenar_etapas_rota_entidade,
    resolver_entidade_alvo,
    serializar_modelo_rota,
    serializar_processo_catalogo,
)


def _erro_validacao_texto(exc: ValidationError) -> str:
    if hasattr(exc, "message_dict") and exc.message_dict:
        partes = []
        for msgs in exc.message_dict.values():
            partes.extend(str(m) for m in msgs)
        return " ".join(partes)
    if getattr(exc, "messages", None):
        return " ".join(str(m) for m in exc.messages)
    return str(exc)


def _ler_json(request) -> dict:
    try:
        raw = request.body.decode("utf-8") if request.body else "{}"
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            raise ValueError("Payload JSON deve ser um objeto.")
        return data
    except Exception:
        raise ValidationError("Payload JSON inválido.")


def _exigir_autenticado(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return JsonResponse(
            {"success": False, "error": "Autenticação necessária."},
            status=401,
        )
    return None


def obter_processos_entidade_view(request, alvo_tipo, alvo_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "GET":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    return JsonResponse(
        {
            "success": True,
            "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
        }
    )


def salvar_config_rota_entidade_view(request, alvo_tipo, alvo_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        payload = _ler_json(request)
        atualizar_configuracao_rota_entidade(tipo, obj, payload, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "mensagem": "Configuração da rota de processos salva com sucesso.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            }
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def criar_etapa_rota_entidade_view(request, alvo_tipo, alvo_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        payload = _ler_json(request)
        etapa = adicionar_etapa_rota_entidade(tipo, obj, payload, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "etapa_id": etapa.id,
                "mensagem": f"Etapa '{etapa.nome}' adicionada à rota.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            },
            status=201,
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def atualizar_etapa_rota_entidade_view(request, alvo_tipo, alvo_id, etapa_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        payload = _ler_json(request)
        etapa = atualizar_etapa_rota_entidade(tipo, obj, etapa_id, payload, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "etapa_id": etapa.id,
                "mensagem": f"Etapa '{etapa.nome}' atualizada.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            }
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def remover_etapa_rota_entidade_view(request, alvo_tipo, alvo_id, etapa_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        remover_etapa_rota_entidade(tipo, obj, etapa_id, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "mensagem": "Etapa removida da rota.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            }
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def reordenar_etapas_rota_entidade_view(request, alvo_tipo, alvo_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        payload = _ler_json(request)
        reordenar_etapas_rota_entidade(tipo, obj, payload.get("etapa_ids") or [], user=request.user)
        return JsonResponse(
            {
                "success": True,
                "mensagem": "Ordem das etapas atualizada.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            }
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def aplicar_modelo_rota_entidade_view(request, alvo_tipo, alvo_id):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    tipo, obj, _ = resolver_entidade_alvo(alvo_tipo, alvo_id)
    try:
        payload = _ler_json(request)
        modelo_id = payload.get("modelo_id")
        if modelo_id in (None, ""):
            raise ValidationError("Selecione um modelo de rota para aplicar.")
        substituir = bool(payload.get("substituir", True))
        rota = aplicar_modelo_rota_a_entidade(
            alvo_tipo=tipo,
            alvo_obj=obj,
            modelo_id=int(modelo_id),
            substituir=substituir,
            user=request.user,
        )
        return JsonResponse(
            {
                "success": True,
                "mensagem": f"Modelo '{rota.modelo_origem_nome}' aplicado como cópia independente.",
                "data": obter_contexto_processos_entidade(tipo, obj, user=request.user),
            }
        )
    except (TypeError, ValueError):
        return JsonResponse({"success": False, "error": "Identificador de modelo inválido."}, status=400)
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


# Wrappers de compatibilidade para URLs diretas de item
def obter_processos_item_view(request, item_id):
    return obter_processos_entidade_view(request, "item", item_id)


def salvar_config_rota_item_view(request, item_id):
    return salvar_config_rota_entidade_view(request, "item", item_id)


def criar_etapa_rota_view(request, item_id):
    return criar_etapa_rota_entidade_view(request, "item", item_id)


def atualizar_etapa_rota_view(request, item_id, etapa_id):
    return atualizar_etapa_rota_entidade_view(request, "item", item_id, etapa_id)


def remover_etapa_rota_view(request, item_id, etapa_id):
    return remover_etapa_rota_entidade_view(request, "item", item_id, etapa_id)


def reordenar_etapas_rota_view(request, item_id):
    return reordenar_etapas_rota_entidade_view(request, "item", item_id)


def aplicar_modelo_rota_view(request, item_id):
    return aplicar_modelo_rota_entidade_view(request, "item", item_id)


def criar_modelo_rota_view(request):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    try:
        payload = _ler_json(request)
        modelo = criar_modelo_rota(payload, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "mensagem": f"Modelo reutilizável '{modelo.nome}' criado com sucesso.",
                "modelo": serializar_modelo_rota(modelo),
            },
            status=201,
        )
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)


def criar_processo_catalogo_view(request):
    bloqueio = _exigir_autenticado(request)
    if bloqueio is not None:
        return bloqueio
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    try:
        payload = _ler_json(request)
        proc = criar_processo_catalogo(payload, user=request.user)
        return JsonResponse(
            {
                "success": True,
                "mensagem": f"Processo '{proc.nome}' cadastrado no catálogo.",
                "processo": serializar_processo_catalogo(proc),
            },
            status=201,
        )
    except PermissionDenied as exc:
        return JsonResponse({"success": False, "error": str(exc)}, status=403)
    except ValidationError as exc:
        return JsonResponse({"success": False, "error": _erro_validacao_texto(exc)}, status=400)
