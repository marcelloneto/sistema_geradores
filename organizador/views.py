import base64
import glob
import json
import os
import socket
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count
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
    ArquivoAdicionalDocumento,
    CRIADOR_CHOICES,
    Conjunto,
    DISCIPLINA_CHOICES,
    DocumentoItem,
    EXTENSOES_EDITAVEIS_PERMITIDAS,
    HistoricoDocumento,
    Item,
    ItemListaMaterialDocumento,
    MODELO_CODIGO_CHOICES,
    OrdemServico,
    REVISAO_CHOICES,
    REVISOES_VALIDAS,
    STATUS_DOCUMENTO_CHOICES,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
    extrair_revisao_nome_arquivo,
    obter_choices_usuarios,
)
from .extrator_lm import extrair_lista_materiais_pdf
from .sync_fs import podar_pastas_vazias
from .utils import (
    gerar_pdf_relatorio_os,
    gerar_relatorio_excel_os,
    gerar_zip_documentos,
    processar_upload_lote,
)


def _nome_usuario_logado(request) -> str:
    if request.user.is_authenticated:
        return request.user.get_full_name().strip() or request.user.username
    return ""


def _obter_opcoes_responsaveis(os_obj=None) -> list[str]:
    """Retorna apenas os usuários ativos cadastrados no sistema disponíveis como responsáveis."""
    return [valor for valor, _ in obter_choices_usuarios(incluir_vazio=False, incluir_legado=False)]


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


def _eh_requisicao_json(request) -> bool:
    accept = request.headers.get("Accept", "")
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in accept
        or request.GET.get("format") == "json"
    )


def _extrair_erros_form(form) -> list[str]:
    erros: list[str] = []
    for err in form.non_field_errors():
        erros.append(str(err))
    for field_name, field_errs in form.errors.items():
        if field_name == "__all__":
            continue
        label_campo = form.fields[field_name].label if field_name in form.fields else field_name
        for err in field_errs:
            erros.append(f"{label_campo}: {err}")
    return erros


