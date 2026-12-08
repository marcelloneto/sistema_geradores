from ..models import ArquivoAdicionalDocumento, CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS

from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from ..models import DocumentoItem, EXTENSOES_EDITAVEIS_PERMITIDAS, HistoricoDocumento, REVISOES_VALIDAS, extrair_revisao_nome_arquivo

from django.http import FileResponse, Http404, HttpResponse, JsonResponse

from django.http import JsonResponse

from ..excel_import import analisar_planilha_excel, executar_importacao_excel, gerar_modelo_planilha_excel

from datetime import datetime

from ..utils import gerar_zip_documentos

from django.shortcuts import get_object_or_404, redirect, render

import json

import os

from ..utils import gerar_pdf_relatorio_os, processar_upload_lote

import tempfile

from django.db import transaction

import uuid

from .os import _nome_usuario_logado, _obter_opcoes_responsaveis


def baixar_lote_zip_view(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)

    if request.method == 'POST':
        conjuntos_ids = request.POST.getlist('conjuntos')
        subconjuntos_ids = request.POST.getlist('subconjuntos')
        tipos_docs = request.POST.getlist('tipos_docs')
        extensoes_arquivos = request.POST.getlist('extensoes')
        responsaveis_selecionados = request.POST.getlist('responsaveis')

        if not conjuntos_ids and not subconjuntos_ids:
            return redirect('organizador:detalhe_os', os_id=os_obj.id)

        zip_bytes, docs_incluidos = gerar_zip_documentos(
            os_obj,
            conjuntos_ids,
            subconjuntos_ids,
            tipos_docs,
            extensoes_arquivos,
            responsaveis_selecionados,
        )

        if not zip_bytes:
            return HttpResponse(
                "Nenhum arquivo físico foi encontrado para os filtros selecionados.",
                status=404,
            )

        usuario_log = request.user if request.user.is_authenticated else None
        for doc in docs_incluidos:
            HistoricoDocumento.objects.create(
                documento=doc,
                usuario=usuario_log,
                acao="Fez o download do documento via Arquivo ZIP em Lote",
            )

        response = HttpResponse(zip_bytes, content_type='application/zip')
        agora = datetime.now().strftime("%d-%m-%Y_%Hh%M")
        response['Content-Disposition'] = f'attachment; filename="DOCUMENTOS_OS-{os_obj.numero_os}_{agora}.zip"'
        return response

    return redirect('organizador:detalhe_os', os_id=os_obj.id)


def upload_lote_view(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)

    if request.method == 'POST':
        try:
            metadata_str = request.POST.get('metadata', '[]')
            metadata = json.loads(metadata_str)
            sucessos, erros = processar_upload_lote(os_obj, metadata, request.FILES, request.user)
            return JsonResponse({'success': True, 'sucessos': sucessos, 'erros': erros})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    context = {
        'os': os_obj,
        'status_choices': STATUS_DOCUMENTO_CHOICES,
        'responsaveis_choices': obter_choices_usuarios(incluir_vazio=False, incluir_legado=False),
        'revisao_choices': REVISAO_CHOICES,
        'finalidade_choices': ArquivoAdicionalDocumento.Finalidade.choices,
        'extensoes_editaveis': EXTENSOES_EDITAVEIS_PERMITIDAS,
    }
    return render(request, 'organizador/upload_lote.html', context)


def atualizar_documentos_lote_view(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8') or '{}')
            doc_ids = data.get('documentos_ids', [])
            novo_status = (data.get('status') or '').strip()
            novo_resp = (data.get('responsavel') or '').strip()

            if not doc_ids:
                return JsonResponse({'success': False, 'error': 'Nenhum documento selecionado.'}, status=400)

            if not novo_status and not novo_resp:
                return JsonResponse(
                    {'success': False, 'error': 'Nenhum campo de alteração foi selecionado.'},
                    status=400,
                )

            documentos = DocumentoItem.objects.filter(
                id__in=doc_ids,
                item__subconjunto__conjunto__os=os_obj,
            )
            usuario_log = request.user if request.user.is_authenticated else None
            atualizados = 0

            with transaction.atomic():
                for doc in documentos:
                    status_antigo = doc.status
                    resp_antigo = doc.responsavel

                    if novo_status:
                        doc.status = novo_status
                    if novo_resp:
                        doc.responsavel = novo_resp
                    doc.save()
                    atualizados += 1

                    acoes = []
                    if novo_status and status_antigo != novo_status:
                        acoes.append(f"Atualizou o status em lote de '{status_antigo}' para '{novo_status}'")
                    if novo_resp and resp_antigo != novo_resp:
                        acoes.append(
                            f"Atualizou o responsável em lote de '{resp_antigo or 'Nenhum'}' para '{novo_resp}'"
                        )

                    if acoes:
                        HistoricoDocumento.objects.create(
                            documento=doc,
                            usuario=usuario_log,
                            acao=" | ".join(acoes),
                        )

            return JsonResponse({'success': True, 'atualizados': atualizados})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'success': False, 'error': 'Método não permitido.'}, status=405)


