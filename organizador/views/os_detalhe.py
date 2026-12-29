"""View de detalhe da Ordem de Serviço no Organizador."""

from __future__ import annotations

import json
from urllib.parse import unquote

from django.http import Http404
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from fotos.models import FotoOS
from portal.projetos.contexto import ordem_por_parametro, url_secao
from portal.projetos.layout import preparar_layout

from ..models import (
    DISCIPLINA_CHOICES,
    OrdemServico,
    REVISAO_CHOICES,
    STATUS_DOCUMENTO_CHOICES,
    TIPO_DOCUMENTO_CHOICES,
)
from .os_serializacao import (
    _componentes_sugeridos_para_os,
    _obter_opcoes_responsaveis,
    _serializar_conjuntos_os,
)

MODOS_VISUALIZACAO_VALIDOS = ("hierarquia", "lista")
CAMPOS_ORDENACAO_VALIDOS = ("codigo", "titulo", "responsavel", "data")
DIRECOES_ORDENACAO_VALIDAS = ("asc", "desc")


def _chave_cookie_visualizacao(user) -> str:
    if user and getattr(user, "is_authenticated", False) and getattr(user, "pk", None):
        return f"organizador_vis_u{user.pk}"
    return "organizador_vis_anon"


def _ler_preferencias_visualizacao(request) -> dict[str, str]:
    padrao = {"modo": "hierarquia", "ordenar_por": "codigo", "direcao": "asc"}
    chave = _chave_cookie_visualizacao(getattr(request, "user", None))
    bruto = request.COOKIES.get(chave)
    if not bruto:
        return padrao
    try:
        dados = json.loads(unquote(bruto))
    except (TypeError, ValueError):
        return padrao
    if not isinstance(dados, dict):
        return padrao
    modo = dados.get("modo") if dados.get("modo") in MODOS_VISUALIZACAO_VALIDOS else padrao["modo"]
    ordenar_por = (
        dados.get("ordenar_por")
        if dados.get("ordenar_por") in CAMPOS_ORDENACAO_VALIDOS
        else padrao["ordenar_por"]
    )
    direcao = (
        dados.get("direcao")
        if dados.get("direcao") in DIRECOES_ORDENACAO_VALIDAS
        else padrao["direcao"]
    )
    return {"modo": modo, "ordenar_por": ordenar_por, "direcao": direcao}


def detalhe_os_view(request, os_id):
    os_obj = get_object_or_404(
        OrdemServico.objects.select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina"),
        id=os_id,
    )
    ordem_contexto = ordem_por_parametro(request)
    if ordem_contexto:
        if os_obj.ordem_cadastros_id != ordem_contexto.pk:
            raise Http404("O acervo não pertence à OS informada.")
        preparar_layout(request, "documentos", ordem_contexto)

    navegacao = getattr(request, "navegacao_projeto", None)
    conjuntos_data = _serializar_conjuntos_os(os_obj, projeto_os_id=os_obj.ordem_cadastros_id if navegacao else None)

    usuario_atual_nome = ""
    if request.user.is_authenticated:
        usuario_atual_nome = request.user.get_full_name().strip() or request.user.username

    oc = os_obj.ordem_cadastros
    if navegacao and oc:
        fotos_url = url_secao("fotos", oc.pk)
    else:
        fotos_url = reverse("fotos:galeria_os", args=[oc.pk]) if oc else ""
    total_fotos = (
        FotoOS.objects.filter(servico__ordem_servico_id=oc.pk).count()
        if oc
        else 0
    )
    initial_data = {
        "os": {
            "id": os_obj.id,
            "numero_os": os_obj.numero_os,
            "numero_doc": os_obj.numero_doc,
            "nome_os": os_obj.nome_os,
            "titulo_documentos": os_obj.titulo_documentos,
            "descricao": os_obj.descricao or os_obj.nome_os or "",
            "cliente": (
                oc.cliente.nome
                if (oc and oc.cliente)
                else ""
            ),
            "usina_pasta": os_obj.nome_usina_pasta,
            "caminho_projetos": os_obj.caminho_projetos,
            "usinas": [u.nome for u in oc.usinas_escopo] if oc else [],
            "maquinas": [m.numero_serie for m in oc.maquinas_escopo] if oc else [],
            "tipos_servico": oc.tipos_servico_labels if oc else [],
            "componentes": oc.componentes_labels if oc else [],
            "criado_por": os_obj.criado_por or "",
            "modelo_codigo": os_obj.modelo_codigo,
            "modelo_codigo_display": os_obj.get_modelo_codigo_display(),
            "fotos_url": fotos_url,
            "total_fotos": total_fotos,
        },
        "conjuntos": conjuntos_data,
        "opcoes": {
            "status": [st for st, _ in STATUS_DOCUMENTO_CHOICES],
            "tipos_documento": [
                {"codigo": cod, "nome": nome} for cod, nome in TIPO_DOCUMENTO_CHOICES
            ],
            "disciplinas": [
                {"value": cod, "label": nome} for cod, nome in DISCIPLINA_CHOICES
            ],
            "revisoes": [rev for rev, _ in REVISAO_CHOICES],
            "responsaveis": _obter_opcoes_responsaveis(os_obj),
            "componentes_sugeridos": _componentes_sugeridos_para_os(os_obj),
        },
        "usuario_atual_id": request.user.pk if request.user.is_authenticated else None,
        "usuario_atual_nome": usuario_atual_nome,
        "cookie_visualizacao_nome": _chave_cookie_visualizacao(request.user),
        "preferencias_visualizacao": _ler_preferencias_visualizacao(request),
        "filtros_iniciais": {
            "q": request.GET.get("q", "").strip(),
            "conjuntos": request.GET.getlist("conjunto"),
            "tipos": request.GET.getlist("tipo_doc"),
            "responsaveis": request.GET.getlist("responsavel"),
            "etapas": request.GET.getlist("etapa"),
            "data_entrega": request.GET.get("data_entrega", "").strip(),
        },
        "urls": {
            "lista_os": reverse("organizador:lista_os"),
            "portal_home": reverse("portal:home"),
            "novo_conjunto": reverse("organizador:cadastrar_conjunto", args=[os_obj.id]),
            "novo_subconjunto": reverse("organizador:cadastrar_subconjunto_os", args=[os_obj.id]),
            "novo_item": reverse("organizador:cadastrar_item_os", args=[os_obj.id]),
            "novo_documento": reverse("organizador:cadastrar_documento_os", args=[os_obj.id]),
            "editar_os": reverse("organizador:editar_os", args=[os_obj.id]),
            "exportar_excel": reverse("organizador:exportar_relatorio_excel", args=[os_obj.id]),
            "importar_excel": reverse("organizador:importar_excel", args=[os_obj.id]),
            "exportar_pdf": reverse("organizador:exportar_relatorio_pdf", args=[os_obj.id]),
            "upload_lote": reverse("organizador:upload_lote", args=[os_obj.id]),
            "baixar_lote_zip": reverse("organizador:baixar_lote_zip", args=[os_obj.id]),
            "atualizar_lote": reverse("organizador:atualizar_documentos_lote", args=[os_obj.id]),
        },
        "csrf_token": get_token(request),
    }

    if navegacao:
        initial_data["urls"]["lista_os"] = navegacao["url_todos"]
        initial_data["urls"]["editar_os"] = reverse(
            "organizador:editar_os", args=[os_obj.pk], query={"projeto_os": oc.pk},
        )

    return render(request, "organizador/detalhe_os.html", {"os": os_obj, "initial_data": initial_data})
