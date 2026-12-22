from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from cadastros.models import FerramentasFabricacao, FixacaoCuraIsolacao, MateriaisBobinagemRoebel


ETAPAS_FABRICACAO = (
    {"id": "corte_condutores", "titulo": "Corte de condutores + limpeza de pontas", "campos": ("condutor", "condutor_topo")},
    {"id": "montagem_barras", "titulo": "Montagem de barras", "campos": ("isolacao_panqueca", "isolacao_condutores", "isolacao_entre_colunas", "sobreposicao_iso_panqueca", "comprimento_transposicao_mm", "n_transposicao")},
    {"id": "identificacao", "titulo": "Identifica\u00e7\u00e3o", "campos": (), "ferramentas": ("etiquetas_qtd_manual",)},
    {"id": "cura_condutores", "titulo": "Cura dos condutores", "campos": ("consolidacao_condutores", "protecao_forma_sem_adesivo"), "ferramentas": ("cura_cond_pote_plastico_qtd", "cura_cond_barra_roscada_qtd", "cura_cond_porca_qtd", "cura_cond_formas_qtd", "cura_cond_observacoes")},
    {"id": "acabamento_condutores", "titulo": "Acabamento dos condutores p\u00f3s-cura", "campos": (), "ferramentas": ("acab_cond_gabarito_qtd", "acab_cond_lixas_qtd_manual")},
    {"id": "conferencia_cura_condutores", "titulo": "Confer\u00eancia dos dimensionais ap\u00f3s a cura dos condutores", "campos": (), "ferramentas": ("conf_cura_cond_gabarito_qtd",)},
    {"id": "isolacao_barras", "titulo": "Isola\u00e7\u00e3o das barras", "campos": ("isolacao_principal",)},
    {"id": "conferencia_pre_cura", "titulo": "Confer\u00eancia dos dimensionais antes da cura", "campos": ()},
    {"id": "preparacao_cura", "titulo": "Prepara\u00e7\u00e3o para cura", "campos": ()},
    {"id": "cura_isolacao", "titulo": "Cura da isola\u00e7\u00e3o", "campos": ("isolacao_antiaderente",), "fixacoes": True},
    {"id": "conferencia_cura_isolacao", "titulo": "Confer\u00eancia dos dimensionais ap\u00f3s a cura da isola\u00e7\u00e3o", "campos": (), "ferramentas": ("conf_cura_iso_gabarito_qtd",)},
    {"id": "acabamento_pos_cura", "titulo": "Acabamento p\u00f3s-cura", "campos": (), "ferramentas": ("acab_iso_lixa_qtd",)},
    {"id": "conferencia_dimensional", "titulo": "Confer\u00eancia dos dimensionais", "campos": ()},
    {"id": "supressao_corona", "titulo": "Supress\u00e3o de corona - condutiva e semicondutiva", "campos": ("protecao_condutiva_tipo", "verniz_condutivo", "fita_condutiva", "protecao_semicondutiva_tipo", "verniz_semicondutivo", "fita_semicondutiva", "cadarco_fibra_vidro", "resina_acabamento", "tinta_acabamento")},
    {"id": "ensaios", "titulo": "Ensaios", "campos": ()},
    {"id": "acabamento_final", "titulo": "Acabamento", "campos": ("material_solda", "lamina_solda")},
)

CAMPOS_FABRICACAO_MATERIAIS = tuple(dict.fromkeys(
    [campo for etapa in ETAPAS_FABRICACAO for campo in etapa.get("campos", ())]
    + ["fita_acabamento"]
))
CAMPOS_FERRAMENTAS_POR_ETAPA = {
    etapa["id"]: etapa.get("ferramentas", ()) for etapa in ETAPAS_FABRICACAO if etapa.get("ferramentas")
}
CAMPOS_BOBINAGEM_RESTANTES = tuple(
    field.name for field in MateriaisBobinagemRoebel._meta.concrete_fields
    if field.name not in {"id", "maquina", "posicao", "copiar_topo_campos", *CAMPOS_FABRICACAO_MATERIAIS}
)

TIPOS_FIXACAO_CURA = {choice for choice, _ in FixacaoCuraIsolacao.Tipo.choices}

TAMANHO_LOTE_BARRAS_FIXACAO_CURA = 50
BARRA_ROSCADA_1_POR_LOTE = 6
PORCA_1_POR_LOTE = 96


