"""Listagem de Ordens de Serviço do Organizador."""

from __future__ import annotations

from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from ..models import OrdemServico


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