def _serializar_conjuntos_os(os_obj: OrdemServico) -> list[dict]:
    os_fresh = (
        OrdemServico.objects.select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina")
        .prefetch_related("conjuntos__subconjuntos__itens__documentos__arquivos_adicionais")
        .get(pk=os_obj.pk)
    )
    conjuntos_data = []
    for conj in os_fresh.conjuntos.all().order_by("acronimo_vv"):
        subconjuntos_data = []
        for sub in conj.subconjuntos.all().order_by("acronimo_uu"):
            itens_data = []
            for item in sub.itens.all().order_by("acronimo_tt"):
                docs_data = []
                for doc in item.documentos.all().order_by("tipo_documento"):
                    adicionais_list = [
                        {
                            "id": ad.id,
                            "finalidade": ad.finalidade,
                            "finalidade_display": ad.get_finalidade_display(),
                            "nome_arquivo": ad.nome_arquivo,
                            "descricao": ad.descricao or "",
                            "baixar_url": reverse("organizador:baixar_arquivo_adicional", args=[doc.id, ad.id]),
                        }
                        for ad in doc.arquivos_adicionais.all()
                        if ad.caminho_arquivo
                    ]
                    docs_data.append(
                        {
                            "id": doc.id,
                            "codigo_completo": doc.codigo_completo,
                            "nome_completo_formatado": doc.nome_completo_formatado,
                            "tipo_documento": doc.tipo_documento,
                            "tipo_documento_display": doc.get_tipo_documento_display(),
                            "disciplina": doc.disciplina,
                            "disciplina_display": doc.get_disciplina_display(),
                            "revisao": doc.revisao,
                            "status": doc.status,
                            "responsavel": doc.responsavel or "",
                            "criado_por": doc.criado_por or "",
                            "esconder_titulo_2": bool(doc.esconder_titulo_2),
                            "esconder_titulo_3": bool(doc.esconder_titulo_3),
                            "titulo_2_custom": doc.titulo_2_custom or "",
                            "titulo_3_custom": doc.titulo_3_custom or "",
                            "data_emissao_inicial_br": (
                                doc.data_emissao_inicial.strftime("%d/%m/%Y")
                                if doc.data_emissao_inicial
                                else ""
                            ),
                            "data_emissao_inicial_iso": (
                                doc.data_emissao_inicial.isoformat()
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
                            "tem_editavel": bool(doc.caminho_editavel) and not doc.eh_desenho_tecnico,
                            "eh_desenho_tecnico": doc.eh_desenho_tecnico,
                            "tem_modelo_3d": bool(doc.caminho_modelo_3d),
                            "modelo_3d_nome": doc.nome_modelo_3d_atual,
                            "modelo_3d_caminho": doc.caminho_modelo_3d or "",
                            "tem_detalhamento_2d": bool(doc.caminho_detalhamento_2d),
                            "detalhamento_2d_nome": doc.nome_detalhamento_2d_atual,
                            "detalhamento_2d_caminho": doc.caminho_detalhamento_2d or "",
                            "abrir_modelo_3d_url": reverse("organizador:abrir_arquivo_cad", args=[doc.id, "modelo_3d"]),
                            "atalho_modelo_3d_url": reverse("organizador:baixar_atalho_cad", args=[doc.id, "modelo_3d"]),
                            "abrir_detalhamento_2d_url": reverse("organizador:abrir_arquivo_cad", args=[doc.id, "detalhamento_2d"]),
                            "atalho_detalhamento_2d_url": reverse("organizador:baixar_atalho_cad", args=[doc.id, "detalhamento_2d"]),
                            "tem_adicional": bool(doc.caminho_adicional or adicionais_list),
                            "adicionais": adicionais_list,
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
                        "criado_por": item.criado_por or "",
                        "subconjunto_id": sub.id,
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
                    "criado_por": sub.criado_por or "",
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
                        "criado_por": sub_000.criado_por or "",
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
                "criado_por": conj.criado_por or "",
                "subconjuntos": subconjuntos_data,
                "novo_subconjunto_url": reverse("organizador:cadastrar_subconjunto", args=[conj.id]),
                "novo_item_url": sub_000_url,
                "editar_url": reverse("organizador:editar_conjunto", args=[conj.id]),
                "excluir_url": reverse("organizador:excluir_conjunto", args=[conj.id]),
            }
        )
    return conjuntos_data


@ensure_csrf_cookie
def detalhe_os_view(request, os_id):
    os_obj = get_object_or_404(
        OrdemServico.objects.select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina"),
        id=os_id,
    )
    conjuntos_data = _serializar_conjuntos_os(os_obj)

    usuario_atual_nome = ""
    if request.user.is_authenticated:
        usuario_atual_nome = request.user.get_full_name().strip() or request.user.username

    oc = os_obj.ordem_cadastros
    initial_data = {
        "os": {
            "id": os_obj.id,
            "numero_os": os_obj.numero_os,
            "numero_doc": os_obj.numero_doc,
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
            "modelo_codigo": os_obj.modelo_codigo,
            "modelo_codigo_display": os_obj.get_modelo_codigo_display(),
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


def _parse_hierarquia_os_payload(raw_payload: str, eh_modelo_2: bool) -> tuple[list[dict], list[str]]:
    """Valida e normaliza a árvore opcional (Conjunto/Componente -> Subconjunto -> Item) na criação da OS."""
    texto = (raw_payload or "").strip()
    if not texto:
        return [], []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return [], ["Os dados da hierarquia inicial estão em formato JSON inválido."]
    if not isinstance(dados, list):
        return [], ["Estrutura inválida para a hierarquia inicial da OS."]

    disciplinas_validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    tipos_doc_validos = {cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
    rotulo_conj = "Componente (VVV)" if eh_modelo_2 else "Conjunto (VV)"

    def _normalizar_tipos_doc(raw_tipos, contexto_err: str) -> list[str]:
        if not isinstance(raw_tipos, list):
            return []
        out: list[str] = []
        for t in raw_tipos:
            cod_t = str(t or "").strip()
            if not cod_t:
                continue
            if cod_t not in tipos_doc_validos:
                erros.append(f"{contexto_err}: tipo de documento '{cod_t}' inválido.")
            elif cod_t not in out:
                out.append(cod_t)
        return out
    arvore: list[dict] = []
    erros: list[str] = []
    vv_vistos: set[str] = set()
    t1_vistos: set[str] = set()

    for idx_c, raw_c in enumerate(dados, start=1):
        if not isinstance(raw_c, dict):
            continue
        acronimo_vv = str(raw_c.get("acronimo_vv") or "").strip()
        titulo_1 = str(raw_c.get("titulo_1") or "").strip()
        disciplina = str(raw_c.get("disciplina") or "MEC").strip() or "MEC"
        if disciplina not in disciplinas_validas:
            disciplina = "MEC"

        raw_subs = raw_c.get("subconjuntos") if isinstance(raw_c.get("subconjuntos"), list) else []
        raw_itens_m2 = raw_c.get("itens") if isinstance(raw_c.get("itens"), list) else []

        if not acronimo_vv and not titulo_1 and not raw_subs and not raw_itens_m2:
            continue

        if not acronimo_vv:
            erros.append(f"{rotulo_conj} #{idx_c}: informe o número.")
        else:
            chave_vv = acronimo_vv.lower()
            if chave_vv in vv_vistos:
                erros.append(f"{rotulo_conj} '{acronimo_vv}': número duplicado na hierarquia.")
            vv_vistos.add(chave_vv)

        if titulo_1:
            chave_t1 = titulo_1.lower()
            if chave_t1 in t1_vistos:
                erros.append(f"{rotulo_conj} '{titulo_1}': nome duplicado na hierarquia.")
            t1_vistos.add(chave_t1)

        if eh_modelo_2:
            itens_norm: list[dict] = []
            tt_vistos: set[str] = set()
            t3_vistos: set[str] = set()
            for idx_i, raw_i in enumerate(raw_itens_m2, start=1):
                if not isinstance(raw_i, dict):
                    continue
                acronimo_tt = str(raw_i.get("acronimo_tt") or "").strip()
                titulo_3 = str(raw_i.get("titulo_3") or "").strip()
                tipos_doc_i = _normalizar_tipos_doc(
                    raw_i.get("tipos_doc"),
                    f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item '{acronimo_tt or idx_i}'",
                )
                if not acronimo_tt and not titulo_3 and not tipos_doc_i:
                    continue
                if not acronimo_tt:
                    erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item #{idx_i}: informe o número (TTT).")
                else:
                    chave_tt = acronimo_tt.lower()
                    if chave_tt in tt_vistos:
                        erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}': Item '{acronimo_tt}' duplicado.")
                    tt_vistos.add(chave_tt)
                if titulo_3:
                    chave_t3 = titulo_3.lower()
                    if chave_t3 in t3_vistos:
                        erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}': nome de Item '{titulo_3}' duplicado.")
                    t3_vistos.add(chave_t3)
                itens_norm.append({"acronimo_tt": acronimo_tt, "titulo_3": titulo_3, "tipos_doc": tipos_doc_i})

            arvore.append({
                "acronimo_vv": acronimo_vv,
                "titulo_1": titulo_1,
                "disciplina": disciplina,
                "itens": itens_norm,
            })
        else:
            subs_norm: list[dict] = []
            uu_vistos: set[str] = set()
            t2_vistos: set[str] = set()
            for idx_s, raw_s in enumerate(raw_subs, start=1):
                if not isinstance(raw_s, dict):
                    continue
                acronimo_uu = str(raw_s.get("acronimo_uu") or "").strip()
                titulo_2 = str(raw_s.get("titulo_2") or "").strip()
                raw_itens_s = raw_s.get("itens") if isinstance(raw_s.get("itens"), list) else []
                if not acronimo_uu and not titulo_2 and not raw_itens_s:
                    continue
                if not acronimo_uu:
                    erros.append(f"Conjunto '{acronimo_vv or idx_c}' — Subconjunto #{idx_s}: informe o número (UU).")
                else:
                    if acronimo_uu == "000":
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': código '000' é reservado para Modelo 2.")
                    chave_uu = acronimo_uu.lower()
                    if chave_uu in uu_vistos:
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': Subconjunto '{acronimo_uu}' duplicado.")
                    uu_vistos.add(chave_uu)
                if titulo_2:
                    chave_t2 = titulo_2.lower()
                    if chave_t2 in t2_vistos:
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': nome de Subconjunto '{titulo_2}' duplicado.")
                    t2_vistos.add(chave_t2)

                itens_norm = []
                tt_vistos = set()
                t3_vistos = set()
                for idx_i, raw_i in enumerate(raw_itens_s, start=1):
                    if not isinstance(raw_i, dict):
                        continue
                    acronimo_tt = str(raw_i.get("acronimo_tt") or "").strip()
                    titulo_3 = str(raw_i.get("titulo_3") or "").strip()
                    tipos_doc_i = _normalizar_tipos_doc(
                        raw_i.get("tipos_doc"),
                        f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item '{acronimo_tt or idx_i}'",
                    )
                    if not acronimo_tt and not titulo_3 and not tipos_doc_i:
                        continue
                    if not acronimo_tt:
                        erros.append(
                            f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item #{idx_i}: informe o número (TT)."
                        )
                    else:
                        chave_tt = acronimo_tt.lower()
                        if chave_tt in tt_vistos:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}': Item '{acronimo_tt}' duplicado."
                            )
                        tt_vistos.add(chave_tt)
                    if titulo_3:
                        chave_t3 = titulo_3.lower()
                        if chave_t3 in t3_vistos:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}': nome de Item '{titulo_3}' duplicado."
                            )
                        t3_vistos.add(chave_t3)
                    itens_norm.append({"acronimo_tt": acronimo_tt, "titulo_3": titulo_3, "tipos_doc": tipos_doc_i})

                subs_norm.append({
                    "acronimo_uu": acronimo_uu,
                    "titulo_2": titulo_2,
                    "itens": itens_norm,
                })

            arvore.append({
                "acronimo_vv": acronimo_vv,
                "titulo_1": titulo_1,
                "disciplina": disciplina,
                "subconjuntos": subs_norm,
            })

    return arvore, erros


