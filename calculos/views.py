import json
import re
from decimal import Decimal

from django.db.models import Model
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from calculos.services.calculos_service import CalculosMaquinaService
from calculos.services.lista_materiais_excel import gerar_lista_materiais_excel
from materiais.models import Condutor
from cadastros.models import FerramentasFabricacao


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
            "diametro_mm": float(obj.diametro_mm) if getattr(obj, "diametro_mm", None) is not None else None,
            "lado_mm": float(obj.lado_mm) if getattr(obj, "lado_mm", None) is not None else None,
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

    ferramentas_resumo = None
    materiais_referencia: dict[str, str] = {}
    if maquina and isinstance(ctx.get("calculos"), dict):
        from calculos.calculos.memoria_calculo import construir_memoria_ferramentas
        from maquinas.prontuario.fabricacao import (
            calcular_ferramentas_automaticas,
            serializar_fixacoes_cura,
        )
        ferramentas = FerramentasFabricacao.objects.filter(maquina=maquina).first()
        ferramentas_resumo = calcular_ferramentas_automaticas(ctx["calculos"], ferramentas)
        ferramentas_resumo["memorias"] = construir_memoria_ferramentas(ferramentas_resumo)
        campos_ferr = {
            "cura_cond_pote_plastico_qtd": getattr(ferramentas, "cura_cond_pote_plastico_qtd", None),
            "cura_cond_barra_roscada_qtd": getattr(ferramentas, "cura_cond_barra_roscada_qtd", None),
            "cura_cond_porca_qtd": getattr(ferramentas, "cura_cond_porca_qtd", None),
            "cura_cond_formas_qtd": getattr(ferramentas, "cura_cond_formas_qtd", None),
            "cura_cond_observacoes": getattr(ferramentas, "cura_cond_observacoes", "") or "",
            "acab_cond_gabarito_qtd": getattr(ferramentas, "acab_cond_gabarito_qtd", None),
            "conf_cura_cond_gabarito_qtd": getattr(ferramentas, "conf_cura_cond_gabarito_qtd", None),
            "conf_cura_iso_gabarito_qtd": getattr(ferramentas, "conf_cura_iso_gabarito_qtd", None),
            "acab_iso_lixa_qtd": getattr(ferramentas, "acab_iso_lixa_qtd", None),
        }
        ferramentas_resumo["campos"] = campos_ferr
        ferramentas_resumo["fixacoes_cura_isolacao"] = (
            serializar_fixacoes_cura(ferramentas) if ferramentas else []
        )

        # Materiais cadastrados no prontuário que ainda não têm cálculo automático
        mat_topo, mat_fundo, mat_base = service._obter_materiais_por_posicao()
        fontes_ref = [m for m in (mat_base, mat_fundo, mat_topo) if m is not None]
        for campo_ref in (
            "verniz_semicondutivo",
            "lamina_solda",
            "massa_enchimento",
            "fita_sacrificio",
            "pavio_central",
            "aros_amarracao",
            "calcos_radiais",
            "calcos_tangenciais",
            "conexoes",
            "barramentos_ligacao",
            "cunhagem",
            "sensor",
        ):
            for fonte in fontes_ref:
                obj_ref = getattr(fonte, campo_ref, None)
                if obj_ref is not None:
                    materiais_referencia[campo_ref] = getattr(obj_ref, "nome", str(obj_ref))
                    break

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
        "lote": _para_json(ctx["calculos"].get("lote")) if isinstance(ctx.get("calculos"), dict) else None,
        "ferramentas_fabricacao": _para_json(ferramentas_resumo),
        "materiais_referencia": materiais_referencia,
        "simulacao": {
            "tem_simulacao_ativa": bool(ctx.get("tem_simulacao_ativa")),
            "barras_iguais_estator": bool(ctx.get("barras_iguais_estator", True)),
            "condutor_fundo_id": _ov_id("condutor_fundo"),
            "condutor_topo_id": _ov_id("condutor_topo"),
            "iso_condutores_id": _ov_id("iso_condutores"),
            "iso_panqueca_id": _ov_id("iso_panqueca"),
            "iso_espiras_id": _ov_id("iso_espiras"),
            "iso_principal_id": _ov_id("iso_principal"),
            "armalon_adesivado_id": _ov_id("armalon_adesivado"),
            "protecao_forma_sem_adesivo_id": _ov_id("protecao_forma_sem_adesivo"),
            "fita_condutiva_id": _ov_id("fita_condutiva"),
            "fita_semicondutiva_id": _ov_id("fita_semicondutiva"),
            "fita_fibra_vidro_id": _ov_id("fita_fibra_vidro"),
            "verniz_condutivo_id": _ov_id("verniz_condutivo"),
            "consolidacao_condutores_id": _ov_id("consolidacao_condutores"),
            "resina_cy_id": _ov_id("resina_cy"),
            "resina_f_id": _ov_id("resina_f"),
            "tinta_acabamento_id": _ov_id("tinta_acabamento"),
            "massa_condutiva_id": _ov_id("massa_condutiva"),
            "termoretratil_id": _ov_id("termoretratil"),
            "silfoscoper_id": _ov_id("silfoscoper"),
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
            "sobreposicao_iso_panqueca_pct": (
                float(ctx["sobreposicao_panqueca"]) if ctx.get("sobreposicao_panqueca") is not None else 50
            ),
            "sobreposicao_semicondutiva_pct": (
                float(ctx["sobreposicao_semicondutiva"]) if ctx.get("sobreposicao_semicondutiva") is not None else 50
            ),
            "comprimento_semicondutiva_cabeceira_mm": (
                float(ctx["comp_semicondutiva_cab"]) if ctx.get("comp_semicondutiva_cab") is not None else 200
            ),
            "sobreposicao_fibra_vidro_pct": (
                float(ctx["sobreposicao_fibra_vidro"]) if ctx.get("sobreposicao_fibra_vidro") is not None else 30
            ),
        },
        "opcoes": {
            "condutores": _opcoes(ctx["opcoes_condutor"]),
            "isolacoes_principal": _opcoes(ctx["opcoes_isolacao_principal"]),
            "isolacoes_secundaria": _opcoes(ctx["opcoes_isolacao_secundaria"]),
            "isolacoes_espiras": _opcoes(ctx["opcoes_isolacao_espiras"]),
            "armalon_adesivado": _opcoes(ctx["opcoes_armalon_adesivado"]),
            "armalon_sem_adesivo": _opcoes(ctx["opcoes_armalon_sem_adesivo"]),
            "fitas_condutiva": _opcoes(ctx["opcoes_fita_condutiva"]),
            "fitas_semicondutiva": _opcoes(ctx["opcoes_fita_semicondutiva"]),
            "fitas_fibra_vidro": _opcoes(ctx["opcoes_fita_fibra_vidro"]),
            "quimicos": _opcoes(ctx["opcoes_vernizes"]),
            "termoretrateis": _opcoes(ctx["opcoes_termoretratil"]),
            "soldas": _opcoes(ctx["opcoes_solda"]),
        },
        "urls": {
            "portal_home": reverse("portal:home"),
            "api_compilar": reverse("calculos:api_compilar"),
            "exportar_materiais": reverse("calculos:exportar_materiais"),
            "home": reverse("calculos:home"),
            "fabricacao": reverse("calculos:fabricacao"),
            "bobinagem": reverse("calculos:bobinagem"),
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


def fabricacao_view(request):
    return _render_secao(request, "fabricacao")


def bobinagem_view(request):
    return _render_secao(request, "bobinagem")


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
                    "iso_espiras_id",
                    "iso_principal_id",
                    "armalon_adesivado_id",
                    "protecao_forma_sem_adesivo_id",
                    "fita_condutiva_id",
                    "fita_semicondutiva_id",
                    "fita_fibra_vidro_id",
                    "verniz_condutivo_id",
                    "consolidacao_condutores_id",
                    "resina_cy_id",
                    "resina_f_id",
                    "tinta_acabamento_id",
                    "massa_condutiva_id",
                    "termoretratil_id",
                    "silfoscoper_id",
                    "folga_ranhura_mm",
                    "coeficiente_seguranca",
                    "sobreposicao_iso_principal_pct",
                    "sobreposicao_iso_panqueca_pct",
                    "sobreposicao_semicondutiva_pct",
                    "comprimento_semicondutiva_cabeceira_mm",
                    "sobreposicao_fibra_vidro_pct",
                ):
                    if campo in body:
                        val = body[campo]
                        sim[campo] = "" if val is None else str(val)
                if "lote" in body:
                    if body["lote"] is None:
                        sim.pop("lote", None)
                    else:
                        lote_validado, _ = service_val.validar_lote(body["lote"])
                        sim["lote"] = lote_validado
                request.session.modified = True

            # Evita reprocessar request.POST vazio no service
            request.method = "GET"

    payload = _montar_payload_calculos(request, secao)
    return JsonResponse(payload)


