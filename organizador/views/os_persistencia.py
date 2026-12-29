"""Persistência de Ordens de Serviço com hierarquia inicial, cadastro, edição e exclusão."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from portal.projetos.contexto import ordem_por_parametro, url_secao
from portal.projetos.layout import preparar_layout

from ..forms import OrdemServicoForm
from ..models import (
    CRIADOR_CHOICES,
    Conjunto,
    DISCIPLINA_CHOICES,
    DocumentoItem,
    Item,
    MODELO_CODIGO_CHOICES,
    OrdemServico,
    REVISAO_CHOICES,
    STATUS_DOCUMENTO_CHOICES,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
    garantir_pasta,
    obter_choices_usuarios,
)
from .os_payload import (
    _parse_disciplinas_docs_payload,
    _parse_hierarquia_os_payload,
    _parse_responsaveis_docs_payload,
)
from .os_serializacao import (
    _montar_catalogo_os_cadastros,
    _nome_usuario_logado,
)


def _formatar_validation_error(exc: ValidationError) -> list[str]:
    if hasattr(exc, "message_dict"):
        msgs = []
        for campo, lista in exc.message_dict.items():
            for msg in lista:
                msgs.append(msg if campo == "__all__" else f"{campo}: {msg}")
        return msgs
    return list(exc.messages)


def _salvar_os_com_hierarquia(
    form: OrdemServicoForm,
    hierarquia: list[dict],
    docs_selecionados: list[str],
    responsaveis_docs: dict[str, str],
    disciplinas_docs: dict[str, str],
    usuario_logado: str,
) -> OrdemServico:
    docs_unicos = list(dict.fromkeys(docs_selecionados or []))
    mapa_resp = responsaveis_docs or {}
    mapa_disc = disciplinas_docs or {}

    with transaction.atomic():
        os_obj = form.save(commit=False)
        os_obj._skip_fs_sync = True
        os_obj.save()
        criador_padrao = os_obj.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]

        if hierarquia:
            itens_criados: list[tuple[Item, str, list[str]]] = []
            algum_item_com_docs_proprios = False
            for conj_data in hierarquia:
                conj = Conjunto(
                    os=os_obj,
                    acronimo_vv=conj_data["acronimo_vv"],
                    titulo_1=conj_data["titulo_1"] or None,
                    disciplina=conj_data["disciplina"],
                    criado_por=criador_padrao,
                )
                conj.save()
                if os_obj.eh_modelo_2:
                    sub_000, _ = Subconjunto.objects.get_or_create(
                        conjunto=conj,
                        acronimo_uu="000",
                        defaults={"titulo_2": "", "criado_por": criador_padrao},
                    )
                    for it_data in conj_data.get("itens", []):
                        it = Item(
                            subconjunto=sub_000,
                            acronimo_tt=it_data["acronimo_tt"],
                            titulo_3=it_data["titulo_3"] or None,
                            criado_por=criador_padrao,
                        )
                        it.save()
                        tipos_it = list(dict.fromkeys(it_data.get("tipos_doc") or []))
                        if tipos_it:
                            algum_item_com_docs_proprios = True
                        itens_criados.append((it, f"{conj.acronimo_vv}|000|{it.acronimo_tt}", tipos_it))
                else:
                    for sub_data in conj_data.get("subconjuntos", []):
                        sub = Subconjunto(
                            conjunto=conj,
                            acronimo_uu=sub_data["acronimo_uu"],
                            titulo_2=sub_data["titulo_2"] or None,
                            criado_por=criador_padrao,
                        )
                        sub.save()
                        for it_data in sub_data.get("itens", []):
                            it = Item(
                                subconjunto=sub,
                                acronimo_tt=it_data["acronimo_tt"],
                                titulo_3=it_data["titulo_3"] or None,
                                criado_por=criador_padrao,
                            )
                            it.save()
                            tipos_it = list(dict.fromkeys(it_data.get("tipos_doc") or []))
                            if tipos_it:
                                algum_item_com_docs_proprios = True
                            itens_criados.append((it, f"{conj.acronimo_vv}|{sub.acronimo_uu}|{it.acronimo_tt}", tipos_it))

            for it, item_key, tipos_it in itens_criados:
                tipos_a_criar = tipos_it if algum_item_com_docs_proprios else docs_unicos
                for tipo in tipos_a_criar:
                    eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                    chave_doc = f"{item_key}::{tipo}"
                    resp_doc = mapa_resp.get(chave_doc) or None
                    disc_doc = mapa_disc.get(chave_doc) or "MEC"
                    doc = DocumentoItem(
                        item=it,
                        tipo_documento=tipo,
                        disciplina=disc_doc,
                        responsavel=resp_doc,
                        esconder_titulo_2=eh_geral,
                        esconder_titulo_3=eh_geral,
                        criado_por=criador_padrao,
                    )
                    doc.save()
        elif docs_unicos:
            if os_obj.eh_modelo_2:
                conjunto_padrao = Conjunto.objects.create(
                    os=os_obj,
                    acronimo_vv="001",
                    titulo_1="",
                    disciplina="MEC",
                    criado_por=criador_padrao,
                )
                subconjunto_padrao = conjunto_padrao.subconjuntos.get(acronimo_uu="000")
                item_padrao = Item.objects.create(
                    subconjunto=subconjunto_padrao,
                    acronimo_tt="001",
                    titulo_3="",
                    criado_por=criador_padrao,
                )
                item_key_padrao = "001|000|001"
            else:
                conjunto_padrao = Conjunto.objects.create(
                    os=os_obj,
                    acronimo_vv="01",
                    titulo_1="",
                    disciplina="MEC",
                    criado_por=criador_padrao,
                )
                subconjunto_padrao = Subconjunto.objects.create(
                    conjunto=conjunto_padrao,
                    acronimo_uu="01",
                    titulo_2="",
                    criado_por=criador_padrao,
                )
                item_padrao = Item.objects.create(
                    subconjunto=subconjunto_padrao,
                    acronimo_tt="01",
                    titulo_3="",
                    criado_por=criador_padrao,
                )
                item_key_padrao = "01|01|01"
            for tipo in docs_unicos:
                eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                chave_doc = f"{item_key_padrao}::{tipo}"
                resp_doc = mapa_resp.get(chave_doc) or None
                disc_doc = mapa_disc.get(chave_doc) or "MEC"
                doc = DocumentoItem(
                    item=item_padrao,
                    tipo_documento=tipo,
                    disciplina=disc_doc,
                    responsavel=resp_doc,
                    esconder_titulo_2=eh_geral,
                    esconder_titulo_3=eh_geral,
                    criado_por=criador_padrao,
                )
                doc.save()

    garantir_pasta(os_obj.caminho_projetos)
    garantir_pasta(os_obj.caminho_backups)
    return os_obj


def cadastrar_os(request):
    initial = {}
    usuario_logado = _nome_usuario_logado(request)
    if usuario_logado:
        initial["criado_por"] = usuario_logado
    form = OrdemServicoForm(request.POST or None, initial=initial)
    hierarquia_inicial: list[dict] = []
    responsaveis_docs_inicial: dict[str, str] = {}
    disciplinas_docs_inicial: dict[str, str] = {}

    if request.method == "POST":
        modelo_post = request.POST.get("modelo_codigo") or OrdemServico.MODELO_1
        eh_m2_post = modelo_post == OrdemServico.MODELO_2
        raw_hierarquia = request.POST.get("hierarquia_os_payload", "")
        raw_responsaveis = request.POST.get("responsaveis_docs_payload", "")
        raw_disciplinas = request.POST.get("disciplinas_docs_payload", "")
        hierarquia, erros_hierarquia = _parse_hierarquia_os_payload(raw_hierarquia, eh_m2_post)
        responsaveis_docs, erros_resp = _parse_responsaveis_docs_payload(raw_responsaveis)
        disciplinas_docs, erros_disc = _parse_disciplinas_docs_payload(raw_disciplinas)
        hierarquia_inicial = hierarquia
        responsaveis_docs_inicial = responsaveis_docs
        disciplinas_docs_inicial = disciplinas_docs
        erros_extras = erros_hierarquia + erros_resp + erros_disc
        for err in erros_extras:
            form.add_error(None, err)
        if form.is_valid() and not erros_extras:
            try:
                docs_selecionados = form.cleaned_data.get("documentos_iniciais", [])
                os_obj = _salvar_os_com_hierarquia(
                    form,
                    hierarquia,
                    docs_selecionados,
                    responsaveis_docs,
                    disciplinas_docs,
                    usuario_logado,
                )
                return redirect("organizador:detalhe_os", os_id=os_obj.id)
            except ValidationError as exc:
                form.instance.pk = None
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)
            except IntegrityError:
                form.instance.pk = None
                form.add_error(
                    None,
                    "Não foi possível concluir o cadastro da OS por conflito de integridade nos dados. "
                    "Nenhuma alteração parcial foi salva; revise os códigos informados e tente novamente.",
                )

    responsaveis_choices = [
        {"value": v, "label": l}
        for v, l in obter_choices_usuarios(incluir_vazio=False, incluir_legado=False)
    ]
    os_cadastros_dict = _montar_catalogo_os_cadastros()
    os_cadastros_lista = []
    for obj in form.fields["ordem_cadastros"].queryset:
        info = os_cadastros_dict.get(str(obj.id), {})
        cliente_nome = obj.cliente.nome if obj.cliente else "Sem cliente"
        nome_os = f" - {obj.nome}" if obj.nome else ""
        os_cadastros_lista.append({
            **info,
            "id": str(obj.id),
            "label": f"{obj.numero}{nome_os} ({cliente_nome})",
        })

    erros_form: list[str] = []
    for err in form.non_field_errors():
        erros_form.append(str(err))
    for field_name, field_errs in form.errors.items():
        if field_name == "__all__":
            continue
        label_campo = form.fields[field_name].label if field_name in form.fields else field_name
        for err in field_errs:
            erros_form.append(f"{label_campo}: {err}")

    valores_iniciais = {
        "ordem_cadastros": str(request.POST.get("ordem_cadastros") or ""),
        "usina": str(request.POST.get("usina") or ""),
        "modelo_codigo": str(request.POST.get("modelo_codigo") or OrdemServico.MODELO_1),
        "descricao": str(request.POST.get("descricao") or ""),
        "criado_por": str(request.POST.get("criado_por") or usuario_logado or ""),
        "documentos_iniciais": list(request.POST.getlist("documentos_iniciais")) if request.method == "POST" else [],
        "hierarquia": hierarquia_inicial,
        "responsaveis_docs": responsaveis_docs_inicial,
        "disciplinas_docs": disciplinas_docs_inicial,
    }

    react_os_initial_data = {
        "csrf_token": get_token(request),
        "post_url": reverse("organizador:cadastrar_os"),
        "voltar_url": reverse("organizador:lista_os"),
        "titulo": "Nova Ordem de Serviço",
        "subtitulo": "Vincule uma OS oficial, defina o modelo de estruturação, monte a árvore e atribua os responsáveis.",
        "os_cadastros": os_cadastros_lista,
        "modelos": [{"value": c, "label": l} for c, l in MODELO_CODIGO_CHOICES],
        "disciplinas": [{"value": c, "label": l} for c, l in DISCIPLINA_CHOICES],
        "usuarios": responsaveis_choices,
        "tipos_documento": [{"codigo": c, "nome": n} for c, n in TIPO_DOCUMENTO_CHOICES],
        "status_opcoes": [c for c, _ in STATUS_DOCUMENTO_CHOICES],
        "revisao_opcoes": [c for c, _ in REVISAO_CHOICES],
        "valores_iniciais": valores_iniciais,
        "erros": erros_form,
    }

    return render(request, "organizador/os_form.html", {
        "form": form,
        "titulo": "Nova Ordem de Serviço",
        "subtitulo": "Vincule uma OS oficial, defina o modelo de estruturação, monte a árvore e atribua os responsáveis.",
        "voltar_url": reverse("organizador:lista_os"),
        "react_os_initial_data": react_os_initial_data,
    })


def editar_os(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    ordem_projeto = ordem_por_parametro(request)
    if ordem_projeto and os_obj.ordem_cadastros_id != ordem_projeto.pk:
        raise Http404("O acervo não pertence à OS informada.")
    form = OrdemServicoForm(request.POST or None, instance=os_obj)
    if ordem_projeto:
        preparar_layout(request, "documentos", ordem_projeto)
        form.fields["ordem_cadastros"].disabled = True
    voltar_url = (
        url_secao("documentos", ordem_projeto.pk) if ordem_projeto
        else reverse("organizador:detalhe_os", args=[os_obj.pk])
    )
    if "documentos_iniciais" in form.fields:
        del form.fields["documentos_iniciais"]
    if form.is_valid():
        form.save()
        return redirect(voltar_url)
    return render(request, "organizador/os_form.html", {
        "form": form,
        "titulo": f"Editar OS: {os_obj.numero_os}",
        "subtitulo": "Atualize o vínculo, modelo de estruturação (se ainda não houver itens), descrição ou criador.",
        "voltar_url": voltar_url,
        "os_cadastros_info": _montar_catalogo_os_cadastros(),
    })


def excluir_os(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    if request.method == "POST":
        os_obj.delete()
        return redirect("organizador:lista_os")
    return render(request, "organizador/confirmar_exclusao.html", {"objeto": os_obj.numero_os, "tipo": "Ordem de Serviço"})
