from ..models import ArquivoAdicionalDocumento, CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS

from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from ..forms import ConjuntoForm, DocumentoItemForm, ItemForm, SubconjuntoForm

from django.http import JsonResponse

from django.core.exceptions import ValidationError

from datetime import datetime

from django.shortcuts import get_object_or_404, redirect, render

import json

import os

from django.urls import reverse

from django.db import transaction

from .hierarquia import dados_com_pai_padrao, opcoes_hierarquia, sem_pai_disponivel
from .os import _componentes_sugeridos_para_os, _eh_requisicao_json, _extrair_erros_form, _formatar_validation_error, _nome_usuario_logado, _obter_opcoes_responsaveis, _serializar_conjuntos_os


def _parse_lista_cascata(raw_payload: str, rotulo: str) -> tuple[list, list[str]]:
    if not (raw_payload or "").strip():
        return [], []
    try:
        dados = json.loads(raw_payload)
    except (TypeError, ValueError):
        return [], [f"Formato inválido para {rotulo}."]
    if not isinstance(dados, list):
        return [], [f"Informe uma lista de {rotulo}."]
    return dados, []


def _ler_linhas_hierarquia(dados: list, rotulo: str, prefixo=""):
    linhas, erros = [], []
    codigos_vistos, nomes_vistos = set(), set()
    for idx, bruto in enumerate(dados, start=1):
        contexto = f"{prefixo}{rotulo} {idx}"
        if not isinstance(bruto, dict):
            erros.append(f"{contexto}: formato inválido.")
            continue
        codigo = str(bruto.get("codigo") or "").strip()
        nome = str(bruto.get("nome") or "").strip()
        if not codigo:
            erros.append(f"{contexto}: informe o número.")
        elif rotulo == "Subconjunto" and codigo == "000":
            erros.append(f"{contexto}: o número '000' é reservado para o Modelo 2.")
        elif codigo.casefold() in codigos_vistos:
            erros.append(f"{contexto}: número '{codigo}' duplicado no mesmo nível.")
        if nome and nome.casefold() in nomes_vistos:
            erros.append(f"{contexto}: nome '{nome}' duplicado no mesmo nível.")
        codigos_vistos.add(codigo.casefold())
        if nome:
            nomes_vistos.add(nome.casefold())
        linhas.append((contexto, codigo, nome, bruto))
    return linhas, erros


def _normalizar_docs_rapidos(bruto):
    tipos = bruto.get("tipos_doc", [])
    cfg = bruto.get("docs_config") or {}
    if not isinstance(tipos, list) or any(not isinstance(tipo, str) or not tipo.strip() for tipo in tipos):
        return [], ["Selecione tipos de documento válidos."]
    if not isinstance(cfg, dict) or any(not isinstance(cfg.get(tipo, {}), dict) for tipo in tipos):
        return [], ["Configuração de documentos inválida."]
    linhas = [
        {
            "tipo_documento": tipo,
            "disciplina": cfg.get(tipo, {}).get("disciplina"),
            "responsavel": cfg.get(tipo, {}).get("responsavel"),
        }
        for tipo in tipos
    ]
    return _normalizar_documentos_item(linhas)


def _normalizar_itens_rapidos(dados, prefixo=""):
    if not isinstance(dados, list):
        return [], [f"{prefixo}Informe uma lista de itens."]
    linhas, erros = _ler_linhas_hierarquia(dados, "Item", prefixo)
    itens = []
    for contexto, codigo, nome, bruto in linhas:
        docs, erros_docs = _normalizar_docs_rapidos(bruto)
        erros.extend(f"{contexto}: {erro}" for erro in erros_docs)
        itens.append({
            "codigo": codigo,
            "nome": nome,
            "documentos": docs,
            "tipos_doc": bruto.get("tipos_doc") or [],
            "docs_config": bruto.get("docs_config") or {},
        })
    return itens, erros


