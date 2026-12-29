import json

from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
    ResIsolamento,
    UnidadeGeradora,
    Usinas,
)

from portal.projetos.contexto import url_secao

from ..forms import NovaMaquinaForm
from .catalogo import _serializar_maquina


def _inicializar_blocos_tecnicos(maquina: Maquina) -> None:
    DadosEstator.objects.get_or_create(maquina=maquina)
    DadosPerifericos.objects.get_or_create(maquina=maquina)
    DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
    DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
    ResIsolamento.objects.get_or_create(maquina=maquina)
    MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina, posicao="topo")
    MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina, posicao="fundo")


class NovaMaquinaView(View):
    @transaction.atomic
    def post(self, request):
        form = NovaMaquinaForm(request.POST)
        if form.is_valid():
            maquina = form.save()
            _inicializar_blocos_tecnicos(maquina)
            return redirect("maquinas:home", pk=maquina.id)

        return redirect("maquinas:lista")


class NovaMaquinaApiView(View):
    @transaction.atomic
    def post(self, request):
        if request.content_type and "application/json" in request.content_type:
            try:
                raw = json.loads(request.body.decode("utf-8") or "{}")
                payload = {k: ("" if v is None else v) for k, v in raw.items()}
            except (ValueError, UnicodeDecodeError):
                payload = {}
        else:
            payload = request.POST.dict()

        form = NovaMaquinaForm(payload)
        if form.is_valid():
            maquina = form.save()
            _inicializar_blocos_tecnicos(maquina)

            return JsonResponse(
                {
                    "maquina": _serializar_maquina(maquina),
                    "redirect_url": reverse("maquinas:home", args=[maquina.id]),
                    "mensagem": f"Máquina '{maquina.numero_serie}' cadastrada com sucesso.",
                },
                status=201,
            )

        erros = {campo: [str(msg) for msg in msgs] for campo, msgs in form.errors.items()}
        return JsonResponse({"errors": erros}, status=400)


class DeletarMaquinaView(View):
    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        maquina.delete()
        return redirect("maquinas:lista")


class UnidadesPorUsinaView(View):
    def get(self, request, usina_id):
        maquina_id = request.GET.get("maquina_id")
        qs = UnidadeGeradora.objects.filter(usina_id=usina_id)
        if maquina_id and maquina_id.isdigit():
            qs = qs.filter(Q(maquina__isnull=True) | Q(maquina__pk=int(maquina_id)))
        else:
            qs = qs.filter(maquina__isnull=True)
        unidades = list(qs.order_by("nome").values("id", "nome"))
        return JsonResponse({"unidades": unidades})


class IrParaCalculosView(View):
    """Encaminha links antigos de Cálculos para a Visão geral da OS."""

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem = OrdemServico.objects.filter(Q(maquina=maquina) | Q(maquinas=maquina)).order_by(
            "-data_registro", "-id",
        ).first()
        if ordem:
            return redirect(url_secao("visao-geral", ordem.pk))
        return redirect("maquinas:lista_os", pk=maquina.pk)


class ClienteApiCriarMaquinasView(View):
    def post(self, request):
        from usinas.views import _criar_cliente_json

        return _criar_cliente_json(request)


class UsinaApiCriarMaquinasView(View):
    def post(self, request):
        from usinas.forms import UsinaForm
        from usinas.views import _formatar_erros_form, _parse_payload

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
        if nome and Usinas.objects.filter(nome__iexact=nome).exists():
            msg = f"Já existe uma instalação cadastrada com o nome '{nome}'."
            return JsonResponse({"error": msg, "errors": {"nome": [msg]}}, status=400)

        form = UsinaForm(payload)
        if form.is_valid():
            usina = form.save()
            return JsonResponse(
                {
                    "usina": {
                        "id": usina.id,
                        "nome": usina.nome,
                        "tipo": usina.tipo or "",
                        "codigo_ceg": usina.codigo_ceg or "",
                        "operadora_id": usina.operadora_id,
                        "operadora_nome": usina.operadora.nome if usina.operadora else "",
                    },
                    "mensagem": f"Instalação '{usina.nome}' cadastrada com sucesso.",
                },
                status=201,
            )

        erros = _formatar_erros_form(form)
        first_msg = next(iter(erros.values()))[0] if erros else "Dados inválidos."
        return JsonResponse({"error": first_msg, "errors": erros}, status=400)
