from urllib.parse import urlencode

from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse

from cadastros.models import OrdemServico


SECOES = (
    ("visao-geral", "Visão geral"),
    ("prontuarios", "Prontuários"),
    ("calculos", "Cálculos"),
    ("documentos", "Documentos"),
    ("fotos", "Fotos"),
    ("ensaios", "Ensaios"),
    ("modelos-3d", "Modelos 3D"),
)
SECOES_EM_JANELA = ("calculos", "modelos-3d")
SESSAO_RECENTES = "projetos_os_recentes"


def secoes_disponiveis(usuario):
    pode_modelar = usuario.has_perm("cadastros.change_maquina")
    return {
        chave: rotulo for chave, rotulo in SECOES
        if chave != "modelos-3d" or pode_modelar
    }


def url_secao(secao_projeto, os_id=None, **parametros):
    if os_id is None:
        rota = reverse("portal:projetos:global", kwargs={"secao": secao_projeto})
    else:
        rota = reverse("portal:projetos:secao", kwargs={"secao": secao_projeto, "os_id": os_id})
    return f"{rota}?{urlencode(parametros)}" if parametros else rota


def url_com_consulta(nome, *, args=None, **parametros):
    url = reverse(nome, args=args)
    return f"{url}?{urlencode(parametros)}" if parametros else url


def ordem_por_parametro(request):
    os_id = request.GET.get("projeto_os")
    if os_id is None:
        return None
    try:
        os_id = int(os_id)
    except (TypeError, ValueError) as exc:
        raise Http404("Ordem de serviço inválida.") from exc
    return get_object_or_404(ordens_consultaveis(), pk=os_id)


def maquinas_da_os(ordem):
    return sorted(ordem.maquinas_escopo, key=lambda maquina: maquina.pk != ordem.maquina_id)


def maquina_inicial(ordem, maquinas):
    if not maquinas:
        return None
    if len(maquinas) == 1:
        return maquinas[0]
    return next((maquina for maquina in maquinas if maquina.pk == ordem.maquina_id), None)


def url_prontuario(ordem, maquina):
    return url_com_consulta("maquinas:home", args=[maquina.pk], projeto_os=ordem.pk)


def ordens_consultaveis(termo=""):
    ordens = OrdemServico.objects.select_related("cliente").order_by("-data_registro", "-pk")
    for palavra in termo.split()[:8]:
        ordens = ordens.filter(
            Q(numero__icontains=palavra)
            | Q(nome__icontains=palavra)
            | Q(cliente__nome__icontains=palavra)
            | Q(usinas__nome__icontains=palavra)
            | Q(maquina__usina__nome__icontains=palavra)
            | Q(maquinas__usina__nome__icontains=palavra)
            | Q(unidade_fabril__icontains=palavra)
        ).distinct()
    return ordens


def registrar_os_recente(request, os_id):
    recentes = request.session.get(SESSAO_RECENTES, [])
    atualizadas = [os_id, *(pk for pk in recentes if pk != os_id)][:8]
    if recentes != atualizadas:
        request.session[SESSAO_RECENTES] = atualizadas


def ordens_recentes(request):
    ids = request.session.get(SESSAO_RECENTES, [])
    ordens = ordens_consultaveis().in_bulk(ids) if ids else {}
    return [ordens[pk] for pk in ids if pk in ordens]
