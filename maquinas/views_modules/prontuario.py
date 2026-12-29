import json

from django.contrib import messages
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    ResIsolamento,
)

from portal.projetos.contexto import maquinas_da_os, ordem_por_parametro, url_com_consulta, url_prontuario
from portal.projetos.layout import preparar_layout

from ..forms import (
    DadosBobinaForm,
    DadosEnsaiosForm,
    DadosEstatorForm,
    DadosGeometricosForm,
    DadosMaquinaForm,
    DadosPerifericosForm,
    MateriaisBobinagemRoebelForm,
)


def _escopo_prontuario(request, maquina):
    ordem = ordem_por_parametro(request)
    maquinas = maquinas_da_os(ordem) if ordem else []
    if ordem and not any(item.pk == maquina.pk for item in maquinas):
        raise Http404("A máquina não pertence à OS informada.")
    return ordem, maquinas


def _retorno_prontuario(rota, maquina, ordem):
    if ordem:
        return redirect(url_com_consulta(rota, args=[maquina.pk], projeto_os=ordem.pk))
    return redirect(rota, pk=maquina.pk)


def _render_prontuario_react(request, pk, active_tab: str):
    from ..prontuario_service import serializar_prontuario_completo

    maquina = get_object_or_404(Maquina.objects.select_related("cliente", "usina"), pk=pk)
    ordem, maquinas = _escopo_prontuario(request, maquina)
    if ordem:
        preparar_layout(
            request, "prontuarios", ordem, maquina_id=maquina.pk,
            maquinas=[
                {"id": item.pk, "serie": item.numero_serie, "url": url_prontuario(ordem, item),
                 "principal": item.pk == ordem.maquina_id}
                for item in maquinas
            ],
        )

    initial_data = serializar_prontuario_completo(maquina, active_tab, compactar_opcoes=True)
    initial_data["csrf_token"] = get_token(request)
    return render(
        request,
        "maquinas/prontuario_react.html",
        {"maquina": maquina, "initial_data": initial_data},
    )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaquinaHomeView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "dados_gerais")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        form = DadosMaquinaForm(request.POST, instance=maquina)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados gerais da máquina atualizados com sucesso.")
            return _retorno_prontuario("maquinas:home", maquina, ordem)
        return _render_prontuario_react(request, pk, "dados_gerais")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class EstatorView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "estator")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        form = DadosEstatorForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados do estator atualizados com sucesso.")
            return _retorno_prontuario("maquinas:estator", maquina, ordem)
        return _render_prontuario_react(request, pk, "estator")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class GeometricosView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "geometricos")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        form = DadosGeometricosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados geométricos atualizados com sucesso.")
            return _retorno_prontuario("maquinas:geometricos", maquina, ordem)
        return _render_prontuario_react(request, pk, "geometricos")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class PerifericosView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "perifericos")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        form = DadosPerifericosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados periféricos atualizados com sucesso.")
            return _retorno_prontuario("maquinas:perifericos", maquina, ordem)
        return _render_prontuario_react(request, pk, "perifericos")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class EnsaiosView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "ensaios")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        form = DadosEnsaiosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados de ensaios atualizados com sucesso.")
            return _retorno_prontuario("maquinas:ensaios", maquina, ordem)
        return _render_prontuario_react(request, pk, "ensaios")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ConstrutivosView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "construtivos")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        form = DadosBobinaForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados construtivos da bobina atualizados com sucesso.")
            return _retorno_prontuario("maquinas:construtivos", maquina, ordem)
        return _render_prontuario_react(request, pk, "construtivos")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class BobinagemRoebelView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "bobinagem")

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordem, _ = _escopo_prontuario(request, maquina)
        dados, _ = MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina, posicao="topo")
        form = MateriaisBobinagemRoebelForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Materiais de bobinagem atualizados com sucesso.")
            return _retorno_prontuario("maquinas:bobinagem_roebel", maquina, ordem)
        return _render_prontuario_react(request, pk, "bobinagem")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class FabricacaoView(View):
    def get(self, request, pk):
        return _render_prontuario_react(request, pk, "fabricacao")


class ProntuarioSalvarApiView(View):
    def post(self, request, pk):
        from ..prontuario_service import salvar_secao_prontuario

        if not request.user.is_authenticated:
            return JsonResponse({"error": "Autenticação necessária."}, status=401)

        maquina = get_object_or_404(Maquina, pk=pk)
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"error": "JSON inválido."}, status=400)

        tab_id = str(body.get("tab_id") or "").strip()
        fields_data = body.get("fields") or {}
        posicao = body.get("posicao")
        copiar_topo_campos = body.get("copiar_topo_campos")
        if not tab_id or not isinstance(fields_data, dict):
            return JsonResponse({"error": "Parâmetros inválidos."}, status=400)

        ok, resp_data = salvar_secao_prontuario(
            maquina,
            tab_id,
            fields_data,
            posicao=posicao,
            copiar_topo_campos=copiar_topo_campos,
            compactar_opcoes=True,
        )
        return JsonResponse(resp_data, status=200 if ok else 400)


class BobinagemCalcularApiView(View):
    def post(self, request, pk):
        from ..prontuario_service import calcular_bobinagem_dinamico

        if not request.user.is_authenticated:
            return JsonResponse({"error": "Autenticação necessária."}, status=401)

        maquina = get_object_or_404(Maquina, pk=pk)
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            body = {}

        overrides = body.get("overrides") if isinstance(body, dict) else None
        posicao = body.get("posicao") if isinstance(body, dict) else None
        resultado = calcular_bobinagem_dinamico(maquina, overrides=overrides, posicao=posicao)
        return JsonResponse(resultado)
