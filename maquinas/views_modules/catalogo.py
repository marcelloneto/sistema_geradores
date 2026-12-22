from django.db.models import Count, Q
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import (
    Cliente,
    Maquina,
    OrdemServico,
    TipoAcionamento,
    TipoPlanta,
    Usinas,
)


def _serializar_maquina(m) -> dict:
    total_os = getattr(m, "total_os", None)
    if total_os is None:
        total_os = m.ordens_servico.count()

    local_nome = m.usina.nome if (m.tipo_planta == "usina" and m.usina) else (m.unidade_fabril or "")
    tag_nome = m.tag_equipamento or (
        m.unidade_geradora.nome if (m.tipo_planta == "usina" and m.unidade_geradora) else ""
    )

    return {
        "id": m.id,
        "numero_serie": m.numero_serie,
        "cliente_id": m.cliente_id,
        "cliente_nome": m.cliente.nome if m.cliente else "",
        "tipo_planta": m.tipo_planta or "usina",
        "tipo_planta_display": m.get_tipo_planta_display() if m.tipo_planta else "Usina de Geração",
        "usina_nome": m.usina.nome if m.usina else "",
        "unidade_geradora": m.unidade_geradora.nome if m.unidade_geradora else "",
        "unidade_fabril": m.unidade_fabril or "",
        "tag_equipamento": tag_nome,
        "local_instalacao": local_nome,
        "tipo_acionamento": m.tipo_acionamento or "",
        "tipo_acionamento_display": m.get_tipo_acionamento_display() if m.tipo_acionamento else "",
        "tipo": m.tipo or "",
        "tipo_display": m.get_tipo_display() if m.tipo else "",
        "potencia_kva": float(m.potencia_kva) if m.potencia_kva is not None else None,
        "potencia_kw": float(m.potencia_kw) if m.potencia_kw is not None else None,
        "tensao_v": float(m.tensao_v) if m.tensao_v is not None else None,
        "numero_polos": m.numero_polos,
        "rotacao_rpm": float(m.rotacao_rpm) if m.rotacao_rpm is not None else None,
        "total_os": total_os,
        "prontuario_url": reverse("maquinas:home", args=[m.id]),
        "os_url": reverse("maquinas:lista_os", args=[m.id]),
        "delete_url": reverse("maquinas:deletar_maquina", args=[m.id]),
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaquinaListView(View):
    def get(self, request):
        maquinas_qs = (
            Maquina.objects.select_related("cliente", "usina", "unidade_geradora")
            .annotate(total_os=Count("ordens_servico", distinct=True))
            .order_by("numero_serie")
        )
        clientes_data = list(Cliente.objects.order_by("nome").values("id", "nome"))
        usinas_data = list(Usinas.objects.order_by("nome").values("id", "nome"))

        initial_data = {
            "maquinas": [_serializar_maquina(m) for m in maquinas_qs],
            "clientes": clientes_data,
            "usinas": usinas_data,
            "tipos_planta": [
                {"value": cod, "label": label} for cod, label in TipoPlanta.choices
            ],
            "tipos_acionamento": [
                {"value": cod, "label": label} for cod, label in TipoAcionamento.choices
            ],
            "tipos_maquina": [
                {"value": cod, "label": label} for cod, label in Maquina.Tipo.choices
            ],
            "tipos_usina": [
                {"value": cod, "label": label} for cod, label in Usinas.TipoUsina.choices
            ],
            "urls": {
                "portal_home": reverse("portal:home"),
                "api_criar": reverse("maquinas:api_nova_maquina"),
                "api_cliente_criar": reverse("maquinas:api_cliente_criar"),
                "api_usina_criar": reverse("maquinas:api_usina_criar"),
            },
            "csrf_token": get_token(request),
        }

        return render(request, "maquinas/lista.html", {"initial_data": initial_data})


class ListaOSView(View):
    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordens = (
            OrdemServico.objects.filter(Q(maquina=maquina) | Q(maquinas=maquina))
            .select_related("cliente")
            .prefetch_related("usinas", "maquinas")
            .distinct()
            .order_by("-numero")
        )
        return render(
            request,
            "maquinas/lista_os.html",
            {
                "maquina": maquina,
                "ordens": ordens,
            },
        )
