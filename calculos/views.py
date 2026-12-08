import json
from decimal import Decimal

from django.db.models import Model
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie

from calculos.services.calculos_service import CalculosMaquinaService
from materiais.models import Condutor


def _para_json(obj):
    """Converte recursivamente Decimal e Models Django em estruturas JSON puras."""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {str(k): _para_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_para_json(v) for v in obj]
    if isinstance(obj, Condutor):
        return {
            "id": obj.id,
            "nome": obj.nome,
            "largura_mm": float(obj.largura_mm) if obj.largura_mm is not None else None,
            "altura_mm": float(obj.altura_mm) if obj.altura_mm is not None else None,
            "largura_isolacao_mm": (
                float(obj.largura_isolacao_mm) if obj.largura_isolacao_mm is not None else None
            ),
            "altura_isolacao_mm": (
                float(obj.altura_isolacao_mm) if obj.altura_isolacao_mm is not None else None
            ),
            "densidade_kg_m3": float(obj.densidade_kg_m3) if obj.densidade_kg_m3 is not None else None,
            "forma_display": obj.get_forma_display(),
            "material_display": obj.get_material_condutor_display(),
        }
    if isinstance(obj, Model):
        return {
            "id": obj.pk,
            "nome": getattr(obj, "nome", str(obj)),
        }
    if hasattr(obj, "__dict__"):
        return {
            str(k): _para_json(v)
            for k, v in vars(obj).items()
            if not str(k).startswith("_")
        }
    return str(obj)


def _montar_payload_calculos(request, secao: str) -> dict:
    service = CalculosMaquinaService(request, secao)
    service.processar_post()
    ctx = service.contexto_base()

    ordem_sel = ctx["ordem_selecionada"]
    maquina = ctx["maquina"]
    overrides = ctx["overrides"]

    ordens_list = [
        {
            "id": o.id,
            "numero": o.numero,
            "nome": o.nome or "",
            "cliente": o.cliente.nome if o.cliente else "",
            "maquina_serie": o.maquina.numero_serie if o.maquina else "",
        }
        for o in ctx["ordens"]
    ]

    def _opcoes(qs):
        return [{"id": item.id, "nome": item.nome} for item in qs]

    def _ov_id(chave):
        obj = overrides.get(chave)
        return obj.id if obj is not None else None

    return {
        "secao_inicial": secao,
        "ordens": ordens_list,
        "ordem_selecionada": (
            {
                "id": ordem_sel.id,
                "numero": ordem_sel.numero,
                "nome": ordem_sel.nome or "",
                "cliente": ordem_sel.cliente.nome if ordem_sel.cliente else "",
            }
            if ordem_sel
            else None
        ),
        "maquina": (
            {
                "id": maquina.id,
                "numero_serie": maquina.numero_serie,
                "prontuario_url": reverse("maquinas:home", args=[maquina.id]),
            }
            if maquina
            else None
        ),
        "calculos": _para_json(ctx["calculos"]),
        "simulacao": {
            "condutor_fundo_id": _ov_id("condutor_fundo"),
            "condutor_topo_id": _ov_id("condutor_topo"),
            "iso_condutores_id": _ov_id("iso_condutores"),
            "iso_panqueca_id": _ov_id("iso_panqueca"),
            "iso_principal_id": _ov_id("iso_principal"),
            "selecoes_legadas": ctx.get("selecoes_legadas", {}),
            "fita_semicondutiva_nome": (
                overrides["fita_semicondutiva"].nome
                if overrides.get("fita_semicondutiva")
                else ""
            ),
            "fita_fibra_vidro_nome": (
                overrides["fita_fibra_vidro"].nome
                if overrides.get("fita_fibra_vidro")
                else ""
            ),
            "iso_principal_nome": (
                overrides["iso_principal"].nome
                if overrides.get("iso_principal")
                else ""
            ),
            "folga_ranhura_mm": float(ctx["folga_ran"]) if ctx["folga_ran"] is not None else 0,
            "coeficiente_seguranca": (
                float(ctx["coeficiente_seguranca"])
                if ctx["coeficiente_seguranca"] is not None
                else 1.1
            ),
            "sobreposicao_iso_principal_pct": (
                float(ctx["sobreposicao"]) if ctx["sobreposicao"] is not None else 50
            ),
        },
        "opcoes": {
            "condutores": _opcoes(ctx["opcoes_condutor"]),
            "isolacoes_principal": _opcoes(ctx["opcoes_isolacao_principal"]),
            "isolacoes_secundaria": _opcoes(ctx["opcoes_isolacao_secundaria"]),
        },
        "urls": {
            "portal_home": reverse("portal:home"),
            "api_compilar": reverse("calculos:api_compilar"),
            "home": reverse("calculos:home"),
            "condutor": reverse("calculos:condutor"),
            "isolamento": reverse("calculos:isolamento"),
            "pintura": reverse("calculos:pintura"),
        },
        "csrf_token": get_token(request),
    }


@ensure_csrf_cookie
def _render_secao(request, secao: str):
    initial_data = _montar_payload_calculos(request, secao)
    return render(request, "calculos/react_shell.html", {"initial_data": initial_data})


def home_calculos(request):
    secao = request.GET.get("secao", "consolidado")
    return _render_secao(request, secao)


def condutor_view(request):
    return _render_secao(request, "condutor")


def isolamento_view(request):
    return _render_secao(request, "isolacao")


def pintura_view(request):
    return _render_secao(request, "pintura")


def api_compilar_calculos(request):
    """Endpoint JSON para selecionar OS, aplicar simulações ou resetar parâmetros sem recarregar a página."""
    secao = request.GET.get("secao", "consolidado")

    if request.method == "POST":
        if request.content_type and "application/json" in request.content_type:
            try:
                body = json.loads(request.body.decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                body = {}

            os_num = body.get("os")
            if os_num is not None:
                # Atualiza a OS selecionada via querystring simulada na sessão do OrdemService
                request.GET = request.GET.copy()
                request.GET["os"] = str(os_num)

            if body.get("reset"):
                request.session["simulacao_calculos"] = {"os_numero": os_num}
                request.session.modified = True
            else:
                # Valida IDs de isolação contra a finalidade da máquina antes de salvar na sessão
                service_val = CalculosMaquinaService(request, secao)
                erros = service_val.validar_dados_simulacao(body)
                if erros:
                    return JsonResponse(
                        {"erro": " ".join(erros.values()), "erros_campos": erros},
                        status=400,
                    )

                sim = request.session.setdefault("simulacao_calculos", {})
                if os_num is not None and sim.get("os_numero") != os_num:
                    sim = {"os_numero": os_num}
                    request.session["simulacao_calculos"] = sim

                for campo in (
                    "condutor_fundo_id",
                    "condutor_topo_id",
                    "iso_condutores_id",
                    "iso_panqueca_id",
                    "iso_principal_id",
                    "folga_ranhura_mm",
                    "coeficiente_seguranca",
                    "sobreposicao_iso_principal_pct",
                ):
                    if campo in body:
                        val = body[campo]
                        sim[campo] = "" if val is None else str(val)
                request.session.modified = True

            # Evita reprocessar request.POST vazio no service
            request.method = "GET"

    payload = _montar_payload_calculos(request, secao)
    return JsonResponse(payload)
