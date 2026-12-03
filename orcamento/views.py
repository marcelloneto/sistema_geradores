from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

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
from .custos import calcular_valores_orcamento
from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento


CAMPOS_MATERIAIS_ROEBEL = [
    "isolacao_panqueca", "isolacao_condutores", "isolacao_principal", "isolacao_antiaderente",
    "consolidacao_condutores", "resina_impregnacao", "resina_acabamento",
    "massa_enchimento", "massa_condutiva",
    "verniz_condutivo", "fita_condutiva", "verniz_semicondutivo", "fita_semicondutiva",
    "fita_sacrificio", "cadarco_fibra_vidro", "fita_acabamento", "termorretratil",
    "material_solda", "calcos_radiais", "calcos_tangenciais",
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


def get_materiais_agrupados():
    ordem_padrao = ("codigo_material", "nome")
    prefetch_precos = ("precos_fornecedores__fornecedor", "precos_fornecedores__unidade_preco")

    resinas_vernizes = (
        ResinaVerniz.objects.filter(ativo=True)
        .exclude(sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao)
    )

    fitas = (
        Fita.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao)
    )

    cordoes = (
        CordaoPavio.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao)
    )

    return {
        # Condutores
        "condutores": Condutor.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        # Isolações
        "mat_isolacao": Isolacao.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_iso_antiaderente": Isolacao.objects.filter(
            ativo=True,
            finalidades__contains=[Isolacao.Aplicacao.DESMOLDE],
        )
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        # Resinas, Tintas, Massas e Vernizes
        "mat_resina": resinas_vernizes.filter(
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA
        ),
        "mat_tinta_acabamento": resinas_vernizes.filter(
            finalidades__contains=[ResinaVerniz.Finalidade.ACABAMENTO]
        ),
        "mat_massa": resinas_vernizes.filter(
            categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA
        ),
        "mat_massa_isolante": resinas_vernizes.filter(
            categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA,
            finalidades__contains=[ResinaVerniz.Finalidade.ENCHIMENTO],
        ),
        "mat_massa_condutiva": resinas_vernizes.filter(
            categoria_quimica=ResinaVerniz.CategoriaQuimica.MASSA,
            finalidades__contains=[ResinaVerniz.Finalidade.CONDUTIVO],
        ),
        "mat_verniz": resinas_vernizes.filter(
            categoria_quimica__in=[
                ResinaVerniz.CategoriaQuimica.VERNIZ,
                ResinaVerniz.CategoriaQuimica.TINTA,
            ]
        ),

        # Fitas e Cadarços (separando Categoria física de Finalidade)
        "mat_fita": fitas.exclude(categoria=Fita.Categoria.CADARCO),
        "mat_fita_sacrificio": fitas.filter(
            Q(finalidades__contains=[Fita.Finalidade.SACRIFICIO])
            | Q(categoria=Fita.Categoria.FITA_CONTRATIL)
        ),
        "mat_fita_acabamento": fitas.filter(
            finalidades__contains=[Fita.Finalidade.ACABAMENTO]
        ),
        "mat_cadarco": fitas.filter(
            Q(categoria=Fita.Categoria.CADARCO)
            | Q(finalidades__contains=[Fita.Finalidade.CADARCO])
            | Q(substrato=Fita.SubstratoFita.FIBRA_VIDRO)
        ),

        # Termorretráteis e Solda
        "mat_termoretratil": Termorretratil.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_solda": MaterialSolda.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        # Cordões, Calços, Conexões, Barramentos, Cunhas e Sensores
        "mat_pavio": cordoes.exclude(
            tipo__in=[CordaoPavio.TipoCordao.ARO, CordaoPavio.TipoCordao.BARBANTE_ROVING]
        ),
        "mat_aro": cordoes.filter(
            tipo__in=[CordaoPavio.TipoCordao.ARO, CordaoPavio.TipoCordao.BARBANTE_ROVING]
        ),

        "mat_calco": Calco.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_conexao": MaterialAuxiliar.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_barramento": Material.objects.filter(
            Q(
                tipo_material=Material.TipoMaterial.AUXILIAR,
                materialauxiliar__subtipo=MaterialAuxiliar.Subtipo.BARRAMENTO_COBRE,
            )
            | Q(codigo_material__startswith="BAR-"),
            ativo=True,
        )
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_cunha": Cunha.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),

        "mat_sensor": SensorTemperatura.objects.filter(ativo=True)
        .prefetch_related(*prefetch_precos)
        .order_by(*ordem_padrao),
    }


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
        },
    }
    return render(request, "orcamento/lista.html", {"initial_data": initial_data})


