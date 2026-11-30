from urllib.parse import quote

from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import OrdemServico


@ensure_csrf_cookie
def home(request):
    ordens = (
        OrdemServico.objects.select_related("cliente", "maquina", "maquina__usina")
        .prefetch_related("usinas", "maquinas__usina")
        .order_by("numero")
    )

    operacao_home_url = reverse("operacao:home")

    ordens_data = []
    for o in ordens:
        usinas_list = o.usinas_escopo
        maquinas_list = o.maquinas_escopo
        pot_total = o.potencia_total_kva
        tipos_labels = o.tipos_servico_labels
        comps_labels = o.componentes_labels

        ordens_data.append(
            {
                "id": o.id,
                "numero": o.numero,
                "nome": o.nome or "",
                "cliente": o.cliente.nome if o.cliente else "",
                "tipo_servico": ", ".join(tipos_labels) if tipos_labels else (o.tipo_servico or ""),
                "tipos_servico": tipos_labels,
                "componentes": comps_labels,
                "localizacao": o.localizacao or "",
                "data_registro": o.data_registro.isoformat() if o.data_registro else None,
                "maquina_id": o.maquina_id or (maquinas_list[0].id if maquinas_list else None),
                "maquina_serie": ", ".join(m.numero_serie for m in maquinas_list),
                "maquinas": [
                    {
                        "id": m.id,
                        "numero_serie": m.numero_serie,
                        "url": reverse("maquinas:home", args=[m.id]),
                    }
                    for m in maquinas_list
                ],
                "usina": (
                    ", ".join(u.nome for u in usinas_list)
                    if o.tipo_planta == "usina"
                    else (o.unidade_fabril or "")
                ),
                "usinas": (
                    [u.nome for u in usinas_list]
                    if o.tipo_planta == "usina"
                    else ([o.unidade_fabril] if o.unidade_fabril else [])
                ),
                "potencia_kva": float(pot_total) if pot_total is not None else None,
                "numero_polos": (
                    o.maquina.numero_polos
                    if (o.maquina and o.maquina.numero_polos is not None)
                    else (maquinas_list[0].numero_polos if maquinas_list else None)
                ),
                "rotacao_rpm": (
                    float(o.maquina.rotacao_rpm)
                    if (o.maquina and o.maquina.rotacao_rpm is not None)
                    else (
                        float(maquinas_list[0].rotacao_rpm)
                        if (maquinas_list and maquinas_list[0].rotacao_rpm is not None)
                        else None
                    )
                ),
                "abrir_url": f"{operacao_home_url}?os={quote(o.numero)}",
                "maquina_url": (
                    reverse("maquinas:home", args=[o.maquina_id])
                    if o.maquina_id
                    else (reverse("maquinas:home", args=[maquinas_list[0].id]) if maquinas_list else None)
                ),
                "delete_url": reverse("operacao:deletar_os", args=[o.id]),
            }
        )

    tipos_servico = sorted(
        {t for o in ordens_data for t in (o["tipos_servico"] or ([o["tipo_servico"]] if o["tipo_servico"] else []))}
    )
    clientes = sorted({o["cliente"] for o in ordens_data if o["cliente"]})

    initial_data = {
        "ordens": ordens_data,
        "clientes": clientes,
        "tipos_servico": tipos_servico,
        "urls": {
            "portal_home": reverse("portal:home"),
            "nova_os": reverse("operacao:nova_os"),
            "operacao_home": operacao_home_url,
        },
        "csrf_token": get_token(request),
    }

    return render(request, "listagem/home.html", {
        "initial_data": initial_data,
    })
