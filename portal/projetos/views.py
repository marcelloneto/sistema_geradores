from django.core.paginator import Paginator
from django.db.models import prefetch_related_objects
from django.http import Http404, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .contexto import (
    SECOES_EM_JANELA,
    maquinas_da_os,
    ordens_consultaveis,
    secoes_disponiveis,
    url_com_consulta,
    url_prontuario,
    url_secao,
)
from .consulta_documentos import contexto_documentos_globais
from .destinos import descrever_destino
from .documentos import listar_acervos
from .integracao import abrir_calculos, abrir_documentos, abrir_ensaios, abrir_fotos, abrir_modelagem, abrir_prontuario
from .layout import preparar_layout


@require_GET
def entrada(request):
    return redirect(url_secao("documentos"))


def _renderizar(request, secao, titulo, ordem=None, **extras):
    preparar_layout(request, secao, ordem)
    return render(request, "portal/projetos/pagina.html", {
        "secao": secao,
        "titulo": titulo,
        "ordem": ordem,
        **extras,
    })


@require_http_methods(["GET", "POST"])
def pagina(request, secao, os_id=None):
    secoes = secoes_disponiveis(request.user)
    if secao not in secoes:
        raise Http404("Seção de projeto indisponível.")

    ordem = get_object_or_404(ordens_consultaveis(), pk=os_id) if os_id is not None else None
    if ordem and secao in SECOES_EM_JANELA:
        request.janela_projeto = request.GET.get("janela") == "1"
    if secao == "modelos-3d" and ordem is not None:
        return abrir_modelagem(request, ordem)
    if request.method == "POST":
        return HttpResponseNotAllowed(["GET"])

    if secao == "calculos" and ordem is not None:
        return abrir_calculos(request, ordem)
    if secao == "fotos":
        return abrir_fotos(request, ordem)
    if secao == "ensaios":
        return abrir_ensaios(request, ordem)

    maquinas = maquinas_da_os(ordem) if ordem and secao in {"visao-geral", "prontuarios"} else []
    if maquinas and secao == "prontuarios":
        resposta = abrir_prontuario(ordem, maquinas)
        if resposta:
            return resposta

    if secao == "documentos" and ordem is None:
        extras = contexto_documentos_globais(request)
    elif secao == "documentos":
        if (resposta := abrir_documentos(request, ordem)):
            return resposta
        termo = request.GET.get("q", "").strip()[:150]
        acervos = Paginator(listar_acervos(termo, ordem), 20).get_page(request.GET.get("page"))
        for acervo in acervos:
            acervo.url_projeto = url_com_consulta("organizador:detalhe_os", args=[acervo.pk], projeto_os=ordem.pk)
        extras = {
            "acervos": acervos,
            "termo": termo,
            "pode_criar_acervo": request.user.has_perm("organizador.add_ordemservico"),
        }
    elif secao == "visao-geral" and ordem is not None:
        prefetch_related_objects(maquinas, "cliente", "usina", "unidade_geradora")
        extras = {
            "maquinas": [
                {"objeto": maquina, "url": url_prontuario(ordem, maquina)} for maquina in maquinas
            ],
            "gerir_os_url": url_com_consulta("operacao:home", os=ordem.numero, editar=1),
            "ferramentas_projeto": [
                {"titulo": secoes[chave], "url": url_secao(chave, ordem.pk, janela=1)}
                for chave in SECOES_EM_JANELA if chave in secoes
            ],
        }
    elif secao == "prontuarios" and maquinas:
        extras = {"maquinas": [
            {"objeto": maquina, "url": url_prontuario(ordem, maquina)} for maquina in maquinas
        ]}
    else:
        extras = descrever_destino(secao, ordem)

    return _renderizar(request, secao, secoes[secao], ordem, **extras)


@require_GET
def listar_ordens(request):
    termo = request.GET.get("q", "").strip()[:150]
    ordens = Paginator(ordens_consultaveis(termo), 20).get_page(request.GET.get("page"))
    return _renderizar(request, "ordens", "Ordens de serviço", ordens=ordens, termo=termo)


@require_GET
def buscar_ordens(request):
    secao = request.GET.get("secao", "documentos")
    if secao in SECOES_EM_JANELA or secao not in secoes_disponiveis(request.user):
        raise Http404("Seção de projeto indisponível.")
    termo = request.GET.get("q", "").strip()[:150]
    ordens = Paginator(ordens_consultaveis(termo), 12).get_page(request.GET.get("page"))
    return JsonResponse({
        "resultados": [
            {"numero": ordem.numero, "nome": ordem.nome, "cliente": ordem.cliente.nome, "url": url_secao(secao, ordem.pk)}
            for ordem in ordens.object_list
        ],
        "proxima_pagina": ordens.next_page_number() if ordens.has_next() else None,
    })
