from django.http import Http404

from portal.projetos.contexto import maquina_inicial, maquinas_da_os, ordem_por_parametro, url_secao


def contexto_projeto(request, ordem=None):
    ordem = ordem or ordem_por_parametro(request)
    if ordem is None:
        return None, [], None
    maquinas = maquinas_da_os(ordem)
    parametro = request.GET.get("maquina")
    if parametro is None:
        return ordem, maquinas, maquina_inicial(ordem, maquinas)
    maquina = next((item for item in maquinas if str(item.pk) == parametro), None)
    if maquina is None:
        raise Http404("A máquina informada não está vinculada à OS.")
    return ordem, maquinas, maquina


def url_calculos(ordem, maquina, secao, *, janela=False):
    parametros = {"maquina": maquina.pk}
    if secao != "consolidado":
        parametros["secao"] = secao
    if janela:
        parametros["janela"] = 1
    return url_secao("calculos", ordem.pk, **parametros)
