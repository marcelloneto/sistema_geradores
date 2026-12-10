from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from cadastros.models import Maquina, OrdemServico, Usinas
from materiais.models import Material

try:
    from orcamento.models import Orcamento
except Exception:
    Orcamento = None


def home(request):
    stats = {
        "maquinas": Maquina.objects.count(),
        "usinas": Usinas.objects.count(),
        "materiais": Material.objects.filter(ativo=True).count(),
        "ordens_servico": OrdemServico.objects.count(),
        "orcamentos_ativos": (
            Orcamento.objects.filter(status="ativo").count()
            if Orcamento is not None else 0
        ),
    }

    initial_data = {
        "stats": stats,
        "hoje": timezone.localdate().strftime("%d/%m/%Y"),
        "urls": {
            "admin": "/admin/",
            "listagem": reverse("listagem:home"),
            "usinas": reverse("usinas:lista_usinas"),
            "maquinas": reverse("maquinas:lista"),
            "orcamento": reverse("orcamento:lista"),
            "calculos": reverse("calculos:home"),
            "ensaios": reverse("ensaios:lista"),
            "materiais": reverse("materiais:lista_materiais"),
            "organizador": reverse("organizador:lista_os"),
            "pcp": reverse("pcp:painel"),
            "fotos": reverse("fotos:lista_os"),
        },
    }

    return render(request, "portal/home.html", {"initial_data": initial_data})
