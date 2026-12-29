from django import forms
from django.core.paginator import Paginator
from django.db.models import Case, Count, F, Q, Subquery, Value, When
from django.http import Http404, JsonResponse
from django.shortcuts import get_list_or_404, get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_headers

from organizador.models import (
    DISCIPLINA_CHOICES, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, TIPO_DOCUMENTO_CHOICES,
    OrdemServico as Acervo,
)
from organizador.services.consulta_documental import consultar_documentos, conjuntos_para_arvore, documentos_para_lista

from .contexto import ordens_consultaveis, url_secao
from .serializacao_documentos import dados_documentos, serializar_ramos


class FiltrosDocumentos(forms.Form):
    q = forms.CharField(
        required=False, label="Código ou título", max_length=150,
        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Código, título, cliente ou usina"}),
    )
    os = forms.CharField(
        required=False, label="Nº da OS", max_length=50,
        widget=forms.TextInput(attrs={"placeholder": "Ex.: 3076.10-2026"}),
    )
    tipo_documento = forms.ChoiceField(required=False, label="Tipo", choices=[("", "Todos"), *TIPO_DOCUMENTO_CHOICES])
    disciplina = forms.ChoiceField(required=False, label="Disciplina", choices=[("", "Todas"), *DISCIPLINA_CHOICES])
    revisao = forms.ChoiceField(required=False, label="Revisão", choices=[("", "Todas"), *REVISAO_CHOICES])
    status = forms.ChoiceField(required=False, label="Situação", choices=[("", "Todas"), *STATUS_DOCUMENTO_CHOICES])

    def clean_os(self):
        valor = self.cleaned_data["os"]
        if not valor or valor.casefold() == "sem-os":
            return valor
        ordem = ordens_consultaveis().filter(numero__iexact=valor).values_list("pk", flat=True).first()
        if ordem is None:
            raise forms.ValidationError("Esta OS não foi encontrada.")
        return ordem


def _consulta(request):
    form = FiltrosDocumentos(request.GET)
    if not form.is_valid():
        return form, consultar_documentos().none(), True
    filtros = form.cleaned_data.copy()
    termo = filtros.pop("q")
    if str(filtros["os"]).casefold() == "sem-os":
        filtros["os"] = None
        filtros["sem_os"] = True
    return form, consultar_documentos(termo=termo, filtros=filtros), bool(termo or any(filtros.values()))


def _consulta_query(request, *, modo=None, expandir=None):
    permitidos = {"modo", "page", "expandir", *FiltrosDocumentos.base_fields}
    params = request.GET.copy()
    for chave in set(params) - permitidos:
        params.pop(chave)
    if modo:
        params["modo"] = modo
        params.pop("page", None)
        params.pop("expandir", None)
    if expandir:
        params["expandir"] = expandir
    return f"?{params.urlencode()}" if params else ""


def _url_consulta(request, **alteracoes):
    return url_secao("documentos") + _consulta_query(request, **alteracoes)


def _acervo_chave(acervo):
    return f"os-{acervo.ordem_cadastros_id}" if acervo.ordem_cadastros_id else f"acervo-{acervo.pk}"


def _links_acervo(acervo):
    if acervo.ordem_cadastros_id:
        return url_secao("documentos", acervo.ordem_cadastros_id)
    return reverse("organizador:detalhe_os", args=[acervo.pk])