def _parse_cascata_filhos_conjunto(raw_payload: str, eh_modelo_2: bool) -> tuple[list[dict], list[str]]:
    dados, erros = _parse_lista_cascata(raw_payload, "registros iniciais")
    if erros:
        return [], erros
    if eh_modelo_2:
        return _normalizar_itens_rapidos(dados)

    linhas, erros = _ler_linhas_hierarquia(dados, "Subconjunto")
    subs = []
    for contexto, codigo, nome, bruto in linhas:
        dados_itens = bruto.get("itens", [])
        if "itens" not in bruto and any(bruto.get(k) for k in ("item_codigo", "item_nome", "tipos_doc")):
            # O formulário HTML antigo envia um único item por subconjunto.
            dados_itens = [{
                "codigo": str(bruto.get("item_codigo") or "").strip() or "01",
                "nome": bruto.get("item_nome"),
                "tipos_doc": bruto.get("tipos_doc") or [],
                "docs_config": bruto.get("docs_config") or {},
            }]
        elif "itens" in bruto and bruto.get("tipos_doc"):
            erros.append(f"{contexto}: adicione os documentos ao item correspondente.")

        itens, erros_itens = _normalizar_itens_rapidos(dados_itens, f"{contexto} / ")
        erros.extend(erros_itens)
        primeiro = itens[0] if itens else {}
        subs.append({
            "codigo": codigo,
            "nome": nome,
            "itens": itens,
            "item_codigo": primeiro.get("codigo", ""),
            "item_nome": primeiro.get("nome", ""),
            "tipos_doc": primeiro.get("tipos_doc", []),
            "docs_config": primeiro.get("docs_config", {}),
        })
    return subs, erros


def _parse_cascata_documentos_item(raw_payload: str) -> tuple[list[dict], list[str]]:
    dados, erros = _parse_lista_cascata(raw_payload, "documentos iniciais")
    return ([], erros) if erros else _normalizar_documentos_item(dados)


def _normalizar_documentos_item(dados):
    tipos_validos = {cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
    disciplinas_validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    status_validos = {cod for cod, _ in STATUS_DOCUMENTO_CHOICES}
    revisoes_validas = {cod for cod, _ in REVISAO_CHOICES}

    linhas: list[dict] = []
    erros: list[str] = []
    tipos_vistos: set[str] = set()

    for idx, row in enumerate(dados, start=1):
        if not isinstance(row, dict):
            erros.append(f"Documento {idx}: formato inválido.")
            continue
        tipo = str(row.get("tipo_documento") or "").strip()
        disciplina = str(row.get("disciplina") or "MEC").strip().upper() or "MEC"
        if disciplina not in disciplinas_validas:
            disciplina = "MEC"
        responsavel = str(row.get("responsavel") or "").strip()
        status = str(row.get("status") or "Não iniciado").strip() or "Não iniciado"
        revisao = str(row.get("revisao") or "R00").strip() or "R00"
        dt_ini_raw = str(row.get("data_emissao_inicial") or "").strip()
        dt_fim_raw = str(row.get("data_emissao_final") or "").strip()

        if not tipo and not responsavel and not dt_ini_raw and not dt_fim_raw:
            continue

        if not tipo:
            erros.append(f"Documento {idx}: selecione o tipo de documento.")
        elif tipo not in tipos_validos:
            erros.append(f"Documento {idx}: tipo '{tipo}' inválido.")
        elif tipo in tipos_vistos:
            erros.append(f"Documento {idx}: o tipo '{tipo}' foi adicionado mais de uma vez para o mesmo item.")
        else:
            tipos_vistos.add(tipo)

        if status not in status_validos:
            erros.append(f"Documento {idx}: status '{status}' inválido.")
        if revisao not in revisoes_validas:
            erros.append(f"Documento {idx}: revisão '{revisao}' inválida.")

        dt_ini = None
        dt_fim = None
        if dt_ini_raw:
            try:
                dt_ini = datetime.strptime(dt_ini_raw, "%Y-%m-%d").date()
            except ValueError:
                erros.append(f"Documento {idx}: data de emissão inicial inválida.")
        if dt_fim_raw:
            try:
                dt_fim = datetime.strptime(dt_fim_raw, "%Y-%m-%d").date()
            except ValueError:
                erros.append(f"Documento {idx}: data de emissão final inválida.")

        linhas.append({
            "tipo_documento": tipo,
            "disciplina": disciplina,
            "responsavel": responsavel or None,
            "status": status,
            "revisao": revisao,
            "data_emissao_inicial": dt_ini,
            "data_emissao_final": dt_fim,
            "data_emissao_inicial_raw": dt_ini_raw,
            "data_emissao_final_raw": dt_fim_raw,
        })

    return linhas, erros


def _salvar_documentos_iniciais(item, linhas_docs, criador):
    for linha in linhas_docs:
        tipo = linha["tipo_documento"]
        eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
        DocumentoItem.objects.create(
            item=item,
            tipo_documento=tipo,
            disciplina=linha["disciplina"],
            responsavel=linha["responsavel"],
            status=linha["status"],
            revisao=linha["revisao"],
            data_emissao_inicial=linha["data_emissao_inicial"],
            data_emissao_final=linha["data_emissao_final"],
            esconder_titulo_2=eh_geral,
            esconder_titulo_3=eh_geral,
            criado_por=criador,
        )


def _salvar_itens_iniciais(sub, linhas, criador):
    for linha in linhas:
        item = Item.objects.create(
            subconjunto=sub, acronimo_tt=linha["codigo"],
            titulo_3=linha["nome"] or None, criado_por=criador,
        )
        _salvar_documentos_iniciais(item, linha["documentos"], criador)


@transaction.atomic
def _salvar_conjunto_em_cascata(form: ConjuntoForm, os_obj: OrdemServico, linhas_filhos: list[dict], usuario_logado: str) -> Conjunto:
    conjunto = form.save(commit=False)
    conjunto.os = os_obj
    conjunto.modelo_codigo = os_obj.modelo_codigo
    conjunto.save()

    criador = conjunto.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]
    if os_obj.eh_modelo_2:
        if linhas_filhos:
            sub = conjunto.subconjuntos.get(acronimo_uu="000")
            _salvar_itens_iniciais(sub, linhas_filhos, criador)
    else:
        for linha in linhas_filhos:
            sub = Subconjunto.objects.create(
                conjunto=conjunto, acronimo_uu=linha["codigo"],
                titulo_2=linha["nome"] or None, criado_por=criador,
            )
            _salvar_itens_iniciais(sub, linha["itens"], criador)
    return conjunto


