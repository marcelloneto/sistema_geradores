from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import models

from cadastros.models import FerramentasFabricacao, FixacaoCuraIsolacao, MateriaisBobinagemRoebel


ETAPAS_FABRICACAO = (
    {"id": "corte_condutores", "titulo": "Corte de condutores + limpeza de pontas", "campos": ("condutor", "condutor_topo")},
    {"id": "montagem_barras", "titulo": "Montagem de barras", "campos": ("isolacao_panqueca", "isolacao_condutores", "isolacao_entre_colunas", "sobreposicao_iso_panqueca", "comprimento_transposicao_mm", "n_transposicao")},
    {"id": "identificacao", "titulo": "Identifica\u00e7\u00e3o", "campos": (), "ferramentas": ("etiquetas_qtd_manual",)},
    {"id": "cura_condutores", "titulo": "Cura dos condutores", "campos": ("consolidacao_condutores", "protecao_forma_sem_adesivo"), "ferramentas": ("cura_cond_pote_plastico_qtd", "cura_cond_barra_roscada_qtd", "cura_cond_porca_qtd", "cura_cond_formas_qtd", "cura_cond_observacoes")},
    {"id": "acabamento_condutores", "titulo": "Acabamento dos condutores p\u00f3s-cura", "campos": (), "ferramentas": ("acab_cond_gabarito_qtd", "acab_cond_lixas_qtd_manual")},
    {"id": "conferencia_cura_condutores", "titulo": "Confer\u00eancia dos dimensionais ap\u00f3s a cura dos condutores", "campos": (), "ferramentas": ("conf_cura_cond_gabarito_qtd",)},
    {"id": "isolacao_barras", "titulo": "Isola\u00e7\u00e3o das barras", "campos": ("isolacao_principal", "isolacao_principal_cabeceira", "resina_impregnacao")},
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
CAMPOS_COPIA_MATERIAIS_POR_ETAPA = {
    etapa["id"]: {
        nome for nome in etapa["campos"]
        if nome not in {"condutor_topo", "isolacao_panqueca"}
        and (
            isinstance(MateriaisBobinagemRoebel._meta.get_field(nome), models.ForeignKey)
            or nome in {"protecao_condutiva_tipo", "protecao_semicondutiva_tipo"}
        )
    }
    for etapa in ETAPAS_FABRICACAO
}
PREFIXO_COPIA_ETAPA = "fabricacao:"


def campos_copiados_fabricacao(fundo):
    preferencias = fundo.copiar_topo_campos or {}
    return {
        nome for etapa, campos in CAMPOS_COPIA_MATERIAIS_POR_ETAPA.items()
        if preferencias.get(PREFIXO_COPIA_ETAPA + etapa) is True
        for nome in campos
    }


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


def _copiar_materiais_fabricacao(topo, fundo, campos):
    from .comuns import _copiar_campos_bobinagem

    if campos:
        _copiar_campos_bobinagem(topo, fundo, apenas_campos=campos, usar_materiais_legados=True)


def salvar_secao_fabricacao(
    maquina,
    fields_data: dict[str, Any],
    posicao: str | None,
    *,
    compactar_opcoes: bool = False,
):
    from django import forms
    from django.forms import modelform_factory
    from cadastros.models import DadosEstator
    from materiais.models import Material
    from materiais.services.selecao_service import validar_material_para_campo
    from ..forms import MateriaisBobinagemRoebelForm
    from .comuns import _obter_ou_criar_bobinagem

    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    posicao = posicao or ("unica" if estator.tipo_bobina == "multiespiras" else "topo")
    alvos = ["topo", "fundo"] if posicao == "compartilhada" else [posicao]
    if estator.tipo_bobina == "multiespiras":
        alvos = ["unica"]

    dados = dict(fields_data)
    eh_roebel = estator.tipo_bobina == "barra_roebel"
    if eh_roebel:
        type(maquina).objects.select_for_update().get(pk=maquina.pk)

    alteracao_copia = dados.pop("copiar_etapa_topo", None)
    if "copiar_etapa_topo" in fields_data:
        etapa = alteracao_copia.get("etapa") if isinstance(alteracao_copia, dict) else None
        ativo = alteracao_copia.get("ativo") if isinstance(alteracao_copia, dict) else None
        if (
            not eh_roebel or posicao != "fundo" or dados or not isinstance(etapa, str)
            or not CAMPOS_COPIA_MATERIAIS_POR_ETAPA.get(etapa) or type(ativo) is not bool
        ):
            return False, {"error": "Selecione uma etapa de materiais da Barra de Fundo."}

        fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        fundo.copiar_topo_campos = {**(fundo.copiar_topo_campos or {}), PREFIXO_COPIA_ETAPA + etapa: ativo}
        fundo.save(update_fields=["copiar_topo_campos"])
        if ativo:
            topo = _obter_ou_criar_bobinagem(maquina, "topo")
            _copiar_materiais_fabricacao(topo, fundo, CAMPOS_COPIA_MATERIAIS_POR_ETAPA[etapa])
        return _resposta_fabricacao(maquina, compactar_opcoes=compactar_opcoes)

    fixacoes_raw = dados.pop("fixacoes_cura_isolacao", None)
    processo_enviado = "processo_impregnacao" in dados
    processo_raw = dados.pop("processo_impregnacao", None)
    outra_pos_iso_enviado = "outra_posicao_isolacao_principal" in dados
    outra_pos_iso_raw = dados.pop("outra_posicao_isolacao_principal", None)

    erros: dict[str, list[str]] = {}
    fixacoes_preparadas = None
    if fixacoes_raw is not None:
        fixacoes_preparadas, erros_fixacoes = validar_fixacoes_cura(fixacoes_raw)
        erros.update(erros_fixacoes)

    from cadastros.services.processo_impregnacao import (
        obter_tipo_fita_exigido,
        resolver_politica_impregnacao,
        validar_compatibilidade_fita_processo,
        validar_processo_para_tensao,
    )

    novo_processo_gravar: str | None = None
    if processo_enviado:
        val_proc, erro_proc = validar_processo_para_tensao(
            processo_raw,
            getattr(maquina, "tensao_v", None),
            permitir_vazio=True,
        )
        if erro_proc:
            erros["processo_impregnacao"] = [erro_proc]
        else:
            novo_processo_gravar = val_proc

    politica_efetiva = resolver_politica_impregnacao(
        getattr(maquina, "tensao_v", None),
        processo_salvo=(novo_processo_gravar if novo_processo_gravar is not None else (estator.processo_impregnacao or "")),
    )
    processo_efetivo = politica_efetiva.get("processo_efetivo") or ""
    tipo_fita_exigido = obter_tipo_fita_exigido(processo_efetivo)
    if not politica_efetiva["usa_resina_impregnacao"]:
        dados.pop("resina_impregnacao", None)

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
        copiados = campos_copiados_fabricacao(instancia) if eh_roebel and alvo == "fundo" else set()
        for nome in dados:
            if nome not in form.fields or nome in copiados:
                continue
            field_form = form.fields[nome]
            try:
                if (
                    isinstance(field_form, forms.ModelChoiceField)
                    and field_form.queryset is not None
                    and issubclass(field_form.queryset.model, Material)
                ):
                    atual_id = getattr(instancia, f"{nome}_id", None)
                    tipo_fita_param = (
                        tipo_fita_exigido
                        if (nome == "isolacao_principal" and tipo_fita_exigido)
                        else None
                    )
                    obj_valido, erro_mat = validar_material_para_campo(
                        dados[nome],
                        nome,
                        atual_id=atual_id,
                        rotulo_campo=str(field_form.label or nome),
                        model_cls=field_form.queryset.model,
                        tipo_fita_isolante=tipo_fita_param,
                        processo=processo_efetivo,
                        familia_construtiva=estator.tipo_bobina or "",
                    )
                    if erro_mat:
                        raise forms.ValidationError(erro_mat)
                    valores[nome] = obj_valido
                else:
                    valores[nome] = field_form.clean(dados[nome])
            except forms.ValidationError as erro:
                erros[nome] = list(erro.messages)
        valores_materiais_por_alvo[alvo] = (instancia, valores)

    # Validação cruzada da isolação principal ao alterar processo de impregnação (posição ativa + outra posição Roebel)
    outra_posicao_update: tuple[MateriaisBobinagemRoebel, Any] | None = None
    if processo_enviado and not erros.get("processo_impregnacao") and tipo_fita_exigido:
        if eh_roebel:
            topo_inst = (
                valores_materiais_por_alvo["topo"][0]
                if "topo" in valores_materiais_por_alvo
                else _obter_ou_criar_bobinagem(maquina, "topo")
            )
            fundo_inst = (
                valores_materiais_por_alvo["fundo"][0]
                if "fundo" in valores_materiais_por_alvo
                else _obter_ou_criar_bobinagem(maquina, "fundo")
            )
            fundo_copia_iso = "isolacao_principal" in campos_copiados_fabricacao(fundo_inst)

            pos_ativa = alvos[0]
            pos_outra = "fundo" if pos_ativa == "topo" else "topo"
            inst_outra = fundo_inst if pos_outra == "fundo" else topo_inst
            rotulo_outra = "Barra de Fundo" if pos_outra == "fundo" else "Barra de Topo"

            # 1) Se a outra posição recebeu correção explícita no modal, valida já
            if outra_pos_iso_enviado:
                obj_outra, erro_outra = validar_material_para_campo(
                    outra_pos_iso_raw,
                    "isolacao_principal",
                    atual_id=inst_outra.isolacao_principal_id,
                    rotulo_campo=f"Isolação principal ({rotulo_outra})",
                    tipo_fita_isolante=tipo_fita_exigido,
                    processo=processo_efetivo,
                    familia_construtiva=estator.tipo_bobina or "",
                )
                if erro_outra:
                    erros["outra_posicao_isolacao_principal"] = [erro_outra]
                else:
                    outra_posicao_update = (inst_outra, obj_outra)

            # 2) Determina a fita efetiva de cada posição após a operação
            iso_topo_efetiva = (
                valores_materiais_por_alvo["topo"][1]["isolacao_principal"]
                if ("topo" in valores_materiais_por_alvo and "isolacao_principal" in valores_materiais_por_alvo["topo"][1])
                else (
                    outra_posicao_update[1]
                    if (outra_posicao_update is not None and pos_outra == "topo")
                    else topo_inst.isolacao_principal
                )
            )
            if fundo_copia_iso:
                iso_fundo_efetiva = iso_topo_efetiva
            else:
                iso_fundo_efetiva = (
                    valores_materiais_por_alvo["fundo"][1]["isolacao_principal"]
                    if ("fundo" in valores_materiais_por_alvo and "isolacao_principal" in valores_materiais_por_alvo["fundo"][1])
                    else (
                        outra_posicao_update[1]
                        if (outra_posicao_update is not None and pos_outra == "fundo")
                        else fundo_inst.isolacao_principal
                    )
                )

            # 3) Valida posição ativa (caso não tenha enviado isolacao_principal e a salva seja incompatível)
            iso_ativa_efetiva = iso_topo_efetiva if pos_ativa == "topo" else iso_fundo_efetiva
            if pos_ativa == "fundo" and fundo_copia_iso:
                if iso_topo_efetiva is not None and "outra_posicao_isolacao_principal" not in erros:
                    ok_t, err_t = validar_compatibilidade_fita_processo(iso_topo_efetiva, processo_efetivo)
                    if not ok_t:
                        erros["outra_posicao_isolacao_principal"] = [
                            f"Barra de Topo (origem da cópia do Fundo): {err_t}"
                        ]
            else:
                if iso_ativa_efetiva is not None and "isolacao_principal" not in erros:
                    ok_a, err_a = validar_compatibilidade_fita_processo(iso_ativa_efetiva, processo_efetivo)
                    if not ok_a:
                        erros["isolacao_principal"] = [err_a]

                # 4) Valida a outra posição (se independente — quando Fundo copia do Topo e estamos no Topo, já copia junto!)
                if not (pos_ativa == "topo" and fundo_copia_iso):
                    iso_outra_efetiva = iso_fundo_efetiva if pos_outra == "fundo" else iso_topo_efetiva
                    if iso_outra_efetiva is not None and "outra_posicao_isolacao_principal" not in erros:
                        ok_o, err_o = validar_compatibilidade_fita_processo(iso_outra_efetiva, processo_efetivo)
                        if not ok_o:
                            erros["outra_posicao_isolacao_principal"] = [f"{rotulo_outra}: {err_o}"]
        else:
            # Multiespiras / Cavalete (posição única)
            inst_unica, vals_unica = valores_materiais_por_alvo[alvos[0]]
            iso_efetiva = (
                vals_unica["isolacao_principal"]
                if "isolacao_principal" in vals_unica
                else inst_unica.isolacao_principal
            )
            if iso_efetiva is not None and "isolacao_principal" not in erros:
                ok_u, err_u = validar_compatibilidade_fita_processo(iso_efetiva, processo_efetivo)
                if not ok_u:
                    erros["isolacao_principal"] = [err_u]

    if erros:
        return False, {"errors": erros, "error": next(iter(erros.values()))[0]}

    if novo_processo_gravar is not None and estator.processo_impregnacao != novo_processo_gravar:
        estator.processo_impregnacao = novo_processo_gravar
        estator.save(update_fields=["processo_impregnacao"])

    for nome, valor in valores_ferramentas.items():
        setattr(ferramentas, nome, valor)
    if valores_ferramentas:
        ferramentas.save()
    if fixacoes_preparadas is not None:
        salvar_fixacoes_cura(ferramentas, fixacoes_preparadas)

    for instancia, valores in valores_materiais_por_alvo.values():
        for nome, valor in valores.items():
            setattr(instancia, nome, valor)
        if eh_roebel and instancia.posicao == "topo" and "condutor" in valores:
            instancia.condutor_topo_id = None
        if eh_roebel and "cadarco_fibra_vidro" in valores:
            instancia.fita_acabamento_id = None
        if valores:
            instancia.save()

    if outra_posicao_update is not None:
        inst_outra_upd, obj_outra_upd = outra_posicao_update
        inst_outra_upd.isolacao_principal = obj_outra_upd
        inst_outra_upd.save(update_fields=["isolacao_principal"])
        if eh_roebel and inst_outra_upd.posicao == "topo":
            fundo_inst_cp = _obter_ou_criar_bobinagem(maquina, "fundo")
            if "isolacao_principal" in campos_copiados_fabricacao(fundo_inst_cp):
                _copiar_materiais_fabricacao(inst_outra_upd, fundo_inst_cp, {"isolacao_principal"})

    if eh_roebel and "topo" in valores_materiais_por_alvo:
        topo, valores_topo = valores_materiais_por_alvo["topo"]
        if valores_topo:
            fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
            _copiar_materiais_fabricacao(topo, fundo, campos_copiados_fabricacao(fundo) & valores_topo.keys())

    return _resposta_fabricacao(maquina, compactar_opcoes=compactar_opcoes)


def _resposta_fabricacao(maquina, *, compactar_opcoes: bool = False):
    from .bobinagem import calcular_bobinagem_dinamico
    from .serializacao import (
        _ContextoSerializacaoMateriais,
        _serializar_aba,
        compactar_opcoes_payload_prontuario,
    )

    cache_ctx = _ContextoSerializacaoMateriais()
    tabs = [
        _serializar_aba(maquina, "fabricacao", cache_ctx=cache_ctx),
        _serializar_aba(maquina, "bobinagem", cache_ctx=cache_ctx),
    ]
    payload = {
        "tab": tabs[0],
        "tabs_atualizadas": tabs,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina),
        "mensagem": "Dados de fabrica\u00e7\u00e3o e ferramentas salvos.",
    }
    if compactar_opcoes:
        payload = compactar_opcoes_payload_prontuario(
            payload,
            catalogo_base=cache_ctx.obter_catalogo_base_por_chave(),
        )
    return True, payload
