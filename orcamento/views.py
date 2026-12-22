import json
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from cadastros.models import Cliente, TipoAcionamento, TipoPlanta, Usinas
from materiais.models import (
    Calco,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)
from calculos.calculos.compilador import CompiladorCalculosOrcamento
from .calculos.calculo_rapido_condutor import calcular_condutor_externo
from .custos import calcular_valores_orcamento
from .editor_service import (
    ValidacaoMateriaisError,
    construir_bootstrap_editor,
    construir_importacao_maquina,
    salvar_orcamento_payload,
    serializar_materiais_agrupados,
    simular_orcamento_payload,
)
from materiais.services.finalidades_service import (
    FINALIDADES_POR_LISTA_FITA,
    FINALIDADES_POR_LISTA_ISOLACAO,
    filtrar_materiais_por_finalidade,
)
from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento


CAMPOS_MATERIAIS_ROEBEL = [
    "isolacao_panqueca", "isolacao_condutores", "isolacao_entre_colunas", "isolacao_principal", "isolacao_antiaderente", "protecao_forma_sem_adesivo",
    "consolidacao_condutores", "resina_impregnacao", "resina_acabamento",
    "massa_enchimento", "massa_condutiva",
    "verniz_condutivo", "fita_condutiva", "verniz_semicondutivo", "fita_semicondutiva",
    "fita_sacrificio", "cadarco_fibra_vidro", "fita_acabamento", "termorretratil",
    "material_solda", "lamina_solda", "tinta_acabamento", "calcos_radiais", "calcos_tangenciais",
    "conexoes", "barramentos_ligacao", "pavio_central",
    "cunhagem", "sensor", "aros_amarracao",
]

