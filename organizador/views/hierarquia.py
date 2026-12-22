"""Opções de vínculo e caminho inicial para os modais da árvore documental."""

from django.http import JsonResponse
from django.shortcuts import render

from ..forms import queryset_subconjuntos_os, rotulo_conjunto
from .os_serializacao import _eh_requisicao_json


def dados_com_pai_padrao(request, campo, pai):
    if request.method != "POST":
        return None
    if pai is None or campo in request.POST:
        return request.POST
    dados = request.POST.copy()
    dados[campo] = str(pai.pk)
    return dados


def sem_pai_disponivel(request, mensagem):
    if _eh_requisicao_json(request):
        return JsonResponse({"success": False, "errors": [mensagem]}, status=400)
    return render(request, "organizador/erro_hierarquia.html", {"mensagem": mensagem}, status=400)


def opcoes_hierarquia(os_obj, entidade):
    conjuntos = []
    for conjunto in os_obj.conjuntos.order_by("acronimo_vv"):
        opcao = {
            "id": conjunto.pk,
            "acronimo_vv": conjunto.acronimo_vv,
            "titulo_1": conjunto.titulo_1 or "",
            "label": rotulo_conjunto(conjunto),
        }
        if entidade == "subconjunto":
            opcao["next_code"] = conjunto.proximo_codigo_subconjunto()
        conjuntos.append(opcao)

    payload = {"eh_modelo_2": os_obj.eh_modelo_2, "conjunto_opcoes": conjuntos}
    if entidade == "item" or (entidade == "documento" and not os_obj.eh_modelo_2):
        subs = []
        for sub in queryset_subconjuntos_os(os_obj):
            opcao = {
                "id": sub.pk,
                "conjunto_id": sub.conjunto_id,
                "acronimo_uu": sub.acronimo_uu,
                "titulo_2": sub.titulo_2 or "",
                "label": rotulo_conjunto(sub.conjunto) if os_obj.eh_modelo_2 else f"{sub.acronimo_uu} - {sub.titulo_2 or 'Geral'}",
            }
            if entidade == "item":
                opcao["next_code"] = sub.proximo_codigo_item()
            subs.append(opcao)
        payload["subconjunto_opcoes"] = subs
    return payload


def caminho_item(item):
    return {
        "conjunto": item.subconjunto.conjunto_id,
        "subconjunto": item.subconjunto_id,
        "item": item.pk,
    }


def opcoes_documento(os_obj, itens):
    return {
        **opcoes_hierarquia(os_obj, "documento"),
        "item_opcoes": [
            {
                "id": item.pk,
                "conjunto_id": item.subconjunto.conjunto_id,
                "subconjunto_id": item.subconjunto_id,
                "acronimo_tt": item.acronimo_tt,
                "titulo_3": item.titulo_3 or "",
                "label": f"{item.acronimo_tt} - {item.titulo_3 or 'Geral'}",
            }
            for item in itens
        ],
    }
