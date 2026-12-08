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

from .os import _componentes_sugeridos_para_os, _eh_requisicao_json, _extrair_erros_form, _formatar_validation_error, _nome_usuario_logado, _obter_opcoes_responsaveis, _serializar_conjuntos_os


def _parse_cascata_filhos_conjunto(raw_payload: str, eh_modelo_2: bool) -> tuple[list[dict], list[str]]:
    """Valida e normaliza as linhas de criação em cascata da tela de Novo Conjunto / Componente."""
    texto = (raw_payload or "").strip()
    if not texto:
        return [], []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return [], ["Os dados de criação rápida em cascata estão em formato inválido."]
    if not isinstance(dados, list):
        return [], ["Estrutura inválida para os itens em cascata."]

    tipos_validos = {cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
    disciplinas_validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    rotulo_filho = "Item (TTT)" if eh_modelo_2 else "Subconjunto (UU)"
    linhas: list[dict] = []
    erros: list[str] = []
    codigos_vistos: set[str] = set()
    nomes_vistos: set[str] = set()

    for idx, item in enumerate(dados, start=1):
        if not isinstance(item, dict):
            continue
        codigo = str(item.get("codigo") or "").strip()
        nome = str(item.get("nome") or "").strip()
        item_codigo = str(item.get("item_codigo") or "").strip()
        item_nome = str(item.get("item_nome") or "").strip()
        raw_tipos = item.get("tipos_doc") or []
        if not isinstance(raw_tipos, list):
            raw_tipos = []
        raw_docs_cfg = item.get("docs_config") if isinstance(item.get("docs_config"), dict) else {}
        tipos_doc: list[str] = []
        docs_config: dict[str, dict] = {}
        for t in raw_tipos:
            cod_t = str(t or "").strip()
            if not cod_t:
                continue
            if cod_t not in tipos_validos:
                erros.append(f"Linha {idx}: tipo de documento '{cod_t}' inválido.")
            elif cod_t not in tipos_doc:
                tipos_doc.append(cod_t)
                cfg_t = raw_docs_cfg.get(cod_t) if isinstance(raw_docs_cfg.get(cod_t), dict) else {}
                disc_t = str(cfg_t.get("disciplina") or "MEC").strip().upper()
                if disc_t not in disciplinas_validas:
                    disc_t = "MEC"
                resp_t = str(cfg_t.get("responsavel") or "").strip() or None
                docs_config[cod_t] = {"disciplina": disc_t, "responsavel": resp_t}

        # Ignora linha completamente vazia
        if not codigo and not nome and not item_codigo and not item_nome and not tipos_doc:
            continue

        if not codigo:
            erros.append(f"Linha {idx}: informe o nº do {rotulo_filho}.")
        else:
            if not eh_modelo_2 and codigo == "000":
                erros.append(f"Linha {idx}: o código '000' é reservado para estrutura interna do Modelo 2.")
            chave_cod = codigo.lower()
            if chave_cod in codigos_vistos:
                erros.append(f"Linha {idx}: nº '{codigo}' duplicado na lista de criação rápida.")
            codigos_vistos.add(chave_cod)

        if nome:
            chave_nome = nome.lower()
            if chave_nome in nomes_vistos:
                erros.append(f"Linha {idx}: nome '{nome}' duplicado na lista de criação rápida.")
            nomes_vistos.add(chave_nome)

        criar_item_m1 = (not eh_modelo_2) and bool(item_codigo or item_nome or tipos_doc)
        if criar_item_m1 and not item_codigo:
            item_codigo = "01"

        linhas.append({
            "codigo": codigo,
            "nome": nome,
            "item_codigo": item_codigo,
            "item_nome": item_nome,
            "criar_item": criar_item_m1,
            "tipos_doc": tipos_doc,
            "docs_config": docs_config,
        })

    return linhas, erros


def _parse_cascata_documentos_item(raw_payload: str) -> tuple[list[dict], list[str]]:
    """Valida e normaliza as linhas de Documentos iniciais da tela de Novo Item."""
    texto = (raw_payload or "").strip()
    if not texto:
        return [], []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return [], ["Os dados de documentos iniciais estão em formato inválido."]
    if not isinstance(dados, list):
        return [], ["Estrutura inválida para os documentos iniciais."]

    tipos_validos = {cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
    disciplinas_validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    status_validos = {cod for cod, _ in STATUS_DOCUMENTO_CHOICES}
    revisoes_validas = {cod for cod, _ in REVISAO_CHOICES}

    linhas: list[dict] = []
    erros: list[str] = []
    tipos_vistos: set[str] = set()

    for idx, row in enumerate(dados, start=1):
        if not isinstance(row, dict):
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


def _salvar_conjunto_em_cascata(form: ConjuntoForm, os_obj: OrdemServico, linhas_filhos: list[dict], usuario_logado: str) -> Conjunto:
    conjunto = form.save(commit=False)
    conjunto.os = os_obj
    conjunto.modelo_codigo = os_obj.modelo_codigo
    conjunto.save()

    if not linhas_filhos:
        return conjunto

    criador = conjunto.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]
    if os_obj.eh_modelo_2:
        sub_000, _ = Subconjunto.objects.get_or_create(
            conjunto=conjunto,
            acronimo_uu="000",
            defaults={"titulo_2": "", "criado_por": criador},
        )
        for linha in linhas_filhos:
            item_obj = Item(
                subconjunto=sub_000,
                acronimo_tt=linha["codigo"],
                titulo_3=linha["nome"] or None,
                criado_por=criador,
            )
            item_obj.save()
            for tipo in linha["tipos_doc"]:
                eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                cfg_doc = (linha.get("docs_config") or {}).get(tipo) or {}
                doc = DocumentoItem(
                    item=item_obj,
                    tipo_documento=tipo,
                    disciplina=cfg_doc.get("disciplina") or "MEC",
                    responsavel=cfg_doc.get("responsavel") or None,
                    esconder_titulo_2=eh_geral,
                    esconder_titulo_3=eh_geral,
                    criado_por=criador,
                )
                doc.full_clean()
                doc.save()
    else:
        for linha in linhas_filhos:
            sub_obj = Subconjunto(
                conjunto=conjunto,
                acronimo_uu=linha["codigo"],
                titulo_2=linha["nome"] or None,
                criado_por=criador,
            )
            sub_obj.save()
            if linha["criar_item"]:
                item_obj = Item(
                    subconjunto=sub_obj,
                    acronimo_tt=linha["item_codigo"],
                    titulo_3=linha["item_nome"] or None,
                    criado_por=criador,
                )
                item_obj.save()
                for tipo in linha["tipos_doc"]:
                    eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                    cfg_doc = (linha.get("docs_config") or {}).get(tipo) or {}
                    doc = DocumentoItem(
                        item=item_obj,
                        tipo_documento=tipo,
                        disciplina=cfg_doc.get("disciplina") or "MEC",
                        responsavel=cfg_doc.get("responsavel") or None,
                        esconder_titulo_2=eh_geral,
                        esconder_titulo_3=eh_geral,
                        criado_por=criador,
                    )
                    doc.full_clean()
                    doc.save()

    return conjunto


def _salvar_item_em_cascata(form: ItemForm, sub_padrao: Subconjunto, linhas_docs: list[dict], usuario_logado: str) -> Item:
    item = form.save(commit=False)
    if not item.subconjunto_id:
        item.subconjunto = sub_padrao
    item.save()

    if not linhas_docs:
        return item

    criador = item.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]
    for linha in linhas_docs:
        tipo = linha["tipo_documento"]
        eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
        doc = DocumentoItem(
            item=item,
            tipo_documento=tipo,
            disciplina=linha.get("disciplina") or "MEC",
            responsavel=linha["responsavel"],
            status=linha["status"],
            revisao=linha["revisao"],
            data_emissao_inicial=linha["data_emissao_inicial"],
            data_emissao_final=linha["data_emissao_final"],
            esconder_titulo_2=eh_geral,
            esconder_titulo_3=eh_geral,
            criado_por=criador,
        )
        doc.full_clean()
        doc.save()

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
            'nome_os': os_obj.nome_os,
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
            'nome_os': conjunto.os.nome_os,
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
    conjunto = get_object_or_404(Conjunto, id=conjunto_id)
    usuario_logado = _nome_usuario_logado(request)
    eh_json = _eh_requisicao_json(request)
    if request.method == 'POST':
        form = SubconjuntoForm(request.POST, conjunto_pai=conjunto)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.conjunto = conjunto
            sub.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'criado_id': sub.id,
                    'conjuntos': _serializar_conjuntos_os(conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)
    else:
        form = SubconjuntoForm(
            conjunto_pai=conjunto,
            initial={'criado_por': usuario_logado} if usuario_logado else None,
        )
    if eh_json:
        return JsonResponse({
            'success': True,
            'next_code': conjunto.proximo_codigo_subconjunto(),
            'initial': {
                'acronimo_uu': conjunto.proximo_codigo_subconjunto(),
                'titulo_2': '',
                'criado_por': usuario_logado,
            },
        })
    return render(request, 'organizador/subconjunto_form.html', {
        'form': form,
        'titulo': f'Novo Subconjunto (Conjunto: {conjunto.acronimo_vv})',
        'subtitulo': 'O próximo número sequencial do subconjunto foi sugerido automaticamente.',
        'voltar_url': reverse('organizador:detalhe_os', args=[conjunto.os.id]),
    })