@transaction.atomic
def _salvar_subconjunto_em_cascata(form, linhas_itens):
    sub = form.save()
    _salvar_itens_iniciais(sub, linhas_itens, sub.criado_por)
    return sub


@transaction.atomic
def _salvar_item_em_cascata(form: ItemForm, sub_padrao: Subconjunto, linhas_docs: list[dict], usuario_logado: str) -> Item:
    item = form.save(commit=False)
    if not item.subconjunto_id:
        item.subconjunto = sub_padrao
    item.save()
    criador = item.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]
    _salvar_documentos_iniciais(item, linhas_docs, criador)
    return item


def cadastrar_conjunto(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    initial = {'os': os_obj}
    usuario_logado = _nome_usuario_logado(request)
    if usuario_logado:
        initial['criado_por'] = usuario_logado
    form = ConjuntoForm(request.POST or None, initial=initial, os_pai=os_obj)
    cascata_linhas_iniciais: list[dict] = []
    eh_json = _eh_requisicao_json(request)

    if request.method == 'POST':
        raw_cascata = request.POST.get('cascata_payload', '')
        linhas_filhos, erros_cascata = _parse_cascata_filhos_conjunto(raw_cascata, os_obj.eh_modelo_2)
        cascata_linhas_iniciais = linhas_filhos
        for err in erros_cascata:
            form.add_error(None, err)
        if form.is_valid() and not erros_cascata:
            try:
                conj = _salvar_conjunto_em_cascata(form, os_obj, linhas_filhos, usuario_logado)
                if eh_json:
                    return JsonResponse({
                        'success': True,
                        'criado_id': conj.id,
                        'conjuntos': _serializar_conjuntos_os(os_obj),
                    })
                return redirect('organizador:detalhe_os', os_id=os_obj.id)
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)

    if eh_json:
        return JsonResponse({
            'success': True,
            'next_code': os_obj.proximo_codigo_conjunto(),
            'eh_modelo_2': os_obj.eh_modelo_2,
            'modelo_codigo': os_obj.modelo_codigo,
            'modelo_codigo_display': os_obj.get_modelo_codigo_display(),
            'initial': {
                'acronimo_vv': os_obj.proximo_codigo_conjunto(),
                'titulo_1': '',
                'criado_por': usuario_logado,
            },
        })

    rotulo = "Componente" if os_obj.eh_modelo_2 else "Conjunto"
    return render(request, 'organizador/conjunto_form.html', {
        'form': form,
        'titulo': f'Novo {rotulo} (OS: {os_obj.numero_os})',
        'subtitulo': f'Estrutura da OS: {os_obj.get_modelo_codigo_display()}. O próximo número já foi sugerido automaticamente.',
        'voltar_url': reverse('organizador:detalhe_os', args=[os_obj.id]),
        'conjunto_preview_info': {
            'numero_doc': os_obj.numero_doc,
            'nome_os': os_obj.titulo_documentos,
            'modelo_codigo': os_obj.modelo_codigo,
            'modelo_codigo_display': os_obj.get_modelo_codigo_display(),
            'componentes_sugeridos': _componentes_sugeridos_para_os(os_obj),
        },
        'cascata_config': {
            'modo': 'conjunto_filhos',
            'eh_modelo_2': os_obj.eh_modelo_2,
            'tipos_documento': [{'codigo': c, 'nome': n} for c, n in TIPO_DOCUMENTO_CHOICES],
            'linhas_iniciais': cascata_linhas_iniciais,
        },
    })


