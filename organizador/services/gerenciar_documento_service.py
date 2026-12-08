"""
Serviço de montagem do payload `initial_data` para a interface React
de Gerenciamento de Arquivos, Status, Adendos e Lista de Materiais de um Documento.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
import unicodedata
from urllib.parse import urlencode

from django.db.models import Count
from django.middleware.csrf import get_token
from django.urls import reverse

from materiais.models import Fixador, TransmissaoMovimentacao
from materiais.services.config_service import listar_ligas_choices, listar_opcoes_tecnicas
from organizador.models import DocumentoItem
from organizador.services.config_service import (
    listar_finalidades_adendo_choices,
    obter_extensoes_editaveis,
    obter_mapa_pastas_finalidades,
)

ORDEM_CATEGORIAS_LM = [
    ("submontagem", "Submontagens"),
    ("peca", "Peças"),
    ("fixador", "Fixadores"),
    ("transmissao", "Transmissão e Movimentação"),
    ("estrutural", "Estruturais"),
    ("materia_prima", "Matérias-primas"),
]


def _re_vincular_itens_lm_se_necessario(doc: DocumentoItem, itens_lm: list) -> list:
    if not any(not it.documento_referencia_id and not it.material_catalogo_id for it in itens_lm):
        return itens_lm

    from organizador.identificador_mecanico import (
        construir_mapa_documentos_os,
        identificar_item_mecanico,
    )

    os_atual = doc.item.subconjunto.conjunto.os
    mapa_docs = construir_mapa_documentos_os(os_atual)
    houve_alteracao = False

    for it in itens_lm:
        if it.documento_referencia_id or it.material_catalogo_id:
            continue
        ident = identificar_item_mecanico(
            descricao=it.descricao,
            material=it.material,
            qtd=it.qtd,
            peso_kg=it.peso_kg,
            numero_peca=it.numero_peca,
            os_obj=os_atual,
            mapa_documentos=mapa_docs,
        )
        alterado = False
        if ident["documento_referencia_id"] and ident["documento_referencia_id"] != doc.id:
            it.documento_referencia_id = ident["documento_referencia_id"]
            alterado = True
        if ident["material_catalogo_id"]:
            it.material_catalogo_id = ident["material_catalogo_id"]
            if not it.codigo_interno and ident["codigo_interno"]:
                it.codigo_interno = ident["codigo_interno"]
            if not it.tipo_item_mecanico and ident["tipo_item_mecanico"]:
                it.tipo_item_mecanico = ident["tipo_item_mecanico"][:30]
            if not it.bitola_identificada and ident["bitola_identificada"]:
                it.bitola_identificada = ident["bitola_identificada"][:100]
            if not it.dimensoes_mm and ident["dimensoes_mm"]:
                it.dimensoes_mm = ident["dimensoes_mm"][:100]
            if it.area_unitaria_m2 is None and ident["area_unitaria_m2"] is not None:
                it.area_unitaria_m2 = ident["area_unitaria_m2"]
            if it.comprimento_unitario_m is None and ident["comprimento_unitario_m"] is not None:
                it.comprimento_unitario_m = ident["comprimento_unitario_m"]
            alterado = True
        if alterado:
            it.save()
            houve_alteracao = True

    if not houve_alteracao:
        return itens_lm

    return list(
        doc.itens_lista_material.select_related(
            "material_catalogo",
            "documento_referencia__item__subconjunto__conjunto__os",
        )
        .annotate(ref_lm_count=Count("documento_referencia__itens_lista_material"))
        .all()
    )


def _serializar_item_lm(it_lm) -> dict:
    sug = it_lm.sugestao_cadastro_catalogo
    cod_efetivo = it_lm.codigo_interno_efetivo or ""
    url_catalogo_base = reverse("materiais:lista_materiais")
    url_catalogo = ""
    if cod_efetivo:
        url_catalogo = f"{url_catalogo_base}?{urlencode({'q': cod_efetivo})}"
    elif it_lm.material_catalogo:
        url_catalogo = f"{url_catalogo_base}?{urlencode({'q': it_lm.material_catalogo.nome})}"

    doc_ref = it_lm.documento_referencia
    return {
        "id": it_lm.id,
        "categoria_item": it_lm.categoria_item or "estrutural",
        "pos": it_lm.pos or "",
        "qtd": it_lm.qtd or "",
        "descricao": it_lm.material_catalogo.nome if it_lm.material_catalogo else (it_lm.descricao or ""),
        "descricao_exibicao": (
            it_lm.material_catalogo.nome
            if it_lm.material_catalogo
            else (it_lm.bitola_identificada or it_lm.descricao or "—")
        ),
        "numero_peca": it_lm.numero_peca or "",
        "documento_referencia_id": doc_ref.id if doc_ref else None,
        "documento_referencia_codigo": doc_ref.codigo_completo if doc_ref else "",
        "documento_referencia_url": (
            reverse("organizador:gerenciar_documento_arquivos", args=[doc_ref.id]) if doc_ref else ""
        ),
        "documento_referencia_pdf_url": (
            reverse("organizador:visualizar_pdf", args=[doc_ref.id])
            if doc_ref and doc_ref.nome_arquivo_pdf_atual
            else ""
        ),
        "ref_lm_count": getattr(it_lm, "ref_lm_count", 0) or 0,
        "material_catalogo_id": it_lm.material_catalogo_id,
        "material_catalogo_nome": it_lm.material_catalogo.nome if it_lm.material_catalogo else "",
        "material_catalogo_tipo": it_lm.material_catalogo.tipo_material if it_lm.material_catalogo else "",
        "material_catalogo_tipo_display": (
            it_lm.material_catalogo.get_tipo_material_display() if it_lm.material_catalogo else ""
        ),
        "url_catalogo": url_catalogo,
        "codigo_interno": cod_efetivo,
        "bitola_identificada": it_lm.bitola_identificada or "",
        "dimensoes_mm": it_lm.dimensoes_mm or "",
        "area_unitaria_m2": it_lm.area_unitaria_br or "",
        "area_total_m2": it_lm.area_total_br or "",
        "comprimento_unitario_m": it_lm.comprimento_unitario_br or "",
        "material": it_lm.material or "",
        "peso_kg": it_lm.peso_kg or "",
        "precisa_cadastro_catalogo": bool(sug.get("precisa_cadastro_catalogo")),
        "familia_sugerida": sug.get("familia_sugerida") or "",
        "familia_sugerida_label": sug.get("familia_sugerida_label") or "",
        "codigo_sugerido": sug.get("codigo_sugerido") or "",
        "dados_sugeridos": dict(sug.get("dados_sugeridos") or {}),
        "url_cadastro_catalogo": sug.get("url_cadastro_catalogo") or "",
    }


def _parse_dec_lm(valor, default: Decimal | None = None) -> Decimal | None:
    if valor is None:
        return default
    if isinstance(valor, Decimal):
        return valor
    txt = str(valor).strip()
    if not txt:
        return default
    m = re.search(r"-?\d+(?:[\.,]\d+)?", txt)
    if not m:
        return default
    try:
        return Decimal(m.group(0).replace(",", "."))
    except InvalidOperation:
        return default


def _fmt_dec_br(valor: Decimal | None, max_casas: int = 3) -> str:
    if valor is None:
        return ""
    if valor == valor.to_integral_value():
        return str(int(valor))
    q = Decimal("10") ** (-max_casas)
    v = valor.quantize(q)
    s = f"{v:f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def _norm_chave(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s.upper().strip())


def explodir_lista_materiais_documento(
    doc_raiz: DocumentoItem,
    itens_raiz: list,
) -> dict:
    """
    Executa a explosão recursiva (BOM multinível) da Lista de Materiais de um DocumentoItem:
      - Resolve submontagens via `documento_referencia` ou fallback por `numero_peca` na mesma OS.
      - Propaga multiplicador acumulado (`qtd_acumulada = qtd_pai * qtd_filho`) para todos os níveis.
      - Protege contra ciclos usando `visited_doc_ids` por ramo da recursão.
      - Agrupa/consolida materiais equivalentes somando quantidades, áreas, comprimentos e pesos,
        mantendo a rastreabilidade de cada origem (direto vs. submontagens).
    """
    if not itens_raiz:
        return {
            "itens_consolidados": [],
            "submontagens_arvore": [],
            "resumo": {
                "total_diretos": 0,
                "total_consolidados": 0,
                "total_submontagens": 0,
                "submontagens_pendentes": 0,
                "peso_total_consolidado_kg": "",
            },
        }

    from organizador.identificador_mecanico import (
        buscar_documento_por_numero_peca,
        construir_mapa_documentos_os,
    )

    os_atual = doc_raiz.item.subconjunto.conjunto.os
    mapa_docs = construir_mapa_documentos_os(os_atual)
    cache_itens_doc: dict[int, list] = {doc_raiz.id: list(itens_raiz)}
    submontagens_arvore: list[dict] = []
    grupos_consolidados: dict[tuple, dict] = {}
    ordem_cat_idx = {cod: idx for idx, (cod, _) in enumerate(ORDEM_CATEGORIAS_LM)}

    def _obter_itens_doc(doc_obj: DocumentoItem) -> list:
        if doc_obj.id not in cache_itens_doc:
            cache_itens_doc[doc_obj.id] = list(
                doc_obj.itens_lista_material.select_related(
                    "material_catalogo",
                    "documento_referencia__item__subconjunto__conjunto__os",
                ).all()
            )
        return cache_itens_doc[doc_obj.id]

    def _resolver_doc_ref(it_lm, doc_atual_id: int) -> DocumentoItem | None:
        if it_lm.documento_referencia_id and it_lm.documento_referencia_id != doc_atual_id:
            return it_lm.documento_referencia
        nro = (it_lm.numero_peca or "").strip()
        if nro:
            doc_encontrado = buscar_documento_por_numero_peca(
                nro, os_obj=os_atual, mapa_codigos=mapa_docs
            )
            if doc_encontrado and doc_encontrado.id != doc_atual_id:
                return doc_encontrado
        return None

    def _adicionar_ao_consolidado(
        it_lm,
        qtd_acumulada: Decimal,
        mult_pai: Decimal,
        origem_doc: DocumentoItem,
        eh_direto: bool,
    ):
        ser = _serializar_item_lm(it_lm)
        cat = ser["categoria_item"]
        dim_norm = _norm_chave(ser["dimensoes_mm"])
        cod_int = (ser["codigo_interno"] or "").strip().upper()

        if it_lm.material_catalogo_id:
            chave = ("cat", it_lm.material_catalogo_id, dim_norm)
        elif cod_int:
            chave = ("cod", cod_int, dim_norm)
        elif it_lm.documento_referencia_id:
            chave = ("doc", it_lm.documento_referencia_id)
        else:
            chave = (
                "desc",
                cat,
                _norm_chave(ser["descricao_exibicao"] or ser["descricao"]),
                _norm_chave(ser["numero_peca"]),
                dim_norm,
                _norm_chave(ser["material"]),
            )

        peso_linha = _parse_dec_lm(it_lm.peso_kg)
        peso_contrib = (peso_linha * mult_pai) if peso_linha is not None else None
        area_contrib = (
            (it_lm.area_unitaria_m2 * qtd_acumulada)
            if it_lm.area_unitaria_m2 is not None
            else None
        )
        comp_contrib = (
            (it_lm.comprimento_unitario_m * qtd_acumulada)
            if it_lm.comprimento_unitario_m is not None
            else None
        )

        if chave not in grupos_consolidados:
            grupos_consolidados[chave] = {
                "chave": "|".join(str(x) for x in chave),
                "categoria_item": cat,
                "descricao": ser["descricao"],
                "descricao_exibicao": ser["descricao_exibicao"],
                "numero_peca": ser["numero_peca"],
                "documento_referencia_id": ser["documento_referencia_id"],
                "documento_referencia_codigo": ser["documento_referencia_codigo"],
                "documento_referencia_url": ser["documento_referencia_url"],
                "documento_referencia_pdf_url": ser["documento_referencia_pdf_url"],
                "material_catalogo_id": ser["material_catalogo_id"],
                "material_catalogo_nome": ser["material_catalogo_nome"],
                "material_catalogo_tipo": ser["material_catalogo_tipo"],
                "material_catalogo_tipo_display": ser["material_catalogo_tipo_display"],
                "url_catalogo": ser["url_catalogo"],
                "codigo_interno": ser["codigo_interno"],
                "bitola_identificada": ser["bitola_identificada"],
                "dimensoes_mm": ser["dimensoes_mm"],
                "material": ser["material"],
                "qtd_dec": Decimal("0"),
                "area_total_dec": Decimal("0") if area_contrib is not None else None,
                "comp_total_dec": Decimal("0") if comp_contrib is not None else None,
                "peso_total_dec": Decimal("0") if peso_contrib is not None else None,
                "origens_map": {},
            }

        grp = grupos_consolidados[chave]
        grp["qtd_dec"] += qtd_acumulada
        if area_contrib is not None:
            grp["area_total_dec"] = (grp["area_total_dec"] or Decimal("0")) + area_contrib
        if comp_contrib is not None:
            grp["comp_total_dec"] = (grp["comp_total_dec"] or Decimal("0")) + comp_contrib
        if peso_contrib is not None:
            grp["peso_total_dec"] = (grp["peso_total_dec"] or Decimal("0")) + peso_contrib

        # Registra rastreabilidade agrupada por documento de origem
        orig_key = ("direto", origem_doc.id) if eh_direto else ("sub", origem_doc.id)
        if orig_key not in grp["origens_map"]:
            grp["origens_map"][orig_key] = {
                "documento_id": origem_doc.id,
                "codigo_completo": origem_doc.codigo_completo,
                "eh_direto": eh_direto,
                "multiplicador_dec": mult_pai,
                "qtd_contribuida_dec": Decimal("0"),
                "url_gerenciar": reverse(
                    "organizador:gerenciar_documento_arquivos", args=[origem_doc.id]
                ),
            }
        grp["origens_map"][orig_key]["qtd_contribuida_dec"] += qtd_acumulada

    def _percorrer(
        doc_atual: DocumentoItem,
        mult_pai: Decimal,
        nivel: int,
        visited_doc_ids: frozenset[int],
    ):
        itens_doc = _obter_itens_doc(doc_atual)
        for it_lm in itens_doc:
            qtd_item = _parse_dec_lm(it_lm.qtd, Decimal("1"))
            if qtd_item is None or qtd_item <= 0:
                qtd_item = Decimal("1")
            qtd_acumulada = mult_pai * qtd_item

            doc_ref = _resolver_doc_ref(it_lm, doc_atual.id)
            if doc_ref is not None:
                is_ciclo = doc_ref.id in visited_doc_ids
                filhos_lm = [] if is_ciclo else _obter_itens_doc(doc_ref)
                eh_submontagem_ou_tem_lm = (
                    (it_lm.categoria_item == "submontagem") or (len(filhos_lm) > 0)
                )
                if eh_submontagem_ou_tem_lm:
                    submontagens_arvore.append(
                        {
                            "documento_id": doc_ref.id,
                            "codigo_completo": doc_ref.codigo_completo,
                            "descricao": (
                                it_lm.descricao
                                or (doc_ref.item.nome if doc_ref.item_id else "")
                                or doc_ref.codigo_completo
                            ),
                            "categoria_item": it_lm.categoria_item or "submontagem",
                            "nivel": nivel,
                            "pai_codigo": doc_atual.codigo_completo,
                            "qtd_no_pai": _fmt_dec_br(qtd_item),
                            "multiplicador_acumulado": _fmt_dec_br(qtd_acumulada),
                            "qtd_itens_lm": len(filhos_lm),
                            "tem_lm": len(filhos_lm) > 0,
                            "ciclo_detectado": is_ciclo,
                            "url_gerenciar": reverse(
                                "organizador:gerenciar_documento_arquivos", args=[doc_ref.id]
                            ),
                            "url_pdf": (
                                reverse("organizador:visualizar_pdf", args=[doc_ref.id])
                                if doc_ref.nome_arquivo_pdf_atual
                                else ""
                            ),
                        }
                    )

                if len(filhos_lm) > 0 and not is_ciclo:
                    _percorrer(
                        doc_atual=doc_ref,
                        mult_pai=qtd_acumulada,
                        nivel=nivel + 1,
                        visited_doc_ids=visited_doc_ids | {doc_ref.id},
                    )
                    continue

                # Submontagem sem LM cadastrada ainda: já aparece na árvore com alerta de pendência
                if it_lm.categoria_item == "submontagem":
                    continue

            _adicionar_ao_consolidado(
                it_lm=it_lm,
                qtd_acumulada=qtd_acumulada,
                mult_pai=mult_pai,
                origem_doc=doc_atual,
                eh_direto=(nivel == 1),
            )

    _percorrer(
        doc_atual=doc_raiz,
        mult_pai=Decimal("1"),
        nivel=1,
        visited_doc_ids=frozenset({doc_raiz.id}),
    )

    itens_consolidados: list[dict] = []
    peso_total_geral = Decimal("0")
    tem_algum_peso = False

    for grp in grupos_consolidados.values():
        origens_lista = []
        for orig in grp["origens_map"].values():
            origens_lista.append(
                {
                    "documento_id": orig["documento_id"],
                    "codigo_completo": orig["codigo_completo"],
                    "eh_direto": orig["eh_direto"],
                    "multiplicador": _fmt_dec_br(orig["multiplicador_dec"]),
                    "qtd_contribuida": _fmt_dec_br(orig["qtd_contribuida_dec"]),
                    "url_gerenciar": orig["url_gerenciar"],
                }
            )
        origens_lista.sort(key=lambda o: (not o["eh_direto"], o["codigo_completo"]))

        if grp["peso_total_dec"] is not None:
            peso_total_geral += grp["peso_total_dec"]
            tem_algum_peso = True

        itens_consolidados.append(
            {
                "chave": grp["chave"],
                "categoria_item": grp["categoria_item"],
                "descricao": grp["descricao"],
                "descricao_exibicao": grp["descricao_exibicao"],
                "numero_peca": grp["numero_peca"],
                "documento_referencia_id": grp["documento_referencia_id"],
                "documento_referencia_codigo": grp["documento_referencia_codigo"],
                "documento_referencia_url": grp["documento_referencia_url"],
                "documento_referencia_pdf_url": grp["documento_referencia_pdf_url"],
                "material_catalogo_id": grp["material_catalogo_id"],
                "material_catalogo_nome": grp["material_catalogo_nome"],
                "material_catalogo_tipo": grp["material_catalogo_tipo"],
                "material_catalogo_tipo_display": grp["material_catalogo_tipo_display"],
                "url_catalogo": grp["url_catalogo"],
                "codigo_interno": grp["codigo_interno"],
                "bitola_identificada": grp["bitola_identificada"],
                "dimensoes_mm": grp["dimensoes_mm"],
                "material": grp["material"],
                "qtd": _fmt_dec_br(grp["qtd_dec"]),
                "area_total_m2": _fmt_dec_br(grp["area_total_dec"], 4) if grp["area_total_dec"] is not None else "",
                "comprimento_total_m": _fmt_dec_br(grp["comp_total_dec"], 3) if grp["comp_total_dec"] is not None else "",
                "peso_kg": _fmt_dec_br(grp["peso_total_dec"], 2) if grp["peso_total_dec"] is not None else "",
                "origens": origens_lista,
            }
        )

    itens_consolidados.sort(
        key=lambda x: (
            ordem_cat_idx.get(x["categoria_item"], 99),
            (x["codigo_interno"] or "").upper(),
            (x["descricao_exibicao"] or x["descricao"] or "").upper(),
        )
    )

    submontagens_pendentes = sum(1 for s in submontagens_arvore if not s["tem_lm"])
    return {
        "itens_consolidados": itens_consolidados,
        "submontagens_arvore": submontagens_arvore,
        "resumo": {
            "total_diretos": len(itens_raiz),
            "total_consolidados": len(itens_consolidados),
            "total_submontagens": len(submontagens_arvore),
            "submontagens_pendentes": submontagens_pendentes,
            "peso_total_consolidado_kg": _fmt_dec_br(peso_total_geral, 2) if tem_algum_peso else "",
        },
    }


def montar_initial_data_gerenciar_documento(
    request,
    doc: DocumentoItem,
    form,
    erro_validacao: str | None = None,
) -> dict:
    extensoes_editaveis = obter_extensoes_editaveis(doc.tipo_documento)

    itens_lm_salvos = []
    if doc.eh_desenho_tecnico:
        itens_lm_salvos = list(
            doc.itens_lista_material.select_related(
                "material_catalogo",
                "documento_referencia__item__subconjunto__conjunto__os",
            )
            .annotate(ref_lm_count=Count("documento_referencia__itens_lista_material"))
            .all()
        )
        itens_lm_salvos = _re_vincular_itens_lm_se_necessario(doc, itens_lm_salvos)

    lm_primeiro = itens_lm_salvos[0] if itens_lm_salvos else None
    itens_lm_serializados = [_serializar_item_lm(it) for it in itens_lm_salvos]
    explosao_lm = (
        explodir_lista_materiais_documento(doc, itens_lm_salvos)
        if doc.eh_desenho_tecnico
        else {
            "itens_consolidados": [],
            "submontagens_arvore": [],
            "resumo": {
                "total_diretos": 0,
                "total_consolidados": 0,
                "total_submontagens": 0,
                "submontagens_pendentes": 0,
                "peso_total_consolidado_kg": "",
            },
        }
    )

    adendos = [
        {
            "id": ad.id,
            "finalidade": ad.finalidade,
            "finalidade_display": ad.get_finalidade_display(),
            "nome_arquivo": ad.nome_arquivo,
            "descricao": ad.descricao or "",
            "pasta_finalidade_nome": ad.pasta_finalidade_nome,
            "existe_no_disco": ad.existe_no_disco,
            "url_baixar": reverse("organizador:baixar_arquivo_adicional", args=[doc.id, ad.id]),
            "url_remover": reverse("organizador:remover_arquivo_adicional", args=[doc.id, ad.id]),
        }
        for ad in doc.arquivos_adicionais.select_related("enviado_por").all()
    ]

    historico = [
        {
            "id": log.id,
            "usuario": (log.usuario.get_full_name() or log.usuario.username) if log.usuario else "Sistema",
            "criado_em": log.criado_em.strftime("%d/%m/%y - %H:%M") if log.criado_em else "",
            "acao": log.acao,
        }
        for log in doc.historico.select_related("usuario").all()
    ]

    def _choices(field_name: str) -> list[dict[str, str]]:
        f = form.fields.get(field_name)
        if not f:
            return []
        return [{"value": str(k), "label": str(v)} for k, v in f.choices]

    item_obj = doc.item
    os_obj = item_obj.subconjunto.conjunto.os

    return {
        "doc": {
            "id": doc.id,
            "item_id": item_obj.id,
            "item_codigo": item_obj.acronimo_tt,
            "item_titulo": item_obj.titulo_3 or "",
            "item_rotulo": str(item_obj),
            "os_id": os_obj.id,
            "codigo_completo": doc.codigo_completo,
            "nome_arquivo_padrao": doc.nome_arquivo_padrao,
            "tipo_documento": doc.tipo_documento,
            "tipo_documento_display": doc.get_tipo_documento_display(),
            "eh_desenho_tecnico": doc.eh_desenho_tecnico,
            "caminho_pasta": doc.caminho_pasta or "",
            "nome_pasta_tipo_documento": doc.nome_pasta_tipo_documento or "",
            "nome_arquivo_pdf_atual": doc.nome_arquivo_pdf_atual or "",
            "nome_arquivo_editavel_atual": doc.nome_arquivo_editavel_atual or "",
            "nome_arquivo_adicional_atual": doc.nome_arquivo_adicional_atual or "",
            "caminho_modelo_3d": doc.caminho_modelo_3d or "",
            "nome_modelo_3d_atual": doc.nome_modelo_3d_atual or "",
            "caminho_detalhamento_2d": doc.caminho_detalhamento_2d or "",
            "nome_detalhamento_2d_atual": doc.nome_detalhamento_2d_atual or "",
            "status": form["status"].value() or doc.status or "",
            "responsavel": form["responsavel"].value() or doc.responsavel or "",
            "revisao": form["revisao"].value() or doc.revisao or "R00",
            "os_numero": os_obj.numero_os,
        },
        "opcoes_form": {
            "status": _choices("status"),
            "responsavel": _choices("responsavel"),
            "revisao": _choices("revisao"),
            "finalidades": [{"value": k, "label": v} for k, v in listar_finalidades_adendo_choices()],
            "pasta_por_finalidade": obter_mapa_pastas_finalidades(),
            "extensoes_editaveis": extensoes_editaveis,
            "ligas_metalicas": [{"value": k, "label": v} for k, v in listar_ligas_choices()],
            "tipos_fixador": [
                {"value": k, "label": v}
                for k, v in listar_opcoes_tecnicas("tipo_fixador", fallback=list(Fixador.TipoFixador.choices))
            ],
            "subtipos_transmissao": [
                {"value": k, "label": v}
                for k, v in listar_opcoes_tecnicas(
                    "subtipo_transmissao", fallback=list(TransmissaoMovimentacao.Subtipo.choices)
                )
            ],
        },
        "arquivos_adicionais": adendos,
        "lm_salva": {
            "formato": lm_primeiro.formato_folha if lm_primeiro else "",
            "tipo_desenho": lm_primeiro.tipo_desenho if lm_primeiro else "",
            "tipo_display": lm_primeiro.get_tipo_desenho_display() if lm_primeiro else "",
            "itens": itens_lm_serializados,
            "itens_diretos": itens_lm_serializados,
            "itens_consolidados": explosao_lm["itens_consolidados"],
            "submontagens_arvore": explosao_lm["submontagens_arvore"],
            "resumo_explosao": explosao_lm["resumo"],
        },
        "historico": historico,
        "erro_validacao": erro_validacao or "",
        "urls": {
            "voltar_os": reverse("organizador:detalhe_os", args=[os_obj.id]),
            "visualizar_pdf": reverse("organizador:visualizar_pdf", args=[doc.id]),
            "baixar_pdf": reverse("organizador:baixar_arquivo", args=[doc.id, "pdf"]),
            "desanexar_pdf": reverse("organizador:desanexar_arquivo_pdf", args=[doc.id]),
            "baixar_editavel": reverse("organizador:baixar_arquivo", args=[doc.id, "editavel"]),
            "desanexar_editavel": reverse("organizador:desanexar_arquivo_editavel", args=[doc.id]),
            "baixar_adicional": reverse("organizador:baixar_arquivo", args=[doc.id, "adicional"]),
            "abrir_modelo_3d": reverse("organizador:abrir_arquivo_cad", args=[doc.id, "modelo_3d"]),
            "abrir_detalhamento_2d": reverse("organizador:abrir_arquivo_cad", args=[doc.id, "detalhamento_2d"]),
            "selecionar_modelo_3d": reverse("organizador:selecionar_arquivo_cad", args=[doc.id, "modelo_3d"]),
            "selecionar_detalhamento_2d": reverse(
                "organizador:selecionar_arquivo_cad", args=[doc.id, "detalhamento_2d"]
            ),
            "baixar_instalador_solidworks": reverse("organizador:baixar_instalador_solidworks"),
            "explorar_pasta_cad": reverse("organizador:explorar_pasta_cad"),
            "extrair_lm_pdf": reverse("organizador:extrair_lm_pdf", args=[doc.id]),
            "salvar_lm_pdf": reverse("organizador:salvar_lm_pdf", args=[doc.id]),
            "buscar_materiais_catalogo": reverse("organizador:buscar_materiais_catalogo"),
            "criar_material_rapido": reverse("organizador:criar_material_rapido"),
            "self_post": request.path,
        },
        "csrf_token": get_token(request),
    }
