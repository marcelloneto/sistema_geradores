from django.http import Http404
from django.urls import reverse

from portal.projetos.contexto import ordem_por_parametro, url_com_consulta, url_secao
from portal.projetos.layout import preparar_layout


def ativar_navegacao_ensaio(request, ensaio=None):
    ordem = ordem_por_parametro(request)
    if ordem and ensaio and ensaio.ordem_servico_id != ordem.pk:
        raise Http404("O ensaio não pertence à OS informada.")
    if ordem:
        preparar_layout(request, "ensaios", ordem)
    return ordem


def url_ensaio(nome, ordem=None, args=None):
    if ordem:
        return url_com_consulta(nome, args=args, projeto_os=ordem.pk)
    return reverse(nome, args=args)


def url_lista_ensaios(ordem=None):
    return url_secao("ensaios", ordem.pk) if ordem else reverse("ensaios:lista")
