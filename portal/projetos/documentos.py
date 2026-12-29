from django.db.models import Count, Q

from organizador.models import OrdemServico as ProjetoOrganizador


def listar_acervos(termo="", ordem=None):
    """Lista os acervos registrados na estrutura do Organizador."""
    acervos = ProjetoOrganizador.objects.select_related("ordem_cadastros__cliente", "usina")
    if ordem is not None:
        acervos = acervos.filter(ordem_cadastros=ordem)
    for palavra in termo.split()[:8]:
        acervos = acervos.filter(
            Q(ordem_cadastros__numero__icontains=palavra)
            | Q(ordem_cadastros__nome__icontains=palavra)
            | Q(ordem_cadastros__cliente__nome__icontains=palavra)
            | Q(descricao__icontains=palavra)
            | Q(usina__nome__icontains=palavra)
        )
    return acervos.annotate(
        total_documentos=Count("conjuntos__subconjuntos__itens__documentos"),
    ).order_by("-criado_em", "-pk")