def calcular_fixacoes_cura_condutores_roebel(quantidade_barras: int) -> dict[str, int]:
    """
    Calcula Barra roscada 1" e Porca 1" por lote inteiro de 50 barras Roebel
    (arredondamento para cima no número de lotes, sem proporção fracionária):
    - lotes = ceil(quantidade_barras / 50)
    - barra_roscada_1 = lotes * 6
    - porca_1 = lotes * 96
    """
    qtd = max(0, int(quantidade_barras or 0))
    lotes = (
        (qtd + TAMANHO_LOTE_BARRAS_FIXACAO_CURA - 1) // TAMANHO_LOTE_BARRAS_FIXACAO_CURA
        if qtd > 0
        else 0
    )
    return {
        "quantidade_barras": qtd,
        "tamanho_lote": TAMANHO_LOTE_BARRAS_FIXACAO_CURA,
        "lotes": lotes,
        "barra_roscada_1": lotes * BARRA_ROSCADA_1_POR_LOTE,
        "porca_1": lotes * PORCA_1_POR_LOTE,
    }


def calcular_ferramentas_automaticas(calculos: dict | None, ferramentas: FerramentasFabricacao | None = None) -> dict:
    """Calcula quantidades de ferramentas automáticas a partir da quantidade já compilada."""
    dados = calculos if isinstance(calculos, dict) else {}
    quantidade = max(0, int(dados.get("quantidade_barras_considerada") or 0))
    multiespira = bool(dados.get("is_multiespira"))
    lixas_auto = quantidade * (2 if multiespira else 1)
    etiquetas_manual = getattr(ferramentas, "etiquetas_qtd_manual", None)
    lixas_manual = getattr(ferramentas, "acab_cond_lixas_qtd_manual", None)
    barra_roscada_manual = getattr(ferramentas, "cura_cond_barra_roscada_qtd", None)
    porca_manual = getattr(ferramentas, "cura_cond_porca_qtd", None)

    fix_roebel = None if multiespira else calcular_fixacoes_cura_condutores_roebel(quantidade)
    barra_roscada_auto = fix_roebel["barra_roscada_1"] if fix_roebel is not None else None
    porca_auto = fix_roebel["porca_1"] if fix_roebel is not None else None
    lotes_fixacao = fix_roebel["lotes"] if fix_roebel is not None else None

    return {
        "quantidade_pecas": quantidade,
        "unidade": "bobinas" if multiespira else "barras",
        "is_multiespira": multiespira,
        "etiquetas": {
            "automatico": quantidade,
            "manual": etiquetas_manual,
            "efetivo": etiquetas_manual if etiquetas_manual is not None else quantidade,
        },
        "lixas": {
            "automatico": lixas_auto,
            "manual": lixas_manual,
            "efetivo": lixas_manual if lixas_manual is not None else lixas_auto,
        },
        "cura_cond_barra_roscada_1": {
            "automatico": barra_roscada_auto,
            "manual": barra_roscada_manual,
            "efetivo": barra_roscada_manual if barra_roscada_manual is not None else barra_roscada_auto,
            "lotes": lotes_fixacao,
            "tamanho_lote": TAMANHO_LOTE_BARRAS_FIXACAO_CURA,
            "pecas_por_lote": BARRA_ROSCADA_1_POR_LOTE,
        },
        "cura_cond_porca_1": {
            "automatico": porca_auto,
            "manual": porca_manual,
            "efetivo": porca_manual if porca_manual is not None else porca_auto,
            "lotes": lotes_fixacao,
            "tamanho_lote": TAMANHO_LOTE_BARRAS_FIXACAO_CURA,
            "pecas_por_lote": PORCA_1_POR_LOTE,
        },
    }


def serializar_fixacoes_cura(ferramentas: FerramentasFabricacao) -> list[dict[str, Any]]:
    if not ferramentas.pk:
        return []
    return [
        {"id": item.pk, "tipo": item.tipo, "tamanho": item.tamanho,
         "comprimento_mm": str(item.comprimento_mm) if item.comprimento_mm is not None else "",
         "quantidade": item.quantidade, "ordem": item.ordem}
        for item in ferramentas.fixacoes_cura_isolacao.all()
    ]


def validar_fixacoes_cura(dados: Any):
    if not isinstance(dados, list) or len(dados) > 100:
        return None, {"fixacoes_cura_isolacao": ["Informe uma lista v\u00e1lida com at\u00e9 100 fixa\u00e7\u00f5es."]}
    preparados, erros = [], {}
    for indice, item in enumerate(dados, 1):
        chave = f"fixacoes_cura_isolacao.{indice}"
        if not isinstance(item, dict):
            erros[chave] = ["Registro inv\u00e1lido."]
            continue
        tipo = str(item.get("tipo") or "").strip()
        tamanho = str(item.get("tamanho") or "").strip()
        if tipo not in TIPOS_FIXACAO_CURA:
            erros[chave + ".tipo"] = ["Selecione barra roscada ou porca."]
        if not tamanho or len(tamanho) > 60:
            erros[chave + ".tamanho"] = ["Informe o tamanho ou bitola."]
        comprimento_raw = str(item.get("comprimento_mm") or "").strip().replace(",", ".")
        comprimento = None
        if comprimento_raw:
            try:
                comprimento = Decimal(comprimento_raw)
                if not comprimento.is_finite() or comprimento <= 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError, TypeError):
                erros[chave + ".comprimento_mm"] = ["Informe um comprimento positivo em mil\u00edmetros."]
        try:
            quantidade_raw = str(item.get("quantidade") or "").strip()
            quantidade = int(quantidade_raw)
            if quantidade <= 0 or quantidade > 1000000:
                raise ValueError
        except (ValueError, TypeError):
            erros[chave + ".quantidade"] = ["Informe uma quantidade inteira maior que zero."]
            quantidade = 1
        preparados.append({"tipo": tipo, "tamanho": tamanho, "comprimento_mm": comprimento,
                           "quantidade": quantidade, "ordem": indice - 1})
    return (None if erros else preparados), erros


