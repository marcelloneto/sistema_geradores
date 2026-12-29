"""Regras de aptidão técnica e política de seleção contextual de materiais.

Centraliza no servidor:
- Mapeamento explícito campo técnico -> código estável de aplicação.
- Ativação controlada por lote/contexto (`MATERIAIS_FILTRO_APTIDAO_ATIVO`),
  iniciando desligada para permitir saneamento progressivo e rollback seguro.
- Avaliação de aptidão por variante (`apto`, `inapto`, `pendente`) distinguindo
  processo específico (`vpi`, `manual`, `resin_rich`) de aptidão `geral`.
- Restrição de `tipo_fita_isolante` exclusivamente às aplicações de isolação
  principal de mica (`isolacao_reta`, `isolacao_cabeceiras`).
- Regras de revestimento anti-corona (`ResinaVerniz` como Tinta ou Verniz) e
  exclusão de revestimentos/partes avulsas em `impregnacao_principal`.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db.models import Q, QuerySet

from materiais.models import (
    AptidaoTecnicaMaterial,
    Fita,
    Isolacao,
    Material,
    ResinaVerniz,
    eh_fita_isolante_elegivel,
)

Aplicacao = AptidaoTecnicaMaterial.Aplicacao
ProcessoAplicacao = AptidaoTecnicaMaterial.ProcessoAplicacao
Decisao = AptidaoTecnicaMaterial.Decisao

# Aplicações onde `tipo_fita_isolante` (prepreg / mica_seca) é exigido/governante
APLICACOES_ISOLACAO_PRINCIPAL_MICA: frozenset[str] = frozenset({
    Aplicacao.ISOLACAO_RETA,
    Aplicacao.ISOLACAO_CABECEIRAS,
})

# Aplicações onde VPI e Impregnação manual exigem decisão separada por processo (não herdam "geral")
APLICACOES_PROCESSO_ESTRITO: frozenset[str] = frozenset({
    Aplicacao.IMPREGNACAO_PRINCIPAL,
})

# Aplicações de revestimento anti-corona que aceitam ResinaVerniz em categoria Tinta ou Verniz
APLICACOES_ANTICORONA: frozenset[str] = frozenset({
    Aplicacao.ANTICORONA_CONDUTIVA,
    Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
})

# Categorias químicas de ResinaVerniz explicitamente incompatíveis com impregnação principal
CATEGORIAS_QUIMICAS_EXCLUIDAS_IMPREGNACAO: frozenset[str] = frozenset({
    ResinaVerniz.CategoriaQuimica.TINTA,
    ResinaVerniz.CategoriaQuimica.MASSA,
    ResinaVerniz.CategoriaQuimica.ENDURECEDOR_CATALISADOR,
    ResinaVerniz.CategoriaQuimica.DILUENTE_SOLVENTE,
    ResinaVerniz.CategoriaQuimica.CARGA_ADITIVO,
})

# Mapeamento estável e extensível de campo técnico -> aplicação
APLICACAO_POR_CAMPO_TECNICO: dict[str, str] = {
    "isolacao_principal": Aplicacao.ISOLACAO_RETA,
    "isolacao_principal_cabeceira": Aplicacao.ISOLACAO_CABECEIRAS,
    "resina_impregnacao": Aplicacao.IMPREGNACAO_PRINCIPAL,
    "consolidacao_condutores": Aplicacao.CONSOLIDACAO,
    "fita_condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "verniz_condutivo": Aplicacao.ANTICORONA_CONDUTIVA,
    "massa_condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "fita_semicondutiva": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "verniz_semicondutivo": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "resina_acabamento": Aplicacao.ACABAMENTO,
    "tinta_acabamento": Aplicacao.ACABAMENTO,
    "cadarco_fibra_vidro": Aplicacao.AMARRACAO_CADARCO,
    "fita_acabamento": Aplicacao.AMARRACAO_CADARCO,
    "fita_sacrificio": Aplicacao.SACRIFICIO,
    "isolacao_antiaderente": Aplicacao.ANTIADERENTE,
    "protecao_forma_sem_adesivo": Aplicacao.ANTIADERENTE,
    "isolacao_panqueca": Aplicacao.PANQUECA,
    "isolacao_entre_colunas": Aplicacao.ENTRE_COLUNAS,
    "termorretratil": Aplicacao.TERMORRETRATIL,
}

# Unidades comerciais aceitas diretamente no fechamento de custo de revestimento químico (massa)
UNIDADES_REVESTIMENTO_MASSA: frozenset[str] = frozenset({"kg", "g"})
UNIDADES_REVESTIMENTO_VOLUME: frozenset[str] = frozenset({"l", "lt", "ml"})
UNIDADES_REVESTIMENTO_EMBALAGEM: frozenset[str] = frozenset({"un", "gl", "gal", "lt", "lata", "balde", "cx", "kit", "cj"})


def obter_aplicacao_por_campo(
    nome_campo: str | None,
    *,
    familia_construtiva: str | None = None,
) -> str:
    """Resolve o código estável de aplicação a partir do campo técnico e da família construtiva."""
    campo = (nome_campo or "").strip()
    if not campo:
        return ""
    if campo == "isolacao_condutores":
        if (familia_construtiva or "").strip().lower() == "multiespiras":
            return Aplicacao.ENTRE_ESPIRAS
        return Aplicacao.TRANSPOSICAO
    return APLICACAO_POR_CAMPO_TECNICO.get(campo, "")


def aplicacao_usa_tipo_fita_isolante(aplicacao: str | None, nome_campo: str | None = None) -> bool:
    """Retorna True somente para contextos de isolação principal de mica."""
    app = (aplicacao or "").strip()
    if app:
        return app in APLICACOES_ISOLACAO_PRINCIPAL_MICA
    campo = (nome_campo or "").strip()
    if campo:
        return campo in ("isolacao_principal", "isolacao_principal_cabeceira")
    return False


def filtro_estrito_ativo_para_contexto(
    aplicacao: str | None,
    processo: str | None = "",
    *,
    override: bool | None = None,
) -> bool:
    """
    Determina se o filtro estrito de `AptidaoTecnicaMaterial` está ativado para o lote.
    Por padrão fica DESLIGADO até que a engenharia aprove os lotes e habilite o contexto
    em `settings.MATERIAIS_FILTRO_APTIDAO_ATIVO`.
    """
    if override is not None:
        return bool(override)
    app = (aplicacao or "").strip()
    if not app:
        return False

    cfg = getattr(settings, "MATERIAIS_FILTRO_APTIDAO_ATIVO", None)
    if not cfg:
        return False
    proc = (processo or "").strip() or ProcessoAplicacao.GERAL

    if isinstance(cfg, dict):
        entrada = cfg.get(app)
        if isinstance(entrada, bool):
            return entrada
        if isinstance(entrada, (list, tuple, set, frozenset)):
            return proc in entrada or ProcessoAplicacao.GERAL in entrada
        return False

    if isinstance(cfg, (list, tuple, set, frozenset)):
        if app in cfg:
            return True
        if f"{app}:{proc}" in cfg:
            return True
        if (app, proc) in cfg:
            return True
    return False


def _selecionar_registro_aptidao(
    registros: list[AptidaoTecnicaMaterial],
    aplicacao: str,
    processo: str,
) -> AptidaoTecnicaMaterial | None:
    """
    Escolhe o registro de aptidão mais específico:
    1) Exato `(aplicacao, processo)`.
    2) Fallback `(aplicacao, geral)` somente quando a aplicação não exige decisão separada por processo.
    """
    proc = (processo or "").strip() or ProcessoAplicacao.GERAL
    especifico = None
    geral = None
    for reg in registros:
        if reg.aplicacao != aplicacao:
            continue
        if reg.processo == proc:
            especifico = reg
        elif reg.processo == ProcessoAplicacao.GERAL:
            geral = reg

    if especifico is not None:
        return especifico
    if aplicacao in APLICACOES_PROCESSO_ESTRITO and proc != ProcessoAplicacao.GERAL:
        return None
    return geral


def eh_revestimento_anticorona_puro(material: Material) -> bool:
    """Identifica se um ResinaVerniz é revestimento/massa anti-corona (fora de impregnação principal)."""
    inst = getattr(material, "instancia_especifica", material)
    if not isinstance(inst, ResinaVerniz):
        return False
    if inst.categoria_quimica in CATEGORIAS_QUIMICAS_EXCLUIDAS_IMPREGNACAO:
        return True
    fins = set(inst.finalidades or [])
    if not fins and getattr(inst, "finalidade", None):
        fins.add(inst.finalidade)
    # Se só tem finalidades condutiva/semicondutiva/acabamento/catalise/diluicao sem impregnacao
    if fins and fins.issubset({
        ResinaVerniz.Finalidade.CONDUTIVO,
        ResinaVerniz.Finalidade.SEMICONDUTIVO,
        ResinaVerniz.Finalidade.ACABAMENTO,
        ResinaVerniz.Finalidade.CATALISE,
        ResinaVerniz.Finalidade.DILUICAO,
        ResinaVerniz.Finalidade.ADESIVO,
    }):
        return True
    return False


def avaliar_aptidao_material(
    material: Material | None,
    aplicacao: str | None,
    processo: str | None = "",
    *,
    registros_precarregados: list[AptidaoTecnicaMaterial] | None = None,
) -> dict[str, Any]:
    """
    Avalia a aptidão técnica de uma variante para `(aplicacao, processo)`.
    Retorna dicionário estruturado com:
    - `decisao`: `'apto'` | `'inapto'` | `'pendente'`
    - `situacao_tecnica`: `'confirmado'` | `'provisorio'` | `'indisponivel'`
    - `motivo`: descrição exibível
    - `evidencia`, `revisao_ficha`, `responsavel`, `processo_registro`
    """
    app = (aplicacao or "").strip()
    proc = (processo or "").strip() or ProcessoAplicacao.GERAL
    if material is None or not app:
        return {
            "decisao": Decisao.PENDENTE,
            "situacao_tecnica": "provisorio",
            "motivo": "",
            "evidencia": "",
            "revisao_ficha": "",
            "responsavel": "",
            "processo_registro": "",
        }

    inst = getattr(material, "instancia_especifica", material)

    # Regra estrutural: em impregnação principal, partes avulsas e revestimentos anti-corona/tintas são inaptos
    if app == Aplicacao.IMPREGNACAO_PRINCIPAL and isinstance(inst, ResinaVerniz):
        if inst.sistema_componentes == ResinaVerniz.SistemaComponentes.PARTE_SISTEMA:
            return {
                "decisao": Decisao.INAPTO,
                "situacao_tecnica": "indisponivel",
                "motivo": "Componente individual (parte de sistema) não pode ser selecionado diretamente para impregnação principal.",
                "evidencia": "Restrição estrutural do sistema de aplicação.",
                "revisao_ficha": "",
                "responsavel": "",
                "processo_registro": proc,
            }
        if eh_revestimento_anticorona_puro(inst):
            return {
                "decisao": Decisao.INAPTO,
                "situacao_tecnica": "indisponivel",
                "motivo": "Revestimento anti-corona, tinta ou catalisador não é apto para impregnação da isolação principal.",
                "evidencia": "Separação entre revestimento anti-corona e resina de impregnação principal.",
                "revisao_ficha": "",
                "responsavel": "",
                "processo_registro": proc,
            }

    if registros_precarregados is not None:
        registros = list(registros_precarregados)
    else:
        registros = list(
            AptidaoTecnicaMaterial.objects.filter(
                material_id=inst.pk,
                aplicacao=app,
            )
        )

    reg = _selecionar_registro_aptidao(registros, app, proc)
    rotulo_app = dict(Aplicacao.choices).get(app, app)
    rotulo_proc = dict(ProcessoAplicacao.choices).get(proc, proc)

    if reg is None:
        if app in APLICACOES_PROCESSO_ESTRITO and proc != ProcessoAplicacao.GERAL:
            motivo = f"Sem aprovação técnica registrada para {rotulo_app} no processo {rotulo_proc}."
        else:
            motivo = f"Aptidão técnica pendente de revisão para {rotulo_app}."
        return {
            "decisao": Decisao.PENDENTE,
            "situacao_tecnica": "provisorio",
            "motivo": motivo,
            "evidencia": "",
            "revisao_ficha": "",
            "responsavel": "",
            "processo_registro": "",
        }

    if reg.decisao == Decisao.APTO:
        return {
            "decisao": Decisao.APTO,
            "situacao_tecnica": "confirmado",
            "motivo": reg.evidencia or f"Aprovado para {rotulo_app} ({reg.get_processo_display()}).",
            "evidencia": reg.evidencia or "",
            "revisao_ficha": reg.revisao_ficha or "",
            "responsavel": reg.responsavel or "",
            "processo_registro": reg.processo,
        }

    if reg.decisao == Decisao.INAPTO:
        return {
            "decisao": Decisao.INAPTO,
            "situacao_tecnica": "indisponivel",
            "motivo": reg.evidencia or f"Marcado como inapto para {rotulo_app} ({reg.get_processo_display()}).",
            "evidencia": reg.evidencia or "",
            "revisao_ficha": reg.revisao_ficha or "",
            "responsavel": reg.responsavel or "",
            "processo_registro": reg.processo,
        }

    return {
        "decisao": Decisao.PENDENTE,
        "situacao_tecnica": "provisorio",
        "motivo": reg.evidencia or f"Revisão técnica pendente para {rotulo_app}.",
        "evidencia": reg.evidencia or "",
        "revisao_ficha": reg.revisao_ficha or "",
        "responsavel": reg.responsavel or "",
        "processo_registro": reg.processo,
    }


def ids_materiais_aprovados_contexto(aplicacao: str, processo: str = "") -> set[int]:
    """
    Retorna o conjunto de IDs de `Material` com decisão `APTO` efetiva para `(aplicacao, processo)`.
    Respeita sobreposição de `INAPTO` específico de processo sobre `GERAL` e proíbe herança de
    `GERAL` em aplicações de processo estrito (ex.: `impregnacao_principal`).
    """
    app = (aplicacao or "").strip()
    proc = (processo or "").strip() or ProcessoAplicacao.GERAL
    if not app:
        return set()

    qs = AptidaoTecnicaMaterial.objects.filter(aplicacao=app)
    por_material: dict[int, list[AptidaoTecnicaMaterial]] = {}
    for reg in qs:
        por_material.setdefault(reg.material_id, []).append(reg)

    aprovados: set[int] = set()
    for mat_id, regs in por_material.items():
        escolhido = _selecionar_registro_aptidao(regs, app, proc)
        if escolhido is not None and escolhido.decisao == Decisao.APTO:
            aprovados.add(mat_id)
    return aprovados


def filtrar_queryset_por_aptidao(
    qs: QuerySet,
    aplicacao: str | None,
    processo: str = "",
    *,
    incluir_atual_id: int | None = None,
    filtro_estrito: bool | None = None,
) -> tuple[QuerySet, dict[str, Any]]:
    """
    Aplica a política de aptidão técnica ao QuerySet elegível de seleção.
    Retorna `(qs_filtrado, info_politica)`.
    """
    app = (aplicacao or "").strip()
    proc = (processo or "").strip() or ProcessoAplicacao.GERAL
    ativo = filtro_estrito_ativo_para_contexto(app, proc, override=filtro_estrito)

    # Em impregnação principal, mesmo antes do filtro estrito, exclui revestimentos anti-corona/tintas/catalisadores
    if app == Aplicacao.IMPREGNACAO_PRINCIPAL and qs.model is ResinaVerniz:
        filtro_cat = ~Q(categoria_quimica__in=CATEGORIAS_QUIMICAS_EXCLUIDAS_IMPREGNACAO)
        if incluir_atual_id:
            qs = qs.filter(filtro_cat | Q(pk=incluir_atual_id))
        else:
            qs = qs.filter(filtro_cat)

    if not app or not ativo:
        motivo = ""
        if app:
            rotulo_app = dict(Aplicacao.choices).get(app, app)
            motivo = f"Filtro estrito de aptidão em modo de transição para {rotulo_app}."
        return qs, {
            "aplicacao": app,
            "processo": proc,
            "filtro_estrito_ativo": False,
            "modo_transicao": True,
            "sem_candidatos_aprovados": False,
            "motivo_contexto": motivo,
        }

    aprovados = ids_materiais_aprovados_contexto(app, proc)
    # Remove explicitamente revestimentos anti-corona que eventualmente tenham sido filtrados
    qs_aprovados = qs.filter(pk__in=aprovados)
    qtd_aprovados = qs_aprovados.count()

    if qtd_aprovados == 0:
        rotulo_app = dict(Aplicacao.choices).get(app, app)
        rotulo_proc = dict(ProcessoAplicacao.choices).get(proc, proc)
        motivo = (
            f"Nenhum material aprovado cadastrado para {rotulo_app}"
            + (f" no processo {rotulo_proc}" if proc != ProcessoAplicacao.GERAL else "")
            + ". Revise e aprove candidatos antes de fechar a especificação."
        )
        qs_vazio = qs.filter(pk=incluir_atual_id) if incluir_atual_id else qs.none()
        return qs_vazio, {
            "aplicacao": app,
            "processo": proc,
            "filtro_estrito_ativo": True,
            "modo_transicao": False,
            "sem_candidatos_aprovados": True,
            "motivo_contexto": motivo,
        }

    if incluir_atual_id:
        qs_final = qs.filter(Q(pk__in=aprovados) | Q(pk=incluir_atual_id))
    else:
        qs_final = qs_aprovados

    return qs_final, {
        "aplicacao": app,
        "processo": proc,
        "filtro_estrito_ativo": True,
        "modo_transicao": False,
        "sem_candidatos_aprovados": False,
        "motivo_contexto": "",
    }


def verificar_parametros_consumo_revestimento(
    material: Material | None,
    *,
    unidade_preco_simbolo: str = "",
) -> dict[str, Any]:
    """
    Verifica se um produto `ResinaVerniz` usado em revestimento anti-corona (Tinta ou Verniz)
    possui unidade e parâmetros suficientes para fechar o quantitativo de compra e o custo.
    """
    if material is None:
        return {"valido_para_compra": False, "motivo": "Material não selecionado."}

    inst = getattr(material, "instancia_especifica", material)
    if not isinstance(inst, ResinaVerniz):
        return {"valido_para_compra": True, "motivo": ""}

    un_simbolo = (unidade_preco_simbolo or "").strip()
    if not un_simbolo:
        un_obj = getattr(inst, "unidade_preco", None)
        un_simbolo = (getattr(un_obj, "simbolo", "") or "").strip() if un_obj else ""
    un_lower = un_simbolo.lower()

    densidade = getattr(inst, "densidade_kg_m3", None)
    emb_kg = getattr(inst, "quantidade_embalagem", None)
    rend_m = getattr(inst, "rendimento_kg_m", None)
    rend_m2 = getattr(inst, "rendimento_kg_m2", None)
    tem_densidade = densidade is not None and Decimal(str(densidade)) > 0
    tem_emb = emb_kg is not None and Decimal(str(emb_kg)) > 0
    tem_rend = (rend_m is not None and Decimal(str(rend_m)) > 0) or (
        rend_m2 is not None and Decimal(str(rend_m2)) > 0
    )

    if not un_lower:
        return {
            "valido_para_compra": False,
            "motivo": (
                f"O revestimento '{inst.nome}' está sem unidade comercial cadastrada "
                "para fechar o quantitativo de compra e o custo."
            ),
        }

    if un_lower in UNIDADES_REVESTIMENTO_MASSA:
        return {"valido_para_compra": True, "motivo": "", "tem_rendimento": tem_rend}

    if un_lower in UNIDADES_REVESTIMENTO_VOLUME:
        if tem_densidade:
            return {"valido_para_compra": True, "motivo": "", "tem_rendimento": tem_rend}
        return {
            "valido_para_compra": False,
            "motivo": (
                f"O revestimento '{inst.nome}' é cotado por volume ({un_simbolo}) sem densidade "
                "(kg/m³) cadastrada para converter consumo em massa para compra/custo."
            ),
        }

    if un_lower in UNIDADES_REVESTIMENTO_EMBALAGEM:
        if tem_emb:
            return {"valido_para_compra": True, "motivo": "", "tem_rendimento": tem_rend}
        return {
            "valido_para_compra": False,
            "motivo": (
                f"O revestimento '{inst.nome}' é cotado por embalagem ({un_simbolo}) sem peso "
                "por embalagem (kg) cadastrado para fechar o custo."
            ),
        }

    return {
        "valido_para_compra": False,
        "motivo": (
            f"Unidade comercial '{un_simbolo}' do revestimento '{inst.nome}' sem conversão "
            "validada para massa (kg)."
        ),
    }


def resolver_politica_selecao_contextual(
    *,
    nome_campo: str = "",
    aplicacao: str = "",
    familia_construtiva: str = "",
    tensao_v: Any = None,
    processo_impregnacao: str | None = "",
    classe_termica: str = "",
    posicao: str = "",
    filtro_estrito: bool | None = None,
) -> dict[str, Any]:
    """
    Política única no servidor para determinar aplicabilidade, processo efetivo,
    exigência de `tipo_fita_isolante` e estado do filtro contextual de aptidão.
    """
    from cadastros.services.processo_impregnacao import (
        obter_tipo_fita_exigido,
        resolver_politica_impregnacao,
    )

    fam = (familia_construtiva or "").strip().lower()
    app = (aplicacao or "").strip() or obter_aplicacao_por_campo(nome_campo, familia_construtiva=fam)
    politica_imp = resolver_politica_impregnacao(tensao_v, processo_salvo=processo_impregnacao)
    processo_efetivo = politica_imp.get("processo_efetivo") or ""

    # Aplicabilidade baseada nas regras existentes verificadas
    aplicabilidade = "opcional"
    motivo_aplicabilidade = ""

    if app in (Aplicacao.TRANSPOSICAO, Aplicacao.ENTRE_COLUNAS) and fam == "multiespiras":
        aplicabilidade = "inaplicavel"
        motivo_aplicabilidade = "Aplicável apenas a barras Roebel."
    elif app in (Aplicacao.PANQUECA, Aplicacao.ENTRE_ESPIRAS) and fam == "barra_roebel":
        aplicabilidade = "inaplicavel"
        motivo_aplicabilidade = "Aplicável apenas a bobinas Multiespiras / Cavalete."
    elif app == Aplicacao.IMPREGNACAO_PRINCIPAL:
        if processo_efetivo == ProcessoAplicacao.RESIN_RICH:
            aplicabilidade = "inaplicavel"
            motivo_aplicabilidade = "Inaplicável ao processo Resin Rich (resina já incorporada na fita prepreg)."
        elif processo_efetivo in (ProcessoAplicacao.VPI, ProcessoAplicacao.MANUAL):
            aplicabilidade = "obrigatorio"
            motivo_aplicabilidade = f"Resina de impregnação requerida pelo processo {politica_imp.get('processo_efetivo_label')}."
        else:
            aplicabilidade = "opcional"
            motivo_aplicabilidade = politica_imp.get("pendencia") or ""
    elif app == Aplicacao.ISOLACAO_RETA:
        aplicabilidade = "obrigatorio"

    usa_tipo_fita = aplicacao_usa_tipo_fita_isolante(app, nome_campo=nome_campo)
    tipo_fita_exigido = obter_tipo_fita_exigido(processo_efetivo) if usa_tipo_fita else ""

    proc_consulta = (
        processo_efetivo
        if processo_efetivo
        else ProcessoAplicacao.GERAL
    )
    estrito = filtro_estrito_ativo_para_contexto(app, proc_consulta, override=filtro_estrito)

    return {
        "campo": nome_campo,
        "aplicacao": app,
        "familia_construtiva": fam,
        "posicao": posicao,
        "classe_termica": (classe_termica or "").strip(),
        "aplicabilidade": aplicabilidade,
        "motivo_aplicabilidade": motivo_aplicabilidade,
        "politica_impregnacao": politica_imp,
        "processo_efetivo": processo_efetivo,
        "usa_tipo_fita_isolante": usa_tipo_fita,
        "tipo_fita_exigido": tipo_fita_exigido,
        "filtro_estrito_ativo": estrito,
        "modo_transicao": not estrito,
    }


def verificar_legado_tipo_fita_indevido(material: Material | None) -> str | None:
    """
    Retorna aviso explicativo se uma fita fora da isolação principal de mica
    ainda possuir um valor legado preenchido em `tipo_fita_isolante`.
    """
    if material is None:
        return None
    inst = getattr(material, "instancia_especifica", material)
    if not isinstance(inst, (Isolacao, Fita)):
        return None
    valor = (getattr(inst, "tipo_fita_isolante", "") or "").strip()
    if valor and not eh_fita_isolante_elegivel(inst):
        return (
            f"O campo 'tipo_fita_isolante' ({valor}) está preenchido em um material fora da "
            "isolação principal de mica; o valor é ignorado nos seletores/cálculos e deve ser limpo."
        )
    return None
