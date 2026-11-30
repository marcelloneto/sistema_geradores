import json
import os
import tempfile
import uuid
from datetime import datetime

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import OrdemServico as OrdemServicoCadastros

from .excel_import import (
    analisar_planilha_excel,
    executar_importacao_excel,
    gerar_modelo_planilha_excel,
)

from .forms import (
    ConjuntoForm,
    DocumentoArquivosForm,
    DocumentoItemForm,
    ItemForm,
    OrdemServicoForm,
    SubconjuntoForm,
)
from .models import (
    CRIADOR_CHOICES,
    Conjunto,
    DocumentoItem,
    EXTENSOES_EDITAVEIS_PERMITIDAS,
    HistoricoDocumento,
    Item,
    OrdemServico,
    STATUS_DOCUMENTO_CHOICES,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
)
from .utils import (
    gerar_pdf_relatorio_os,
    gerar_relatorio_excel_os,
    gerar_zip_documentos,
    processar_upload_lote,
)


def _obter_opcoes_responsaveis(os_obj=None) -> list[str]:
    """Combina CRIADOR_CHOICES, usuários cadastrados e responsáveis presentes na OS."""
    nomes = [nome for nome, _ in CRIADOR_CHOICES]
    for u in User.objects.all().order_by("first_name", "username"):
        nome = u.get_full_name().strip() or u.username
        if nome and nome not in nomes:
            nomes.append(nome)
    if os_obj is not None:
        existentes = (
            DocumentoItem.objects.filter(item__subconjunto__conjunto__os=os_obj)
            .exclude(responsavel__isnull=True)
            .exclude(responsavel="")
            .values_list("responsavel", flat=True)
            .distinct()
        )
        for r in existentes:
            if r not in nomes:
                nomes.append(r)
    return sorted(set(nomes), key=lambda s: s.lower())


def lista_os_view(request):
    ordens_qs = (
        OrdemServico.objects.select_related(
            "ordem_cadastros",
            "ordem_cadastros__cliente",
            "ordem_cadastros__maquina",
            "ordem_cadastros__maquina__usina",
            "usina",
        )
        .prefetch_related(
            "ordem_cadastros__usinas",
            "ordem_cadastros__maquinas__usina",
            "conjuntos__subconjuntos__itens__documentos",
        )
        .order_by("-criado_em")
    )

    ordens_data = []
    for o in ordens_qs:
        criado_local = timezone.localtime(o.criado_em) if o.criado_em else None
        total_conjuntos = 0
        total_docs = 0
        docs_criticos = 0
        for conj in o.conjuntos.all():
            total_conjuntos += 1
            for sub in conj.subconjuntos.all():
                for it in sub.itens.all():
                    for doc in it.documentos.all():
                        total_docs += 1
                        if doc.alerta_prazo == "red":
                            docs_criticos += 1

        oc = o.ordem_cadastros
        usinas_nomes = [u.nome for u in oc.usinas_escopo] if oc else []
        maquinas_series = [m.numero_serie for m in oc.maquinas_escopo] if oc else []
        tipos_servico = oc.tipos_servico_labels if oc else []
        componentes = oc.componentes_labels if oc else []

        ordens_data.append(
            {
                "id": o.id,
                "numero_os": o.numero_os,
                "nome_os": o.nome_os,
                "descricao": o.descricao or o.nome_os or "",
                "cliente": (
                    oc.cliente.nome
                    if (oc and oc.cliente)
                    else ""
                ),
                "usina_pasta": o.nome_usina_pasta,
                "caminho_projetos": o.caminho_projetos,
                "usinas": usinas_nomes,
                "maquinas": maquinas_series,
                "tipos_servico": tipos_servico,
                "componentes": componentes,
                "criado_por": o.criado_por or "",
                "criado_em_iso": criado_local.isoformat() if criado_local else "",
                "criado_em_br": criado_local.strftime("%d/%m/%Y %H:%M") if criado_local else "",
                "total_conjuntos": total_conjuntos,
                "total_documentos": total_docs,
                "docs_criticos": docs_criticos,
                "detalhe_url": reverse("organizador:detalhe_os", args=[o.id]),
                "editar_url": reverse("organizador:editar_os", args=[o.id]),
                "excluir_url": reverse("organizador:excluir_os", args=[o.id]),
            }
        )

    initial_data = {
        "ordens": ordens_data,
        "urls": {
            "portal_home": reverse("portal:home"),
            "nova_os": reverse("organizador:cadastrar_os"),
        },
    }
    return render(request, "organizador/lista_os.html", {"initial_data": initial_data})


