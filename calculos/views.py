import json
import re
from decimal import Decimal

from django.db.models import Model
from django.http import Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods

from calculos.services.calculos_service import CalculosMaquinaService
from calculos.services.lista_materiais_excel import gerar_lista_materiais_excel
from calculos.services.escopo_projeto import url_calculos
from calculos.services.simulacao_sessao import CAMPOS_SIMULACAO
from portal.projetos.contexto import url_com_consulta, url_prontuario
from portal.projetos.layout import preparar_layout
from materiais.models import Condutor, Material
from materiais.services.parametros_tecnicos_service import (
    filtrar_campos_elegiveis_edicao_rapida,
    usuario_pode_completar_parametros,
)
from materiais.services.selecao_service import serializar_opcao_selecao
from cadastros.models import FerramentasFabricacao


def _para_json(obj):
    """Converte recursivamente Decimal e Models Django em estruturas JSON puras."""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {
            str(k): _para_json(v)
            for k, v in obj.items()
            if str(k) != "cadastro_material"
        }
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


def _projetar_pendencias_edicao_material(pendencias: list, user) -> list[dict]:
    """Projeta pendências de Cálculos anexando `edicao_material` apenas quando autorizado e elegível."""
    if not isinstance(pendencias, list):
        return []

    pode_editar = usuario_pode_completar_parametros(user)
    materiais_por_id: dict[int, Material] = {}

    if pode_editar:
        ids_materiais = {
            ref["material_id"]
            for p in pendencias
            if isinstance(p, dict)
            for ref in [p.get("cadastro_material")]
            if isinstance(ref, dict) and isinstance(ref.get("material_id"), int)
        }
        if ids_materiais:
            materiais_por_id = {
                mat.pk: mat.instancia_especifica
                for mat in Material.objects.filter(pk__in=ids_materiais).select_related(
                    "condutor",
                    "isolacao",
                    "fita",
                    "termorretratil",
                )
            }

    projetadas: list[dict] = []
    for p in pendencias:
        if not isinstance(p, dict):
            continue
        item = {
            str(k): _para_json(v)
            for k, v in p.items()
            if str(k) != "cadastro_material"
        }
        if pode_editar:
            ref = p.get("cadastro_material")
            if isinstance(ref, dict):
                mat_id = ref.get("material_id")
                campos_ref = ref.get("campos")
                mat = materiais_por_id.get(mat_id) if isinstance(mat_id, int) else None
                if mat is not None and isinstance(campos_ref, (list, tuple)):
                    campos_elegiveis = filtrar_campos_elegiveis_edicao_rapida(mat, campos_ref)
                    if campos_elegiveis:
                        item["edicao_material"] = {
                            "material_id": mat.pk,
                            "nome": mat.nome,
                            "codigo": mat.codigo_material or "",
                            "url": reverse(
                                "materiais:api_completar_parametros",
                                kwargs={"pk": mat.pk},
                            ),
                            "campos": campos_elegiveis,
                        }
        projetadas.append(item)
    return projetadas


