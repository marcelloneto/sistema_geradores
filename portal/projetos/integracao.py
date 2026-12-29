from django.shortcuts import redirect

from calculos.views import calculos_do_projeto
from ensaios.views import EnsaioListView
from fotos.views.paginas import galeria_os, lista_os
from organizador.views.os_detalhe import detalhe_os_view
from solidworks.views import piloto_roebel

from .contexto import maquina_inicial, url_prontuario
from .layout import preparar_layout


def abrir_documentos(request, ordem):
    acervos = list(ordem.documentos_organizador.order_by("pk").values_list("pk", flat=True)[:2])
    if len(acervos) == 1:
        preparar_layout(request, "documentos", ordem)
        return detalhe_os_view(request, acervos[0])


def abrir_fotos(request, ordem):
    preparar_layout(request, "fotos", ordem)
    return galeria_os(request, ordem.pk) if ordem else lista_os(request)


def abrir_ensaios(request, ordem):
    preparar_layout(request, "ensaios", ordem)
    return EnsaioListView.as_view()(request, projeto_ordem=ordem)


def abrir_prontuario(ordem, maquinas):
    maquina = maquina_inicial(ordem, maquinas)
    return redirect(url_prontuario(ordem, maquina)) if maquina else None


def abrir_calculos(request, ordem):
    return calculos_do_projeto(request, ordem)


def abrir_modelagem(request, ordem):
    preparar_layout(request, "modelos-3d", ordem)
    return piloto_roebel(request, ordem_projeto=ordem)
