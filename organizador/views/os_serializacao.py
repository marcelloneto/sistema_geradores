"""Serialização da hierarquia de OS, montagem do catálogo de OS oficiais e helpers de formulário."""

from __future__ import annotations

from django.urls import reverse

from cadastros.models import OrdemServico as OrdemServicoCadastros

from ..models import OrdemServico, Subconjunto, obter_choices_usuarios
from ..services.processos_service import serializar_resumo_arvore_para_rota


def _nome_usuario_logado(request) -> str:
    if request.user.is_authenticated:
        return request.user.get_full_name().strip() or request.user.username
    return ""


def _obter_opcoes_responsaveis(os_obj=None) -> list[str]:
    """Retorna apenas os usuários ativos cadastrados no sistema disponíveis como responsáveis."""
    return [valor for valor, _ in obter_choices_usuarios(incluir_vazio=False, incluir_legado=False)]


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


def _serializar_conjuntos_os(os_obj: OrdemServico, *, projeto_os_id=None) -> list[dict]:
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
                            "gerenciar_url": reverse(
                                "organizador:gerenciar_documento_arquivos", args=[doc.id],
                                query={"projeto_os": projeto_os_id} if projeto_os_id is not None else None,
                            ),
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
            sub_000 = next((s for s in conj.subconjuntos.all() if s.acronimo_uu == "000"), None)
            if sub_000 is None:
                sub_000 = Subconjunto.objects.create(
                    conjunto=conj,
                    acronimo_uu="000",
                    titulo_2="",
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