def novo_orcamento(request):
    if request.method == "POST":
        with transaction.atomic():
            cliente_id = request.POST.get("cliente")
            tipo_planta = request.POST.get("tipo_planta") or Orcamento.TipoPlanta.USINA
            usina_id = _to_int(request.POST.get("usina")) if tipo_planta == Orcamento.TipoPlanta.USINA else None
            unidade_fabril = (
                None
                if tipo_planta == Orcamento.TipoPlanta.USINA
                else ((request.POST.get("unidade_fabril") or "").strip() or None)
            )
            tag_equipamento = (request.POST.get("tag_equipamento") or "").strip() or None
            tipo_acionamento = (request.POST.get("tipo_acionamento") or "").strip() or None
            quantidade_barras = _to_int(request.POST.get("quantidade_barras")) or 1
            tipo_bobina = request.POST.get("tipo_bobina")
            tipo_bobinado = request.POST.get("tipo_bobinado", "")
            data_validade = request.POST.get("data_validade")
            observacoes = request.POST.get("observacoes", "")

            tipo_bobinado_valido = (
                tipo_bobinado
                if (tipo_bobina == "multiespiras" or tipo_bobinado in ("imbricado", "ondulado"))
                else ""
            )

            orcamento = Orcamento.objects.create(
                cliente_id=cliente_id,
                tipo_planta=tipo_planta,
                usina_id=usina_id,
                unidade_fabril=unidade_fabril,
                tag_equipamento=tag_equipamento,
                tipo_acionamento=tipo_acionamento,
                quantidade_barras=quantidade_barras,
                tipo_bobina=tipo_bobina,
                tipo_bobinado=tipo_bobinado_valido,
                data_validade=data_validade or None,
                observacoes=observacoes,
            )

            if tipo_bobina == "barra_roebel":
                tipo_param_ranhura = request.POST.get("tipo_parametro_ranhura", "folga")

                DadosGeometricosRoebel.objects.create(
                    orcamento=orcamento,
                    # Barra de Fundo
                    fundo_a=_to_decimal(request.POST.get("fundo_a")),
                    fundo_b=_to_decimal(request.POST.get("fundo_b")),
                    fundo_c=_to_decimal(request.POST.get("fundo_c")),
                    fundo_d=_to_decimal(request.POST.get("fundo_d")),
                    fundo_l=_to_decimal(request.POST.get("fundo_l")),
                    fundo_num_condutores=_to_int(request.POST.get("fundo_num_condutores")),
                    fundo_num_espiras=_to_int(request.POST.get("fundo_num_espiras")),
                    fundo_condutores_por_espira=_to_int(request.POST.get("fundo_condutores_por_espira")),
                    fundo_condutor_id=_to_int(request.POST.get("fundo_condutor")),
                    # Barra de Topo
                    topo_a=_to_decimal(request.POST.get("topo_a")),
                    topo_b=_to_decimal(request.POST.get("topo_b")),
                    topo_c=_to_decimal(request.POST.get("topo_c")),
                    topo_d=_to_decimal(request.POST.get("topo_d")),
                    topo_l=_to_decimal(request.POST.get("topo_l")),
                    topo_num_condutores=_to_int(request.POST.get("topo_num_condutores")),
                    topo_num_espiras=_to_int(request.POST.get("topo_num_espiras")),
                    topo_condutores_por_espira=_to_int(request.POST.get("topo_condutores_por_espira")),
                    topo_condutor_id=_to_int(request.POST.get("topo_condutor")),
                    # Ranhura
                    ranhura_a=_to_decimal(request.POST.get("ranhura_a")),
                    ranhura_b=_to_decimal(request.POST.get("ranhura_b")),
                    ranhura_c=_to_decimal(request.POST.get("ranhura_c")),
                    ranhura_d=_to_decimal(request.POST.get("ranhura_d")),
                    tipo_parametro_ranhura=tipo_param_ranhura,
                    folga_ranhura=_to_decimal(request.POST.get("folga_ranhura")) if tipo_param_ranhura == "folga" else None,
                    espessura_isolacao=_to_decimal(request.POST.get("espessura_isolacao")) if tipo_param_ranhura == "isolacao" else None,
                )

                materiais_id_kwargs = {
                    f"{campo}_id": _to_int(request.POST.get(f"mat_{campo}"))
                    for campo in CAMPOS_MATERIAIS_ROEBEL
                }

                sobressalente = _to_decimal(request.POST.get("sobressalente_bobinas"))
                coeficiente = _to_decimal(request.POST.get("coeficiente_seguranca_bobinas"))

                MateriaisOrcamentoRoebel.objects.create(
                    orcamento=orcamento,
                    sobressalente_bobinas=sobressalente if sobressalente is not None else Decimal("0"),
                    coeficiente_seguranca_bobinas=coeficiente if coeficiente is not None else Decimal("1"),
                    **materiais_id_kwargs,
                )

        return redirect("orcamento:lista")

    context = {
        "clientes": Cliente.objects.all().order_by("nome"),
        "usinas": Usinas.objects.all().order_by("nome"),
        "tipos_planta": TipoPlanta.choices,
        "tipos_acionamento": TipoAcionamento.choices,
        "validade_padrao": (timezone.localdate() + timezone.timedelta(days=30)).isoformat(),
        **get_materiais_agrupados(),
    }
    return render(request, "orcamento/novo.html", context)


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