def editar_conjunto(request, pk):
    conjunto = get_object_or_404(Conjunto, pk=pk)
    form = ConjuntoForm(request.POST or None, instance=conjunto, os_pai=conjunto.os)
    eh_json = _eh_requisicao_json(request)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'conjuntos': _serializar_conjuntos_os(conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)
    if eh_json:
        return JsonResponse({
            'success': True,
            'eh_modelo_2': conjunto.eh_modelo_2,
            'initial': {
                'acronimo_vv': conjunto.acronimo_vv,
                'titulo_1': conjunto.titulo_1 or '',
                'criado_por': conjunto.criado_por or '',
            },
        })
    rotulo = "Componente" if conjunto.eh_modelo_2 else "Conjunto"
    return render(request, 'organizador/conjunto_form.html', {
        'form': form,
        'titulo': f'Editar {rotulo}: {conjunto.acronimo_vv}',
        'subtitulo': f'Estrutura da OS: {conjunto.os.get_modelo_codigo_display()}.',
        'voltar_url': reverse('organizador:detalhe_os', args=[conjunto.os.id]),
        'conjunto_preview_info': {
            'numero_doc': conjunto.os.numero_doc,
            'nome_os': conjunto.os.titulo_documentos,
            'modelo_codigo': conjunto.os.modelo_codigo,
            'modelo_codigo_display': conjunto.os.get_modelo_codigo_display(),
            'componentes_sugeridos': _componentes_sugeridos_para_os(conjunto.os),
        },
    })


def excluir_conjunto(request, pk):
    conjunto = get_object_or_404(Conjunto, pk=pk)
    os_id = conjunto.os.id
    if request.method == 'POST':
        conjunto.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': conjunto.titulo_1, 'tipo': 'Conjunto'})


def cadastrar_subconjunto(request, conjunto_id):
    conjunto = get_object_or_404(Conjunto.objects.select_related("os"), pk=conjunto_id)
    return _formulario_subconjunto(request, conjunto.os, conjunto)


def cadastrar_subconjunto_os(request, os_id):
    return _formulario_subconjunto(request, get_object_or_404(OrdemServico, pk=os_id))


def editar_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto.objects.select_related("conjunto__os"), pk=pk)
    return _formulario_subconjunto(request, sub.conjunto.os, sub.conjunto, sub)


