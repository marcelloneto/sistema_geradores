from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie

from .editor_service import construir_bootstrap_editor
from .models import Orcamento


@ensure_csrf_cookie
def editar_orcamento(request, pk):
    orcamento = get_object_or_404(
        Orcamento.objects.select_related("cliente", "dados_roebel", "materiais_roebel"),
        pk=pk,
    )
    initial_data = construir_bootstrap_editor(orcamento)
    return render(
        request,
        "orcamento/editar.html",
        {"orcamento": orcamento, "initial_data": initial_data},
    )
