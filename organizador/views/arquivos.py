from ..models import ArquivoAdicionalDocumento, CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS

from ..forms import DocumentoArquivosForm

from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from django.http import FileResponse, Http404, HttpResponse, JsonResponse

from ..models import DocumentoItem, EXTENSOES_EDITAVEIS_PERMITIDAS, HistoricoDocumento, REVISOES_VALIDAS, extrair_revisao_nome_arquivo

from django.http import Http404, JsonResponse

from django.http import JsonResponse

from pathlib import Path

from django.shortcuts import get_object_or_404, redirect, render

import json

import os

from ..sync_fs import podar_pastas_vazias

from urllib.parse import quote

from django.urls import reverse

import socket

from .bom import _obter_caminho_cad_documento

from .documentos import _sincronizar_pasta_documento

from .os import _eh_requisicao_json, _serializar_conjuntos_os


def _eh_requisicao_local(request) -> bool:
    remote_ip = (request.META.get("REMOTE_ADDR") or "").strip()
    if remote_ip in ("127.0.0.1", "::1", "localhost"):
        return True
    try:
        ips_locais = set(socket.gethostbyname_ex(socket.gethostname())[2])
        if remote_ip in ips_locais:
            return True
    except OSError:
        pass
    return False


def _construir_url_sgcad(caminho: str) -> str:
    if not caminho:
        return ""
    return f"sgcad://open?path={quote(caminho, safe='')}"


def abrir_arquivo_cad(request, pk, tipo):
    """
    Retorna a URL do protocolo local `sgcad://open?path=...` para que o navegador
    dispare a abertura do SolidWorks diretamente na sessão interativa da máquina do usuário
    (nunca em segundo plano no servidor).
    """
    doc = get_object_or_404(DocumentoItem, pk=pk)
    caminho, rotulo = _obter_caminho_cad_documento(doc, tipo)
    if not caminho:
        return JsonResponse(
            {"success": False, "error": f"Nenhum caminho cadastrado para {rotulo}."},
            status=404,
        )

    return JsonResponse(
        {
            "success": True,
            "modo": "protocolo",
            "protocolo_url": _construir_url_sgcad(caminho),
            "atalho_url": reverse("organizador:baixar_atalho_cad", args=[doc.id, tipo]),
            "instalador_url": reverse("organizador:baixar_instalador_solidworks"),
            "caminho": caminho,
            "mensagem": f"Abrindo {rotulo} ({os.path.basename(caminho)}) via protocolo local SolidWorks...",
        }
    )


def baixar_instalador_solidworks(request):
    """Fornece o script .bat de instalação única do protocolo sgcad:// na máquina do usuário."""
    script_path = os.path.join(
        os.path.dirname(__file__), "scripts", "instalar_abridor_solidworks.bat"
    )
    if not os.path.isfile(script_path):
        raise Http404("Instalador não encontrado.")
    return FileResponse(
        open(script_path, "rb"),
        as_attachment=True,
        filename="instalar_abridor_solidworks.bat",
    )


def _pasta_inicial_cad(doc: DocumentoItem, caminho_atual: str = "") -> str:
    """Sugere a melhor pasta inicial para abrir no Explorer (pasta atual -> pasta do cliente -> Engenharia -> Projetos)."""
    if caminho_atual:
        pasta_atual = os.path.dirname(caminho_atual) if os.path.splitext(caminho_atual)[1] else caminho_atual
        if pasta_atual and os.path.isdir(pasta_atual):
            return pasta_atual

    os_obj = doc.item.subconjunto.conjunto.os
    cliente_nome = os_obj.nome_cliente_pasta
    candidatos = [
        os.path.join(r"K:\Engenharia\CLIENTES", cliente_nome, "ARQUIVOS SW"),
        os.path.join(r"K:\Engenharia\CLIENTES", cliente_nome),
        r"K:\Engenharia\CLIENTES",
        r"K:\Engenharia",
        doc.caminho_pasta,
        os_obj.caminho_projetos,
    ]
    for c in candidatos:
        if c and os.path.isdir(c):
            return c
    return os.path.expanduser("~")