def _formulario_subconjunto(request, os_obj, conjunto=None, sub=None):
    if os_obj.eh_modelo_2:
        return sem_pai_disponivel(request, "O Modelo 2 usa componentes. Cadastre itens diretamente no componente.")
    conjunto_padrao = conjunto
    if conjunto is None:
        conjunto = os_obj.conjuntos.order_by("acronimo_vv").first()
    if conjunto is None:
        return sem_pai_disponivel(request, "Cadastre um conjunto para adicionar um subconjunto.")

    eh_json = _eh_requisicao_json(request)
    usuario = _nome_usuario_logado(request)
    form = SubconjuntoForm(
        dados_com_pai_padrao(request, "conjunto", conjunto_padrao),
        os_pai=os_obj,
        conjunto_pai=conjunto,
        instance=sub,
        initial={"criado_por": usuario} if sub is None else None,
    )
    if request.method == "POST":
        itens_iniciais = []
        if sub is None:
            dados_itens, erros = _parse_lista_cascata(request.POST.get("cascata_payload", ""), "itens iniciais")
            if not erros:
                itens_iniciais, erros = _normalizar_itens_rapidos(dados_itens)
            for erro in erros:
                form.add_error(None, erro)
        if form.is_valid():
            try:
                salvo = form.save() if sub else _salvar_subconjunto_em_cascata(form, itens_iniciais)
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
            else:
                if eh_json:
                    return JsonResponse({
                        "success": True,
                        "criado_id": salvo.pk,
                        "conjuntos": _serializar_conjuntos_os(os_obj),
                    })
                return redirect("organizador:detalhe_os", os_id=os_obj.pk)
        if eh_json:
            return JsonResponse({"success": False, "errors": _extrair_erros_form(form)}, status=400)

    if eh_json:
        opcoes = opcoes_hierarquia(os_obj, "subconjunto")
        proximo = next(opcao["next_code"] for opcao in opcoes["conjunto_opcoes"] if opcao["id"] == conjunto.pk)
        return JsonResponse({
            "success": True,
            **opcoes,
            "next_code": proximo,
            "initial": {
                "conjunto": conjunto.pk,
                "acronimo_uu": sub.acronimo_uu if sub else proximo,
                "titulo_2": (sub.titulo_2 or "") if sub else "",
                "criado_por": sub.criado_por if sub else usuario,
            },
        })
    return render(request, "organizador/subconjunto_form.html", {
        "form": form,
        "titulo": f"Editar Subconjunto: {sub.acronimo_uu}" if sub else "Novo Subconjunto",
        "voltar_url": reverse("organizador:detalhe_os", args=[os_obj.pk]),
    })


def excluir_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto, pk=pk)
    os_id = sub.conjunto.os.id
    if request.method == 'POST':
        sub.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': sub.titulo_2 or sub.acronimo_uu, 'tipo': 'Subconjunto'})


def cadastrar_item(request, subconjunto_id):
    sub = get_object_or_404(Subconjunto.objects.select_related("conjunto__os"), pk=subconjunto_id)
    return _formulario_item(request, sub.conjunto.os, sub=sub)


def cadastrar_item_os(request, os_id):
    return _formulario_item(request, get_object_or_404(OrdemServico, pk=os_id))


def editar_item(request, pk):
    item = get_object_or_404(Item.objects.select_related("subconjunto__conjunto__os"), pk=pk)
    return _formulario_item(request, item.subconjunto.conjunto.os, sub=item.subconjunto, item=item)


