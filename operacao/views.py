from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View

from cadastros.models import Cliente, Maquina, OrdemServico, TipoAcionamento, TipoPlanta, Usinas
from .forms import OrdemServicoForm, RegistroClienteForm, RegistroMaquinaForm


def _formatar_localizacao_usina(localizacao: str, estado: str) -> str:
    loc = (localizacao or "").strip()
    uf = (estado or "").strip().upper()
    if loc and uf:
        if loc.upper().endswith(f"- {uf}") or loc.upper().endswith(f"/{uf}") or loc.upper().endswith(f" {uf}"):
            return loc
        return f"{loc} - {uf}"
    return loc or uf


def _sugerir_acionamento_usina(usina) -> str:
    tipo = (usina.tipo or "").upper()
    if tipo in ("UHE", "PCH", "CGH"):
        return TipoAcionamento.HIDROGERADOR
    turbinas = [
        ug.tipo_turbina
        for ug in usina.unidades_geradoras.all()
        if ug.tipo_turbina
    ]
    if tipo == "IND":
        if "motor_gas" in turbinas:
            return TipoAcionamento.MOTOGERADOR_GAS
        if "vapor" in turbinas:
            return TipoAcionamento.TURBOGERADOR_VAPOR
        return TipoAcionamento.MOTOGERADOR_DIESEL
    if tipo == "UTE":
        if "gas" in turbinas:
            return TipoAcionamento.TURBOGERADOR_GAS
        return TipoAcionamento.TURBOGERADOR_VAPOR
    return ""


def _catalogo_usinas_maquinas():
    usinas = []
    for u in (
        Usinas.objects.select_related("operadora")
        .prefetch_related("unidades_geradoras")
        .order_by("nome")
    ):
        ugs = [ug.nome for ug in u.unidades_geradoras.all() if ug.nome]
        usinas.append(
            {
                "id": u.id,
                "nome": u.nome,
                "tipo": u.tipo or "",
                "tipo_display": u.get_tipo_display() if u.tipo else "",
                "estado": u.estado or "",
                "localizacao": u.localizacao or "",
                "localizacao_completa": _formatar_localizacao_usina(u.localizacao, u.estado),
                "operadora_id": u.operadora_id,
                "operadora_nome": u.operadora.nome if u.operadora else "",
                "tipo_acionamento_sugerido": _sugerir_acionamento_usina(u),
                "unidades_geradoras": ugs,
            }
        )

    maquinas = [
        {
            "id": m.id,
            "numero_serie": m.numero_serie,
            "cliente_id": m.cliente_id,
            "cliente_nome": m.cliente.nome if m.cliente else "",
            "tipo_planta": m.tipo_planta or "usina",
            "usina_id": m.usina_id,
            "usina_nome": m.usina.nome if m.usina else "",
            "unidade_geradora": m.unidade_geradora.nome if m.unidade_geradora else "",
            "unidade_fabril": m.unidade_fabril or "",
            "tag_equipamento": m.tag_equipamento or (m.unidade_geradora.nome if m.unidade_geradora else ""),
            "tipo_acionamento": m.tipo_acionamento or "",
            "potencia_kva": float(m.potencia_kva) if m.potencia_kva is not None else None,
        }
        for m in Maquina.objects.select_related("cliente", "usina", "unidade_geradora").order_by("numero_serie")
    ]
    return usinas, maquinas


def _contexto_modal_usina():
    return {
        "tipos_usina_choices": Usinas.TipoUsina.choices,
        "tipos_planta_choices": TipoPlanta.choices,
        "tipos_acionamento_choices": TipoAcionamento.choices,
        "clientes_modal": Cliente.objects.order_by("nome").values("id", "nome"),
    }