def editar_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto, pk=pk)
    form = SubconjuntoForm(request.POST or None, instance=sub)
    eh_json = _eh_requisicao_json(request)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'conjuntos': _serializar_conjuntos_os(sub.conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=sub.conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)
    if eh_json:
        return JsonResponse({
            'success': True,
            'initial': {
                'acronimo_uu': sub.acronimo_uu,
                'titulo_2': sub.titulo_2 or '',
                'criado_por': sub.criado_por or '',
            },
        })
    return render(request, 'organizador/subconjunto_form.html', {
        'form': form,
        'titulo': f'Editar Subconjunto: {sub.acronimo_uu}',
        'voltar_url': reverse('organizador:detalhe_os', args=[sub.conjunto.os.id]),
    })


def excluir_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto, pk=pk)
    os_id = sub.conjunto.os.id
    if request.method == 'POST':
        sub.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': sub.titulo_2 or sub.acronimo_uu, 'tipo': 'Subconjunto'})


def cadastrar_item(request, subconjunto_id):
    sub = get_object_or_404(Subconjunto, id=subconjunto_id)
    usuario_logado = _nome_usuario_logado(request)
    cascata_docs_iniciais: list[dict] = []
    eh_json = _eh_requisicao_json(request)

    if request.method == 'POST':
        form = ItemForm(request.POST, subconjunto_pai=sub)
        raw_cascata = request.POST.get('cascata_payload', '')
        linhas_docs, erros_cascata = _parse_cascata_documentos_item(raw_cascata)
        cascata_docs_iniciais = [
            {
                'tipo_documento': l['tipo_documento'],
                'responsavel': l['responsavel'] or '',
                'status': l['status'],
                'revisao': l['revisao'],
                'data_emissao_inicial': l['data_emissao_inicial_raw'],
                'data_emissao_final': l['data_emissao_final_raw'],
            }
            for l in linhas_docs
        ]
        for err in erros_cascata:
            form.add_error(None, err)
        if form.is_valid() and not erros_cascata:
            try:
                item = _salvar_item_em_cascata(form, sub, linhas_docs, usuario_logado)
                if eh_json:
                    return JsonResponse({
                        'success': True,
                        'criado_id': item.id,
                        'conjuntos': _serializar_conjuntos_os(item.subconjunto.conjunto.os),
                    })
                return redirect('organizador:detalhe_os', os_id=item.subconjunto.conjunto.os.id)
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)
    else:
        form = ItemForm(
            subconjunto_pai=sub,
            initial={'criado_por': usuario_logado} if usuario_logado else None,
        )

    if eh_json:
        sub_opcoes = [
            {'id': s.id, 'label': str(s)}
            for s in form.fields['subconjunto'].queryset
        ]
        return JsonResponse({
            'success': True,
            'next_code': sub.proximo_codigo_item(),
            'eh_modelo_2': sub.conjunto.eh_modelo_2,
            'subconjunto_opcoes': sub_opcoes,
            'initial': {
                'subconjunto': sub.id,
                'acronimo_tt': sub.proximo_codigo_item(),
                'titulo_3': '',
                'criado_por': usuario_logado,
            },
        })

    if sub.conjunto.eh_modelo_2:
        titulo_item = f'Novo Item (TTT) — Componente {sub.conjunto.acronimo_vv} ({sub.conjunto.titulo_1 or "Sem nome"})'
    else:
        titulo_item = f'Novo Item (Subconjunto: {sub.acronimo_uu})'
    return render(request, 'organizador/item_form.html', {
        'form': form,
        'titulo': titulo_item,
        'subtitulo': 'O próximo número sequencial do item foi sugerido automaticamente. Você também pode adicionar os documentos iniciais abaixo.',
        'voltar_url': reverse('organizador:detalhe_os', args=[sub.conjunto.os.id]),
        'cascata_config': {
            'modo': 'item_documentos',
            'eh_modelo_2': sub.conjunto.eh_modelo_2,
            'usuario_padrao': usuario_logado,
            'tipos_documento': [{'codigo': c, 'nome': n} for c, n in TIPO_DOCUMENTO_CHOICES],
            'status_opcoes': [c for c, _ in STATUS_DOCUMENTO_CHOICES],
            'revisao_opcoes': [c for c, _ in REVISAO_CHOICES],
            'responsaveis': _obter_opcoes_responsaveis(sub.conjunto.os),
            'linhas_iniciais': cascata_docs_iniciais,
        },
    })


def editar_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    form = ItemForm(request.POST or None, instance=item)
    eh_json = _eh_requisicao_json(request)
    if request.method == 'POST':
        if form.is_valid():
            item_salvo = form.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'conjuntos': _serializar_conjuntos_os(item_salvo.subconjunto.conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=item_salvo.subconjunto.conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)
    if eh_json:
        sub_opcoes = [
            {'id': s.id, 'label': str(s)}
            for s in form.fields['subconjunto'].queryset
        ]
        return JsonResponse({
            'success': True,
            'eh_modelo_2': item.subconjunto.conjunto.eh_modelo_2,
            'subconjunto_opcoes': sub_opcoes,
            'initial': {
                'subconjunto': item.subconjunto_id,
                'acronimo_tt': item.acronimo_tt,
                'titulo_3': item.titulo_3 or '',
                'criado_por': item.criado_por or '',
            },
        })
    return render(request, 'organizador/item_form.html', {
        'form': form,
        'titulo': f'Editar Item: {item.acronimo_tt}',
        'voltar_url': reverse('organizador:detalhe_os', args=[item.subconjunto.conjunto.os.id]),
    })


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
