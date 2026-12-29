from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import EmptyPage, Paginator
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods

from cadastros.models import OrdemServico
from fotos.models import ServicoFotosOS
from fotos.services.galeria_service import (
    listar_ordens,
    obter_queryset_fotos,
    obter_servico,
    serializar_foto,
    serializar_galeria_os,
    serializar_os,
)
from fotos.services.permissoes_service import usuario_pode
from fotos.services.storage_service import (
    apagar_pasta_servico_com_backup,
    criar_servico,
    renomear_pasta_servico,
)
from fotos.views.utils import ler_json, mensagens_validacao
from portal.projetos.contexto import url_secao


def _erro(mensagem: str, status: int = 400):
    return JsonResponse({"erro": mensagem}, status=status)


def _serializar_servico(servico):
    return {
        "id": servico.pk,
        "nome": servico.nome,
        "nome_pasta": servico.nome_pasta,
        "descricao": servico.descricao,
        "total_fotos": servico.fotos.count(),
    }


@login_required
@require_GET
def api_os(request):
    termo = request.GET.get("q", "").strip()
    apenas_com_fotos = request.GET.get("com_fotos", "").lower() in {"1", "true", "sim"}
    try:
        pagina = max(1, int(request.GET.get("page", "1") or 1))
        tamanho = min(100, max(1, int(request.GET.get("page_size", "20") or 20)))
    except (TypeError, ValueError):
        return _erro("Página ou tamanho de página inválido.")
    paginador = Paginator(listar_ordens(termo, apenas_com_fotos), tamanho)
    try:
        page = paginador.page(pagina)
    except EmptyPage:
        page = paginador.page(paginador.num_pages or 1)
    resultados = [serializar_os(ordem) for ordem in page.object_list]
    if request.GET.get("contexto") == "projetos":
        for resultado in resultados:
            resultado["url_galeria"] = url_secao("fotos", resultado["id"])
    return JsonResponse(
        {
            "results": resultados,
            "count": paginador.count,
            "page": page.number,
            "page_size": tamanho,
            "pages": paginador.num_pages,
            "has_next": page.has_next(),
            "has_previous": page.has_previous(),
        }
    )


@login_required
@require_GET
def api_galeria_os(request, os_id: int):
    ordem = get_object_or_404(OrdemServico.objects.select_related("cliente"), pk=os_id)
    return JsonResponse(serializar_galeria_os(ordem, usuario=request.user))


@login_required
@require_http_methods(["POST", "PATCH", "DELETE"])
def api_servico(request, os_id: int | None = None, servico_id: int | None = None):
    if request.method == "POST":
        if not usuario_pode(request.user, "criar_servico"):
            return _erro("Você não tem permissão para criar serviços.", 403)
        if os_id is None:
            return _erro("Informe uma OS válida.", 404)
        ordem = get_object_or_404(OrdemServico, pk=os_id)
        try:
            dados = ler_json(request)
            servico = criar_servico(ordem, dados.get("nome"), dados.get("descricao", ""), request.user)
        except ValidationError as exc:
            return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)
        except IntegrityError:
            return _erro("Já existe um serviço com esse nome nesta OS.", 409)
        return JsonResponse({"servico": _serializar_servico(servico)}, status=201)

    if servico_id is None:
        return _erro("Informe um serviço válido.", 404)
    servico = get_object_or_404(ServicoFotosOS.objects.select_related("ordem_servico"), pk=servico_id)
    if request.method == "PATCH":
        if not usuario_pode(request.user, "editar_servico"):
            return _erro("Você não tem permissão para editar serviços.", 403)
        try:
            dados = ler_json(request)
            nome_novo = str(dados.get("nome", servico.nome)).strip()
            if nome_novo != servico.nome:
                with transaction.atomic():
                    renomear_pasta_servico(servico, nome_novo)
            if "descricao" in dados:
                servico.descricao = str(dados.get("descricao") or "").strip()
                servico.save(update_fields=["descricao", "atualizado_em"])
        except ValidationError as exc:
            return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)
        except IntegrityError:
            return _erro("Já existe um serviço com esse nome nesta OS.", 409)
        return JsonResponse({"servico": _serializar_servico(servico)})

    if not usuario_pode(request.user, "excluir_servico"):
        return _erro("Você não tem permissão para excluir serviços.", 403)
    try:
        with transaction.atomic():
            apagar_pasta_servico_com_backup(servico)
            servico.delete()
    except (OSError, ValidationError) as exc:
        mensagem = " ".join(mensagens_validacao(exc)) if isinstance(exc, ValidationError) else str(exc)
        return _erro(mensagem or "Não foi possível excluir o serviço.", 400)
    return JsonResponse({"ok": True})


@login_required
@require_GET
def api_servico_fotos(request, servico_id: int):
    servico = get_object_or_404(ServicoFotosOS.objects.select_related("ordem_servico"), pk=servico_id)
    filtros = {
        chave: request.GET.get(chave, "")
        for chave in ("etapa", "fotografo", "data_inicio", "data_fim", "apenas_destaque", "busca", "ordem")
    }
    try:
        pagina = max(1, int(request.GET.get("page", "1") or 1))
        tamanho = min(200, max(1, int(request.GET.get("page_size", "60") or 60)))
        queryset = obter_queryset_fotos(servico, filtros)
        paginador = Paginator(queryset, tamanho)
        page = paginador.get_page(pagina)
    except (TypeError, ValueError):
        return _erro("Página ou tamanho de página inválido.")
    except ValidationError as exc:
        return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)
    return JsonResponse(
        {
            "results": [serializar_foto(foto) for foto in page.object_list],
            "count": paginador.count,
            "page": page.number,
            "page_size": tamanho,
            "pages": paginador.num_pages,
            "has_next": page.has_next(),
            "has_previous": page.has_previous(),
        }
    )