def salvar_fixacoes_cura(ferramentas: FerramentasFabricacao, dados: list[dict[str, Any]]) -> None:
    ferramentas.fixacoes_cura_isolacao.all().delete()
    FixacaoCuraIsolacao.objects.bulk_create([
        FixacaoCuraIsolacao(ferramentas=ferramentas, **item) for item in dados
    ])


def salvar_secao_fabricacao(maquina, fields_data: dict[str, Any], posicao: str | None):
    from django import forms
    from django.forms import modelform_factory
    from cadastros.models import DadosEstator
    from materiais.services.finalidades_service import MAPA_FINALIDADES_CAMPO_TECNICO
    from ..forms import MateriaisBobinagemRoebelForm
    from .comuns import _obter_ou_criar_bobinagem
    from .bobinagem import calcular_bobinagem_dinamico
    from .serializacao import _serializar_aba

    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    posicao = posicao or ("unica" if estator.tipo_bobina == "multiespiras" else "topo")
    alvos = ["topo", "fundo"] if posicao == "compartilhada" else [posicao]
    if estator.tipo_bobina == "multiespiras":
        alvos = ["unica"]

    dados = dict(fields_data)
    fixacoes_raw = dados.pop("fixacoes_cura_isolacao", None)
    erros: dict[str, list[str]] = {}
    fixacoes_preparadas = None
    if fixacoes_raw is not None:
        fixacoes_preparadas, erros_fixacoes = validar_fixacoes_cura(fixacoes_raw)
        erros.update(erros_fixacoes)

    ferramentas, _ = FerramentasFabricacao.objects.get_or_create(maquina=maquina)
    tool_names = [
        field.name for field in FerramentasFabricacao._meta.concrete_fields
        if field.name not in {"id", "maquina", "atualizado_em"}
    ]
    form_ferramentas_cls = modelform_factory(FerramentasFabricacao, fields=tool_names)
    form_ferramentas = form_ferramentas_cls(data=dados, instance=ferramentas)
    valores_ferramentas = {}
    for nome in dados:
        if nome not in form_ferramentas.fields:
            continue
        try:
            valores_ferramentas[nome] = form_ferramentas.fields[nome].clean(dados[nome])
        except forms.ValidationError as erro:
            erros[nome] = list(erro.messages)

    valores_materiais_por_alvo = {}
    for alvo in alvos:
        instancia = _obter_ou_criar_bobinagem(maquina, alvo)
        form = MateriaisBobinagemRoebelForm(data=dados, instance=instancia)
        valores = {}
        for nome in dados:
            if nome not in form.fields:
                continue
            try:
                valor = form.fields[nome].clean(dados[nome])
                if nome in MAPA_FINALIDADES_CAMPO_TECNICO and valor is not None:
                    from materiais.services.finalidades_service import material_compativel_com_campo
                    if not material_compativel_com_campo(valor, nome, posicao=instancia.posicao):
                        raise forms.ValidationError("Material incompat\u00edvel com a finalidade do campo.")
                    if nome == "protecao_forma_sem_adesivo" and getattr(valor, "adesivado", False):
                        raise forms.ValidationError("Selecione um material sem adesivo.")
                valores[nome] = valor
            except forms.ValidationError as erro:
                erros[nome] = list(erro.messages)
        valores_materiais_por_alvo[alvo] = (instancia, valores)

    if erros:
        return False, {"errors": erros, "error": next(iter(erros.values()))[0]}

    for nome, valor in valores_ferramentas.items():
        setattr(ferramentas, nome, valor)
    if valores_ferramentas:
        ferramentas.save()
    if fixacoes_preparadas is not None:
        salvar_fixacoes_cura(ferramentas, fixacoes_preparadas)

    for instancia, valores in valores_materiais_por_alvo.values():
        for nome, valor in valores.items():
            setattr(instancia, nome, valor)
        if valores:
            instancia.save()

    tabs = [_serializar_aba(maquina, "fabricacao"), _serializar_aba(maquina, "bobinagem")]
    return True, {
        "tab": tabs[0],
        "tabs_atualizadas": tabs,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina),
        "mensagem": "Dados de fabrica\u00e7\u00e3o e ferramentas salvos.",
    }
