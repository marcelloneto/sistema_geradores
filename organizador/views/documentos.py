from ..forms import DocumentoArquivosForm

from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from ..forms import ConjuntoForm, DocumentoItemForm, ItemForm, SubconjuntoForm

from ..models import DocumentoItem, EXTENSOES_EDITAVEIS_PERMITIDAS, HistoricoDocumento, REVISOES_VALIDAS, extrair_revisao_nome_arquivo

from django.http import Http404, JsonResponse

from django.core.exceptions import ValidationError

from ..extrator_lm import extrair_lista_materiais_pdf

from django.shortcuts import get_object_or_404, redirect, render

import json

import os

from django.urls import reverse

from portal.projetos.contexto import ordem_por_parametro, url_secao
from portal.projetos.layout import preparar_layout
from portal.projetos.retorno_documentos import retorno_documentos_global

from .estrutura import _listar_arquivos_fisicos_documento

from .hierarquia import caminho_item, dados_com_pai_padrao, opcoes_documento, sem_pai_disponivel
from .os import _eh_requisicao_json, _extrair_erros_form, _formatar_validation_error, _nome_usuario_logado, _serializar_conjuntos_os


STATUS_SEM_ARQUIVO_OBRIGATORIO = {"Não iniciado", "Em elaboração"}


def _sincronizar_pasta_documento(doc: DocumentoItem) -> bool:
    """Valida caminhos salvos no banco e varre pastas por extensão para mapear arquivos existentes."""
    houve_correcao = False

    if doc.caminho_editavel and not os.path.exists(doc.caminho_editavel):
        doc.caminho_editavel = None
        houve_correcao = True
    if doc.caminho_pdf and not os.path.exists(doc.caminho_pdf):
        doc.caminho_pdf = None
        houve_correcao = True
    if doc.caminho_adicional and not os.path.exists(doc.caminho_adicional):
        doc.caminho_adicional = None
        houve_correcao = True

    codigo_base = doc.codigo_completo.upper()
    padrao_pdf = doc.nome_arquivo_padrao.upper()
    extensoes_editaveis_validas = [e.lower() for lista in EXTENSOES_EDITAVEIS_PERMITIDAS.values() for e in lista]

    for caminho_completo_arq in _listar_arquivos_fisicos_documento(doc):
        arq = os.path.basename(caminho_completo_arq)
        nome_base, ext = os.path.splitext(arq)
        nome_up = nome_base.upper()
        ext_lower = ext.lower()

        if (
            not doc.eh_desenho_tecnico
            and not doc.caminho_editavel
            and nome_up == codigo_base
            and ext_lower in extensoes_editaveis_validas
        ):
            doc.caminho_editavel = caminho_completo_arq
            houve_correcao = True

        if not doc.caminho_pdf and nome_up == padrao_pdf and ext_lower == '.pdf':
            doc.caminho_pdf = caminho_completo_arq
            houve_correcao = True

        if (
            not doc.caminho_adicional
            and nome_up == padrao_pdf
            and ext_lower != '.pdf'
            and ext_lower not in extensoes_editaveis_validas
        ):
            doc.caminho_adicional = caminho_completo_arq
            houve_correcao = True

    if houve_correcao:
        doc.save()
    return houve_correcao


