"""
Serviços de serialização, persistência e simulação em tempo real
para o Editor Modular de Orçamentos (React + Django).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from cadastros.models import Cliente, TipoAcionamento, TipoPlanta, Usinas
from calculos.calculos.compilador import CompiladorCalculosOrcamento
from materiais.models import (
    Condutor,
    Fita,
    Isolacao,
    Material,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)
from materiais.services.finalidades_service import (
    MAPA_FINALIDADES_CAMPO_TECNICO,
    descrever_incompatibilidade,
    material_compativel_com_campo,
    obter_finalidades_efetivas,
)
from .custos import calcular_valores_orcamento, fmt_moeda_br, fmt_num_br
from .escopo import (
    ITENS_POR_ID,
    SETORES_CATALOGO,
    resolver_escopo_orcamento,
    serializar_catalogo_escopo,
)
from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento


class ValidacaoMateriaisError(ValueError):
    """Erro de validação de finalidade de materiais com mapa por campo."""

    def __init__(self, erros_campos: dict[str, str]):
        self.erros_campos = erros_campos
        super().__init__(" ".join(erros_campos.values()))


def _validar_finalidades_materiais(mats: dict) -> None:
    """
    Valida no backend que cada material técnico (Isolacao ou Fita) selecionado
    possui finalidade compatível com o campo correspondente (via serviço compartilhado).
    Campos sem material escolhido não geram erro.
    """
    if not isinstance(mats, dict):
        return

    ids_isolacao: dict[str, int] = {}
    ids_fita: dict[str, int] = {}
    for campo, spec in MAPA_FINALIDADES_CAMPO_TECNICO.items():
        mat_id = _to_int(mats.get(campo))
        if not mat_id:
            continue
        if spec["modelo"] == "Isolacao":
            ids_isolacao[campo] = mat_id
        elif spec["modelo"] == "Fita":
            ids_fita[campo] = mat_id

    if not ids_isolacao and not ids_fita:
        return

    isolacoes_por_id = (
        {iso.id: iso for iso in Isolacao.objects.filter(pk__in=set(ids_isolacao.values()))}
        if ids_isolacao
        else {}
    )
    fitas_por_id = (
        {fita.id: fita for fita in Fita.objects.filter(pk__in=set(ids_fita.values()))}
        if ids_fita
        else {}
    )

    erros_campos: dict[str, str] = {}
    for campo, mat_id in ids_isolacao.items():
        rotulo = MAPA_FINALIDADES_CAMPO_TECNICO[campo]["rotulo"]
        iso = isolacoes_por_id.get(mat_id)
        if iso is None:
            erros_campos[campo] = (
                f"{rotulo}: o material selecionado (ID {mat_id}) não é uma isolação válida e precisa ser substituído."
            )
        elif not material_compativel_com_campo(iso, campo):
            erros_campos[campo] = descrever_incompatibilidade(iso, campo)

    for campo, mat_id in ids_fita.items():
        rotulo = MAPA_FINALIDADES_CAMPO_TECNICO[campo]["rotulo"]
        fita = fitas_por_id.get(mat_id)
        if fita is None:
            erros_campos[campo] = (
                f"{rotulo}: o material selecionado (ID {mat_id}) não é uma fita válida e precisa ser substituído."
            )
        elif not material_compativel_com_campo(fita, campo):
            erros_campos[campo] = descrever_incompatibilidade(fita, campo)

    if erros_campos:
        raise ValidacaoMateriaisError(erros_campos)


def _extrair_selecoes_legadas(mat: MateriaisOrcamentoRoebel | None) -> dict[str, dict]:
    """
    No modo de edição, retorna metadados mínimos (id, código, nome, finalidades)
    somente para campos técnicos de Isolacao/Fita já salvos cuja finalidade atual
    seja incompatível ou não reconhecida, sem carregar listas completas no bootstrap.
    """
    if mat is None:
        return {}

    selecoes: dict[str, dict] = {}
    for campo in MAPA_FINALIDADES_CAMPO_TECNICO:
        obj = getattr(mat, campo, None)
        if obj is None:
            continue
        if not material_compativel_com_campo(obj, campo):
            selecoes[campo] = {
                "id": obj.id,
                "codigo": obj.codigo_material or "",
                "nome": obj.nome,
                "finalidades": sorted(obter_finalidades_efetivas(obj)),
            }
    return selecoes


def _to_dec(val, default=None) -> Decimal | None:
    if val is None or str(val).strip() == "":
        return default
    try:
        return Decimal(str(val).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _to_int(val, default=None) -> int | None:
    if val is None or str(val).strip() == "":
        return default
    try:
        return int(Decimal(str(val).strip().replace(",", ".")))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _dec_str(val) -> str:
    if val is None:
        return ""
    return str(val)


def _serializar_opcao_material(obj) -> dict:
    inst = getattr(obj, "instancia_especifica", obj)
    preco = getattr(inst, "preco", None)
    un_obj = getattr(inst, "unidade_preco", None)
    un_simbolo = getattr(un_obj, "simbolo", "") if un_obj else ""
    preco_fmt = ""
    if preco is not None:
        try:
            if Decimal(str(preco)) > 0:
                preco_fmt = f"{fmt_moeda_br(Decimal(str(preco)))}" + (f"/{un_simbolo}" if un_simbolo else "")
        except InvalidOperation:
            pass
    codigo = getattr(inst, "codigo_material", "") or ""
    nome = getattr(inst, "nome", str(inst))
    return {
        "id": obj.id,
        "codigo": codigo,
        "nome": nome,
        "label": f"{codigo} — {nome}" if codigo else nome,
        "preco_fmt": preco_fmt,
        "unidade": un_simbolo,
    }


def serializar_materiais_agrupados(
    listas: set[str] | list[str] | None = None,
) -> dict[str, list[dict]]:
    from .views import get_materiais_agrupados

    agrupados = get_materiais_agrupados(listas=listas)
    return {
        chave: [_serializar_opcao_material(item) for item in qs]
        for chave, qs in agrupados.items()
    }


def serializar_orcamento_para_editor(orcamento: Orcamento | None = None) -> dict:
    hoje = timezone.localdate()
    validade_default = (hoje + timezone.timedelta(days=30)).isoformat()

    if orcamento is None:
        return {
            "id": None,
            "codigo": "NOVO",
            "dados_gerais": {
                "cliente": "",
                "tipo_planta": Orcamento.TipoPlanta.USINA,
                "usina": "",
                "unidade_fabril": "",
                "tag_equipamento": "",
                "tipo_acionamento": "",
                "quantidade_barras": "1",
                "tipo_bobina": Orcamento.TipoBobina.BARRA_ROEBEL,
                "tipo_bobinado": Orcamento.TipoBobinado.ONDULADO,
                "tipo_construcao_roebel": Orcamento.TipoConstrucaoRoebel.SIMPLES,
                "status": Orcamento.Status.ATIVO,
                "data_validade": validade_default,
                "observacoes": "",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
            },
            "escopo_setores": [],
            "escopo_itens": [],
            "geometria": {
                "fundo_a": "", "fundo_b": "", "fundo_c": "", "fundo_d": "", "fundo_l": "",
                "fundo_num_condutores": "", "fundo_num_espiras": "", "fundo_condutores_por_espira": "",
                "fundo_tipo_construcao_roebel": "simples", "fundo_comprimento_transposicao_mm": "40.00", "fundo_n_transposicao": "",
                "fundo_condutor": "",
                "topo_a": "", "topo_b": "", "topo_c": "", "topo_d": "", "topo_l": "",
                "topo_num_condutores": "", "topo_num_espiras": "", "topo_condutores_por_espira": "",
                "topo_tipo_construcao_roebel": "simples", "topo_comprimento_transposicao_mm": "40.00", "topo_n_transposicao": "",
                "topo_condutor": "",
                "croqui_j": "", "croqui_k": "", "croqui_l": "", "croqui_ponta": "",
                "numero_espiras": "", "condutores_por_espira": "",
                "ranhura_a": "", "ranhura_b": "", "ranhura_c": "", "ranhura_d": "",
                "tipo_parametro_ranhura": "folga",
                "folga_ranhura": "", "espessura_isolacao": "",
                "feixe_largura_mm": "", "feixe_altura_mm": "",
            },
            "materiais": {},
            "selecoes_legadas": {},
            "parametros": {
                "sobreposicao_iso_principal": "50.00",
                "sobreposicao_iso_panqueca": "50.00",
                "sobreposicao_semicondutiva": "50.00",
                "comprimento_semicondutiva_cabeceira_mm": "200.00",
                "sobreposicao_fibra_vidro": "30.00",
            },
            "itens_manuais": {},
        }

    from .views import CAMPOS_MATERIAIS_ROEBEL

    roebel = getattr(orcamento, "dados_roebel", None)
    mat = getattr(orcamento, "materiais_roebel", None)
    escopo = resolver_escopo_orcamento(orcamento)

    materiais_dict = {}
    if mat:
        for campo in CAMPOS_MATERIAIS_ROEBEL:
            val_id = getattr(mat, f"{campo}_id", None)
            if val_id:
                materiais_dict[campo] = str(val_id)

    return {
        "id": orcamento.id,
        "codigo": f"ORC-{orcamento.id:04d}",
        "dados_gerais": {
            "cliente": str(orcamento.cliente_id or ""),
            "tipo_planta": orcamento.tipo_planta or Orcamento.TipoPlanta.USINA,
            "usina": str(orcamento.usina_id or ""),
            "unidade_fabril": orcamento.unidade_fabril or "",
            "tag_equipamento": orcamento.tag_equipamento or "",
            "tipo_acionamento": orcamento.tipo_acionamento or "",
            "quantidade_barras": str(orcamento.quantidade_barras or 1),
            "tipo_bobina": orcamento.tipo_bobina or Orcamento.TipoBobina.BARRA_ROEBEL,
            "tipo_bobinado": orcamento.tipo_bobinado or "",
            "tipo_construcao_roebel": orcamento.tipo_construcao_roebel or Orcamento.TipoConstrucaoRoebel.SIMPLES,
            "status": orcamento.status or Orcamento.Status.ATIVO,
            "data_validade": orcamento.data_validade.isoformat() if orcamento.data_validade else validade_default,
            "observacoes": orcamento.observacoes or "",
            "sobressalente_bobinas": _dec_str(getattr(mat, "sobressalente_bobinas", Decimal("0"))),
            "coeficiente_seguranca_bobinas": _dec_str(getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.00"))),
        },
        "escopo_setores": escopo["setores"],
        "escopo_itens": escopo["itens"],
        "geometria": {
            "fundo_a": _dec_str(getattr(roebel, "fundo_a", None)),
            "fundo_b": _dec_str(getattr(roebel, "fundo_b", None)),
            "fundo_c": _dec_str(getattr(roebel, "fundo_c", None)),
            "fundo_d": _dec_str(getattr(roebel, "fundo_d", None)),
            "fundo_l": _dec_str(getattr(roebel, "fundo_l", None)),
            "fundo_num_condutores": _dec_str(getattr(roebel, "fundo_num_condutores", None)),
            "fundo_tipo_construcao_roebel": getattr(roebel, "fundo_tipo_construcao_roebel", "simples") or "simples",
            "fundo_comprimento_transposicao_mm": _dec_str(getattr(roebel, "fundo_comprimento_transposicao_mm", Decimal("40.00"))),
            "fundo_n_transposicao": _dec_str(getattr(roebel, "fundo_n_transposicao", None) if getattr(roebel, "fundo_n_transposicao", None) is not None else ((getattr(roebel, "fundo_num_condutores", 0) or 0) * 2)),
            "fundo_num_espiras": _dec_str(getattr(roebel, "fundo_num_espiras", None)),
            "fundo_condutores_por_espira": _dec_str(getattr(roebel, "fundo_condutores_por_espira", None)),
            "fundo_condutor": str(getattr(roebel, "fundo_condutor_id", "") or ""),
            "topo_a": _dec_str(getattr(roebel, "topo_a", None)),
            "topo_b": _dec_str(getattr(roebel, "topo_b", None)),
            "topo_c": _dec_str(getattr(roebel, "topo_c", None)),
            "topo_d": _dec_str(getattr(roebel, "topo_d", None)),
            "topo_l": _dec_str(getattr(roebel, "topo_l", None)),
            "topo_num_condutores": _dec_str(getattr(roebel, "topo_num_condutores", None)),
            "topo_tipo_construcao_roebel": getattr(roebel, "topo_tipo_construcao_roebel", "simples") or "simples",
            "topo_comprimento_transposicao_mm": _dec_str(getattr(roebel, "topo_comprimento_transposicao_mm", Decimal("40.00"))),
            "topo_n_transposicao": _dec_str(getattr(roebel, "topo_n_transposicao", None) if getattr(roebel, "topo_n_transposicao", None) is not None else ((getattr(roebel, "topo_num_condutores", 0) or 0) * 2)),
            "topo_num_espiras": _dec_str(getattr(roebel, "topo_num_espiras", None)),
            "topo_condutores_por_espira": _dec_str(getattr(roebel, "topo_condutores_por_espira", None)),
            "topo_condutor": str(getattr(roebel, "topo_condutor_id", "") or ""),
            "croqui_j": _dec_str(getattr(roebel, "croqui_j", None)),
            "croqui_k": _dec_str(getattr(roebel, "croqui_k", None)),
            "croqui_l": _dec_str(getattr(roebel, "croqui_l", None)),
            "croqui_ponta": _dec_str(getattr(roebel, "croqui_ponta", None)),
            "numero_espiras": _dec_str(getattr(roebel, "numero_espiras", None)),
            "condutores_por_espira": _dec_str(getattr(roebel, "condutores_por_espira", None)),
            "ranhura_a": _dec_str(getattr(roebel, "ranhura_a", None)),
            "ranhura_b": _dec_str(getattr(roebel, "ranhura_b", None)),
            "ranhura_c": _dec_str(getattr(roebel, "ranhura_c", None)),
            "ranhura_d": _dec_str(getattr(roebel, "ranhura_d", None)),
            "tipo_parametro_ranhura": getattr(roebel, "tipo_parametro_ranhura", "folga") or "folga",
            "folga_ranhura": _dec_str(getattr(roebel, "folga_ranhura", None)),
            "espessura_isolacao": _dec_str(getattr(roebel, "espessura_isolacao", None)),
            "feixe_largura_mm": _dec_str(getattr(roebel, "feixe_largura_mm", None)),
            "feixe_altura_mm": _dec_str(getattr(roebel, "feixe_altura_mm", None)),
        },
        "materiais": materiais_dict,
        "selecoes_legadas": _extrair_selecoes_legadas(mat),
        "parametros": {
            "sobreposicao_iso_principal": _dec_str(getattr(mat, "sobreposicao_iso_principal", Decimal("50.00"))),
            "sobreposicao_iso_panqueca": _dec_str(getattr(mat, "sobreposicao_iso_panqueca", Decimal("50.00"))),
            "sobreposicao_semicondutiva": _dec_str(getattr(mat, "sobreposicao_semicondutiva", Decimal("50.00"))),
            "comprimento_semicondutiva_cabeceira_mm": _dec_str(getattr(mat, "comprimento_semicondutiva_cabeceira_mm", Decimal("200.00"))),
            "sobreposicao_fibra_vidro": _dec_str(getattr(mat, "sobreposicao_fibra_vidro", Decimal("30.00"))),
        },
        "itens_manuais": getattr(mat, "itens_manuais", None) or {},
    }


def construir_bootstrap_editor(orcamento: Orcamento | None = None) -> dict:
    return {
        "modo": "editar" if orcamento is not None else "novo",
        "orcamento": serializar_orcamento_para_editor(orcamento),
        "catalogo": serializar_catalogo_escopo(),
        "clientes": list(Cliente.objects.order_by("nome").values("id", "nome")),
        "usinas": list(Usinas.objects.order_by("nome").values("id", "nome")),
        "tipos_planta": [{"value": v, "label": l} for v, l in TipoPlanta.choices],
        "tipos_acionamento": [{"value": v, "label": l} for v, l in TipoAcionamento.choices],
        "tipos_bobina": [{"value": v, "label": l} for v, l in Orcamento.TipoBobina.choices],
        "tipos_bobinado": [{"value": v, "label": l} for v, l in Orcamento.TipoBobinado.choices],
        "status_choices": [{"value": v, "label": l} for v, l in Orcamento.Status.choices],
        "materiais": {},
        "urls": {
            "lista": reverse("orcamento:lista"),
            "materiais": reverse("orcamento:api_materiais"),
            "simular": reverse("orcamento:api_simular"),
            "salvar": reverse("orcamento:api_salvar", args=[orcamento.id]) if orcamento else reverse("orcamento:api_criar"),
            "img_roebel": "/static/orcamento/img/barra_roebel_ondulada.png",
            "img_ranhura": "/static/orcamento/img/ranhura_medidas.png",
            "img_condutor": "/static/orcamento/img/condutor_medidas.png",
        },
    }


def _limpar_itens_manuais(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    limpo = {}
    for item_id, cfg in raw.items():
        if item_id not in ITENS_POR_ID:
            continue
        if isinstance(cfg, dict):
            qtd_raw = str(cfg.get("quantidade", "") or "").strip()
            obs = str(cfg.get("observacao", "") or "").strip()
            if qtd_raw or obs:
                limpo[item_id] = {"quantidade": qtd_raw, "observacao": obs}
        elif str(cfg or "").strip():
            limpo[item_id] = {"quantidade": str(cfg).strip(), "observacao": ""}
    return limpo


def _aplicar_dados_geometria(roebel_obj: DadosGeometricosRoebel, geom: dict) -> None:
    tipo_param = geom.get("tipo_parametro_ranhura") or "folga"
    roebel_obj.fundo_a = _to_dec(geom.get("fundo_a"))
    roebel_obj.fundo_b = _to_dec(geom.get("fundo_b"))
    roebel_obj.fundo_c = _to_dec(geom.get("fundo_c"))
    roebel_obj.fundo_d = _to_dec(geom.get("fundo_d"))
    roebel_obj.fundo_l = _to_dec(geom.get("fundo_l"))
    roebel_obj.fundo_num_condutores = _to_int(geom.get("fundo_num_condutores"))
    roebel_obj.fundo_tipo_construcao_roebel = geom.get("fundo_tipo_construcao_roebel") or "simples"
    roebel_obj.fundo_comprimento_transposicao_mm = _to_dec(geom.get("fundo_comprimento_transposicao_mm"), Decimal("40.00"))
    roebel_obj.fundo_n_transposicao = _to_int(geom.get("fundo_n_transposicao"))
    if roebel_obj.fundo_n_transposicao is None and roebel_obj.fundo_num_condutores:
        roebel_obj.fundo_n_transposicao = roebel_obj.fundo_num_condutores * 2
    roebel_obj.fundo_num_espiras = _to_int(geom.get("fundo_num_espiras"))
    roebel_obj.fundo_condutores_por_espira = _to_int(geom.get("fundo_condutores_por_espira"))
    roebel_obj.fundo_condutor_id = _to_int(geom.get("fundo_condutor"))

    roebel_obj.topo_a = _to_dec(geom.get("topo_a"))
    roebel_obj.topo_b = _to_dec(geom.get("topo_b"))
    roebel_obj.topo_c = _to_dec(geom.get("topo_c"))
    roebel_obj.topo_d = _to_dec(geom.get("topo_d"))
    roebel_obj.topo_l = _to_dec(geom.get("topo_l"))
    roebel_obj.topo_num_condutores = _to_int(geom.get("topo_num_condutores"))
    roebel_obj.topo_tipo_construcao_roebel = geom.get("topo_tipo_construcao_roebel") or "simples"
    roebel_obj.topo_comprimento_transposicao_mm = _to_dec(geom.get("topo_comprimento_transposicao_mm"), Decimal("40.00"))
    roebel_obj.topo_n_transposicao = _to_int(geom.get("topo_n_transposicao"))
    if roebel_obj.topo_n_transposicao is None and roebel_obj.topo_num_condutores:
        roebel_obj.topo_n_transposicao = roebel_obj.topo_num_condutores * 2
    roebel_obj.topo_num_espiras = _to_int(geom.get("topo_num_espiras"))
    roebel_obj.topo_condutores_por_espira = _to_int(geom.get("topo_condutores_por_espira"))
    roebel_obj.topo_condutor_id = _to_int(geom.get("topo_condutor"))

    roebel_obj.croqui_j = _to_dec(geom.get("croqui_j"))
    roebel_obj.croqui_k = _to_dec(geom.get("croqui_k"))
    roebel_obj.croqui_l = _to_dec(geom.get("croqui_l"))
    roebel_obj.croqui_ponta = _to_dec(geom.get("croqui_ponta"))
    roebel_obj.numero_espiras = _to_int(geom.get("numero_espiras"))
    roebel_obj.condutores_por_espira = _to_int(geom.get("condutores_por_espira"))

    roebel_obj.ranhura_a = _to_dec(geom.get("ranhura_a"))
    roebel_obj.ranhura_b = _to_dec(geom.get("ranhura_b"))
    roebel_obj.ranhura_c = _to_dec(geom.get("ranhura_c"))
    roebel_obj.ranhura_d = _to_dec(geom.get("ranhura_d"))
    roebel_obj.tipo_parametro_ranhura = tipo_param
    roebel_obj.folga_ranhura = _to_dec(geom.get("folga_ranhura")) if tipo_param == "folga" else None
    roebel_obj.espessura_isolacao = _to_dec(geom.get("espessura_isolacao")) if tipo_param == "isolacao" else None

    roebel_obj.feixe_largura_mm = _to_dec(geom.get("feixe_largura_mm"))
    roebel_obj.feixe_altura_mm = _to_dec(geom.get("feixe_altura_mm"))


def _aplicar_dados_materiais(mat_obj: MateriaisOrcamentoRoebel, dg: dict, mats: dict, params: dict, itens_manuais: dict) -> None:
    from .views import CAMPOS_MATERIAIS_ROEBEL

    for campo in CAMPOS_MATERIAIS_ROEBEL:
        setattr(mat_obj, f"{campo}_id", _to_int(mats.get(campo)))

    mat_obj.sobreposicao_iso_principal = _to_dec(params.get("sobreposicao_iso_principal"), Decimal("50.00"))
    mat_obj.sobreposicao_iso_panqueca = _to_dec(params.get("sobreposicao_iso_panqueca"), Decimal("50.00"))
    mat_obj.sobreposicao_semicondutiva = _to_dec(params.get("sobreposicao_semicondutiva"), Decimal("50.00"))
    mat_obj.comprimento_semicondutiva_cabeceira_mm = _to_dec(params.get("comprimento_semicondutiva_cabeceira_mm"), Decimal("200.00"))
    mat_obj.sobreposicao_fibra_vidro = _to_dec(params.get("sobreposicao_fibra_vidro"), Decimal("30.00"))

    mat_obj.sobressalente_bobinas = _to_dec(dg.get("sobressalente_bobinas"), Decimal("0"))
    mat_obj.coeficiente_seguranca_bobinas = _to_dec(dg.get("coeficiente_seguranca_bobinas"), Decimal("1.00"))
    mat_obj.itens_manuais = _limpar_itens_manuais(itens_manuais)


def salvar_orcamento_payload(payload: dict, orcamento: Orcamento | None = None) -> Orcamento:
    dg = payload.get("dados_gerais") or {}
    geom = payload.get("geometria") or {}
    mats = payload.get("materiais") or {}
    params = payload.get("parametros") or {}

    if (
        (dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL) == Orcamento.TipoBobina.BARRA_ROEBEL
        and (dg.get("tipo_bobinado") or "") == Orcamento.TipoBobinado.CAVALETE
    ):
        raise ValueError("Cavalete s? est? dispon?vel para bobinas multiespiras.")

    _validar_finalidades_materiais(mats)
    escopo_setores = [s for s in (payload.get("escopo_setores") or []) if any(x["id"] == s for x in SETORES_CATALOGO)]
    escopo_itens = [i for i in (payload.get("escopo_itens") or []) if i in ITENS_POR_ID]

    cliente_id = _to_int(dg.get("cliente"))
    if not cliente_id:
        raise ValueError("Selecione o cliente antes de salvar o orçamento.")

    tipo_bobina = dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL
    if tipo_bobina not in (Orcamento.TipoBobina.BARRA_ROEBEL, Orcamento.TipoBobina.MULTIESPIRAS):
        raise ValueError("Tipo de bobina inválido.")

    _validar_finalidades_materiais(mats)

    tipo_planta = dg.get("tipo_planta") or Orcamento.TipoPlanta.USINA
    tipo_bobinado = dg.get("tipo_bobinado") or ""
    if tipo_bobina == Orcamento.TipoBobina.BARRA_ROEBEL and tipo_bobinado == Orcamento.TipoBobinado.CAVALETE:
        raise ValueError("Cavalete s? est? dispon?vel para bobinas multiespiras.")
    tipo_bobinado_valido = (
        tipo_bobinado
        if (tipo_bobina == "multiespiras" or tipo_bobinado in ("imbricado", "ondulado"))
        else ""
    )

    with transaction.atomic():
        if orcamento is None:
            orcamento = Orcamento()

        orcamento.cliente_id = cliente_id
        orcamento.tipo_planta = tipo_planta
        orcamento.usina_id = _to_int(dg.get("usina")) if tipo_planta == Orcamento.TipoPlanta.USINA else None
        orcamento.unidade_fabril = (
            None
            if tipo_planta == Orcamento.TipoPlanta.USINA
            else ((dg.get("unidade_fabril") or "").strip() or None)
        )
        orcamento.tag_equipamento = (dg.get("tag_equipamento") or "").strip() or None
        orcamento.tipo_acionamento = (dg.get("tipo_acionamento") or "").strip() or None
        orcamento.quantidade_barras = max(1, _to_int(dg.get("quantidade_barras"), 1) or 1)
        orcamento.tipo_bobina = tipo_bobina
        orcamento.tipo_bobinado = tipo_bobinado_valido
        tipo_construcao = dg.get("tipo_construcao_roebel") or "simples"
        if tipo_construcao not in ("simples", "dupla"):
            raise ValueError("Constru??o Roebel inv?lida.")
        orcamento.tipo_construcao_roebel = tipo_construcao
        orcamento.status = dg.get("status") or Orcamento.Status.ATIVO
        if dg.get("data_validade"):
            orcamento.data_validade = dg.get("data_validade")
        orcamento.observacoes = dg.get("observacoes") or ""
        orcamento.escopo_setores = escopo_setores
        orcamento.escopo_itens = escopo_itens
        orcamento.save()

        roebel_obj, _ = DadosGeometricosRoebel.objects.get_or_create(orcamento=orcamento)
        _aplicar_dados_geometria(roebel_obj, geom)
        roebel_obj.save()

        mat_obj, _ = MateriaisOrcamentoRoebel.objects.get_or_create(orcamento=orcamento)
        _aplicar_dados_materiais(mat_obj, dg, mats, params, payload.get("itens_manuais") or {})
        mat_obj.save()

    return orcamento


def _resolver_fk_em_memoria(model_cls, pk: int | None):
    if not pk:
        return None
    return (
        model_cls.objects.filter(pk=pk)
        .prefetch_related("precos_fornecedores__fornecedor", "precos_fornecedores__unidade_preco")
        .first()
    )


def _serializar_valores_json(valores: dict) -> dict:
    def _limpar_linha(linha: dict) -> dict:
        return {
            "item_id": linha.get("item_id", ""),
            "setor_id": linha.get("setor_id", ""),
            "setor_nome": linha.get("setor_nome", ""),
            "etapa": linha.get("etapa", ""),
            "codigo": linha.get("codigo", "—"),
            "nome": linha.get("nome", ""),
            "fornecedor": linha.get("fornecedor", "—"),
            "detalhe": linha.get("detalhe", ""),
            "qtd_calc_fmt": linha.get("qtd_calc_fmt", "—"),
            "qtd_rec_fmt": linha.get("qtd_rec_fmt", "—"),
            "preco_unitario_fmt": linha.get("preco_unitario_fmt", "—"),
            "subtotal_calc_fmt": linha.get("subtotal_calc_fmt", "—"),
            "subtotal_rec_fmt": linha.get("subtotal_rec_fmt", "—"),
            "sem_preco": bool(linha.get("sem_preco")),
            "contabilizado": bool(linha.get("contabilizado")),
        }

    return {
        "total_itens": valores.get("total_itens", 0),
        "qtd_precificados": valores.get("qtd_precificados", 0),
        "qtd_sem_preco": valores.get("qtd_sem_preco", 0),
        "tem_sem_preco": bool(valores.get("tem_sem_preco")),
        "total_calculado_fmt": valores.get("total_calculado_fmt", "—"),
        "total_recomendado_fmt": valores.get("total_recomendado_fmt", "—"),
        "custo_por_barra_fmt": valores.get("custo_por_barra_fmt", "—"),
        "quantidade_barras": valores.get("quantidade_barras", 0),
        "setores_resumo": [
            {
                "id": s["id"],
                "nome": s["nome"],
                "subtotal_calc_fmt": s["subtotal_calc_fmt"],
                "subtotal_rec_fmt": s["subtotal_rec_fmt"],
                "itens_quantificados": [_limpar_linha(i) for i in s["itens_quantificados"]],
                "itens_complementares": [_limpar_linha(i) for i in s["itens_complementares"]],
            }
            for s in valores.get("setores_resumo", [])
        ],
    }


def _serializar_resumo_tecnico(calculos: dict, escopo_set: set[str]) -> list[dict]:
    if not calculos or calculos.get("status") != "ok":
        return []
    cons = calculos.get("consolidado") or {}
    base = calculos.get("fundo") or calculos.get("topo")
    cards = []

    def add_card(item_id: str, setor_id: str, titulo: str, valor_principal: str, detalhes: list[str]):
        if escopo_set and item_id not in escopo_set:
            return
        cards.append({
            "item_id": item_id,
            "setor_id": setor_id,
            "titulo": titulo,
            "valor_principal": valor_principal,
            "detalhes": detalhes,
        })

    if base and getattr(base, "resultado_cobre", {}).get("calculavel"):
        if any(k in escopo_set for k in ("condutor_fundo", "condutor_topo", "condutor_multiespira")) or not escopo_set:
            cards.append({
                "item_id": "condutor",
                "setor_id": "condutor",
                "titulo": "Massa de Cobre (Condutor)",
                "valor_principal": f"{fmt_num_br(cons.get('peso_cobre_total_margem_kg'))} kg",
                "detalhes": [
                    f"Líquido: {fmt_num_br(cons.get('peso_cobre_total_kg'))} kg",
                    f"Com margem: {fmt_num_br(cons.get('peso_cobre_total_margem_kg'))} kg",
                ],
            })

    if base and getattr(base, "resultado_iso_principal", {}).get("calculavel"):
        add_card(
            "isolacao_principal",
            "isolacao",
            "Isolação Principal",
            f"{fmt_num_br(cons.get('iso_principal_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('iso_principal_metros_total'))} m",
                f"Rolos est.: {cons.get('iso_principal_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_iso_panqueca", {}).get("calculavel"):
        add_card(
            "isolacao_panqueca",
            "isolacao",
            "Isolacao da Panqueca (etapa preliminar)",
            f"{fmt_num_br(cons.get('iso_panqueca_metros_margem'))} m",
            [
                f"Liquido: {fmt_num_br(cons.get('iso_panqueca_metros_total'))} m",
                f"Rolos est.: {cons.get('iso_panqueca_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_iso_espiras", {}).get("calculavel"):
        add_card(
            "isolacao_condutores",
            "isolacao",
            "Isolacao entre espiras",
            f"{fmt_num_br(cons.get('iso_espiras_metros_margem'))} m",
            [
                f"Liquido: {fmt_num_br(cons.get('iso_espiras_metros_total'))} m",
                f"Rolos est.: {cons.get('iso_espiras_rolos_total', 0)} rl",
            ],
        )
    elif base and getattr(base, "resultado_iso_transposicao", {}).get("calculavel"):
        add_card(
            "isolacao_condutores",
            "isolacao",
            "Isolacao da transposicao",
            f"{fmt_num_br(cons.get('iso_transposicao_metros_margem'))} m",
            [
                f"Liquido: {fmt_num_br(cons.get('iso_transposicao_metros_total'))} m",
                f"Rolos est.: {cons.get('iso_transposicao_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_fita_condutiva", {}).get("calculavel"):
        add_card(
            "fita_condutiva",
            "condutivo_semicondutivo",
            "Fita Condutiva",
            f"{fmt_num_br(cons.get('fita_condutiva_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('fita_condutiva_metros_total'))} m",
                f"Rolos est.: {cons.get('fita_condutiva_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_fita_semicondutiva", {}).get("calculavel"):
        add_card(
            "fita_semicondutiva",
            "condutivo_semicondutivo",
            "Fita Semicondutiva",
            f"{fmt_num_br(cons.get('semicondutiva_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('semicondutiva_metros_total'))} m",
                f"Rolos est.: {cons.get('semicondutiva_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_verniz_condutivo", {}).get("calculavel"):
        add_card(
            "verniz_condutivo",
            "condutivo_semicondutivo",
            "Verniz Condutivo",
            f"{fmt_num_br(cons.get('verniz_condutivo_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('verniz_condutivo_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_fita_fibra_vidro", {}).get("calculavel"):
        item_acab = "cadarco_fibra_vidro" if ("cadarco_fibra_vidro" in escopo_set or not escopo_set) else "fita_acabamento"
        add_card(
            item_acab,
            "acabamento_processo",
            "Cadarço / Fita de Acabamento",
            f"{fmt_num_br(cons.get('fibra_vidro_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('fibra_vidro_metros_total'))} m",
                f"Rolos est.: {cons.get('fibra_vidro_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_armalon", {}).get("calculavel"):
        add_card(
            "isolacao_antiaderente",
            "acabamento_processo",
            "Isolação Antiaderente",
            f"{fmt_num_br(cons.get('armalon_metros_margem'))} m",
            [f"Líquido: {fmt_num_br(cons.get('armalon_metros_total'))} m"],
        )

    if base and getattr(base, "resultado_termoretratil", {}).get("calculavel"):
        add_card(
            "termorretratil",
            "acabamento_processo",
            "Tubo Termorretrátil",
            f"{fmt_num_br(cons.get('termoretratil_metros_margem'))} m",
            [f"Líquido: {fmt_num_br(cons.get('termoretratil_metros_total'))} m"],
        )

    if base and getattr(base, "resultado_iso_3004", {}).get("calculavel"):
        add_card(
            "consolidacao_condutores",
            "quimicos",
            "Consolidação de Condutores",
            f"{fmt_num_br(cons.get('iso_3004_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('iso_3004_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_resina_cy", {}).get("calculavel"):
        add_card(
            "resina_impregnacao",
            "quimicos",
            "Resina de Impregnação",
            f"{fmt_num_br(cons.get('resina_cy_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('resina_cy_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_resina_f", {}).get("calculavel"):
        add_card(
            "resina_acabamento",
            "quimicos",
            "Resina / Tinta de Acabamento",
            f"{fmt_num_br(cons.get('resina_f_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('resina_f_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_massa_condutiva", {}).get("calculavel"):
        add_card(
            "massa_condutiva",
            "condutivo_semicondutivo",
            "Massa Condutiva",
            f"{fmt_num_br(cons.get('massa_condutiva_total_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('massa_condutiva_total_kg'))} kg"],
        )

    if base and getattr(base, "resultado_silfoscoper", {}).get("calculavel"):
        add_card(
            "material_solda",
            "solda_acessorios",
            "Vareta de Solda / Brasagem",
            f"{cons.get('silfoscoper_varetas_margem', 0)} varetas",
            [f"Massa est.: {fmt_num_br(cons.get('silfoscoper_kg_margem'))} kg"],
        )

    return cards


def simular_orcamento_payload(payload: dict) -> dict:
    """
    Executa CompiladorCalculos + calcular_valores_orcamento em memória (sem gravar no banco)
    para atualizar a etapa final de Resultados Técnicos & Valores em tempo real.
    """
    dg = payload.get("dados_gerais") or {}
    geom = payload.get("geometria") or {}
    mats = payload.get("materiais") or {}
    params = payload.get("parametros") or {}

    if (
        (dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL) == Orcamento.TipoBobina.BARRA_ROEBEL
        and (dg.get("tipo_bobinado") or "") == Orcamento.TipoBobinado.CAVALETE
    ):
        raise ValueError("Cavalete s\\u00f3 est\\u00e1 dispon\\u00edvel para bobinas multiespiras.")

    _validar_finalidades_materiais(mats)
    escopo_setores = [s for s in (payload.get("escopo_setores") or []) if any(x["id"] == s for x in SETORES_CATALOGO)]
    escopo_itens = [i for i in (payload.get("escopo_itens") or []) if i in ITENS_POR_ID]

    orc = Orcamento(
        quantidade_barras=max(1, _to_int(dg.get("quantidade_barras"), 1) or 1),
        tipo_bobina=dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL,
        tipo_bobinado=dg.get("tipo_bobinado") or "",
        tipo_construcao_roebel=dg.get("tipo_construcao_roebel") or "simples",
        escopo_setores=escopo_setores,
        escopo_itens=escopo_itens,
    )

    roebel = DadosGeometricosRoebel(orcamento=orc)
    _aplicar_dados_geometria(roebel, geom)
    roebel.fundo_condutor = _resolver_fk_em_memoria(Condutor, roebel.fundo_condutor_id)
    roebel.topo_condutor = _resolver_fk_em_memoria(Condutor, roebel.topo_condutor_id)

    mat = MateriaisOrcamentoRoebel(orcamento=orc)
    _aplicar_dados_materiais(mat, dg, mats, params, payload.get("itens_manuais") or {})

    # Resolve FKs selecionadas em memória para cálculo e custos
    modelo_por_campo = {
        "isolacao_panqueca": Isolacao,
        "isolacao_condutores": Isolacao,
        "isolacao_entre_colunas": Isolacao,
        "isolacao_principal": Isolacao,
        "isolacao_antiaderente": Isolacao,
        "consolidacao_condutores": ResinaVerniz,
        "resina_impregnacao": ResinaVerniz,
        "resina_acabamento": ResinaVerniz,
        "massa_enchimento": ResinaVerniz,
        "massa_condutiva": ResinaVerniz,
        "verniz_condutivo": ResinaVerniz,
        "verniz_semicondutivo": ResinaVerniz,
        "fita_condutiva": Fita,
        "fita_semicondutiva": Fita,
        "fita_sacrificio": Fita,
        "cadarco_fibra_vidro": Fita,
        "fita_acabamento": Fita,
        "termorretratil": Termorretratil,
        "material_solda": MaterialSolda,
        "sensor": SensorTemperatura,
        "pavio_central": Material,
        "aros_amarracao": Material,
        "calcos_radiais": Material,
        "calcos_tangenciais": Material,
        "conexoes": Material,
        "barramentos_ligacao": Material,
        "cunhagem": Material,
    }
    for campo, model_cls in modelo_por_campo.items():
        fk_id = getattr(mat, f"{campo}_id", None)
        if fk_id:
            setattr(mat, campo, _resolver_fk_em_memoria(model_cls, fk_id))

    # Vincula no cache de relação OneToOne em memória (sem tocar o banco)
    orc.dados_roebel = roebel
    orc.materiais_roebel = mat

    calculos = CompiladorCalculosOrcamento(orc, escopo_itens=escopo_itens if escopo_itens else None).executar()
    valores = calcular_valores_orcamento(orc, calculos)

    return {
        "status": (calculos or {}).get("status", "incompleto"),
        "tipo": (calculos or {}).get("tipo", ""),
        "mensagem": (calculos or {}).get("mensagem", ""),
        "quantidade_barras_considerada": (calculos or {}).get("quantidade_barras_considerada", orc.quantidade_barras),
        "pendencias": (calculos or {}).get("pendencias", []),
        "visualizacao": (calculos or {}).get("visualizacao"),
        "cards_tecnicos": _serializar_resumo_tecnico(calculos, set(escopo_itens)),
        "financeiro": _serializar_valores_json(valores),
    }