def _parse_responsaveis_docs_payload(raw_payload: str) -> tuple[dict[str, str], list[str]]:
    """Valida e normaliza o mapa JSON `{ 'vv|uu|tt::TIPO': 'Responsavel' }`."""
    texto = (raw_payload or "").strip()
    if not texto:
        return {}, []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return {}, ["Os dados de responsáveis por documento estão em formato JSON inválido."]
    if not isinstance(dados, dict):
        return {}, ["Estrutura inválida para os responsáveis por documento."]
    mapa: dict[str, str] = {}
    for k, v in dados.items():
        chave = str(k or "").strip()
        resp = str(v or "").strip()
        if chave and resp:
            mapa[chave] = resp
    return mapa, []


def _parse_disciplinas_docs_payload(raw_payload: str) -> tuple[dict[str, str], list[str]]:
    """Valida e normaliza o mapa JSON `{ 'vv|uu|tt::TIPO': 'MEC'|'ELE'|'GER' }`."""
    texto = (raw_payload or "").strip()
    if not texto:
        return {}, []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return {}, ["Os dados de disciplinas por documento estão em formato JSON inválido."]
    if not isinstance(dados, dict):
        return {}, ["Estrutura inválida para as disciplinas por documento."]
    validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    mapa: dict[str, str] = {}
    for k, v in dados.items():
        chave = str(k or "").strip()
        disc = str(v or "").strip().upper()
        if chave and disc in validas:
            mapa[chave] = disc
    return mapa, []