def _grupos(request, documentos, filtrado):
    acervos = Acervo.objects.select_related("ordem_cadastros__cliente", "usina")
    escopo_docs = "conjuntos__subconjuntos__itens__documentos"
    filtro_count = Q(**{f"{escopo_docs}__in": Subquery(documentos.values("pk"))}) if filtrado else None
    contagem = Count(escopo_docs, filter=filtro_count)
    if filtrado:
        ids_filtrados = documentos.order_by().values("item__subconjunto__conjunto__os_id")
        acervos = acervos.filter(pk__in=Subquery(ids_filtrados))
    raizes = (
        acervos.order_by().values("ordem_cadastros_id", "ordem_cadastros__numero")
        .annotate(
            legado_id=Case(When(ordem_cadastros__isnull=True, then=F("pk")), default=Value(None)),
        )
        .annotate(acervos_na_raiz=Count("pk", distinct=True))
        .order_by(F("ordem_cadastros__numero").desc(nulls_last=True), "-ordem_cadastros_id", "-legado_id")
    )
    pagina = Paginator(raizes, 20).get_page(request.GET.get("page"))
    os_ids = [raiz["ordem_cadastros_id"] for raiz in pagina if raiz["ordem_cadastros_id"] is not None]
    legados = [raiz["legado_id"] for raiz in pagina if raiz["legado_id"] is not None]
    por_chave = {}
    for acervo in acervos.filter(Q(ordem_cadastros_id__in=os_ids) | Q(pk__in=legados)).annotate(
        total_documentos=contagem,
    ).order_by("pk"):
        por_chave.setdefault(_acervo_chave(acervo), []).append(acervo)

    grupos = []
    for raiz in pagina:
        tipo, pk = ("os", raiz["ordem_cadastros_id"]) if raiz["ordem_cadastros_id"] else ("acervo", raiz["legado_id"])
        chave = f"{tipo}-{pk}"
        membros = por_chave.get(chave, [])
        if not membros:
            continue
        primeiro = membros[0]
        grupo = {
            "chave": chave, "ordem": primeiro.ordem_cadastros, "ordem_id": primeiro.ordem_cadastros_id,
            "titulo": primeiro.nome_os if primeiro.ordem_cadastros_id else primeiro.titulo_documentos,
            "url_projeto": _links_acervo(primeiro),
            "total": sum(acervo.total_documentos for acervo in membros),
            "url_ramo": reverse("portal:projetos:ramo_documentos", args=[tipo, pk]) + _consulta_query(request),
        }
        if request.GET.get("expandir") == chave:
            grupo["ramos"] = _ramos(request, membros, documentos, filtrado, chave)
        grupos.append(grupo)
    return pagina, grupos


def _ramos(request, membros, documentos, filtrado, chave):
    retorno = _url_consulta(request, expandir=chave)
    return [
        {
            "acervo": acervo,
            "conjuntos": conjuntos_para_arvore(acervo, documentos, filtrado=filtrado),
            "retorno": retorno,
        }
        for acervo in membros
    ]


def contexto_documentos_globais(request):
    form, documentos, filtrado = _consulta(request)
    modo = "lista" if request.GET.get("modo") == "lista" else "hierarquia"
    contexto = {
        "documentos_globais": True,
        "filtros_documentos": form,
        "modo_documentos": modo,
        "url_hierarquia": _url_consulta(request, modo="hierarquia"),
        "url_lista": _url_consulta(request, modo="lista"),
        "pode_criar_acervo": request.user.has_perm("organizador.add_ordemservico"),
    }
    if modo == "lista":
        pagina = Paginator(documentos_para_lista(documentos), 25).get_page(request.GET.get("page"))
        contexto.update(pagina_documentos=pagina, retorno_documentos=_url_consulta(request))
    else:
        pagina, grupos = _grupos(request, documentos, filtrado)
        contexto.update(pagina_documentos=pagina, grupos_documentos=grupos)
    contexto["documentos_initial_data"] = dados_documentos(contexto)
    return contexto


@require_GET
@vary_on_headers("Accept")
def ramo_documentos(request, tipo, pk):
    form, documentos, filtrado = _consulta(request)
    como_json = request.get_preferred_type(["text/html", "application/json"]) == "application/json"
    if not form.is_valid():
        if como_json:
            return JsonResponse({"ramos": []}, status=400)
        return render(request, "portal/projetos/documentos/ramo.html", {"ramos": []}, status=400)
    acervos = Acervo.objects.select_related("ordem_cadastros__cliente", "usina")
    if tipo == "os":
        membros = get_list_or_404(acervos.order_by("pk"), ordem_cadastros_id=pk)
    elif tipo == "acervo":
        membros = [get_object_or_404(acervos, pk=pk, ordem_cadastros__isnull=True)]
    else:
        raise Http404("Ramo documental inválido.")
    if filtrado:
        ids = set(documentos.filter(item__subconjunto__conjunto__os__in=membros).values_list(
            "item__subconjunto__conjunto__os_id", flat=True,
        ).distinct())
        membros = [acervo for acervo in membros if acervo.pk in ids]
    ramos = _ramos(request, membros, documentos, filtrado, f"{tipo}-{pk}")
    if como_json:
        return JsonResponse({"ramos": serializar_ramos(ramos)})
    return render(request, "portal/projetos/documentos/ramo.html", {"ramos": ramos})
