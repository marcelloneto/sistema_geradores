import json

from django.db.models import Count
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import Cliente, UnidadeGeradora, Usinas
from .forms import UnidadeGeradoraForm, UsinaForm


def _serializar_usina_resumo(usina) -> dict:
    total_ugs = getattr(usina, "total_ugs_cadastradas", None)
    if total_ugs is None:
        total_ugs = usina.unidades_geradoras.count()

    total_maqs = getattr(usina, "total_maquinas_cadastradas", None)
    if total_maqs is None:
        total_maqs = usina.maquinas.count()

    return {
        "id": usina.id,
        "nome": usina.nome,
        "codigo_ceg": usina.codigo_ceg or "",
        "tipo": usina.tipo or "",
        "tipo_display": usina.get_tipo_display() if usina.tipo else "",
        "localizacao": usina.localizacao or "",
        "estado": usina.estado or "",
        "operadora_id": usina.operadora_id,
        "operadora_nome": usina.operadora.nome if usina.operadora else "",
        "n_maquinas": usina.n_maquinas,
        "total_ugs_cadastradas": total_ugs,
        "total_maquinas_cadastradas": total_maqs,
        "potencia_total": float(usina.potencia_total) if usina.potencia_total is not None else None,
        "capacidade_ponte_rolante_t": (
            float(usina.capacidade_ponte_rolante_t)
            if usina.capacidade_ponte_rolante_t is not None
            else None
        ),
        "observacoes": usina.observacoes or "",
        "data_registro": usina.data_registro.strftime("%d/%m/%Y") if usina.data_registro else "",
    }


def _serializar_usina_detalhe(usina_pk: int) -> dict:
    usina = (
        Usinas.objects.select_related("operadora")
        .prefetch_related("unidades_geradoras__maquina", "maquinas__unidade_geradora")
        .get(pk=usina_pk)
    )

    unidades = []
    for ug in usina.unidades_geradoras.all():
        maq = getattr(ug, "maquina", None)
        unidades.append(
            {
                "id": ug.id,
                "nome": ug.nome,
                "potencia_kva": float(ug.potencia_kva) if ug.potencia_kva is not None else None,
                "tensao_kv": float(ug.tensao_kv) if ug.tensao_kv is not None else None,
                "fabricante": ug.fabricante or "",
                "tipo_turbina": ug.tipo_turbina or "",
                "tipo_turbina_display": ug.get_tipo_turbina_display() if ug.tipo_turbina else "",
                "ano_operacao": ug.ano_operacao,
                "status": ug.status,
                "status_display": ug.get_status_display(),
                "observacoes": ug.observacoes or "",
                "maquina_id": maq.id if maq else None,
                "maquina_serie": maq.numero_serie if maq else "",
                "maquina_url": reverse("maquinas:home", args=[maq.id]) if maq else None,
            }
        )

    maquinas = []
    for maq in usina.maquinas.all():
        maquinas.append(
            {
                "id": maq.id,
                "numero_serie": maq.numero_serie,
                "unidade_geradora": maq.unidade_geradora.nome if maq.unidade_geradora else "",
                "potencia_kva": float(maq.potencia_kva) if maq.potencia_kva is not None else None,
                "tensao_v": float(maq.tensao_v) if maq.tensao_v is not None else None,
                "rotacao_rpm": float(maq.rotacao_rpm) if maq.rotacao_rpm is not None else None,
                "numero_polos": maq.numero_polos,
                "url": reverse("maquinas:home", args=[maq.id]),
            }
        )

    dados = _serializar_usina_resumo(usina)
    dados["unidades"] = unidades
    dados["maquinas"] = maquinas
    return dados


def _parse_payload(request) -> dict:
    if request.content_type and "application/json" in request.content_type:
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
            return {k: ("" if v is None else v) for k, v in body.items()}
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST.dict()


def _formatar_erros_form(form) -> dict:
    return {campo: [str(msg) for msg in msgs] for campo, msgs in form.errors.items()}


