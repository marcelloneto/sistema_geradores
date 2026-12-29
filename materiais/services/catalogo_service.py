"""
Serviço de operações do Catálogo de Materiais:
  - Serialização do catálogo para a interface React / API
  - Execução de ações em lote (inativar / excluir com proteção de integridade)
  - Extração de parâmetros de pré-preenchimento via querystring
"""

from __future__ import annotations

from django.db.models import Prefetch, ProtectedError
from django.urls import reverse

from materiais.models import Material, PrecoFornecedorMaterial
from materiais.services.resumo_service import gerar_resumo_tecnico

RELACOES_SELECT_RELATED = (
    "familia",
    "condutor",
    "isolacao",
    "fita",
    "termorretratil",
    "resinaverniz",
    "materialsolda",
    "cordaopavio",
    "calco",
    "cunha",
    "sensortemperatura",
    "materialauxiliar",
    "chapa",
    "barrachata",
    "cantoneira",
    "tuboperfil",
    "fixador",
    "transmissaomovimentacao",
)

CAMPOS_PREFILL_NOVO = (
    "nome",
    "descricao",
    "codigo_material",
    "norma",
    "rosca_bitola",
    "comprimento_mm",
    "liga_metalica",
    "bitola_comercial",
    "espessura_mm",
    "tipo_fixador",
    "grupo_material",
)


def serializar_materiais_queryset() -> list[dict]:
    precos_prefetch = Prefetch(
        "precos_fornecedores",
        queryset=PrecoFornecedorMaterial.objects.select_related(
            "fornecedor", "unidade_preco"
        ).order_by("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id"),
    )
    queryset = (
        Material.objects.select_related(*RELACOES_SELECT_RELATED)
        .prefetch_related(precos_prefetch)
        .all()
        .order_by("-ativo", "tipo_material", "nome")
    )

    lista = []
    for m in queryset:
        ativos = m.precos_fornecedores_ativos
        principal = ativos[0] if ativos else None
        fornecedores_unicos: dict[int, str] = {}
        referencias_unicas: list[str] = []
        for p in ativos:
            if p.fornecedor_id and p.fornecedor and p.fornecedor_id not in fornecedores_unicos:
                fornecedores_unicos[p.fornecedor_id] = p.fornecedor.nome
            if p.referencia_fornecedor and p.referencia_fornecedor not in referencias_unicas:
                referencias_unicas.append(p.referencia_fornecedor)

        lista.append(
            {
                "id": m.id,
                "codigo_material": m.codigo_material or "",
                "ncm": m.ncm or "",
                "grupo_material": m.grupo_material or "",
                "grupo_material_display": m.get_grupo_material_display() if m.grupo_material else "",
                "familia_id": m.familia_id,
                "familia_nome": m.familia.nome if (m.familia_id and m.familia) else "",
                "familia_identificador": (
                    m.familia.identificador if (m.familia_id and m.familia) else ""
                ),
                "codigo_fornecedor": principal.referencia_fornecedor if principal else "",
                "referencias_fornecedores": referencias_unicas,
                "nome": m.nome,
                "descricao": m.descricao or "",
                "tipo_material": m.tipo_material,
                "tipo_display": m.get_tipo_material_display(),
                "resumo_tecnico": gerar_resumo_tecnico(m),
                "fornecedor_id": principal.fornecedor_id if principal else None,
                "fornecedor_nome": (
                    principal.fornecedor.nome
                    if (principal and principal.fornecedor)
                    else ""
                ),
                "fornecedores_ids": list(fornecedores_unicos.keys()),
                "fornecedores_nomes": list(fornecedores_unicos.values()),
                "total_fornecedores": len(fornecedores_unicos),
                "total_cotacoes": len(ativos),
                "preco": (
                    float(principal.preco_unitario)
                    if (principal and principal.preco_unitario is not None)
                    else None
                ),
                "unidade_preco": (
                    principal.unidade_preco.simbolo
                    if (principal and principal.unidade_preco)
                    else ""
                ),
                "data_cotacao": (
                    principal.data_cotacao.strftime("%d/%m/%Y")
                    if (principal and principal.data_cotacao)
                    else ""
                ),
                "prioridade": principal.prioridade if principal else 1,
                "preferencial": bool(principal.preferencial) if principal else False,
                "ativo": m.ativo,
                "painel_url": reverse("materiais:material_painel", args=[m.id]),
                "editar_painel_url": f"{reverse('materiais:material_painel', args=[m.id])}?modo=editar",
                "remover_url": reverse("materiais:material_remover", args=[m.id]),
            }
        )
    return lista


def executar_acao_lote_materiais(ids: list, acao: str = "excluir") -> dict:
    """Executa inativação ou exclusão em lote e devolve estatísticas e mensagens."""
    qs = Material.objects.filter(id__in=ids)

    if acao == "inativar":
        atualizados = qs.update(ativo=False)
        return {
            "acao": "inativar",
            "atualizados": atualizados,
            "excluidos": 0,
            "bloqueados": 0,
            "mensagem": f"{atualizados} material(is) marcado(s) como inativo(s).",
            "tipo": "success",
        }

    excluidos = 0
    bloqueados = 0
    for mat in qs:
        try:
            mat.delete()
            excluidos += 1
        except ProtectedError:
            bloqueados += 1

    partes = []
    if excluidos:
        partes.append(f"{excluidos} material(is) excluído(s).")
    if bloqueados:
        partes.append(
            f"{bloqueados} não puderam ser excluídos por vínculo com máquinas ou orçamentos (use 'Inativar')."
        )

    return {
        "acao": "excluir",
        "atualizados": 0,
        "excluidos": excluidos,
        "bloqueados": bloqueados,
        "mensagem": " ".join(partes) or "Nenhuma alteração realizada.",
        "tipo": "warning" if bloqueados else "success",
    }


def extrair_initial_prefill(request, form_cls) -> dict:
    """Extrai valores iniciais de cadastro a partir dos parâmetros GET."""
    initial = {}
    form_fields = getattr(form_cls, "base_fields", {})
    for campo in CAMPOS_PREFILL_NOVO:
        val = (request.GET.get(campo) or "").strip()
        if val and campo in form_fields:
            initial[campo] = val
    if "grupo_material" not in initial and "grupo_material" in form_fields:
        tipo_req = request.GET.get("tipo") or ""
        if tipo_req in Material.GRUPO_PADRAO_POR_TIPO:
            initial["grupo_material"] = Material.GRUPO_PADRAO_POR_TIPO[tipo_req]
    return initial