def selecionar_arquivo_cad(request, pk, tipo):
    """
    Retorna a pasta inicial sugerida para o navegador de pastas diretamente no browser
    (instantâneo, sem abrir diálogos bloqueantes no servidor).
    """
    doc = get_object_or_404(DocumentoItem, pk=pk)
    if tipo not in ("modelo_3d", "detalhamento_2d"):
        return JsonResponse({"success": False, "error": "Tipo inválido."}, status=400)

    caminho_atual = ""
    if request.method == "POST":
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
            caminho_atual = (body.get("caminho_atual") or "").strip().strip('"').strip("'")
        except Exception:
            pass
    if not caminho_atual:
        caminho_atual = (doc.caminho_modelo_3d if tipo == "modelo_3d" else doc.caminho_detalhamento_2d) or ""

    pasta_inicial = _pasta_inicial_cad(doc, caminho_atual)
    return JsonResponse(
        {
            "success": True,
            "modo": "browser",
            "pasta_inicial": pasta_inicial,
            "explorar_url": reverse("organizador:explorar_pasta_cad"),
        }
    )


def explorar_pasta_cad(request):
    """Lista subpastas e arquivos CAD no servidor para seleção de caminho em estações remotas na rede."""
    pasta_req = (request.GET.get("dir") or "").strip().strip('"').strip("'")
    tipo = (request.GET.get("tipo") or "modelo_3d").strip()

    raizes_permitidas = [r"K:\Engenharia", r"K:\Producao"]
    raizes_existentes = [r for r in raizes_permitidas if os.path.isdir(r)]

    if not pasta_req:
        pasta_req = raizes_existentes[0] if raizes_existentes else os.path.expanduser("~")

    pasta_abs = os.path.abspath(pasta_req)
    permitido = any(
        os.path.normcase(pasta_abs) == os.path.normcase(r)
        or os.path.normcase(pasta_abs).startswith(os.path.normcase(r) + os.sep)
        for r in raizes_existentes
    )
    if not permitido or not os.path.isdir(pasta_abs):
        pasta_abs = raizes_existentes[0] if raizes_existentes else os.path.expanduser("~")

    exts = {".sldprt", ".sldasm"} if tipo == "modelo_3d" else {".slddrw", ".dwg", ".dxf"}
    pastas = []
    arquivos = []
    try:
        for entrada in sorted(os.listdir(pasta_abs), key=lambda s: s.lower()):
            if entrada.startswith(".") or entrada.startswith("~$"):
                continue
            full = os.path.join(pasta_abs, entrada)
            if os.path.isdir(full):
                pastas.append({"nome": entrada, "caminho": full})
            elif os.path.isfile(full):
                ext = os.path.splitext(entrada)[1].lower()
                if ext in exts:
                    arquivos.append({"nome": entrada, "caminho": full})
    except OSError as exc:
        return JsonResponse({"success": False, "error": str(exc)}, status=400)

    pai = os.path.dirname(pasta_abs)
    pode_subir = pai != pasta_abs and any(
        os.path.normcase(pai) == os.path.normcase(r)
        or os.path.normcase(pai).startswith(os.path.normcase(r) + os.sep)
        for r in raizes_existentes
    )

    return JsonResponse(
        {
            "success": True,
            "pasta_atual": pasta_abs,
            "pasta_pai": pai if pode_subir else "",
            "raizes": raizes_existentes,
            "pastas": pastas,
            "arquivos": arquivos,
        }
    )


