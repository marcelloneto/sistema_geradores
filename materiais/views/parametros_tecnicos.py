"""API JSON para completar parâmetros técnicos pendentes de um material."""

from __future__ import annotations

import json

from django.http import JsonResponse
from django.views import View

from materiais.services.parametros_tecnicos_service import (
    ErroParametroTecnico,
    carregar_parametros_para_edicao,
    salvar_parametros_tecnicos,
    usuario_pode_completar_parametros,
)


class MaterialCompletarParametrosApiView(View):
    http_method_names = ["get", "post"]

    def _verificar_acesso(self, request):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return JsonResponse({"erro": "Autenticação necessária."}, status=401)
        if not usuario_pode_completar_parametros(user):
            return JsonResponse(
                {"erro": "Você não tem permissão para completar parâmetros de materiais."},
                status=403,
            )
        return None

    def get(self, request, pk: int):
        erro_acesso = self._verificar_acesso(request)
        if erro_acesso is not None:
            return erro_acesso

        campos = request.GET.getlist("campos")
        try:
            payload = carregar_parametros_para_edicao(pk, campos)
        except ErroParametroTecnico as exc:
            return JsonResponse(exc.to_payload(), status=exc.status_code)
        return JsonResponse(payload, status=200)

    def post(self, request, pk: int):
        erro_acesso = self._verificar_acesso(request)
        if erro_acesso is not None:
            return erro_acesso

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"erro": "Payload JSON inválido."}, status=400)

        if not isinstance(body, dict):
            return JsonResponse({"erro": "Payload JSON inválido."}, status=400)

        try:
            payload = salvar_parametros_tecnicos(
                pk,
                body.get("valores"),
                body.get("valores_esperados"),
            )
        except ErroParametroTecnico as exc:
            return JsonResponse(exc.to_payload(), status=exc.status_code)
        return JsonResponse(payload, status=200)