@method_decorator(ensure_csrf_cookie, name="dispatch")
class UsinaListView(View):
    def get(self, request):
        usinas_qs = (
            Usinas.objects.select_related("operadora")
            .annotate(
                total_ugs_cadastradas=Count("unidades_geradoras", distinct=True),
                total_maquinas_cadastradas=Count("maquinas", distinct=True),
            )
            .order_by("nome")
        )

        usinas_data = [_serializar_usina_resumo(u) for u in usinas_qs]
        clientes_data = list(Cliente.objects.order_by("nome").values("id", "nome"))

        initial_data = {
            "usinas": usinas_data,
            "clientes": clientes_data,
            "choices": {
                "tipos": [
                    {"value": cod, "label": label} for cod, label in Usinas.TipoUsina.choices
                ],
                "turbinas": [
                    {"value": cod, "label": label}
                    for cod, label in UnidadeGeradora.TipoTurbina.choices
                ],
                "status_ug": [
                    {"value": cod, "label": label}
                    for cod, label in UnidadeGeradora.StatusOperacional.choices
                ],
            },
            "filtros_iniciais": {
                "tipo": request.GET.get("tipo", "").strip(),
                "estado": request.GET.get("estado", "").strip(),
                "operadora": request.GET.get("operadora", "").strip(),
                "q": request.GET.get("q", "").strip(),
            },
            "urls": {
                "portal_home": reverse("portal:home"),
                "api_criar": reverse("usinas:api_usina_criar"),
                "api_detalhe_base": reverse("usinas:api_usina_detalhe", args=[0]),
                "api_editar_base": reverse("usinas:api_usina_editar", args=[0]),
                "api_ug_criar_base": reverse("usinas:api_ug_criar", args=[0]),
                "api_ug_remover_base": reverse("usinas:api_ug_remover", args=[0, 0]),
                "api_cliente_criar": reverse("usinas:api_cliente_criar"),
            },
            "csrf_token": get_token(request),
        }

        return render(request, "usinas/lista.html", {"initial_data": initial_data})


# ==============================================================================
# ENDPOINTS API JSON (consumidos pelo frontend React)
# ==============================================================================
class UsinaApiDetalheView(View):
    def get(self, request, pk):
        get_object_or_404(Usinas, pk=pk)
        return JsonResponse({"detalhe": _serializar_usina_detalhe(pk)})


class UsinaApiCriarView(View):
    def post(self, request):
        form = UsinaForm(_parse_payload(request))
        if form.is_valid():
            usina = form.save()
            detalhe = _serializar_usina_detalhe(usina.pk)
            resumo = {k: v for k, v in detalhe.items() if k not in ("unidades", "maquinas")}
            return JsonResponse(
                {
                    "usina": resumo,
                    "detalhe": detalhe,
                    "mensagem": f"Instalação '{usina.nome}' cadastrada com sucesso.",
                },
                status=201,
            )
        return JsonResponse({"errors": _formatar_erros_form(form)}, status=400)


class UsinaApiEditarView(View):
    def post(self, request, pk):
        usina = get_object_or_404(Usinas, pk=pk)
        form = UsinaForm(_parse_payload(request), instance=usina)
        if form.is_valid():
            usina = form.save()
            detalhe = _serializar_usina_detalhe(usina.pk)
            resumo = {k: v for k, v in detalhe.items() if k not in ("unidades", "maquinas")}
            return JsonResponse(
                {
                    "usina": resumo,
                    "detalhe": detalhe,
                    "mensagem": "Dados da instalação atualizados com sucesso.",
                }
            )
        return JsonResponse({"errors": _formatar_erros_form(form)}, status=400)