def gerenciar_documento_arquivos(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    ordem_projeto = ordem_por_parametro(request)
    if ordem_projeto and doc.item.subconjunto.conjunto.os.ordem_cadastros_id != ordem_projeto.pk:
        raise Http404("O documento não pertence à OS informada.")
    retorno_global = retorno_documentos_global(request)
    voltar_url = (
        retorno_global
        or (url_secao("documentos", ordem_projeto.pk) if ordem_projeto else
            reverse("organizador:detalhe_os", args=[doc.item.subconjunto.conjunto.os_id]))
    )
    erro_validacao = None

    status_antigo = doc.status
    revisao_antiga = doc.revisao
    responsavel_antigo = doc.responsavel
    modelo_3d_antigo = doc.caminho_modelo_3d or ""
    detalhamento_2d_antigo = doc.caminho_detalhamento_2d or ""

    _sincronizar_pasta_documento(doc)

    caminho_editavel_antigo = doc.caminho_editavel
    caminho_pdf_antigo = doc.caminho_pdf
    caminho_adicional_antigo = doc.caminho_adicional

    if request.method == 'POST':
        form = DocumentoArquivosForm(request.POST, request.FILES, instance=doc)
        if form.is_valid():
            documento = form.save(commit=False)

            if doc.eh_desenho_tecnico:
                # Para Desenho Técnico, o editável é substituído por Modelo 3D e Detalhamento 2D (somente caminho)
                documento.caminho_editavel = caminho_editavel_antigo
            elif not request.FILES.get('upload_editavel'):
                documento.caminho_editavel = caminho_editavel_antigo
            if not request.FILES.get('upload_pdf'):
                documento.caminho_pdf = caminho_pdf_antigo
            if not request.FILES.get('upload_adicional'):
                documento.caminho_adicional = caminho_adicional_antigo

            status_alterado = documento.status != status_antigo
            revisao_alterada = documento.revisao != revisao_antiga

            # Se o usuário enviou PDF com sufixo de revisão (-R01, =1, -1) sem ter alterado manualmente o select,
            # atualiza a revisão automaticamente (dentro do limite R00–R05).
            pdf_upload = request.FILES.get('upload_pdf')
            if pdf_upload and not revisao_alterada:
                rev_detectada = extrair_revisao_nome_arquivo(pdf_upload.name)
                if rev_detectada and rev_detectada != documento.revisao:
                    if rev_detectada in REVISOES_VALIDAS:
                        documento.revisao = rev_detectada
                        revisao_alterada = True

            # Coleta múltiplos arquivos adicionais (adendos) enviados no formulário
            adicionais_enviados: list[tuple[object, str, str]] = []
            idx_keys = sorted(
                [k for k in request.FILES.keys() if k.startswith('adicional_arquivo_')],
                key=lambda k: int(k.rsplit('_', 1)[-1]) if k.rsplit('_', 1)[-1].isdigit() else 0,
            )
            for key in idx_keys:
                sufixo = key.rsplit('_', 1)[-1]
                arq = request.FILES.get(key)
                if arq:
                    fin = (request.POST.get(f'adicional_finalidade_{sufixo}') or '').strip()
                    desc = (request.POST.get(f'adicional_descricao_{sufixo}') or '').strip()
                    adicionais_enviados.append((arq, fin, desc))

            tem_upload_novo = bool(
                request.FILES.get('upload_editavel')
                or request.FILES.get('upload_pdf')
                or request.FILES.get('upload_adicional')
                or adicionais_enviados
            )

            try:
                # Valida finalidade obrigatória antes de gravar qualquer arquivo (via tabela FinalidadeAdendoConfig)
                from organizador.services.config_service import listar_finalidades_adendo_choices

                finalidades_validas = dict(listar_finalidades_adendo_choices())
                for arq, fin, _ in adicionais_enviados:
                    if not fin or fin not in finalidades_validas:
                        raise ValidationError(
                            f"É obrigatório selecionar a finalidade do arquivo adicional '{arq.name}'."
                        )

                if status_alterado:
                    novo_responsavel = request.POST.get('responsavel', '').strip()
                    if not novo_responsavel:
                        raise ValidationError(
                            "O status do documento foi alterado. É obrigatório selecionar um responsável."
                        )

                exige_arquivo = documento.status not in STATUS_SEM_ARQUIVO_OBRIGATORIO
                if (
                    exige_arquivo
                    and (status_alterado or revisao_alterada)
                    and not (request.FILES.get('upload_editavel') or request.FILES.get('upload_pdf'))
                ):
                    padrao_novo = documento.nome_arquivo_padrao.upper()
                    codigo_base = documento.codigo_completo.upper()
                    arquivo_fisico_encontrado = False
                    for caminho_arq in _listar_arquivos_fisicos_documento(documento):
                        nome_base, _ = os.path.splitext(os.path.basename(caminho_arq))
                        if nome_base.upper() in (padrao_novo, codigo_base):
                            arquivo_fisico_encontrado = True
                            break

                    if not arquivo_fisico_encontrado:
                        raise ValidationError(
                            f"Você alterou o Status ('{documento.status}') ou a Revisão ('{documento.revisao}'). "
                            f"Não é permitido prosseguir sem anexar o arquivo correspondente ao padrão '{documento.nome_arquivo_padrao}.ext' "
                            f"ou sem garantir que ele já esteja na pasta física."
                        )

                if not documento.eh_desenho_tecnico and request.FILES.get('upload_editavel'):
                    caminho = documento.tratar_upload_arquivo(request.FILES['upload_editavel'], tipo_campo='editavel')
                    if caminho:
                        documento.caminho_editavel = caminho

                if request.FILES.get('upload_pdf'):
                    caminho = documento.tratar_upload_arquivo(request.FILES['upload_pdf'], tipo_campo='pdf')
                    if caminho:
                        documento.caminho_pdf = caminho

                if request.FILES.get('upload_adicional'):
                    caminho = documento.tratar_upload_arquivo(request.FILES['upload_adicional'], tipo_campo='adicional')
                    if caminho:
                        documento.caminho_adicional = caminho

                if documento.caminho_editavel and not os.path.exists(documento.caminho_editavel):
                    documento.caminho_editavel = None
                if documento.caminho_pdf and not os.path.exists(documento.caminho_pdf):
                    documento.caminho_pdf = None
                if documento.caminho_adicional and not os.path.exists(documento.caminho_adicional):
                    documento.caminho_adicional = None

                documento.save()

                adicionais_salvos = []
                for arq, fin, desc in adicionais_enviados:
                    ad_obj = documento.adicionar_arquivo_adicional(
                        arq, finalidade=fin, descricao=desc, user=request.user
                    )
                    if ad_obj:
                        adicionais_salvos.append(ad_obj)

                acoes_realizadas = []
                if status_alterado:
                    acoes_realizadas.append(f"Alterou a etapa de '{status_antigo}' para '{documento.status}'")
                if revisao_alterada:
                    acoes_realizadas.append(f"Alterou a revisão de '{revisao_antiga}' para '{documento.revisao}'")
                if responsavel_antigo != documento.responsavel:
                    acoes_realizadas.append(
                        f"Alterou o responsável de '{responsavel_antigo or 'Nenhum'}' para '{documento.responsavel or 'Nenhum'}'"
                    )
                if not documento.eh_desenho_tecnico and request.FILES.get('upload_editavel'):
                    acoes_realizadas.append("Fez upload de um novo arquivo Editável")
                if documento.eh_desenho_tecnico and (documento.caminho_modelo_3d or "") != modelo_3d_antigo:
                    acoes_realizadas.append(
                        f"Atualizou caminho do Modelo 3D ({documento.nome_modelo_3d_atual or 'removido'})"
                    )
                if documento.eh_desenho_tecnico and (documento.caminho_detalhamento_2d or "") != detalhamento_2d_antigo:
                    acoes_realizadas.append(
                        f"Atualizou caminho do Detalhamento 2D ({documento.nome_detalhamento_2d_atual or 'removido'})"
                    )
                if request.FILES.get('upload_pdf'):
                    acoes_realizadas.append("Fez upload de um novo arquivo PDF")
                if request.FILES.get('upload_adicional'):
                    acoes_realizadas.append("Fez upload de um novo arquivo Adicional")
                for ad_obj in adicionais_salvos:
                    acoes_realizadas.append(
                        f"Anexou adendo [{ad_obj.get_finalidade_display()}]: {ad_obj.nome_arquivo}"
                    )

                if acoes_realizadas:
                    HistoricoDocumento.objects.create(
                        documento=documento,
                        usuario=request.user if request.user.is_authenticated else None,
                        acao=" | ".join(acoes_realizadas),
                    )

                if _eh_requisicao_json(request):
                    from organizador.services.gerenciar_documento_service import (
                        montar_initial_data_gerenciar_documento,
                    )

                    documento.refresh_from_db()
                    form_fresh = DocumentoArquivosForm(instance=documento)
                    data_fresh = montar_initial_data_gerenciar_documento(
                        request=request,
                        doc=documento,
                        form=form_fresh,
                        erro_validacao=None,
                    )
                    if ordem_projeto or retorno_global:
                        data_fresh["urls"]["self_post"] = request.get_full_path()
                        data_fresh["urls"]["voltar_os"] = voltar_url
                    data_fresh["consulta_global"] = bool(retorno_global)
                    return JsonResponse({
                        'success': True,
                        'data': data_fresh,
                        'conjuntos': _serializar_conjuntos_os(
                            documento.item.subconjunto.conjunto.os,
                            projeto_os_id=ordem_projeto.pk if ordem_projeto else None,
                        ),
                    })

                return redirect(voltar_url)

            except ValidationError as e:
                erro_validacao = e.message if hasattr(e, 'message') else (e.messages[0] if hasattr(e, 'messages') else str(e))
        else:
            erros_f = _extrair_erros_form(form)
            if erros_f:
                erro_validacao = " | ".join(erros_f)
    else:
        form = DocumentoArquivosForm(instance=doc)

    from organizador.services.gerenciar_documento_service import (
        montar_initial_data_gerenciar_documento,
    )

    initial_data = montar_initial_data_gerenciar_documento(
        request=request,
        doc=doc,
        form=form,
        erro_validacao=erro_validacao,
    )
    if ordem_projeto or retorno_global:
        initial_data["urls"]["voltar_os"] = voltar_url
        initial_data["urls"]["self_post"] = request.get_full_path()
    initial_data["consulta_global"] = bool(retorno_global)

    if _eh_requisicao_json(request):
        if request.method == 'POST' and erro_validacao:
            return JsonResponse({'success': False, 'error': erro_validacao, 'data': initial_data}, status=400)
        return JsonResponse({'success': True, 'data': initial_data})

    if ordem_projeto or retorno_global:
        preparar_layout(request, "documentos", ordem_projeto)

    return render(
        request,
        'organizador/form_gerenciar_arquivos.html',
        {
            'doc': doc,
            'titulo': f'Gerenciar Arquivos e Status - {doc.codigo_completo}',
            'initial_data': initial_data,
        },
    )


def extrair_lista_material_pdf_view(request, pk):
    """Analisa o PDF anexado ao documento (A3/A4, Peça/Montagem), recorta a tabela e extrai a LM via gemini-4-hydrogen."""
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    doc = get_object_or_404(DocumentoItem, pk=pk)
    _sincronizar_pasta_documento(doc)

    if not doc.caminho_pdf or not os.path.isfile(doc.caminho_pdf):
        return JsonResponse(
            {"success": False, "error": "Nenhum arquivo PDF anexado e acessível no disco para este documento."},
            status=400,
        )

    pagina = 1
    forcar_formato = None
    forcar_tipo = None
    forcar_modelo = None
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
        pagina = int(body.get("pagina") or 1)
        forcar_formato = (body.get("formato") or "").strip().upper() or None
        forcar_tipo = (body.get("tipo_desenho") or "").strip().lower() or None
        forcar_modelo = (body.get("modelo") or "").strip().lower() or None
    except Exception:
        pass

    try:
        resultado = extrair_lista_materiais_pdf(
            caminho_pdf=doc.caminho_pdf,
            pagina=pagina,
            forcar_formato=forcar_formato,
            forcar_tipo=forcar_tipo,
            forcar_modelo=forcar_modelo,
            os_obj=doc.item.subconjunto.conjunto.os,
        )
        return JsonResponse({"success": True, **resultado})
    except Exception as exc:
        return JsonResponse(
            {"success": False, "error": f"Falha ao extrair lista de materiais: {exc}"},
            status=500,
        )


def cadastrar_documento(request, item_id):
    item = get_object_or_404(Item.objects.select_related("subconjunto__conjunto__os"), pk=item_id)
    return _formulario_documento(request, item.subconjunto.conjunto.os, item=item)


def cadastrar_documento_os(request, os_id):
    return _formulario_documento(request, get_object_or_404(OrdemServico, pk=os_id))


def editar_documento(request, pk):
    doc = get_object_or_404(DocumentoItem.objects.select_related("item__subconjunto__conjunto__os"), pk=pk)
    return _formulario_documento(request, doc.item.subconjunto.conjunto.os, item=doc.item, doc=doc)


def _formulario_documento(request, os_obj, item=None, doc=None):
    eh_json = _eh_requisicao_json(request)
    usuario = _nome_usuario_logado(request)
    form = DocumentoItemForm(
        dados_com_pai_padrao(request, "item", item),
        os_pai=os_obj,
        instance=doc,
        initial={"item": item, "criado_por": usuario} if doc is None else None,
    )
    itens = form.fields["item"].queryset
    if item is None:
        item = itens.first()
        if item is None:
            return sem_pai_disponivel(request, "Cadastre um item para adicionar um documento.")
        form.initial["item"] = item.pk

    if request.method == "POST":
        if form.is_valid():
            try:
                salvo = form.save()
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
            else:
                if eh_json:
                    return JsonResponse({
                        "success": True,
                        "doc_id": salvo.pk,
                        "conjuntos": _serializar_conjuntos_os(os_obj),
                    })
                return redirect("organizador:detalhe_os", os_id=os_obj.pk)
        if eh_json:
            return JsonResponse({"success": False, "errors": _extrair_erros_form(form)}, status=400)

    if eh_json:
        return JsonResponse({
            "success": True,
            **opcoes_documento(os_obj, itens),
            "item_id": item.pk,
            **({"codigo_completo": doc.codigo_completo} if doc else {}),
            "initial": {
                **caminho_item(item),
                "tipo_documento": doc.tipo_documento if doc else "",
                "disciplina": doc.disciplina if doc else "MEC",
                "responsavel": (doc.responsavel or "") if doc else "",
                "data_emissao_inicial": doc.data_emissao_inicial.isoformat() if doc and doc.data_emissao_inicial else "",
                "data_emissao_final": doc.data_emissao_final.isoformat() if doc and doc.data_emissao_final else "",
                "esconder_titulo_2": bool(doc and doc.esconder_titulo_2),
                "esconder_titulo_3": bool(doc and doc.esconder_titulo_3),
                "titulo_2_custom": (doc.titulo_2_custom or "") if doc else "",
                "titulo_3_custom": (doc.titulo_3_custom or "") if doc else "",
                "criado_por": doc.criado_por if doc else usuario,
            },
        })

    return render(request, "organizador/documento_form.html", {
        "form": form,
        "titulo": f"Editar Informações do Documento: {doc.codigo_completo}" if doc else "Novo Documento",
        "voltar_url": reverse("organizador:detalhe_os", args=[os_obj.pk]),
    })


def excluir_documento(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    os_id = doc.item.subconjunto.conjunto.os.id
    if request.method == 'POST':
        doc.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': doc.codigo_completo, 'tipo': 'Documento'})
