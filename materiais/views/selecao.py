"""Endpoint GET de seleção de materiais por contexto enumerado, categoria, busca e medidas."""

from __future__ import annotations

from django.http import JsonResponse
from django.views import View

from materiais.services.selecao_service import (
    ErroConsultaSelecao,
    PAGE_SIZE_PADRAO,
    consultar_materiais_selecao,
    obter_spec_contexto,
)


class MaterialSelecaoApiView(View):
    http_method_names = ["get"]

    def get(self, request):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return JsonResponse({"erro": "Autenticação necessária."}, status=401)

        contexto = (request.GET.get("contexto") or "").strip()
        spec = obter_spec_contexto(contexto)
        if spec is None:
            return JsonResponse(
                {
                    "erro": "Contexto de seleção inválido ou não informado.",
                    "erros_campos": {"contexto": "Informe um contexto válido."},
                },
                status=400,
            )

        q = request.GET.get("q") or ""
        categoria = request.GET.get("categoria") or ""
        adesivado = request.GET.get("adesivado") or ""
        tipo_fita_isolante = request.GET.get("tipo_fita_isolante") or ""
        aplicacao = request.GET.get("aplicacao") or ""
        processo = request.GET.get("processo") or ""
        familia_id = request.GET.get("familia_id") or ""
        modo = request.GET.get("modo") or "sugestoes"
        atual_id = request.GET.get("atual_id") or ""

        try:
            page = int(request.GET.get("page") or 1)
        except (TypeError, ValueError):
            return JsonResponse(
                {"erro": "Página inválida.", "erros_campos": {"page": "Informe um número inteiro positivo."}},
                status=400,
            )

        try:
            page_size = int(request.GET.get("page_size") or PAGE_SIZE_PADRAO)
        except (TypeError, ValueError):
            return JsonResponse(
                {"erro": "Tamanho de página inválido.", "erros_campos": {"page_size": "Informe um número inteiro positivo."}},
                status=400,
            )

        criterios_medidas_raw: dict[str, tuple[str, str]] = {}
        for mspec in spec.medidas:
            val_raw = request.GET.get(mspec.campo)
            if val_raw is not None and str(val_raw).strip() != "":
                op_raw = request.GET.get(f"{mspec.campo}_op") or "igual"
                criterios_medidas_raw[mspec.campo] = (op_raw, val_raw)

        try:
            payload = consultar_materiais_selecao(
                contexto=contexto,
                q=q,
                categoria=categoria,
                adesivado=adesivado,
                tipo_fita_isolante=tipo_fita_isolante,
                aplicacao=aplicacao,
                processo=processo,
                familia_id=familia_id,
                criterios_medidas_raw=criterios_medidas_raw,
                modo=modo,
                atual_id=atual_id,
                page=page,
                page_size=page_size,
            )
        except ErroConsultaSelecao as exc:
            return JsonResponse(
                {"erro": exc.mensagem, "erros_campos": exc.erros_campos},
                status=400,
            )

        return JsonResponse(payload, status=200)