class UnidadeGeradoraApiCriarView(View):
    def post(self, request, pk):
        usina = get_object_or_404(Usinas, pk=pk)
        form = UnidadeGeradoraForm(_parse_payload(request))
        if form.is_valid():
            ug = form.save(commit=False)
            ug.usina = usina
            ug.save()
            detalhe = _serializar_usina_detalhe(usina.pk)
            resumo = {k: v for k, v in detalhe.items() if k not in ("unidades", "maquinas")}
            return JsonResponse(
                {
                    "usina": resumo,
                    "detalhe": detalhe,
                    "mensagem": f"Unidade '{ug.nome}' adicionada.",
                },
                status=201,
            )
        return JsonResponse({"errors": _formatar_erros_form(form)}, status=400)


class UnidadeGeradoraApiRemoverView(View):
    def post(self, request, pk, ug_pk):
        usina = get_object_or_404(Usinas, pk=pk)
        ug = get_object_or_404(UnidadeGeradora, pk=ug_pk, usina=usina)
        nome_ug = ug.nome
        ug.delete()
        detalhe = _serializar_usina_detalhe(usina.pk)
        resumo = {k: v for k, v in detalhe.items() if k not in ("unidades", "maquinas")}
        return JsonResponse(
            {
                "usina": resumo,
                "detalhe": detalhe,
                "mensagem": f"Unidade '{nome_ug}' removida.",
            }
        )