def baixar_atalho_cad(request, pk, tipo):
    """Gera um atalho Windows (.url) apontando para o caminho de rede/local do arquivo SolidWorks."""
    doc = get_object_or_404(DocumentoItem, pk=pk)
    caminho, _ = _obter_caminho_cad_documento(doc, tipo)
    if not caminho:
        raise Http404("Caminho não cadastrado.")

    caminho_norm = caminho.replace("\\", "/")
    if caminho_norm.startswith("//"):
        file_uri = "file:" + quote(caminho_norm, safe="/:@")
    else:
        try:
            file_uri = Path(caminho).as_uri()
        except ValueError:
            file_uri = "file:///" + quote(caminho_norm.lstrip("/"), safe="/:@")

    conteudo = f"[InternetShortcut]\r\nURL={file_uri}\r\n"
    nome_base = os.path.splitext(os.path.basename(caminho))[0] or f"{doc.codigo_completo}_{tipo}"
    response = HttpResponse(conteudo, content_type="application/internet-shortcut")
    response["Content-Disposition"] = f'attachment; filename="{nome_base}.url"'
    return response


def baixar_arquivo_adicional(request, pk, adicional_id):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    adendo = get_object_or_404(ArquivoAdicionalDocumento, pk=adicional_id, documento=doc)
    if adendo.caminho_arquivo and os.path.isfile(adendo.caminho_arquivo):
        HistoricoDocumento.objects.create(
            documento=doc,
            usuario=request.user if request.user.is_authenticated else None,
            acao=f"Fez download do adendo [{adendo.get_finalidade_display()}]: {adendo.nome_arquivo}",
        )
        return FileResponse(open(adendo.caminho_arquivo, 'rb'), as_attachment=True, filename=adendo.nome_arquivo)
    raise Http404("Arquivo adicional não encontrado no disco.")


def remover_arquivo_adicional(request, pk, adicional_id):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    adendo = get_object_or_404(ArquivoAdicionalDocumento, pk=adicional_id, documento=doc)
    if request.method == 'POST':
        nome = adendo.nome_arquivo
        fin_label = adendo.get_finalidade_display()
        caminho = adendo.caminho_arquivo
        if caminho and os.path.isfile(caminho):
            pasta_fin = os.path.dirname(caminho)
            doc.mover_para_obsoleto(caminho, pasta_fin)
            podar_pastas_vazias(pasta_fin, doc.item.subconjunto.conjunto.os.caminho_projetos)
        adendo.delete()
        HistoricoDocumento.objects.create(
            documento=doc,
            usuario=request.user if request.user.is_authenticated else None,
            acao=f"Removeu o adendo [{fin_label}]: {nome}",
        )
        if _eh_requisicao_json(request):
            from organizador.services.gerenciar_documento_service import (
                montar_initial_data_gerenciar_documento,
            )

            doc.refresh_from_db()
            form_fresh = DocumentoArquivosForm(instance=doc)
            data_fresh = montar_initial_data_gerenciar_documento(
                request=request,
                doc=doc,
                form=form_fresh,
                erro_validacao=None,
            )
            return JsonResponse({
                'success': True,
                'data': data_fresh,
                'conjuntos': _serializar_conjuntos_os(doc.item.subconjunto.conjunto.os),
            })
    return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)


def desanexar_arquivo_editavel(request, pk):
    """
    Desassocia o arquivo principal editável de um documento genérico,
    movendo o arquivo físico para OBSOLETO (sem exclusão permanente) e
    preservando PDF, CAD, adendos, histórico e o registro do documento.
    """
    if request.method != 'POST':
        if _eh_requisicao_json(request):
            return JsonResponse({'success': False, 'error': 'Método não permitido. Use POST.'}, status=405)
        from django.http import HttpResponseNotAllowed
        return HttpResponseNotAllowed(['POST'])

    doc = get_object_or_404(DocumentoItem, pk=pk)

    if doc.eh_desenho_tecnico:
        msg = 'Desenhos técnicos utilizam vínculos CAD (3D/2D), não arquivo editável genérico.'
        if _eh_requisicao_json(request):
            return JsonResponse({'success': False, 'error': msg}, status=400)
        return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)

    caminho = (doc.caminho_editavel or '').strip()
    if not caminho:
        msg = 'Não há arquivo editável anexado a este documento.'
        if _eh_requisicao_json(request):
            return JsonResponse({'success': False, 'error': msg}, status=400)
        return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)

    nome = os.path.basename(caminho)
    if os.path.isfile(caminho):
        pasta_origem = os.path.dirname(caminho)
        doc.mover_para_obsoleto(caminho, pasta_origem)

    doc.caminho_editavel = None
    doc.save(update_fields=['caminho_editavel'])

    if _eh_requisicao_json(request):
        from organizador.services.gerenciar_documento_service import (
            montar_initial_data_gerenciar_documento,
        )

        doc.refresh_from_db()
        form_fresh = DocumentoArquivosForm(instance=doc)
        data_fresh = montar_initial_data_gerenciar_documento(
            request=request,
            doc=doc,
            form=form_fresh,
            erro_validacao=None,
        )
        return JsonResponse({
            'success': True,
            'mensagem': f'Arquivo editável "{nome}" desanexado e arquivado em OBSOLETO.',
            'data': data_fresh,
            'conjuntos': _serializar_conjuntos_os(doc.item.subconjunto.conjunto.os),
        })

    return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)


