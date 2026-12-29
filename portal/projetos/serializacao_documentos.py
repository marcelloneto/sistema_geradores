"""Dados de apresentação da consulta global de Documentos."""

from django.urls import reverse

from .contexto import url_secao
from .retorno_documentos import url_documento_global


def _documento(doc, retorno):
    return {
        "id": doc.pk,
        "codigo": doc.codigo_completo,
        "titulo": doc.nome_completo_formatado,
        "tipo": doc.get_tipo_documento_display(),
        "disciplina": doc.get_disciplina_display(),
        "revisao": doc.revisao,
        "status": doc.status,
        "url": url_documento_global(doc, retorno),
    }


def _linha_lista(doc, retorno):
    acervo = doc.item.subconjunto.conjunto.os
    ordem = acervo.ordem_cadastros
    return {
        **_documento(doc, retorno),
        "projeto": acervo.titulo_documentos,
        "numero_os": ordem.numero if ordem else "",
        "url_projeto": url_secao("documentos", ordem.pk) if ordem else "",
    }


def _titulo(codigo, titulo, fallback):
    return titulo or ("GERAL" if codigo in ("01", "001") else fallback)


def _item(item, retorno):
    return {
        "id": item.pk, "nivel": "item", "codigo": item.acronimo_tt,
        "titulo": _titulo(item.acronimo_tt, item.titulo_3, "Item"),
        "documentos": [_documento(doc, retorno) for doc in item.documentos_consulta],
    }


def _subconjunto(sub, retorno):
    return {
        "id": sub.pk, "nivel": "subconjunto", "codigo": sub.acronimo_uu,
        "titulo": sub.titulo_2 or "Subconjunto",
        "filhos": [_item(item, retorno) for item in sub.itens_consulta],
    }


def _conjunto(conjunto, retorno):
    if conjunto.eh_modelo_2:
        nivel = "componente"
        filhos = [
            _item(item, retorno)
            for sub in conjunto.subconjuntos_consulta
            for item in sub.itens_consulta
        ]
    else:
        nivel = "conjunto"
        filhos = [_subconjunto(sub, retorno) for sub in conjunto.subconjuntos_consulta]
    return {
        "id": conjunto.pk, "nivel": nivel, "codigo": conjunto.acronimo_vv,
        "titulo": _titulo(conjunto.acronimo_vv, conjunto.titulo_1, f"{nivel.capitalize()} sem título"),
        "filhos": filhos,
    }


def serializar_ramos(ramos):
    dados = []
    for ramo in ramos:
        acervo = ramo["acervo"]
        ordem_id = acervo.ordem_cadastros_id
        dados.append({
            "id": acervo.pk,
            "titulo": acervo.titulo_documentos,
            "url": url_secao("documentos", ordem_id) if ordem_id else reverse(
                "organizador:detalhe_os", args=[acervo.pk],
            ),
            "rotulo_url": "Abrir documentos da OS" if ordem_id else "Abrir no Organizador",
            "nos": [_conjunto(conjunto, ramo["retorno"]) for conjunto in ramo["conjuntos"]],
        })
    return dados


def _grupo(grupo):
    return {
        "chave": grupo["chave"], "numero_os": grupo["ordem"].numero if grupo["ordem"] else "",
        "titulo": grupo["titulo"], "total": grupo["total"], "url_projeto": grupo["url_projeto"],
        "url_ramo": grupo["url_ramo"],
        "ramos": serializar_ramos(grupo["ramos"]) if "ramos" in grupo else None,
    }


def _filtro(campo):
    return {
        "nome": campo.name, "rotulo": campo.label, "valor": campo.value() or "",
        "placeholder": campo.field.widget.attrs.get("placeholder", ""),
        "max_length": getattr(campo.field, "max_length", None),
        "opcoes": [{"valor": valor, "rotulo": rotulo} for valor, rotulo in getattr(campo.field, "choices", ())],
        "erros": list(campo.errors),
    }


def dados_documentos(contexto):
    modo = contexto["modo_documentos"]
    pagina = contexto["pagina_documentos"]
    url = url_secao("documentos")
    parametros = {
        campo.name: campo.value()
        for campo in contexto["filtros_documentos"]
        if campo.value()
    }

    def link_pagina(numero):
        return reverse("portal:projetos:global", args=["documentos"], query={
            **parametros, "modo": modo, "page": numero,
        })

    return {
        "modo": modo,
        "url_hierarquia": contexto["url_hierarquia"],
        "url_lista": contexto["url_lista"],
        "url_consulta": url,
        "url_limpar": f"{url}?modo=lista" if modo == "lista" else url,
        "url_cadastro": reverse("organizador:cadastrar_os") if contexto["pode_criar_acervo"] else "",
        "filtros": [_filtro(campo) for campo in contexto["filtros_documentos"]],
        "paginacao": {
            "atual": pagina.number,
            "total_paginas": pagina.paginator.num_pages,
            "total_resultados": pagina.paginator.count,
            "anterior": link_pagina(pagina.previous_page_number()) if pagina.has_previous() else "",
            "proxima": link_pagina(pagina.next_page_number()) if pagina.has_next() else "",
        },
        "grupos": [_grupo(grupo) for grupo in contexto.get("grupos_documentos", ())],
        "documentos": [_linha_lista(doc, contexto["retorno_documentos"]) for doc in pagina] if modo == "lista" else [],
    }