def baixar_modelo_excel_view(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    modelo = request.GET.get("modelo", Conjunto.MODELO_2)
    if modelo not in (Conjunto.MODELO_1, Conjunto.MODELO_2):
        modelo = Conjunto.MODELO_2

    wb = gerar_modelo_planilha_excel(os_obj, modelo=modelo)
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    sufixo = "M1" if modelo == Conjunto.MODELO_1 else "M2"
    response["Content-Disposition"] = (
        f'attachment; filename="MODELO_IMPORTACAO_{os_obj.numero_doc}_{sufixo}.xlsx"'
    )
    wb.save(response)
    return response


def importar_excel_view(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    opcoes_resp = _obter_opcoes_responsaveis(os_obj)
    criadores_choices = obter_choices_usuarios(incluir_vazio=False, incluir_legado=False)
    valores_criadores = [c[0] for c in criadores_choices]
    criador_padrao = _nome_usuario_logado(request)
    if criador_padrao not in valores_criadores:
        criador_padrao = os_obj.criado_por or (valores_criadores[0] if valores_criadores else "")

    tokens_sessao: dict = request.session.get("excel_import_tokens", {})
    erro = None
    analise = None
    resultado_importacao = None
    token_atual = ""
    nome_arquivo = ""
    aba_sel = request.POST.get("aba", "").strip()
    ignorar_cancelados = request.POST.get("ignorar_cancelados") == "1"
    atualizar_existentes = request.POST.get("atualizar_existentes", "1") == "1"
    criado_por_sel = request.POST.get("criado_por", criador_padrao) or criador_padrao

    if request.method == "POST":
        acao = request.POST.get("acao", "analisar")
        arquivo_upload = request.FILES.get("planilha_excel")

        if arquivo_upload:
            ext = os.path.splitext(arquivo_upload.name)[1].lower()
            if ext not in (".xlsx", ".xlsm"):
                erro = "Envie uma planilha Excel válida no formato .xlsx ou .xlsm."
            else:
                # Limpa arquivo temporário anterior desta OS
                chave_os = str(os_obj.id)
                antigo_info = tokens_sessao.get(f"os_{chave_os}")
                if isinstance(antigo_info, dict) and antigo_info.get("path") and os.path.exists(antigo_info["path"]):
                    try:
                        os.remove(antigo_info["path"])
                    except OSError:
                        pass

                token_atual = uuid.uuid4().hex
                caminho_tmp = os.path.join(tempfile.gettempdir(), f"sg_excel_{token_atual}{ext}")
                with open(caminho_tmp, "wb+") as dest:
                    for chunk in arquivo_upload.chunks():
                        dest.write(chunk)

                nome_arquivo = arquivo_upload.name
                tokens_sessao[token_atual] = {"path": caminho_tmp, "name": nome_arquivo, "os_id": os_obj.id}
                tokens_sessao[f"os_{chave_os}"] = {"path": caminho_tmp, "token": token_atual}
                request.session["excel_import_tokens"] = tokens_sessao
                request.session.modified = True
        else:
            token_atual = request.POST.get("token", "").strip()
            info_tok = tokens_sessao.get(token_atual)
            if not isinstance(info_tok, dict) or info_tok.get("os_id") != os_obj.id:
                erro = "Selecione um arquivo Excel (.xlsx) para analisar antes de importar."
            else:
                caminho_tmp = info_tok.get("path", "")
                nome_arquivo = info_tok.get("name", "planilha.xlsx")
                if not caminho_tmp or not os.path.isfile(caminho_tmp):
                    erro = "O arquivo temporário expirou. Selecione a planilha novamente."

        if not erro and token_atual:
            caminho_tmp = tokens_sessao[token_atual]["path"]
            try:
                with open(caminho_tmp, "rb") as fh:
                    analise = analisar_planilha_excel(
                        os_obj=os_obj,
                        arquivo_excel=fh,
                        aba_escolhida=aba_sel or None,
                        ignorar_cancelados=ignorar_cancelados,
                        atualizar_existentes=atualizar_existentes,
                        opcoes_responsaveis=opcoes_resp,
                    )
                aba_sel = analise.aba_utilizada

                if acao == "confirmar":
                    resultado_importacao = executar_importacao_excel(
                        os_obj=os_obj,
                        resultado=analise,
                        criado_por=criado_por_sel,
                        user=request.user,
                    )
                    # Limpa temporário após concluir a importação
                    try:
                        if os.path.exists(caminho_tmp):
                            os.remove(caminho_tmp)
                    except OSError:
                        pass
                    tokens_sessao.pop(token_atual, None)
                    tokens_sessao.pop(f"os_{os_obj.id}", None)
                    request.session["excel_import_tokens"] = tokens_sessao
                    request.session.modified = True
                    token_atual = ""
            except Exception as exc:
                erro = f"Erro ao ler a planilha Excel: {exc}"

    return render(
        request,
        "organizador/importar_excel.html",
        {
            "os": os_obj,
            "erro": erro,
            "analise": analise,
            "resultado_importacao": resultado_importacao,
            "token_atual": token_atual,
            "nome_arquivo": nome_arquivo,
            "aba_sel": aba_sel,
            "ignorar_cancelados": ignorar_cancelados,
            "atualizar_existentes": atualizar_existentes,
            "criadores_choices": criadores_choices,
            "criado_por_sel": criado_por_sel,
        },
    )
