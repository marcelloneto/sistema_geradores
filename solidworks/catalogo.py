"""Resolve a seleção de projeto, máquina e desenhos no Organizador."""

from django.db.models import Q

from organizador.models import DocumentoItem, ItemListaMaterialDocumento, OrdemServico

from .modelos_cad import modelo_do_estator
from .piloto import ContextoPiloto


def projetos_disponiveis():
    return OrdemServico.objects.filter(ordem_cadastros__isnull=False).filter(
        Q(ordem_cadastros__maquina__isnull=False) | Q(ordem_cadastros__maquinas__isnull=False)
    ).select_related("ordem_cadastros", "ordem_cadastros__cliente", "usina").distinct().order_by(
        "-ordem_cadastros__numero", "pk",
    )


def contextos_do_projeto(projeto):
    if projeto is None:
        return {}
    ordem = projeto.ordem_cadastros
    contextos = {}
    for maquina in ordem.maquinas_escopo:
        modelo = modelo_do_estator(getattr(maquina, "dados_estator", None))
        if modelo:
            contextos[maquina.pk] = ContextoPiloto(ordem, projeto, maquina, modelo)
    return contextos


def desenhos_do_projeto(projeto):
    escopo = {"item__subconjunto__conjunto__os": projeto}
    desenhos = DocumentoItem.objects.filter(tipo_documento="DT", **escopo).select_related(
        "item__subconjunto__conjunto__os__ordem_cadastros",
    )
    quantidades = {}
    for desenho_id, qtd in ItemListaMaterialDocumento.objects.filter(
        documento_referencia__in=desenhos, documento__item__subconjunto__conjunto__os=projeto,
    ).values_list("documento_referencia_id", "qtd").distinct():
        if qtd and qtd.strip().isdecimal():
            quantidades.setdefault(desenho_id, set()).add(int(qtd))

    opcoes = {}
    for doc in sorted(desenhos, key=lambda desenho: desenho.codigo_completo):
        item = doc.item
        subconjunto = item.subconjunto
        conjunto = subconjunto.conjunto
        titulo_2 = " - ".join(filter(None, (
            conjunto.titulo_1 if conjunto.acronimo_vv not in {"01", "001", "1"} else "",
            subconjunto.titulo_2 if not conjunto.eh_modelo_2 and subconjunto.acronimo_uu not in {"01", "001", "1"} else "",
        )))
        qtds = quantidades.get(doc.pk, set())
        opcoes[doc.pk] = {
            "codigo": doc.codigo_completo,
            "rotulo": f"{doc.codigo_completo} — {doc.nome_completo_formatado}",
            "nome": doc.nome_arquivo_padrao,
            "titulo_1": projeto.titulo_documentos,
            "titulo_2": "" if doc.esconder_titulo_2 else ((doc.titulo_2_custom or "").strip() or titulo_2),
            "titulo_3": "" if doc.esconder_titulo_3 else ((doc.titulo_3_custom or "").strip() or (item.titulo_3 or "").strip()),
            "quantidade": next(iter(qtds)) if len(qtds) == 1 else "",
            "codigo_cliente": "-",
        }
    return opcoes