def _montar_payload_calculos(request, service: CalculosMaquinaService) -> dict:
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
        return [serializar_opcao_selecao(item) for item in qs]

    def _opcoes_com_atuais(lista_serializada, chaves_override):
        ids_existentes = {item["id"] for item in lista_serializada}
        extras = []
        for chave in chaves_override:
            obj = overrides.get(chave)
            if obj is not None and getattr(obj, "id", None) not in ids_existentes:
                ids_existentes.add(obj.id)
                item_ser = serializar_opcao_selecao(obj)
                if not getattr(obj, "ativo", True):
                    item_ser["selecao_atual_inativa"] = True
                    item_ser["label"] = f"{item_ser['label']} (Inativo — seleção atual)"
                extras.append(item_ser)
        return extras + lista_serializada if extras else lista_serializada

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

    calculos_json = _para_json(ctx["calculos"])
    if (
        isinstance(calculos_json, dict)
        and isinstance(ctx.get("calculos"), dict)
        and isinstance(ctx["calculos"].get("pendencias"), list)
    ):
        calculos_json["pendencias"] = _projetar_pendencias_edicao_material(
            ctx["calculos"]["pendencias"],
            request.user,
        )

    isolacoes_ser = _opcoes(ctx["opcoes_isolacao_principal"])
    isolacoes_sem_adesivo_ser = _opcoes(ctx["opcoes_armalon_sem_adesivo"])
    fitas_ser = _opcoes(ctx["opcoes_fita_condutiva"])
    condutores_ser = _opcoes_com_atuais(_opcoes(ctx["opcoes_condutor"]), ("condutor_fundo", "condutor_topo"))
    quimicos_ser = _opcoes_com_atuais(
        _opcoes(ctx["opcoes_vernizes"]),
        ("verniz_condutivo", "consolidacao_condutores", "resina_cy", "resina_f", "tinta_acabamento", "massa_condutiva"),
    )
    termoretrateis_ser = _opcoes_com_atuais(_opcoes(ctx["opcoes_termoretratil"]), ("termoretratil",))
    soldas_ser = _opcoes_com_atuais(_opcoes(ctx["opcoes_solda"]), ("silfoscoper",))
    isolacoes_com_atuais = _opcoes_com_atuais(
        isolacoes_ser,
        ("iso_principal", "iso_condutores", "iso_panqueca", "iso_espiras", "armalon_adesivado"),
    )
    isolacoes_sem_adesivo_com_atuais = _opcoes_com_atuais(
        isolacoes_sem_adesivo_ser,
        ("protecao_forma_sem_adesivo",),
    )
    fitas_com_atuais = _opcoes_com_atuais(
        fitas_ser,
        ("fita_condutiva", "fita_semicondutiva", "fita_fibra_vidro"),
    )

    urls_escopo = {}
    if service.em_projeto and maquina:
        urls_escopo = {"projeto_os": ordem_sel.pk, "maquina": maquina.pk}

    return {
        "em_projeto": service.em_projeto,
        "secao_inicial": service.secao,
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
                "prontuario_url": (
                    url_prontuario(ordem_sel, maquina) if service.em_projeto
                    else reverse("maquinas:home", args=[maquina.id])
                ),
            }
            if maquina
            else None
        ),
        "calculos": calculos_json,
        "impregnacao": _para_json(ctx.get("impregnacao")),
        "lote": _para_json(ctx["calculos"].get("lote")) if isinstance(ctx.get("calculos"), dict) else None,
        "ferramentas_fabricacao": _para_json(ferramentas_resumo),
        "materiais_referencia": materiais_referencia,
        "simulacao": {
            "tem_simulacao_ativa": bool(ctx.get("tem_simulacao_ativa")),
            "barras_iguais_estator": bool(ctx.get("barras_iguais_estator", True)),
            "processo_impregnacao": ctx.get("processo_impregnacao", ""),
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
            "condutores": condutores_ser,
            "isolacoes_principal": isolacoes_com_atuais,
            "isolacoes_secundaria": isolacoes_com_atuais,
            "isolacoes_espiras": isolacoes_com_atuais,
            "armalon_adesivado": isolacoes_com_atuais,
            "armalon_sem_adesivo": isolacoes_sem_adesivo_com_atuais,
            "fitas_condutiva": fitas_com_atuais,
            "fitas_semicondutiva": fitas_com_atuais,
            "fitas_fibra_vidro": fitas_com_atuais,
            "quimicos": quimicos_ser,
            "termoretrateis": termoretrateis_ser,
            "soldas": soldas_ser,
        },
        "urls": {
            "portal_home": reverse("portal:home"),
            "api_compilar": url_com_consulta("calculos:api_compilar", **urls_escopo),
            "api_selecao_material": reverse("materiais:api_selecao"),
            "exportar_materiais": url_com_consulta("calculos:exportar_materiais", **urls_escopo),
            "exportar_resultados_pdf": url_com_consulta("calculos:exportar_resultados_pdf", **urls_escopo),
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
def _render_secao(request, secao: str, *, ordem_projeto=None):
    service = CalculosMaquinaService(request, secao, ordem_projeto=ordem_projeto)
    if not service.em_projeto:
        service.processar_post()
    if service.em_projeto:
        ordem = service.ordem_selecionada
        maquina = service.maquina
        preparar_layout(
            request, "calculos", ordem, maquina_id=maquina.pk if maquina else None,
            maquinas=[
                {
                    "id": item.pk,
                    "serie": item.numero_serie,
                    "url": url_calculos(ordem, item, secao, janela=getattr(request, "janela_projeto", False)),
                    "principal": item.pk == ordem.maquina_id,
                }
                for item in service.maquinas_projeto
            ],
        )
        if not maquina:
            mensagem = (
                "Selecione uma máquina vinculada para consultar os cálculos."
                if service.maquinas_projeto else "Esta OS ainda não possui máquinas vinculadas."
            )
            return render(request, "portal/projetos/pagina.html", {
                "secao": "calculos", "titulo": "Cálculos", "ordem": ordem, "mensagem": mensagem,
            })
    initial_data = _montar_payload_calculos(request, service)
    initial_data["em_janela"] = getattr(request, "janela_projeto", False)
    return render(request, "calculos/react_shell.html", {"initial_data": initial_data})


@require_GET
def calculos_do_projeto(request, ordem):
    return _render_secao(request, request.GET.get("secao", "consolidado"), ordem_projeto=ordem)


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


@require_http_methods(["GET", "POST"])
def api_compilar_calculos(request):
    """Carrega ou atualiza a simulação da máquina selecionada."""
    secao = request.GET.get("secao", "consolidado")
    body = {}
    if request.method == "POST" and request.content_type == "application/json":
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            body = None
        if not isinstance(body, dict):
            return JsonResponse({"erro": "Envie um objeto JSON válido."}, status=400)
        if body.get("os") is not None and "projeto_os" not in request.GET:
            request.GET = request.GET.copy()
            request.GET["os"] = str(body["os"])

    try:
        service = CalculosMaquinaService(request, secao)
    except Http404 as erro:
        return JsonResponse({"erro": str(erro) or "OS ou máquina indisponível."}, status=404)

    if request.method == "POST":
        if service.em_projeto and body.get("os") not in (None, service.ordem_selecionada.numero):
            return JsonResponse({"erro": "A OS informada não corresponde à OS da URL."}, status=400)
        if service.em_projeto and not service.maquina:
            return JsonResponse({"erro": "Selecione uma máquina vinculada à OS."}, status=400)
        if body.get("reset"):
            service.simulacao.salvar({})
        elif body:
            erros = service.validar_dados_simulacao(body)
            if erros:
                return JsonResponse({"erro": " ".join(erros.values()), "erros_campos": erros}, status=400)

            sim = service.simulacao.ler().copy()
            for campo in CAMPOS_SIMULACAO:
                if campo in body:
                    sim[campo] = "" if body[campo] is None else str(body[campo])
            if "lote" in body:
                if body["lote"] is None:
                    sim.pop("lote", None)
                else:
                    sim["lote"], _ = service.validar_lote(body["lote"])
            service.simulacao.salvar(sim)
        elif not service.em_projeto:
            service.processar_post()

    return JsonResponse(_montar_payload_calculos(request, service))


def _exportar_resultados(request, gerar, prefixo, extensao, tipo_conteudo):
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
        conteudo = gerar(
            calculos,
            ordem.numero,
            getattr(ordem, "nome", "") or "",
            ferramentas=ferramentas,
            maquina_serie=contexto["maquina"].numero_serie,
        )
    except ValueError as erro:
        return HttpResponseBadRequest(str(erro))

    numero_seguro = re.sub(r"[^A-Za-z0-9._-]+", "_", str(ordem.numero)).strip("._-") or "OS"
    if service.em_projeto:
        serie = contexto["maquina"].numero_serie
        serie_segura = re.sub(r"[^A-Za-z0-9._-]+", "_", str(serie)).strip("._-")
        numero_seguro = f"{numero_seguro}_{serie_segura or contexto['maquina'].pk}"
    resposta = HttpResponse(conteudo, content_type=tipo_conteudo)
    resposta["Content-Disposition"] = f'attachment; filename="{prefixo}_{numero_seguro}.{extensao}"'
    resposta["Cache-Control"] = "no-store"
    return resposta


@require_GET
def exportar_lista_materiais(request):
    return _exportar_resultados(
        request, gerar_lista_materiais_excel, "Lista_Materiais", "xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@require_GET
def exportar_resultados_pdf(request):
    from calculos.services.relatorio_resultados_pdf import gerar_relatorio_resultados_pdf

    return _exportar_resultados(request, gerar_relatorio_resultados_pdf, "Resultados_Calculos", "pdf", "application/pdf")