# 1. Página principal de Gestão de Ordens de Serviço
class HomeOSView(View):
    def _render_home(self, request, ordem_selecionada, form):
        ordens = (
            OrdemServico.objects.select_related("cliente", "maquina")
            .prefetch_related("usinas", "maquinas__usina", "maquinas__unidade_geradora")
            .all()
            .order_by("-id")
        )
        usinas_cat, maquinas_cat = _catalogo_usinas_maquinas()
        return render(request, "operacao/home.html", {
            "ordens": ordens,
            "ordem_selecionada": ordem_selecionada,
            "form": form,
            "usinas_catalogo": usinas_cat,
            "maquinas_catalogo": maquinas_cat,
            **_contexto_modal_usina(),
        })

    def get(self, request):
        os_numero = request.GET.get("os")
        ordem_selecionada = None
        form = None

        if os_numero:
            ordem_selecionada = (
                OrdemServico.objects.select_related("cliente", "maquina", "maquina__usina")
                .prefetch_related("usinas", "maquinas__usina", "maquinas__unidade_geradora")
                .filter(numero=os_numero)
                .first()
            )
            if ordem_selecionada:
                form = OrdemServicoForm(instance=ordem_selecionada)

        return self._render_home(request, ordem_selecionada, form)

    def post(self, request):
        os_numero = request.GET.get("os")
        if os_numero:
            ordem_selecionada = get_object_or_404(OrdemServico, numero=os_numero)
            form = OrdemServicoForm(request.POST, instance=ordem_selecionada)
            if form.is_valid():
                ordem_salva = form.save()
                messages.success(request, f"Ordem de Serviço {ordem_salva.numero} atualizada com sucesso.")
                return redirect(f"{request.path}?os={ordem_salva.numero}")
            return self._render_home(request, ordem_selecionada, form)

        return self.get(request)


# 2. Tela dedicada para Abertura de Nova OS
class NovaOrdemView:
    @staticmethod
    def nova_os(request):
        if request.method == "POST":
            form = OrdemServicoForm(request.POST)
            if form.is_valid():
                nova_os = form.save()
                messages.success(request, f"Ordem de Serviço {nova_os.numero} aberta com sucesso.")
                return redirect(f"{reverse_lazy('operacao:home')}?os={nova_os.numero}")
        else:
            form = OrdemServicoForm()

        usinas_cat, maquinas_cat = _catalogo_usinas_maquinas()
        return render(request, "operacao/nova_os.html", {
            "form": form,
            "usinas_catalogo": usinas_cat,
            "maquinas_catalogo": maquinas_cat,
            **_contexto_modal_usina(),
        })


# 3. API JSON para popular máquinas no formulário de criação
class ApiOperacaoView:
    @staticmethod
    def carregar_maquinas_cliente(request):
        cliente_id = request.GET.get("cliente_id")
        usina_id = request.GET.get("usina_id")
        qs = Maquina.objects.select_related("usina").order_by("numero_serie")
        if cliente_id:
            qs = qs.filter(cliente_id=cliente_id)
        if usina_id:
            qs = qs.filter(usina_id=usina_id)
        if not cliente_id and not usina_id:
            return JsonResponse([], safe=False)

        dados = [
            {
                "id": m.id,
                "numero_serie": m.numero_serie,
                "usina_id": m.usina_id,
                "usina_nome": m.usina.nome if m.usina else "",
                "potencia_kva": float(m.potencia_kva) if m.potencia_kva is not None else None,
            }
            for m in qs
        ]
        return JsonResponse(dados, safe=False)


# 4. Ações de Cadastro Rápido / Modais
class Registro:
    @staticmethod
    def registrar_os(request):
        if request.method == "POST":
            form = OrdemServicoForm(request.POST)
            if form.is_valid():
                nova_os = form.save()
                return redirect(f"{reverse_lazy('operacao:home')}?os={nova_os.numero}")
        return redirect(request.META.get("HTTP_REFERER", "operacao:home"))

    @staticmethod
    def registrar_cliente(request):
        if request.method == "POST":
            form = RegistroClienteForm(request.POST)
            if form.is_valid():
                form.save()
        return redirect(request.META.get("HTTP_REFERER", "operacao:home"))

    @staticmethod
    def registrar_maquina(request):
        if request.method == "POST":
            form = RegistroMaquinaForm(request.POST)
            if form.is_valid():
                form.save()
        return redirect(request.META.get("HTTP_REFERER", "operacao:home"))


class DeletarOSView(View):
    def post(self, request, pk):
        ordem = get_object_or_404(OrdemServico, pk=pk)
        ordem.delete()
        return redirect("listagem:home")