def desanexar_arquivo_pdf(request, pk):
    """
    Desassocia o PDF principal do documento, movendo o arquivo físico para OBSOLETO
    (sem exclusão permanente) e preservando editável, CAD, adendos, histórico e o documento.
    """
    if request.method != 'POST':
        if _eh_requisicao_json(request):
            return JsonResponse({'success': False, 'error': 'Método não permitido. Use POST.'}, status=405)
        from django.http import HttpResponseNotAllowed
        return HttpResponseNotAllowed(['POST'])

    doc = get_object_or_404(DocumentoItem, pk=pk)

    caminho = (doc.caminho_pdf or '').strip()
    if not caminho:
        msg = 'Não há arquivo PDF anexado a este documento.'
        if _eh_requisicao_json(request):
            return JsonResponse({'success': False, 'error': msg}, status=400)
        return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)

    nome = os.path.basename(caminho)
    if os.path.isfile(caminho):
        pasta_origem = os.path.dirname(caminho)
        doc.mover_para_obsoleto(caminho, pasta_origem)

    doc.caminho_pdf = None
    doc.save(update_fields=['caminho_pdf'])

    if _eh_requisicao_json(request):
        from organizador.services.gerenciar_documento_service import (
            montar_initial_data_gerenciar_documento,
        )

        doc.refresh_from_db()
        form_fresh = DocumentoArquivosForm(instance=doc)
        data_fresh = montar_initial_data_gerenciar_documento(
            request=request,
            doc=doc,
            form=form_fresh,
            erro_validacao=None,
        )
        return JsonResponse({
            'success': True,
            'mensagem': f'Arquivo PDF "{nome}" desanexado e arquivado em OBSOLETO.',
            'data': data_fresh,
            'conjuntos': _serializar_conjuntos_os(doc.item.subconjunto.conjunto.os),
        })

    return redirect('organizador:gerenciar_documento_arquivos', pk=doc.pk)


def visualizar_pdf(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    _sincronizar_pasta_documento(doc)

    if doc.caminho_pdf and os.path.exists(doc.caminho_pdf):
        return FileResponse(open(doc.caminho_pdf, 'rb'), content_type='application/pdf')

    raise Http404("Arquivo PDF não encontrado.")


def baixar_arquivo(request, pk, tipo):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    _sincronizar_pasta_documento(doc)

    if tipo == 'editavel':
        caminho = doc.caminho_editavel
    elif tipo == 'adicional':
        caminho = doc.caminho_adicional
    else:
        caminho = doc.caminho_pdf

    if caminho and os.path.exists(caminho):
        HistoricoDocumento.objects.create(
            documento=doc,
            usuario=request.user if request.user.is_authenticated else None,
            acao=f"Fez o download do arquivo {tipo.upper()}",
        )
        return FileResponse(open(caminho, 'rb'), as_attachment=True)

    raise Http404("Arquivo não encontrado.")
