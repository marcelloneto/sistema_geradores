from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from ..models import DocumentoItem, EXTENSOES_EDITAVEIS_PERMITIDAS, HistoricoDocumento, REVISOES_VALIDAS, extrair_revisao_nome_arquivo

from django.http import Http404, JsonResponse

from ..models import DocumentoItem, HistoricoDocumento, ItemListaMaterialDocumento

from django.http import JsonResponse

from django.shortcuts import get_object_or_404, redirect, render

import json

from django.db import transaction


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
        from ..identificador_mecanico import (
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
                        numero_peca=numero_peca if categoria_final in ("submontagem", "peca", "fixador", "transmissao", "materia_prima") else "",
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
    Ativado a partir de 3 caracteres: pesquisa por trechos e múltiplos termos em
    qualquer ordem (ignorando acentos/caixa e normalizando vírgula decimal e x/×),
    mantendo prioridade da categoria do item e contrato `items`.
    """
    termo = (request.GET.get("q") or "").strip()
    categoria = (request.GET.get("categoria") or "").strip().lower()
    if len(termo) < 3:
        return JsonResponse({"items": []})

    from materiais.models import Material
    from materiais.services.catalogo_service import RELACOES_SELECT_RELATED
    from materiais.services.selecao_service import (
        corresponde_busca_material,
        normalizar_texto_busca_material,
        obter_categoria_fisica,
        serializar_opcao_selecao,
        tokenizar_busca_material,
    )
    from ..identificador_mecanico import (
        categoria_lm_para_tipo_catalogo,
        tipos_catalogo_para_categoria_lm,
    )

    tokens = tokenizar_busca_material(termo)
    if not tokens:
        return JsonResponse({"items": []})

    qs = Material.objects.filter(ativo=True).select_related(*RELACOES_SELECT_RELATED)

    tipos_preferidos: set[str] = set(tipos_catalogo_para_categoria_lm(categoria))

    resultados_pref = []
    resultados_outros = []
    for m in qs.order_by("nome", "id"):
        ok_match, score_match = corresponde_busca_material(m, tokens)
        if not ok_match:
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

        _, cat_label = obter_categoria_fisica(inst)
        meta = serializar_opcao_selecao(inst)
        item_dict = {
            "id": m.id,
            "codigo_material": m.codigo_material or "",
            "nome": m.nome,
            "tipo_material": m.tipo_material,
            "tipo_display": m.get_tipo_material_display(),
            "categoria_label": cat_label,
            "resumo_curto": meta.get("resumo_curto", ""),
            "categoria_lm_sugerida": categoria_lm_para_tipo_catalogo(m.tipo_material),
            "liga_metalica": liga,
            "norma": norma,
            "bitola_comercial": bitola,
            "placeholder_dimensoes": placeholder_dim,
        }
        chave_ord = (score_match, normalizar_texto_busca_material(m.nome or ""), m.id)
        if not tipos_preferidos or m.tipo_material in tipos_preferidos:
            resultados_pref.append((chave_ord, item_dict))
        else:
            resultados_outros.append((chave_ord, item_dict))

    resultados_pref.sort(key=lambda par: par[0])
    resultados_outros.sort(key=lambda par: par[0])
    combinados = [it for _, it in (resultados_pref + resultados_outros)[:25]]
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