@ensure_csrf_cookie
def detalhe_os_view(request, os_id):
    os_obj = get_object_or_404(
        OrdemServico.objects.select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina")
        .prefetch_related("conjuntos__subconjuntos__itens__documentos"),
        id=os_id,
    )

    conjuntos_data = []
    for conj in os_obj.conjuntos.all().order_by("acronimo_vv"):
        subconjuntos_data = []
        for sub in conj.subconjuntos.all().order_by("acronimo_uu"):
            itens_data = []
            for item in sub.itens.all().order_by("acronimo_tt"):
                docs_data = []
                for doc in item.documentos.all().order_by("tipo_documento"):
                    docs_data.append(
                        {
                            "id": doc.id,
                            "codigo_completo": doc.codigo_completo,
                            "nome_completo_formatado": doc.nome_completo_formatado,
                            "tipo_documento": doc.tipo_documento,
                            "tipo_documento_display": doc.get_tipo_documento_display(),
                            "revisao": doc.revisao,
                            "status": doc.status,
                            "responsavel": doc.responsavel or "",
                            "data_emissao_inicial_br": (
                                doc.data_emissao_inicial.strftime("%d/%m/%Y")
                                if doc.data_emissao_inicial
                                else ""
                            ),
                            "data_emissao_final_br": (
                                doc.data_emissao_final.strftime("%d/%m/%Y")
                                if doc.data_emissao_final
                                else ""
                            ),
                            "data_emissao_final_iso": (
                                doc.data_emissao_final.isoformat()
                                if doc.data_emissao_final
                                else ""
                            ),
                            "alerta_prazo": doc.alerta_prazo,
                            "tem_pdf": bool(doc.caminho_pdf),
                            "tem_editavel": bool(doc.caminho_editavel),
                            "tem_adicional": bool(doc.caminho_adicional),
                            "visualizar_pdf_url": reverse("organizador:visualizar_pdf", args=[doc.id]),
                            "baixar_pdf_url": reverse("organizador:baixar_arquivo", args=[doc.id, "pdf"]),
                            "baixar_editavel_url": reverse("organizador:baixar_arquivo", args=[doc.id, "editavel"]),
                            "baixar_adicional_url": reverse("organizador:baixar_arquivo", args=[doc.id, "adicional"]),
                            "gerenciar_url": reverse("organizador:gerenciar_documento_arquivos", args=[doc.id]),
                            "editar_url": reverse("organizador:editar_documento", args=[doc.id]),
                            "excluir_url": reverse("organizador:excluir_documento", args=[doc.id]),
                        }
                    )
                itens_data.append(
                    {
                        "id": item.id,
                        "acronimo_tt": item.acronimo_tt,
                        "titulo_3": item.titulo_3 or "",
                        "documentos": docs_data,
                        "novo_documento_url": reverse("organizador:cadastrar_documento", args=[item.id]),
                        "editar_url": reverse("organizador:editar_item", args=[item.id]),
                        "excluir_url": reverse("organizador:excluir_item", args=[item.id]),
                    }
                )
            subconjuntos_data.append(
                {
                    "id": sub.id,
                    "acronimo_uu": sub.acronimo_uu,
                    "titulo_2": sub.titulo_2 or "",
                    "itens": itens_data,
                    "novo_item_url": reverse("organizador:cadastrar_item", args=[sub.id]),
                    "editar_url": reverse("organizador:editar_subconjunto", args=[sub.id]),
                    "excluir_url": reverse("organizador:excluir_subconjunto", args=[sub.id]),
                }
            )
        sub_000_url = ""
        if conj.eh_modelo_2:
            sub_000 = next((s for s in conj.subconjuntos.all() if s.acronimo_uu == '000'), None)
            if sub_000 is None:
                sub_000 = Subconjunto.objects.create(
                    conjunto=conj,
                    acronimo_uu='000',
                    titulo_2='',
                    criado_por=conj.criado_por,
                )
            sub_000_url = reverse("organizador:cadastrar_item", args=[sub_000.id])
            if not any(sd["id"] == sub_000.id for sd in subconjuntos_data):
                subconjuntos_data.insert(
                    0,
                    {
                        "id": sub_000.id,
                        "acronimo_uu": sub_000.acronimo_uu,
                        "titulo_2": "",
                        "itens": [],
                        "novo_item_url": sub_000_url,
                        "editar_url": reverse("organizador:editar_subconjunto", args=[sub_000.id]),
                        "excluir_url": reverse("organizador:excluir_subconjunto", args=[sub_000.id]),
                    },
                )

        conjuntos_data.append(
            {
                "id": conj.id,
                "modelo_codigo": conj.modelo_codigo,
                "modelo_codigo_display": conj.get_modelo_codigo_display(),
                "acronimo_vv": conj.acronimo_vv,
                "titulo_1": conj.titulo_1 or "",
                "disciplina": conj.disciplina,
                "subconjuntos": subconjuntos_data,
                "novo_subconjunto_url": reverse("organizador:cadastrar_subconjunto", args=[conj.id]),
                "novo_item_url": sub_000_url,
                "editar_url": reverse("organizador:editar_conjunto", args=[conj.id]),
                "excluir_url": reverse("organizador:excluir_conjunto", args=[conj.id]),
            }
        )

    usuario_atual_nome = ""
    if request.user.is_authenticated:
        usuario_atual_nome = request.user.get_full_name().strip() or request.user.username

    oc = os_obj.ordem_cadastros
    initial_data = {
        "os": {
            "id": os_obj.id,
            "numero_os": os_obj.numero_os,
            "nome_os": os_obj.nome_os,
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
        },
        "conjuntos": conjuntos_data,
        "opcoes": {
            "status": [st for st, _ in STATUS_DOCUMENTO_CHOICES],
            "tipos_documento": [
                {"codigo": cod, "nome": nome} for cod, nome in TIPO_DOCUMENTO_CHOICES
            ],
            "responsaveis": _obter_opcoes_responsaveis(os_obj),
        },
        "usuario_atual_nome": usuario_atual_nome,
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

    return render(request, "organizador/detalhe_os.html", {"os": os_obj, "initial_data": initial_data})


def _montar_catalogo_os_cadastros() -> dict:
    """Retorna mapa {id: dados_principais} das OS oficiais para preview dinâmico no formulário."""
    ordens = (
        OrdemServicoCadastros.objects.select_related(
            "cliente",
            "maquina",
            "maquina__usina",
            "maquina__unidade_geradora",
        )
        .prefetch_related("usinas", "maquinas__usina", "maquinas__unidade_geradora")
        .order_by("-data_registro", "numero")
    )

    catalogo = {}
    for o in ordens:
        usinas_list = o.usinas_escopo
        maquinas_list = o.maquinas_escopo

        localizacao = (o.localizacao or "").strip()
        if not localizacao and usinas_list:
            locs = []
            for u in usinas_list:
                partes_loc = [p for p in [u.localizacao, u.estado] if p]
                if partes_loc:
                    txt = " / ".join(partes_loc)
                    if txt not in locs:
                        locs.append(txt)
            localizacao = "; ".join(locs)

        pot_total = o.potencia_total_kva

        catalogo[str(o.id)] = {
            "id": o.id,
            "numero": o.numero,
            "nome": o.nome or "",
            "operacao_url": f"{reverse('operacao:home')}?os={o.numero}",
            "cliente": o.cliente.nome if o.cliente else "",
            "tipo_planta": o.tipo_planta or "usina",
            "tipo_planta_display": o.get_tipo_planta_display() if o.tipo_planta else "Usina de Geração",
            "unidade_fabril": o.unidade_fabril or "",
            "tag_equipamento": o.tag_equipamento or "",
            "tipo_acionamento_display": o.get_tipo_acionamento_display() if o.tipo_acionamento else "",
            "tipos_servico": o.tipos_servico_labels,
            "tipo_servico": ", ".join(o.tipos_servico_labels),
            "componentes": o.componentes_labels,
            "localizacao": localizacao,
            "usinas": [
                {
                    "id": u.id,
                    "nome": u.nome,
                    "estado": u.estado or "",
                }
                for u in usinas_list
            ],
            "maquinas": [
                {
                    "numero_serie": m.numero_serie,
                    "tipo": m.get_tipo_display() if m.tipo else "",
                    "usina": m.usina.nome if m.usina else "",
                    "unidade_geradora": m.unidade_geradora.nome if m.unidade_geradora else "",
                    "potencia_kva": float(m.potencia_kva) if m.potencia_kva is not None else None,
                    "tensao_v": float(m.tensao_v) if m.tensao_v is not None else None,
                    "numero_polos": m.numero_polos,
                }
                for m in maquinas_list
            ],
            "potencia_total_kva": float(pot_total) if pot_total is not None else None,
        }
    return catalogo


def cadastrar_os(request):
    form = OrdemServicoForm(request.POST or None)
    if form.is_valid():
        os_obj = form.save()
        docs_selecionados = form.cleaned_data.get('documentos_iniciais', [])
        if docs_selecionados:
            criador_padrao = os_obj.criado_por or CRIADOR_CHOICES[0][0]
            modelo_inicial = form.cleaned_data.get('modelo_estrutura_inicial') or Conjunto.MODELO_1
            if modelo_inicial == Conjunto.MODELO_2:
                conjunto_padrao = Conjunto.objects.create(
                    os=os_obj,
                    modelo_codigo=Conjunto.MODELO_2,
                    acronimo_vv='001',
                    titulo_1='',
                    disciplina='MEC',
                    criado_por=criador_padrao,
                )
                subconjunto_padrao = conjunto_padrao.subconjuntos.get(acronimo_uu='000')
                item_padrao = Item.objects.create(
                    subconjunto=subconjunto_padrao,
                    acronimo_tt='001',
                    titulo_3='',
                    criado_por=criador_padrao,
                )
            else:
                conjunto_padrao = Conjunto.objects.create(
                    os=os_obj,
                    modelo_codigo=Conjunto.MODELO_1,
                    acronimo_vv='01',
                    titulo_1='',
                    disciplina='MEC',
                    criado_por=criador_padrao,
                )
                subconjunto_padrao = Subconjunto.objects.create(
                    conjunto=conjunto_padrao,
                    acronimo_uu='01',
                    titulo_2='',
                    criado_por=criador_padrao,
                )
                item_padrao = Item.objects.create(
                    subconjunto=subconjunto_padrao,
                    acronimo_tt='01',
                    titulo_3='',
                    criado_por=criador_padrao,
                )
            for tipo in docs_selecionados:
                eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                DocumentoItem.objects.create(
                    item=item_padrao,
                    tipo_documento=tipo,
                    esconder_titulo_2=eh_geral,
                    esconder_titulo_3=eh_geral,
                    criado_por=criador_padrao,
                )
        return redirect('organizador:detalhe_os', os_id=os_obj.id)
    return render(request, 'organizador/form_generico.html', {
        'form': form,
        'titulo': 'Nova Ordem de Serviço',
        'subtitulo': 'Vincule uma OS oficial para criar a estrutura documental e as pastas do projeto.',
        'voltar_url': reverse('organizador:lista_os'),
        'os_cadastros_info': _montar_catalogo_os_cadastros(),
    })


def editar_os(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    form = OrdemServicoForm(request.POST or None, instance=os_obj)
    if 'documentos_iniciais' in form.fields:
        del form.fields['documentos_iniciais']
    if 'modelo_estrutura_inicial' in form.fields:
        del form.fields['modelo_estrutura_inicial']
    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=os_obj.id)
    return render(request, 'organizador/form_generico.html', {
        'form': form,
        'titulo': f'Editar OS: {os_obj.numero_os}',
        'subtitulo': 'Atualize o vínculo, descrição ou criador desta organização documental.',
        'voltar_url': reverse('organizador:detalhe_os', args=[os_obj.id]),
        'os_cadastros_info': _montar_catalogo_os_cadastros(),
    })


def excluir_os(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    if request.method == 'POST':
        os_obj.delete()
        return redirect('organizador:lista_os')
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': os_obj.numero_os, 'tipo': 'Ordem de Serviço'})


# --- CONJUNTO / COMPONENTE ---
def _componentes_sugeridos_para_os(os_obj: OrdemServico) -> list[str]:
    """Combina componentes vinculados à OS oficial com a lista padrão de ComponenteMaquina."""
    sugeridos: list[str] = []
    if os_obj.ordem_cadastros:
        for lbl in os_obj.ordem_cadastros.componentes_labels:
            if lbl and lbl not in sugeridos:
                sugeridos.append(lbl)
    for _, lbl in OrdemServicoCadastros.COMPONENTE_MAQUINA_CHOICES:
        if lbl and lbl not in sugeridos:
            sugeridos.append(lbl)
    return sugeridos


def cadastrar_conjunto(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    form = ConjuntoForm(request.POST or None, initial={'os': os_obj}, os_pai=os_obj)
    if form.is_valid():
        conjunto = form.save(commit=False)
        conjunto.os = os_obj
        conjunto.save()
        return redirect('organizador:detalhe_os', os_id=os_obj.id)
    return render(request, 'organizador/form_generico.html', {
        'form': form,
        'titulo': f'Novo Conjunto / Componente (OS: {os_obj.numero_os})',
        'subtitulo': 'Escolha o modelo de codificação (Conjunto/Subconjunto/Item ou Componente/Item) e defina a nomenclatura.',
        'voltar_url': reverse('organizador:detalhe_os', args=[os_obj.id]),
        'conjunto_preview_info': {
            'numero_doc': os_obj.numero_doc,
            'nome_os': os_obj.nome_os,
            'componentes_sugeridos': _componentes_sugeridos_para_os(os_obj),
        },
    })


def editar_conjunto(request, pk):
    conjunto = get_object_or_404(Conjunto, pk=pk)
    form = ConjuntoForm(request.POST or None, instance=conjunto, os_pai=conjunto.os)
    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=conjunto.os.id)
    rotulo = "Componente" if conjunto.eh_modelo_2 else "Conjunto"
    return render(request, 'organizador/form_generico.html', {
        'form': form,
        'titulo': f'Editar {rotulo}: {conjunto.acronimo_vv}',
        'voltar_url': reverse('organizador:detalhe_os', args=[conjunto.os.id]),
        'conjunto_preview_info': {
            'numero_doc': conjunto.os.numero_doc,
            'nome_os': conjunto.os.nome_os,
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


# --- SUBCONJUNTO ---
def cadastrar_subconjunto(request, conjunto_id):
    conjunto = get_object_or_404(Conjunto, id=conjunto_id)
    if request.method == 'POST':
        form = SubconjuntoForm(request.POST, conjunto_pai=conjunto)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.conjunto = conjunto
            sub.save()
            return redirect('organizador:detalhe_os', os_id=conjunto.os.id)
    else:
        form = SubconjuntoForm(conjunto_pai=conjunto)
    return render(request, 'organizador/form_generico.html', {'form': form, 'titulo': f'Novo Subconjunto (Conjunto: {conjunto.acronimo_vv})'})


def editar_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto, pk=pk)
    form = SubconjuntoForm(request.POST or None, instance=sub)
    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=sub.conjunto.os.id)
    return render(request, 'organizador/form_generico.html', {'form': form, 'titulo': f'Editar Subconjunto: {sub.acronimo_uu}'})


def excluir_subconjunto(request, pk):
    sub = get_object_or_404(Subconjunto, pk=pk)
    os_id = sub.conjunto.os.id
    if request.method == 'POST':
        sub.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': sub.titulo_2 or sub.acronimo_uu, 'tipo': 'Subconjunto'})


# --- ITEM ---
def cadastrar_item(request, subconjunto_id):
    sub = get_object_or_404(Subconjunto, id=subconjunto_id)
    if request.method == 'POST':
        form = ItemForm(request.POST, subconjunto_pai=sub)
        if form.is_valid():
            item = form.save(commit=False)
            item.subconjunto = sub
            item.save()
            return redirect('organizador:detalhe_os', os_id=sub.conjunto.os.id)
    else:
        form = ItemForm(subconjunto_pai=sub)
    if sub.conjunto.eh_modelo_2:
        titulo_item = f'Novo Item (TTT) — Componente {sub.conjunto.acronimo_vv} ({sub.conjunto.titulo_1 or "Sem nome"})'
    else:
        titulo_item = f'Novo Item (Subconjunto: {sub.acronimo_uu})'
    return render(request, 'organizador/form_generico.html', {
        'form': form,
        'titulo': titulo_item,
        'voltar_url': reverse('organizador:detalhe_os', args=[sub.conjunto.os.id]),
    })


def editar_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    form = ItemForm(request.POST or None, instance=item)
    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=item.subconjunto.conjunto.os.id)
    return render(request, 'organizador/form_generico.html', {'form': form, 'titulo': f'Editar Item: {item.acronimo_tt}'})


def excluir_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    os_id = item.subconjunto.conjunto.os.id
    if request.method == 'POST':
        item.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': item.titulo_3 or item.acronimo_tt, 'tipo': 'Item'})


# --- DOCUMENTO (Informações) ---
def cadastrar_documento(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    form = DocumentoItemForm(request.POST or None, initial={'item': item})
    form.fields['item'].queryset = Item.objects.filter(id=item.id)

    if form.is_valid():
        doc = form.save(commit=False)
        doc.item = item
        doc.save()
        return redirect('organizador:detalhe_os', os_id=item.subconjunto.conjunto.os.id)
    return render(request, 'organizador/form_generico.html', {'form': form, 'titulo': f'Novo Documento para o Item {item.acronimo_tt}'})


def editar_documento(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    form = DocumentoItemForm(request.POST or None, instance=doc)
    form.fields['item'].queryset = Item.objects.filter(id=doc.item.id)

    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=doc.item.subconjunto.conjunto.os.id)
    return render(request, 'organizador/form_generico.html', {'form': form, 'titulo': f'Editar Informações do Documento: {doc.codigo_completo}'})


def excluir_documento(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    os_id = doc.item.subconjunto.conjunto.os.id
    if request.method == 'POST':
        doc.delete()
        return redirect('organizador:detalhe_os', os_id=os_id)
    return render(request, 'organizador/confirmar_exclusao.html', {'objeto': doc.codigo_completo, 'tipo': 'Documento'})


# --- GERENCIAR ARQUIVOS, STATUS, REVISÃO E HISTÓRICO ---
def _listar_arquivos_fisicos_documento(doc: DocumentoItem) -> list[str]:
    """
    Lista arquivos físicos na pasta do Tipo de Documento e nas subpastas por extensão (`.pdf`, `.docx`, `.sldprt`, etc.),
    SEM criar nenhuma pasta. Ignora subpastas `OBSOLETO`.
    """
    encontrados: list[str] = []
    pasta_tipo = doc.caminho_pasta
    if not pasta_tipo or not os.path.exists(pasta_tipo):
        return encontrados

    for entrada in os.listdir(pasta_tipo):
        if entrada.upper() == "OBSOLETO" or entrada.lower().startswith("backup-"):
            continue
        caminho_entrada = os.path.join(pasta_tipo, entrada)
        if os.path.isfile(caminho_entrada):
            encontrados.append(caminho_entrada)
        elif os.path.isdir(caminho_entrada):
            for sub_arq in os.listdir(caminho_entrada):
                if sub_arq.upper() == "OBSOLETO" or sub_arq.lower().startswith("backup-"):
                    continue
                caminho_sub = os.path.join(caminho_entrada, sub_arq)
                if os.path.isfile(caminho_sub):
                    encontrados.append(caminho_sub)
    return encontrados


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

        if not doc.caminho_editavel and nome_up == codigo_base and ext_lower in extensoes_editaveis_validas:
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
    erro_validacao = None

    status_antigo = doc.status
    revisao_antiga = doc.revisao
    responsavel_antigo = doc.responsavel

    _sincronizar_pasta_documento(doc)

    caminho_editavel_antigo = doc.caminho_editavel
    caminho_pdf_antigo = doc.caminho_pdf
    caminho_adicional_antigo = doc.caminho_adicional

    if request.method == 'POST':
        form = DocumentoArquivosForm(request.POST, request.FILES, instance=doc)
        if form.is_valid():
            documento = form.save(commit=False)

            if not request.FILES.get('upload_editavel'):
                documento.caminho_editavel = caminho_editavel_antigo
            if not request.FILES.get('upload_pdf'):
                documento.caminho_pdf = caminho_pdf_antigo
            if not request.FILES.get('upload_adicional'):
                documento.caminho_adicional = caminho_adicional_antigo

            status_alterado = documento.status != status_antigo
            revisao_alterada = documento.revisao != revisao_antiga

            tem_upload_novo = bool(
                request.FILES.get('upload_editavel')
                or request.FILES.get('upload_pdf')
                or request.FILES.get('upload_adicional')
            )

            try:
                if status_alterado:
                    novo_responsavel = request.POST.get('responsavel', '').strip()
                    if not novo_responsavel:
                        raise ValidationError(
                            "O status do documento foi alterado. É obrigatório selecionar um responsável."
                        )

                if (status_alterado or revisao_alterada) and not tem_upload_novo:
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
                            f"Você alterou o Status ou a Revisão ('{documento.revisao}'). "
                            f"Não é permitido prosseguir sem anexar o arquivo correspondente ao padrão '{documento.nome_arquivo_padrao}.ext' "
                            f"ou sem garantir que ele já esteja na pasta física."
                        )

                if request.FILES.get('upload_editavel'):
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

                acoes_realizadas = []
                if status_alterado:
                    acoes_realizadas.append(f"Alterou a etapa de '{status_antigo}' para '{documento.status}'")
                if revisao_alterada:
                    acoes_realizadas.append(f"Alterou a revisão de '{revisao_antiga}' para '{documento.revisao}'")
                if responsavel_antigo != documento.responsavel:
                    acoes_realizadas.append(
                        f"Alterou o responsável de '{responsavel_antigo or 'Nenhum'}' para '{documento.responsavel or 'Nenhum'}'"
                    )
                if request.FILES.get('upload_editavel'):
                    acoes_realizadas.append("Fez upload de um novo arquivo Editável")
                if request.FILES.get('upload_pdf'):
                    acoes_realizadas.append("Fez upload de um novo arquivo PDF")
                if request.FILES.get('upload_adicional'):
                    acoes_realizadas.append("Fez upload de um novo arquivo Adicional")

                if acoes_realizadas:
                    HistoricoDocumento.objects.create(
                        documento=documento,
                        usuario=request.user if request.user.is_authenticated else None,
                        acao=" | ".join(acoes_realizadas),
                    )

                return redirect('organizador:detalhe_os', os_id=doc.item.subconjunto.conjunto.os.id)

            except ValidationError as e:
                erro_validacao = e.message if hasattr(e, 'message') else (e.messages[0] if hasattr(e, 'messages') else str(e))
    else:
        form = DocumentoArquivosForm(instance=doc)

    return render(request, 'organizador/form_gerenciar_arquivos.html', {
        'form': form,
        'doc': doc,
        'historico': doc.historico.select_related('usuario').all(),
        'erro_validacao': erro_validacao,
        'titulo': f'Gerenciar Arquivos e Status - {doc.codigo_completo}',
    })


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


# --- RELATÓRIOS E OPERAÇÕES EM LOTE ---
def exportar_relatorio_excel(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    wb = gerar_relatorio_excel_os(os_obj)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    agora = datetime.now().strftime("%d-%m-%Y - %Hh%M")
    nome_base = (os_obj.nome_os or os_obj.descricao or f"{os_obj.numero_os}").upper()
    response['Content-Disposition'] = f'attachment; filename="{nome_base} - {agora}.xlsx"'

    wb.save(response)
    return response


def exportar_relatorio_pdf(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    pdf_bytes = gerar_pdf_relatorio_os(os_obj)

    if not pdf_bytes:
        return HttpResponse(
            "Erro ao gerar o PDF ou a Ordem de Serviço não possui documentos cadastrados.",
            status=400,
        )

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    agora = datetime.now().strftime("%d-%m-%Y_%Hh%M")
    response['Content-Disposition'] = f'attachment; filename="RELATORIO_{os_obj.numero_os}_{agora}.pdf"'
    return response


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
        'responsaveis': _obter_opcoes_responsaveis(os_obj),
    }
    return render(request, 'organizador/upload_lote.html', context)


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
    criador_padrao = (
        (request.user.get_full_name().strip() or request.user.username)
        if request.user.is_authenticated
        else ""
    )
    if criador_padrao not in [c[0] for c in CRIADOR_CHOICES]:
        criador_padrao = os_obj.criado_por or CRIADOR_CHOICES[0][0]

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
            "criadores_choices": CRIADOR_CHOICES,
            "criado_por_sel": criado_por_sel,
        },
    )