@transaction.atomic
def _salvar_os_com_hierarquia(
    form: OrdemServicoForm,
    hierarquia: list[dict],
    docs_selecionados: list[str],
    responsaveis_docs: dict[str, str],
    disciplinas_docs: dict[str, str],
    usuario_logado: str,
) -> OrdemServico:
    os_obj = form.save()
    criador_padrao = os_obj.criado_por or usuario_logado or CRIADOR_CHOICES[0][0]
    mapa_resp = responsaveis_docs or {}
    mapa_disc = disciplinas_docs or {}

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
                    tipos_it = it_data.get("tipos_doc") or []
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
                        tipos_it = it_data.get("tipos_doc") or []
                        if tipos_it:
                            algum_item_com_docs_proprios = True
                        itens_criados.append((it, f"{conj.acronimo_vv}|{sub.acronimo_uu}|{it.acronimo_tt}", tipos_it))

        for it, item_key, tipos_it in itens_criados:
            tipos_a_criar = tipos_it if algum_item_com_docs_proprios else list(docs_selecionados or [])
            for tipo in tipos_a_criar:
                eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
                chave_doc = f"{item_key}::{tipo}"
                resp_doc = mapa_resp.get(chave_doc) or None
                disc_doc = mapa_disc.get(chave_doc) or 'MEC'
                doc = DocumentoItem(
                    item=it,
                    tipo_documento=tipo,
                    disciplina=disc_doc,
                    responsavel=resp_doc,
                    esconder_titulo_2=eh_geral,
                    esconder_titulo_3=eh_geral,
                    criado_por=criador_padrao,
                )
                doc.full_clean()
                doc.save()
    elif docs_selecionados:
        if os_obj.eh_modelo_2:
            conjunto_padrao = Conjunto.objects.create(
                os=os_obj,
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
            item_key_padrao = '001|000|001'
        else:
            conjunto_padrao = Conjunto.objects.create(
                os=os_obj,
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
            item_key_padrao = '01|01|01'
        for tipo in docs_selecionados:
            eh_geral = tipo in TIPOS_DOCUMENTO_GERAIS
            chave_doc = f"{item_key_padrao}::{tipo}"
            resp_doc = mapa_resp.get(chave_doc) or None
            disc_doc = mapa_disc.get(chave_doc) or 'MEC'
            doc = DocumentoItem(
                item=item_padrao,
                tipo_documento=tipo,
                disciplina=disc_doc,
                responsavel=resp_doc,
                esconder_titulo_2=eh_geral,
                esconder_titulo_3=eh_geral,
                criado_por=criador_padrao,
            )
            doc.full_clean()
            doc.save()

    return os_obj


def cadastrar_os(request):
    initial = {}
    usuario_logado = _nome_usuario_logado(request)
    if usuario_logado:
        initial['criado_por'] = usuario_logado
    form = OrdemServicoForm(request.POST or None, initial=initial)
    hierarquia_inicial: list[dict] = []
    responsaveis_docs_inicial: dict[str, str] = {}
    disciplinas_docs_inicial: dict[str, str] = {}

    if request.method == 'POST':
        modelo_post = request.POST.get('modelo_codigo') or OrdemServico.MODELO_1
        eh_m2_post = modelo_post == OrdemServico.MODELO_2
        raw_hierarquia = request.POST.get('hierarquia_os_payload', '')
        raw_responsaveis = request.POST.get('responsaveis_docs_payload', '')
        raw_disciplinas = request.POST.get('disciplinas_docs_payload', '')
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
                docs_selecionados = form.cleaned_data.get('documentos_iniciais', [])
                os_obj = _salvar_os_com_hierarquia(
                    form,
                    hierarquia,
                    docs_selecionados,
                    responsaveis_docs,
                    disciplinas_docs,
                    usuario_logado,
                )
                return redirect('organizador:detalhe_os', os_id=os_obj.id)
            except ValidationError as exc:
                for msg in _formatar_validation_error(exc):
                    form.add_error(None, msg)

    responsaveis_choices = [
        {'value': v, 'label': l}
        for v, l in obter_choices_usuarios(incluir_vazio=False, incluir_legado=False)
    ]
    os_cadastros_dict = _montar_catalogo_os_cadastros()
    os_cadastros_lista = []
    for obj in form.fields['ordem_cadastros'].queryset:
        info = os_cadastros_dict.get(str(obj.id), {})
        cliente_nome = obj.cliente.nome if obj.cliente else 'Sem cliente'
        nome_os = f" - {obj.nome}" if obj.nome else ""
        os_cadastros_lista.append({
            'id': str(obj.id),
            'label': f"{obj.numero}{nome_os} ({cliente_nome})",
            **info,
        })

    erros_form: list[str] = []
    for err in form.non_field_errors():
        erros_form.append(str(err))
    for field_name, field_errs in form.errors.items():
        if field_name == '__all__':
            continue
        label_campo = form.fields[field_name].label if field_name in form.fields else field_name
        for err in field_errs:
            erros_form.append(f"{label_campo}: {err}")

    valores_iniciais = {
        'ordem_cadastros': str(request.POST.get('ordem_cadastros') or ''),
        'usina': str(request.POST.get('usina') or ''),
        'modelo_codigo': str(request.POST.get('modelo_codigo') or OrdemServico.MODELO_1),
        'descricao': str(request.POST.get('descricao') or ''),
        'criado_por': str(request.POST.get('criado_por') or usuario_logado or ''),
        'documentos_iniciais': list(request.POST.getlist('documentos_iniciais')) if request.method == 'POST' else [],
        'hierarquia': hierarquia_inicial,
        'responsaveis_docs': responsaveis_docs_inicial,
        'disciplinas_docs': disciplinas_docs_inicial,
    }

    react_os_initial_data = {
        'csrf_token': get_token(request),
        'post_url': reverse('organizador:cadastrar_os'),
        'voltar_url': reverse('organizador:lista_os'),
        'titulo': 'Nova Ordem de Serviço',
        'subtitulo': 'Vincule uma OS oficial, defina o modelo de estruturação, monte a árvore e atribua os responsáveis.',
        'os_cadastros': os_cadastros_lista,
        'modelos': [{'value': c, 'label': l} for c, l in MODELO_CODIGO_CHOICES],
        'disciplinas': [{'value': c, 'label': l} for c, l in DISCIPLINA_CHOICES],
        'usuarios': responsaveis_choices,
        'tipos_documento': [{'codigo': c, 'nome': n} for c, n in TIPO_DOCUMENTO_CHOICES],
        'status_opcoes': [c for c, _ in STATUS_DOCUMENTO_CHOICES],
        'revisao_opcoes': [c for c, _ in REVISAO_CHOICES],
        'valores_iniciais': valores_iniciais,
        'erros': erros_form,
    }

    return render(request, 'organizador/os_form.html', {
        'form': form,
        'titulo': 'Nova Ordem de Serviço',
        'subtitulo': 'Vincule uma OS oficial, defina o modelo de estruturação, monte a árvore e atribua os responsáveis.',
        'voltar_url': reverse('organizador:lista_os'),
        'react_os_initial_data': react_os_initial_data,
    })


def editar_os(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    form = OrdemServicoForm(request.POST or None, instance=os_obj)
    if 'documentos_iniciais' in form.fields:
        del form.fields['documentos_iniciais']
    if form.is_valid():
        form.save()
        return redirect('organizador:detalhe_os', os_id=os_obj.id)
    return render(request, 'organizador/os_form.html', {
        'form': form,
        'titulo': f'Editar OS: {os_obj.numero_os}',
        'subtitulo': 'Atualize o vínculo, modelo de estruturação (se ainda não houver itens), descrição ou criador.',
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


def _formatar_validation_error(exc: ValidationError) -> list[str]:
    if hasattr(exc, "message_dict"):
        msgs = []
        for campo, lista in exc.message_dict.items():
            for msg in lista:
                msgs.append(msg if campo == "__all__" else f"{campo}: {msg}")
        return msgs
    return list(exc.messages)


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


@transaction.atomic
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


@transaction.atomic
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


# --- SUBCONJUNTO ---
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


# --- ITEM ---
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


# --- DOCUMENTO (Informações) ---
def cadastrar_documento(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    initial = {'item': item}
    usuario_logado = _nome_usuario_logado(request)
    if usuario_logado:
        initial['criado_por'] = usuario_logado
    form = DocumentoItemForm(request.POST or None, initial=initial)
    form.fields['item'].queryset = Item.objects.filter(id=item.id)
    eh_json = _eh_requisicao_json(request)

    if request.method == 'POST':
        if form.is_valid():
            doc = form.save(commit=False)
            doc.item = item
            doc.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'doc_id': doc.id,
                    'conjuntos': _serializar_conjuntos_os(item.subconjunto.conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=item.subconjunto.conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)

    if eh_json:
        return JsonResponse({
            'success': True,
            'eh_modelo_2': item.subconjunto.conjunto.eh_modelo_2,
            'item_id': item.id,
            'initial': {
                'tipo_documento': '',
                'disciplina': 'MEC',
                'responsavel': '',
                'data_emissao_inicial': '',
                'data_emissao_final': '',
                'esconder_titulo_2': False,
                'esconder_titulo_3': False,
                'titulo_2_custom': '',
                'titulo_3_custom': '',
                'criado_por': usuario_logado,
            },
        })

    return render(request, 'organizador/documento_form.html', {
        'form': form,
        'titulo': f'Novo Documento para o Item {item.acronimo_tt}',
        'voltar_url': reverse('organizador:detalhe_os', args=[item.subconjunto.conjunto.os.id]),
    })


def editar_documento(request, pk):
    doc = get_object_or_404(DocumentoItem, pk=pk)
    form = DocumentoItemForm(request.POST or None, instance=doc)
    form.fields['item'].queryset = Item.objects.filter(id=doc.item.id)
    eh_json = _eh_requisicao_json(request)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            if eh_json:
                return JsonResponse({
                    'success': True,
                    'doc_id': doc.id,
                    'conjuntos': _serializar_conjuntos_os(doc.item.subconjunto.conjunto.os),
                })
            return redirect('organizador:detalhe_os', os_id=doc.item.subconjunto.conjunto.os.id)
        if eh_json:
            return JsonResponse({'success': False, 'errors': _extrair_erros_form(form)}, status=400)

    if eh_json:
        return JsonResponse({
            'success': True,
            'eh_modelo_2': doc.item.subconjunto.conjunto.eh_modelo_2,
            'item_id': doc.item_id,
            'codigo_completo': doc.codigo_completo,
            'initial': {
                'tipo_documento': doc.tipo_documento,
                'disciplina': doc.disciplina,
                'responsavel': doc.responsavel or '',
                'data_emissao_inicial': doc.data_emissao_inicial.isoformat() if doc.data_emissao_inicial else '',
                'data_emissao_final': doc.data_emissao_final.isoformat() if doc.data_emissao_final else '',
                'esconder_titulo_2': bool(doc.esconder_titulo_2),
                'esconder_titulo_3': bool(doc.esconder_titulo_3),
                'titulo_2_custom': doc.titulo_2_custom or '',
                'titulo_3_custom': doc.titulo_3_custom or '',
                'criado_por': doc.criado_por or '',
            },
        })

    return render(request, 'organizador/documento_form.html', {
        'form': form,
        'titulo': f'Editar Informações do Documento: {doc.codigo_completo}',
        'voltar_url': reverse('organizador:detalhe_os', args=[doc.item.subconjunto.conjunto.os.id]),
    })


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

                if (status_alterado or revisao_alterada) and not (
                    request.FILES.get('upload_editavel') or request.FILES.get('upload_pdf')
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
                            f"Você alterou o Status ou a Revisão ('{documento.revisao}'). "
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
                    return JsonResponse({
                        'success': True,
                        'data': data_fresh,
                        'conjuntos': _serializar_conjuntos_os(documento.item.subconjunto.conjunto.os),
                    })

                return redirect('organizador:detalhe_os', os_id=doc.item.subconjunto.conjunto.os.id)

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
    if _eh_requisicao_json(request):
        if request.method == 'POST' and erro_validacao:
            return JsonResponse({'success': False, 'error': erro_validacao, 'data': initial_data}, status=400)
        return JsonResponse({'success': True, 'data': initial_data})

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


def salvar_lista_material_pdf_view(request, pk):
    """Salva a lista de materiais verificada/editada pelo usuário no banco vinculada ao DocumentoItem."""
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    doc = get_object_or_404(DocumentoItem, pk=pk)
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
        formato = (body.get("formato") or "").strip().upper()[:10]
        tipo_desenho = (body.get("tipo_desenho") or "peca").strip().lower()
        if tipo_desenho not in ("peca", "montagem"):
            tipo_desenho = "peca"
        itens_in = body.get("itens") or []
        if not isinstance(itens_in, list):
            return JsonResponse({"success": False, "error": "Lista de itens inválida."}, status=400)

        usuario_log = request.user if request.user.is_authenticated else None
        novos_objs: list[ItemListaMaterialDocumento] = []
        from materiais.models import Material
        from .identificador_mecanico import (
            calcular_metricas_por_dimensoes,
            classificar_categoria_item,
            construir_mapa_documentos_os,
            identificar_item_mecanico,
        )

        os_atual = doc.item.subconjunto.conjunto.os
        mapa_docs = construir_mapa_documentos_os(os_atual)
        categorias_validas = {c[0] for c in ItemListaMaterialDocumento.CategoriaItem.choices}

        with transaction.atomic():
            doc.itens_lista_material.all().delete()
            for idx, it in enumerate(itens_in, start=1):
                if not isinstance(it, dict):
                    continue
                pos = str(it.get("pos") or "").strip()[:20]
                qtd = str(it.get("qtd") or "").strip()[:30]
                descricao = str(it.get("descricao") or "").strip()[:255]
                numero_peca = str(it.get("numero_peca") or "").strip()[:120]
                material = str(it.get("material") or "").strip()[:150]
                peso_kg = str(it.get("peso_kg") or "").strip()[:40]
                dimensoes_in = str(it.get("dimensoes_mm") or "").strip()[:100]
                categoria_in = str(it.get("categoria_item") or "").strip().lower()
                if not any((pos, qtd, descricao, numero_peca, material, peso_kg, dimensoes_in)):
                    continue

                ident = identificar_item_mecanico(
                    descricao=descricao,
                    material=material,
                    qtd=qtd,
                    peso_kg=peso_kg,
                    numero_peca=numero_peca,
                    os_obj=os_atual,
                    mapa_documentos=mapa_docs,
                )
                doc_ref_id = ident["documento_referencia_id"]
                if doc_ref_id == doc.id:
                    doc_ref_id = None

                # Respeita vínculo explícito escolhido no autocomplete do catálogo
                mat_cat_id = ident["material_catalogo_id"]
                mat_cat_obj = None
                raw_cat_id = it.get("material_catalogo_id")
                if raw_cat_id not in (None, "", "null"):
                    try:
                        mat_cat_obj = Material.objects.select_related(
                            "chapa", "barrachata", "cantoneira", "tuboperfil", "fixador", "transmissaomovimentacao"
                        ).filter(pk=int(raw_cat_id), ativo=True).first()
                    except (TypeError, ValueError):
                        mat_cat_obj = None
                if mat_cat_obj is not None:
                    mat_cat_id = mat_cat_obj.id

                codigo_interno_in = str(it.get("codigo_interno") or "").strip()[:150]
                codigo_interno_final = (
                    codigo_interno_in
                    or (mat_cat_obj.codigo_material if mat_cat_obj and mat_cat_obj.codigo_material else "")
                    or ident["codigo_interno"]
                )

                tipo_mec = (mat_cat_obj.tipo_material if mat_cat_obj else ident["tipo_item_mecanico"])[:30]
                dimensoes_final = dimensoes_in or ident["dimensoes_mm"]

                # Bitola amigável para exibição
                bitola_final = ident["bitola_identificada"]
                if mat_cat_obj is not None:
                    inst = mat_cat_obj.instancia_especifica
                    if hasattr(inst, "bitola_comercial") and inst.bitola_comercial:
                        prefixo_tipo = {
                            "chapa": "Chapa",
                            "barra_chata": "Barra Chata",
                            "cantoneira": "Cantoneira",
                            "tubo_perfil": "",
                        }.get(mat_cat_obj.tipo_material, "")
                        bitola_final = f"{prefixo_tipo} {inst.bitola_comercial}".strip()
                    else:
                        bitola_final = mat_cat_obj.nome

                # Recalcula área / comprimento caso o usuário tenha preenchido ou editado `dimensoes_mm`
                area_m2 = ident["area_unitaria_m2"]
                comp_m = ident["comprimento_unitario_m"]
                if dimensoes_in:
                    area_calc, comp_calc = calcular_metricas_por_dimensoes(dimensoes_in, tipo_mec)
                    if area_calc is not None or comp_calc is not None:
                        area_m2, comp_m = area_calc, comp_calc

                categoria_final = (
                    categoria_in
                    if categoria_in in categorias_validas
                    else classificar_categoria_item(
                        descricao=descricao,
                        numero_peca=numero_peca,
                        tipo_item_mecanico=tipo_mec,
                        tem_doc_referencia=bool(doc_ref_id),
                    )
                )

                novos_objs.append(
                    ItemListaMaterialDocumento(
                        documento=doc,
                        formato_folha=formato,
                        tipo_desenho=tipo_desenho,
                        categoria_item=categoria_final,
                        ordem=idx,
                        pos=pos,
                        qtd=qtd,
                        descricao=descricao,
                        numero_peca=numero_peca if categoria_final in ("submontagem", "peca", "fixador", "transmissao") else "",
                        material=material,
                        peso_kg=peso_kg,
                        documento_referencia_id=doc_ref_id,
                        material_catalogo_id=mat_cat_id,
                        codigo_interno=codigo_interno_final,
                        tipo_item_mecanico=tipo_mec,
                        bitola_identificada=(bitola_final or "")[:100],
                        dimensoes_mm=dimensoes_final[:100],
                        area_unitaria_m2=area_m2,
                        comprimento_unitario_m=comp_m,
                        criado_por=usuario_log,
                    )
                )
            if novos_objs:
                ItemListaMaterialDocumento.objects.bulk_create(novos_objs)

            tipo_lbl = "Montagem" if tipo_desenho == "montagem" else "Peça"
            HistoricoDocumento.objects.create(
                documento=doc,
                usuario=usuario_log,
                acao=f"Salvou Lista de Materiais extraída do PDF ({formato or 'PDF'} / {tipo_lbl} — {len(novos_objs)} item(ns))",
            )

        return JsonResponse(
            {
                "success": True,
                "total_salvos": len(novos_objs),
                "mensagem": f"Lista de Materiais salva com sucesso ({len(novos_objs)} item(ns)).",
            }
        )
    except Exception as exc:
        return JsonResponse({"success": False, "error": f"Erro ao salvar Lista de Materiais: {exc}"}, status=400)


def buscar_materiais_catalogo_view(request):
    """
    Autocomplete para o campo Descrição do modal de Lista de Materiais.
    Ativado a partir de 3 caracteres: retorna materiais cadastrados cujo nome
    começa exatamente com o prefixo digitado (sem acentos, case-insensitive).
    """
    termo = (request.GET.get("q") or "").strip()
    categoria = (request.GET.get("categoria") or "").strip().lower()
    if len(termo) < 3:
        return JsonResponse({"items": []})

    from materiais.models import Material
    from .identificador_mecanico import _sem_acentos

    termo_norm = _sem_acentos(termo).lower()
    qs = Material.objects.filter(ativo=True).select_related(
        "chapa", "barrachata", "cantoneira", "tuboperfil", "fixador", "transmissaomovimentacao"
    )

    tipos_preferidos: set[str] = set()
    if categoria == "fixador":
        tipos_preferidos = {"fixador"}
    elif categoria == "transmissao":
        tipos_preferidos = {"transmissao_movimentacao"}
    elif categoria == "estrutural":
        tipos_preferidos = {"chapa", "barra_chata", "cantoneira", "tubo_perfil"}

    resultados_pref = []
    resultados_outros = []
    for m in qs.order_by("nome"):
        nome_norm = _sem_acentos(m.nome or "").lower()
        cod_norm = _sem_acentos(m.codigo_material or "").lower()
        if not (nome_norm.startswith(termo_norm) or cod_norm.startswith(termo_norm)):
            continue

        inst = m.instancia_especifica
        liga = getattr(inst, "liga_metalica", "") or ""
        norma = getattr(inst, "norma", "") or ""
        bitola = getattr(inst, "bitola_comercial", "") or ""
        placeholder_dim = ""
        if m.tipo_material == "chapa":
            placeholder_dim = "Ex.: 1346 × 607"
        elif m.tipo_material in ("barra_chata", "cantoneira", "tubo_perfil"):
            placeholder_dim = "Ex.: L = 1200"

        item_dict = {
            "id": m.id,
            "codigo_material": m.codigo_material or "",
            "nome": m.nome,
            "tipo_material": m.tipo_material,
            "tipo_display": m.get_tipo_material_display(),
            "liga_metalica": liga,
            "norma": norma,
            "bitola_comercial": bitola,
            "placeholder_dimensoes": placeholder_dim,
        }
        if not tipos_preferidos or m.tipo_material in tipos_preferidos:
            resultados_pref.append(item_dict)
        else:
            resultados_outros.append(item_dict)

    combinados = (resultados_pref + resultados_outros)[:25]
    return JsonResponse({"items": combinados})


def criar_material_rapido_view(request):
    """
    Cria rapidamente um material no catálogo a partir do pop-up da Lista de Materiais,
    delegando a regra de negócio para `materiais.services.cadastro_rapido_service`.
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método não permitido."}, status=405)

    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

    from materiais.services.cadastro_rapido_service import criar_material_rapido

    _, payload, status_code = criar_material_rapido(body)
    return JsonResponse(payload, status=status_code)


def _obter_caminho_cad_documento(doc: DocumentoItem, tipo: str) -> tuple[str, str]:
    if tipo == 'modelo_3d':
        return (doc.caminho_modelo_3d or '').strip(), 'Modelo 3D'
    if tipo == 'detalhamento_2d':
        return (doc.caminho_detalhamento_2d or '').strip(), 'Detalhamento 2D'
    raise Http404("Tipo de arquivo CAD inválido.")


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
        'responsaveis_choices': obter_choices_usuarios(incluir_vazio=False, incluir_legado=False),
        'revisao_choices': REVISAO_CHOICES,
        'finalidade_choices': ArquivoAdicionalDocumento.Finalidade.choices,
        'extensoes_editaveis': EXTENSOES_EDITAVEIS_PERMITIDAS,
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