def _to_decimal(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        return Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        return None


def _to_int(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        return None


CHAVES_MATERIAIS_PERMITIDAS: set[str] = {
    "condutores",
    "mat_isolacao",
    "mat_isolacao_principal",
    "mat_isolacao_panqueca",
    "mat_isolacao_condutores",
    "mat_isolacao_entre_colunas",
    "mat_iso_antiaderente",
    "mat_protecao_forma_sem_adesivo",
    "mat_resina",
    "mat_tinta_acabamento",
    "mat_massa",
    "mat_massa_isolante",
    "mat_massa_condutiva",
    "mat_verniz",
    "mat_fita",
    "mat_fita_condutiva",
    "mat_fita_semicondutiva",
    "mat_fita_sacrificio",
    "mat_fita_acabamento",
    "mat_cadarco",
    "mat_termoretratil",
    "mat_solda",
    "mat_pavio",
    "mat_aro",
    "mat_calco",
    "mat_conexao",
    "mat_barramento",
    "mat_cunha",
    "mat_sensor",
}

_CHAVES_ISOLACAO = {
    "mat_isolacao",
    "mat_isolacao_principal",
    "mat_isolacao_panqueca",
    "mat_isolacao_condutores",
    "mat_isolacao_entre_colunas",
    "mat_iso_antiaderente",
    "mat_protecao_forma_sem_adesivo",
}

_CHAVES_RESINAS = {
    "mat_resina",
    "mat_tinta_acabamento",
    "mat_massa",
    "mat_massa_isolante",
    "mat_massa_condutiva",
    "mat_verniz",
}
_CHAVES_FITAS = {
    "mat_fita",
    "mat_fita_condutiva",
    "mat_fita_semicondutiva",
    "mat_fita_sacrificio",
    "mat_fita_acabamento",
    "mat_cadarco",
}
_CHAVES_CORDOES = {"mat_pavio", "mat_aro"}
_CHAVES_SOLDA = {"mat_solda", "mat_lamina_solda"}


def get_materiais_agrupados(listas: set[str] | list[str] | None = None) -> dict:
    chaves = (
        CHAVES_MATERIAIS_PERMITIDAS
        if listas is None
        else (set(listas) & CHAVES_MATERIAIS_PERMITIDAS)
    )
    if not chaves:
        return {}

    ordem_padrao = ("codigo_material", "nome")
    prefetch_precos = ("precos_fornecedores__fornecedor", "precos_fornecedores__unidade_preco")
    resultado: dict = {}

    if "condutores" in chaves:
        resultado["condutores"] = (
            Condutor.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if chaves & _CHAVES_ISOLACAO:
        isolacoes_base = list(
            Isolacao.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )
        if "mat_isolacao" in chaves:
            resultado["mat_isolacao"] = isolacoes_base
        for chave_iso, finalidades_aceitas in FINALIDADES_POR_LISTA_ISOLACAO.items():
            if chave_iso in chaves:
                materiais_filtrados = filtrar_materiais_por_finalidade(
                    isolacoes_base, finalidades_aceitas, modelo_esperado="Isolacao"
                )
                if chave_iso == "mat_protecao_forma_sem_adesivo":
                    materiais_filtrados = [m for m in materiais_filtrados if getattr(m, "adesivado", None) is not True]
                resultado[chave_iso] = materiais_filtrados

    if chaves & _CHAVES_RESINAS:
        resinas_vernizes = (
            ResinaVerniz.objects.filter(ativo=True)
            .exclude(sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )
        if "mat_resina" in chaves:
            resultado["mat_resina"] = resinas_vernizes.filter(
                categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA
            )
        if "mat_tinta_acabamento" in chaves:
            from materiais.services.finalidades_service import material_compativel_com_finalidades
            resultado["mat_tinta_acabamento"] = [
                material for material in resinas_vernizes
                if material_compativel_com_finalidades(
                    material,
                    {"acabamento", "consolidacao"},
                    modelo_esperado="ResinaVerniz",
                )
            ]
        if "mat_massa" in chaves:
            resultado["mat_massa"] = resinas_vernizes.filter(
                categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA
            )
        if "mat_massa_isolante" in chaves:
            resultado["mat_massa_isolante"] = resinas_vernizes.filter(
                categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA,
                finalidades__contains=[ResinaVerniz.Finalidade.ENCHIMENTO],
            )
        if "mat_massa_condutiva" in chaves:
            resultado["mat_massa_condutiva"] = resinas_vernizes.filter(
                categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA,
                finalidades__contains=[ResinaVerniz.Finalidade.CONDUTIVO],
            )
        if "mat_verniz" in chaves:
            resultado["mat_verniz"] = resinas_vernizes.filter(
                categoria_quimica__in=[
                    ResinaVerniz.CategoriaQuimica.VERNIZ,
                    ResinaVerniz.CategoriaQuimica.TINTA,
                ]
            )

    if chaves & _CHAVES_FITAS:
        fitas_base = list(
            Fita.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )
        if "mat_fita" in chaves:
            resultado["mat_fita"] = [
                f for f in fitas_base if f.categoria != Fita.Categoria.CADARCO
            ]
        for chave_fita, finalidades_aceitas in FINALIDADES_POR_LISTA_FITA.items():
            if chave_fita in chaves:
                resultado[chave_fita] = filtrar_materiais_por_finalidade(
                    fitas_base, finalidades_aceitas, modelo_esperado="Fita"
                )

    if "mat_termoretratil" in chaves:
        resultado["mat_termoretratil"] = (
            Termorretratil.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if chaves & _CHAVES_SOLDA:
        soldas = list(
            MaterialSolda.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )
        if "mat_solda" in chaves:
            resultado["mat_solda"] = soldas
        if "mat_lamina_solda" in chaves:
            resultado["mat_lamina_solda"] = soldas

    if chaves & _CHAVES_CORDOES:
        cordoes = (
            CordaoPavio.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )
        if "mat_pavio" in chaves:
            resultado["mat_pavio"] = cordoes.exclude(
                tipo__in=[CordaoPavio.TipoCordao.ARO, CordaoPavio.TipoCordao.BARBANTE_ROVING]
            )
        if "mat_aro" in chaves:
            resultado["mat_aro"] = cordoes.filter(
                tipo__in=[CordaoPavio.TipoCordao.ARO, CordaoPavio.TipoCordao.BARBANTE_ROVING]
            )

    if "mat_calco" in chaves:
        resultado["mat_calco"] = (
            Calco.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if "mat_conexao" in chaves:
        resultado["mat_conexao"] = (
            MaterialAuxiliar.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if "mat_barramento" in chaves:
        resultado["mat_barramento"] = (
            Material.objects.filter(
                Q(
                    tipo_material=Material.TipoMaterial.AUXILIAR,
                    materialauxiliar__subtipo=MaterialAuxiliar.Subtipo.BARRAMENTO_COBRE,
                )
                | Q(codigo_material__startswith="BAR-"),
                ativo=True,
            )
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if "mat_cunha" in chaves:
        resultado["mat_cunha"] = (
            Cunha.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    if "mat_sensor" in chaves:
        resultado["mat_sensor"] = (
            SensorTemperatura.objects.filter(ativo=True)
            .prefetch_related(*prefetch_precos)
            .order_by(*ordem_padrao)
        )

    return resultado


@ensure_csrf_cookie
def lista_orcamentos(request):
    hoje = timezone.localdate()
    aba = request.GET.get("aba", "ativos")
    if aba not in ("ativos", "vencidos", "todos"):
        aba = "ativos"

    qs = Orcamento.objects.select_related("cliente", "usina").order_by("-data_criacao")

    orcamentos_data = []
    for orc in qs:
        criacao_local = timezone.localtime(orc.data_criacao) if orc.data_criacao else None
        dias_restantes = (orc.data_validade - hoje).days if orc.data_validade else None
        local_inst = (
            orc.usina.nome
            if (orc.tipo_planta == "usina" and orc.usina)
            else (orc.unidade_fabril or "")
        )
        orcamentos_data.append(
            {
                "id": orc.id,
                "codigo": f"ORC-{orc.id:04d}",
                "cliente_id": orc.cliente_id,
                "cliente_nome": orc.cliente.nome if orc.cliente else "",
                "tipo_planta": orc.tipo_planta or "usina",
                "tipo_planta_display": orc.get_tipo_planta_display() if orc.tipo_planta else "Usina de Geração",
                "local_instalacao": local_inst,
                "tag_equipamento": orc.tag_equipamento or "",
                "tipo_acionamento_display": orc.get_tipo_acionamento_display() if orc.tipo_acionamento else "",
                "tipo_bobina": orc.tipo_bobina,
                "tipo_bobina_display": orc.get_tipo_bobina_display(),
                "tipo_bobinado": orc.tipo_bobinado or "",
                "tipo_bobinado_display": orc.get_tipo_bobinado_display() if orc.tipo_bobinado else "",
                "quantidade_barras": orc.quantidade_barras,
                "status": orc.status,
                "status_display": orc.get_status_display(),
                "esta_vencido": orc.esta_vencido,
                "data_criacao_iso": criacao_local.date().isoformat() if criacao_local else "",
                "data_criacao_br": criacao_local.strftime("%d/%m/%Y") if criacao_local else "",
                "data_validade_iso": orc.data_validade.isoformat() if orc.data_validade else "",
                "data_validade_br": orc.data_validade.strftime("%d/%m/%Y") if orc.data_validade else "",
                "dias_restantes": dias_restantes,
                "observacoes": orc.observacoes or "",
                "detalhe_url": reverse("orcamento:detalhe", args=[orc.id]),
                "editar_url": reverse("orcamento:editar", args=[orc.id]),
            }
        )

    initial_data = {
        "orcamentos": orcamentos_data,
        "clientes": list(Cliente.objects.order_by("nome").values("id", "nome")),
        "tipos_planta": [
            {"value": val, "label": label} for val, label in Orcamento.TipoPlanta.choices
        ],
        "tipos_bobina": [
            {"value": val, "label": label} for val, label in Orcamento.TipoBobina.choices
        ],
        "tipos_bobinado": [
            {"value": val, "label": label} for val, label in Orcamento.TipoBobinado.choices
        ],
        "aba_inicial": aba,
        "filtros_iniciais": {
            "cliente": request.GET.get("cliente", ""),
            "data": request.GET.get("data", ""),
            "tipo_bobina": request.GET.get("tipo_bobina", ""),
            "tipo_bobinado": request.GET.get("tipo_bobinado", ""),
        },
        "urls": {
            "portal_home": reverse("portal:home"),
            "novo_orcamento": reverse("orcamento:novo"),
            "calculo_rapido_condutor": reverse("orcamento:calculo_rapido_condutor"),
        },
    }
    return render(request, "orcamento/lista.html", {"initial_data": initial_data})


@ensure_csrf_cookie
def novo_orcamento(request):
    initial_data = construir_bootstrap_editor(None)
    return render(request, "orcamento/novo.html", {"initial_data": initial_data})


def api_materiais_editor(request):
    """Retorna apenas as listas de materiais solicitadas via ?listas=... para a Etapa 4."""
    listas_raw = (request.GET.get("listas") or "").strip()
    if not listas_raw:
        return JsonResponse({"materiais": {}})
    chaves_validas = [
        chave
        for chave in (item.strip() for item in listas_raw.split(","))
        if chave in CHAVES_MATERIAIS_PERMITIDAS
    ]
    if not chaves_validas:
        return JsonResponse({"materiais": {}})
    return JsonResponse({"materiais": serializar_materiais_agrupados(listas=chaves_validas)})


@require_POST
def api_importar_maquina(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"erro": "Corpo JSON inválido."}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({"erro": "O corpo deve ser um objeto JSON."}, status=400)
    try:
        resultado = construir_importacao_maquina(
            int(payload.get("maquina_id")),
            int(payload["cliente_id"]) if payload.get("cliente_id") else None,
        )
    except (TypeError, ValueError) as exc:
        return JsonResponse({"erro": str(exc) or "Informe uma máquina válida."}, status=400)
    return JsonResponse(resultado)


@require_POST
def api_simular_orcamento(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"erro": "Corpo JSON inválido."}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({"erro": "O corpo deve ser um objeto JSON."}, status=400)
    try:
        resultado = simular_orcamento_payload(payload)
    except ValidacaoMateriaisError as exc:
        return JsonResponse({"erro": str(exc), "erros_campos": exc.erros_campos}, status=400)
    except Exception as exc:
        return JsonResponse({"erro": str(exc)}, status=400)
    return JsonResponse(resultado)


@require_POST
def api_criar_orcamento(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"erro": "Corpo JSON inválido."}, status=400)
    try:
        orcamento = salvar_orcamento_payload(payload, orcamento=None)
    except ValidacaoMateriaisError as exc:
        return JsonResponse({"erro": str(exc), "erros_campos": exc.erros_campos}, status=400)
    except ValueError as exc:
        return JsonResponse({"erro": str(exc)}, status=400)
    return JsonResponse(
        {
            "ok": True,
            "id": orcamento.id,
            "codigo": f"ORC-{orcamento.id:04d}",
            "redirect_url": reverse("orcamento:lista"),
            "editar_url": reverse("orcamento:editar", args=[orcamento.id]),
        },
        status=201,
    )


@require_POST
def api_salvar_orcamento(request, pk):
    orcamento = get_object_or_404(Orcamento, pk=pk)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"erro": "Corpo JSON inválido."}, status=400)
    try:
        orcamento = salvar_orcamento_payload(payload, orcamento=orcamento)
    except ValidacaoMateriaisError as exc:
        return JsonResponse({"erro": str(exc), "erros_campos": exc.erros_campos}, status=400)
    except ValueError as exc:
        return JsonResponse({"erro": str(exc)}, status=400)
    return JsonResponse(
        {
            "ok": True,
            "id": orcamento.id,
            "codigo": f"ORC-{orcamento.id:04d}",
            "redirect_url": reverse("orcamento:lista"),
            "editar_url": reverse("orcamento:editar", args=[orcamento.id]),
        }
    )


def detalhe_orcamento(request, pk):
    related_materiais = []
    prefetch_materiais = [
        "dados_roebel__fundo_condutor__precos_fornecedores__fornecedor",
        "dados_roebel__fundo_condutor__precos_fornecedores__unidade_preco",
        "dados_roebel__topo_condutor__precos_fornecedores__fornecedor",
        "dados_roebel__topo_condutor__precos_fornecedores__unidade_preco",
    ]
    for campo in CAMPOS_MATERIAIS_ROEBEL:
        related_materiais.append(f"materiais_roebel__{campo}")
        prefetch_materiais.append(f"materiais_roebel__{campo}__precos_fornecedores__fornecedor")
        prefetch_materiais.append(f"materiais_roebel__{campo}__precos_fornecedores__unidade_preco")

    orcamento = get_object_or_404(
        Orcamento.objects.select_related(
            "cliente",
            "usina",
            "dados_roebel",
            "dados_roebel__fundo_condutor",
            "dados_roebel__topo_condutor",
            "materiais_roebel",
            *related_materiais,
        ).prefetch_related(*prefetch_materiais),
        pk=pk,
    )

    resultados_calculo = CompiladorCalculosOrcamento(orcamento).executar()
    valores_orcamento = calcular_valores_orcamento(orcamento, resultados_calculo)

    context = {
        "orcamento": orcamento,
        "roebel": getattr(orcamento, "dados_roebel", None),
        "materiais": getattr(orcamento, "materiais_roebel", None),
        "calculos": resultados_calculo,
        "valores_orcamento": valores_orcamento,
    }
    return render(request, "orcamento/partials/detalhe_orcamento.html", context)

@require_POST
def api_calculo_rapido_condutor(request):
    """Calcula area, comprimento, volume e massa para instancias de bobinas."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"erro": "Corpo JSON invalido."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"erro": "O corpo deve ser um objeto JSON."}, status=400)

    try:
        resultado = calcular_condutor_externo(
            payload.get("instancias"),
            densidade_g_cm3=payload.get("densidade_g_cm3"),
        )
    except (TypeError, ValueError, ArithmeticError) as exc:
        return JsonResponse({"erro": str(exc)}, status=400)
    return JsonResponse(resultado)