def _formulario_item(request, os_obj, sub=None, item=None):
    usuario = _nome_usuario_logado(request)
    eh_json = _eh_requisicao_json(request)
    form = ItemForm(
        dados_com_pai_padrao(request, "subconjunto", sub),
        os_pai=os_obj,
        subconjunto_pai=sub,
        instance=item,
        initial={"criado_por": usuario} if item is None else None,
    )
    campo_pai = form.fields["subconjunto"]
    if sub is None:
        sub = campo_pai.queryset.first()
        if sub:
            form.initial["subconjunto"] = sub.pk
            form.initial["acronimo_tt"] = sub.proximo_codigo_item()
    if sub is None:
        mensagem = (
            "Cadastre um componente para adicionar um item."
            if os_obj.eh_modelo_2 else "Cadastre um subconjunto para adicionar um item."
        )
        return sem_pai_disponivel(request, mensagem)

    linhas_docs = []
    if request.method == "POST":
        if item is None:
            linhas_docs, erros_cascata = _parse_cascata_documentos_item(request.POST.get("cascata_payload", ""))
            for erro in erros_cascata:
                form.add_error(None, erro)
        if form.is_valid():
            try:
                salvo = form.save() if item else _salvar_item_em_cascata(form, sub, linhas_docs, usuario)
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
            else:
                if eh_json:
                    return JsonResponse({
                        "success": True,
                        "criado_id": salvo.pk,
                        "conjuntos": _serializar_conjuntos_os(os_obj),
                    })
                return redirect("organizador:detalhe_os", os_id=os_obj.pk)
        if eh_json:
            return JsonResponse({"success": False, "errors": _extrair_erros_form(form)}, status=400)

    if eh_json:
        opcoes = opcoes_hierarquia(os_obj, "item")
        # A rota antiga pode apontar para uma subdivisão legada que o modelo atual esconde.
        inicial = next((opcao for opcao in opcoes["subconjunto_opcoes"] if opcao["id"] == sub.pk), None)
        proximo = inicial["next_code"] if inicial else sub.proximo_codigo_item()
        return JsonResponse({
            "success": True,
            **opcoes,
            "next_code": proximo,
            "initial": {
                "conjunto": sub.conjunto_id,
                "subconjunto": sub.pk,
                "acronimo_tt": item.acronimo_tt if item else proximo,
                "titulo_3": (item.titulo_3 or "") if item else "",
                "criado_por": item.criado_por if item else usuario,
            },
        })

    contexto = {
        "form": form,
        "titulo": f"Editar Item: {item.acronimo_tt}" if item else "Novo Item",
        "voltar_url": reverse("organizador:detalhe_os", args=[os_obj.pk]),
    }
    if item is None:
        contexto["cascata_config"] = {
            "modo": "item_documentos",
            "eh_modelo_2": os_obj.eh_modelo_2,
            "usuario_padrao": usuario,
            "tipos_documento": [{"codigo": c, "nome": n} for c, n in TIPO_DOCUMENTO_CHOICES],
            "status_opcoes": [c for c, _ in STATUS_DOCUMENTO_CHOICES],
            "revisao_opcoes": [c for c, _ in REVISAO_CHOICES],
            "responsaveis": _obter_opcoes_responsaveis(os_obj),
            "linhas_iniciais": [
                {
                    "tipo_documento": linha["tipo_documento"],
                    "responsavel": linha["responsavel"] or "",
                    "status": linha["status"],
                    "revisao": linha["revisao"],
                    "data_emissao_inicial": linha["data_emissao_inicial_raw"],
                    "data_emissao_final": linha["data_emissao_final_raw"],
                }
                for linha in linhas_docs
            ],
        }
    return render(request, "organizador/item_form.html", contexto)


def excluir_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    os_id = item.subconjunto.conjunto.os.id
    if request.method == 'POST':
        item.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': item.titulo_3 or item.acronimo_tt, 'tipo': 'Item'})


def _listar_arquivos_fisicos_documento(doc: DocumentoItem) -> list[str]:
    """
    Lista arquivos físicos na pasta do Tipo de Documento (PDF e editável),
    SEM criar nenhuma pasta. Ignora subpastas `OBSOLETO` e subpastas de finalidade de adendos.
    """
    encontrados: list[str] = []
    pasta_tipo = doc.caminho_pasta
    if not pasta_tipo or not os.path.exists(pasta_tipo):
        return encontrados

    pastas_finalidade = {
        nome.upper() for nome in ArquivoAdicionalDocumento.PASTA_POR_FINALIDADE.values()
    }

    for entrada in os.listdir(pasta_tipo):
        if entrada.upper() == "OBSOLETO" or entrada.lower().startswith("backup-"):
            continue
        caminho_entrada = os.path.join(pasta_tipo, entrada)
        if os.path.isfile(caminho_entrada):
            encontrados.append(caminho_entrada)
        elif os.path.isdir(caminho_entrada):
            if entrada.upper() in pastas_finalidade:
                continue
            for sub_arq in os.listdir(caminho_entrada):
                if sub_arq.upper() == "OBSOLETO" or sub_arq.lower().startswith("backup-"):
                    continue
                caminho_sub = os.path.join(caminho_entrada, sub_arq)
                if os.path.isfile(caminho_sub):
                    encontrados.append(caminho_sub)
    return encontrados