@require_GET
def exportar_lista_materiais(request):
    """Gera uma planilha de materiais e quantidades da OS atual."""
    service = CalculosMaquinaService(request, "consolidado")
    contexto = service.contexto_base()
    ordem = contexto.get("ordem_selecionada")
    calculos = _para_json(contexto.get("calculos"))

    if not ordem or not contexto.get("maquina"):
        return HttpResponseBadRequest("Selecione uma OS vinculada a uma m\u00e1quina para exportar os materiais.")
    if not isinstance(calculos, dict) or calculos.get("status") != "ok":
        return HttpResponseBadRequest("Os c\u00e1lculos desta OS ainda n\u00e3o est\u00e3o dispon\u00edveis para exporta\u00e7\u00e3o.")
    lote_info = calculos.get("lote")
    if isinstance(lote_info, dict) and lote_info.get("invalido"):
        return HttpResponseBadRequest(
            lote_info.get("mensagem_invalido")
            or "O lote salvo na sessão está desatualizado. Aplique uma nova quantidade ou volte ao padrão da máquina antes de exportar."
        )

    try:
        ferramentas = FerramentasFabricacao.objects.filter(maquina=contexto["maquina"]).first()
        conteudo = gerar_lista_materiais_excel(
            calculos,
            ordem.numero,
            getattr(ordem, "nome", "") or "",
            ferramentas=ferramentas,
        )
    except ValueError as erro:
        return HttpResponseBadRequest(str(erro))

    numero_seguro = re.sub(r"[^A-Za-z0-9._-]+", "_", str(ordem.numero)).strip("._-") or "OS"
    resposta = HttpResponse(
        conteudo,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resposta["Content-Disposition"] = f'attachment; filename="Lista_Materiais_{numero_seguro}.xlsx"'
    resposta["Cache-Control"] = "no-store"
    return resposta
