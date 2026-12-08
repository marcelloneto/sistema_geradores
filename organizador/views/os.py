from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from cadastros.models import OrdemServico as OrdemServicoCadastros

from ..forms import OrdemServicoForm

from django.core.exceptions import ValidationError

from django.views.decorators.csrf import ensure_csrf_cookie

from django.shortcuts import get_object_or_404, redirect, render

from django.middleware.csrf import get_token

import json

from django.urls import reverse

from django.utils import timezone

from django.db import transaction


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
    from ..services.processos_service import serializar_resumo_arvore_para_rota

    os_fresh = (
        OrdemServico.objects.select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina")
        .prefetch_related(
            "conjuntos__rota_processos__etapas",
            "conjuntos__subconjuntos__rota_processos__etapas",
            "conjuntos__subconjuntos__itens__rota_processos__etapas",
            "conjuntos__subconjuntos__itens__documentos__arquivos_adicionais",
        )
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
                rota_item = getattr(item, "rota_processos", None)
                itens_data.append(
                    {
                        "id": item.id,
                        "acronimo_tt": item.acronimo_tt,
                        "titulo_3": item.titulo_3 or "",
                        "criado_por": item.criado_por or "",
                        "subconjunto_id": sub.id,
                        "documentos": docs_data,
                        "processos_url": reverse("organizador:obter_processos_entidade", args=["item", item.id]),
                        "processos_resumo": serializar_resumo_arvore_para_rota(rota_item),
                        "novo_documento_url": reverse("organizador:cadastrar_documento", args=[item.id]),
                        "editar_url": reverse("organizador:editar_item", args=[item.id]),
                        "excluir_url": reverse("organizador:excluir_item", args=[item.id]),
                    }
                )
            rota_sub = getattr(sub, "rota_processos", None)
            subconjuntos_data.append(
                {
                    "id": sub.id,
                    "acronimo_uu": sub.acronimo_uu,
                    "titulo_2": sub.titulo_2 or "",
                    "criado_por": sub.criado_por or "",
                    "itens": itens_data,
                    "processos_url": reverse("organizador:obter_processos_entidade", args=["subconjunto", sub.id]),
                    "processos_resumo": serializar_resumo_arvore_para_rota(rota_sub),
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

        rota_conj = getattr(conj, "rota_processos", None)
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
                "processos_url": reverse("organizador:obter_processos_entidade", args=["conjunto", conj.id]),
                "processos_resumo": serializar_resumo_arvore_para_rota(rota_conj),
                "novo_subconjunto_url": reverse("organizador:cadastrar_subconjunto", args=[conj.id]),
                "novo_item_url": sub_000_url,
                "editar_url": reverse("organizador:editar_conjunto", args=[conj.id]),
                "excluir_url": reverse("organizador:excluir_conjunto", args=[conj.id]),
            }
        )
    return conjuntos_data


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
            **info,
            'id': str(obj.id),
            'label': f"{obj.numero}{nome_os} ({cliente_nome})",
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