def _criar_cliente_json(request):
    """Cria um Cliente via JSON (POST autenticado + CSRF) e retorna JsonResponse."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "error": "Autenticação necessária.",
                "errors": {"__all__": ["Autenticação necessária."]},
            },
            status=401,
        )

    payload = _parse_payload(request)
    nome = str(payload.get("nome", "")).strip()
    localizacao = str(payload.get("localizacao", "")).strip()
    meio_contato_1 = str(payload.get("meio_contato_1", "")).strip()
    contato_1 = str(payload.get("contato_1", "")).strip()
    meio_contato_2 = str(payload.get("meio_contato_2", "")).strip()
    contato_2 = str(payload.get("contato_2", "")).strip()

    errors: dict[str, list[str]] = {}
    if not nome:
        errors["nome"] = ["Informe o nome do cliente."]
    elif len(nome) > 150:
        errors["nome"] = ["O nome do cliente deve ter no máximo 150 caracteres."]
    elif Cliente.objects.filter(nome__iexact=nome).exists():
        errors["nome"] = [f"Já existe um cliente cadastrado com o nome '{nome}'."]

    if len(localizacao) > 200:
        errors["localizacao"] = ["A localização deve ter no máximo 200 caracteres."]
    if len(meio_contato_1) > 50:
        errors["meio_contato_1"] = ["Máximo de 50 caracteres."]
    if len(contato_1) > 150:
        errors["contato_1"] = ["Máximo de 150 caracteres."]
    if len(meio_contato_2) > 50:
        errors["meio_contato_2"] = ["Máximo de 50 caracteres."]
    if len(contato_2) > 150:
        errors["contato_2"] = ["Máximo de 150 caracteres."]

    if errors:
        first_msg = next(iter(errors.values()))[0]
        return JsonResponse({"error": first_msg, "errors": errors}, status=400)

    cliente = Cliente.objects.create(
        nome=nome,
        localizacao=localizacao,
        meio_contato_1=meio_contato_1,
        contato_1=contato_1,
        meio_contato_2=meio_contato_2,
        contato_2=contato_2,
    )
    return JsonResponse(
        {
            "cliente": {
                "id": cliente.id,
                "nome": cliente.nome,
                "localizacao": cliente.localizacao,
                "meio_contato_1": cliente.meio_contato_1,
                "contato_1": cliente.contato_1,
                "meio_contato_2": cliente.meio_contato_2,
                "contato_2": cliente.contato_2,
            },
            "mensagem": f"Cliente '{cliente.nome}' cadastrado com sucesso.",
        },
        status=201,
    )


class ClienteApiCriarView(View):
    def post(self, request):
        return _criar_cliente_json(request)


# ==============================================================================
# VIEWS LEGADAS DO PAINEL HTML (mantidas por compatibilidade)
# ==============================================================================
def _contexto_visualizar_usina(usina, ug_form=None, abrir_form_ug=False, mensagem_sucesso=None):
    usina = (
        Usinas.objects.select_related("operadora")
        .prefetch_related("unidades_geradoras__maquina", "maquinas__unidade_geradora")
        .get(pk=usina.pk)
    )
    return {
        "usina": usina,
        "modo": "visualizar",
        "unidades": usina.unidades_geradoras.all(),
        "maquinas": usina.maquinas.all(),
        "ug_form": ug_form or UnidadeGeradoraForm(),
        "abrir_form_ug": abrir_form_ug,
        "salvo_sucesso": mensagem_sucesso,
    }


class UsinaPainelView(View):
    template_name = "usinas/partials/detalhe_usina.html"

    def get(self, request, pk):
        usina = get_object_or_404(Usinas, pk=pk)
        modo = request.GET.get("modo", "visualizar")
        if modo == "editar":
            return render(
                request,
                self.template_name,
                {"usina": usina, "modo": "editar", "form": UsinaForm(instance=usina)},
            )
        return render(request, self.template_name, _contexto_visualizar_usina(usina))

    def post(self, request, pk):
        usina = get_object_or_404(Usinas, pk=pk)
        form = UsinaForm(request.POST, instance=usina)
        if form.is_valid():
            usina = form.save()
            response = render(
                request,
                self.template_name,
                _contexto_visualizar_usina(
                    usina, mensagem_sucesso="Dados da usina atualizados com sucesso."
                ),
            )
            response["X-Usina-Salva"] = "1"
            return response
        return render(
            request,
            self.template_name,
            {"usina": usina, "modo": "editar", "form": form},
        )


class UsinaNovoPainelView(View):
    template_name = "usinas/partials/detalhe_usina.html"

    def get(self, request):
        initial = {}
        tipo = request.GET.get("tipo", "").strip()
        if tipo:
            initial["tipo"] = tipo
        return render(
            request,
            self.template_name,
            {"usina": None, "modo": "criar", "form": UsinaForm(initial=initial)},
        )

    def post(self, request):
        form = UsinaForm(request.POST)
        if form.is_valid():
            usina = form.save()
            response = render(
                request,
                self.template_name,
                _contexto_visualizar_usina(
                    usina, mensagem_sucesso=f"Usina '{usina.nome}' cadastrada com sucesso."
                ),
            )
            response["X-Usina-Salva"] = "1"
            return response
        return render(
            request,
            self.template_name,
            {"usina": None, "modo": "criar", "form": form},
        )


class UnidadeGeradoraPainelCreateView(View):
    template_name = "usinas/partials/detalhe_usina.html"

    def post(self, request, pk):
        usina = get_object_or_404(Usinas, pk=pk)
        ug_form = UnidadeGeradoraForm(request.POST)
        if ug_form.is_valid():
            ug = ug_form.save(commit=False)
            ug.usina = usina
            ug.save()
            response = render(
                request,
                self.template_name,
                _contexto_visualizar_usina(
                    usina, mensagem_sucesso=f"Unidade '{ug.nome}' adicionada."
                ),
            )
            response["X-Usina-Salva"] = "1"
            return response
        return render(
            request,
            self.template_name,
            _contexto_visualizar_usina(usina, ug_form=ug_form, abrir_form_ug=True),
        )


class UnidadeGeradoraPainelDeleteView(View):
    template_name = "usinas/partials/detalhe_usina.html"

    def post(self, request, pk, ug_pk):
        usina = get_object_or_404(Usinas, pk=pk)
        ug = get_object_or_404(UnidadeGeradora, pk=ug_pk, usina=usina)
        nome_ug = ug.nome
        ug.delete()
        response = render(
            request,
            self.template_name,
            _contexto_visualizar_usina(
                usina, mensagem_sucesso=f"Unidade '{nome_ug}' removida."
            ),
        )
        response["X-Usina-Salva"] = "1"
        return response
