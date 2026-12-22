from django.contrib.auth.decorators import login_required
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone

from cadastros.models import OrdemServico


@login_required
def lista_os(request):
    initial_data = {
        "api_os": reverse("fotos:api_os"),
        "portal_home": reverse("portal:home"),
        "hoje": timezone.localdate().isoformat(),
        "csrf_token": get_token(request),
    }
    return render(request, "fotos/lista_os.html", {"initial_data": initial_data})


@login_required
def galeria_os(request, os_id: int):
    ordem = get_object_or_404(OrdemServico, pk=os_id)
    initial_data = {
        "os_id": ordem.pk,
        "api_galeria": reverse("fotos:api_galeria_os", args=[ordem.pk]),
        "csrf_token": get_token(request),
    }
    return render(
        request,
        "fotos/galeria_os.html",
        {"ordem_servico": ordem, "initial_data": initial_data},
    )