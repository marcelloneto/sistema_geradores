"""
Serviço compartilhado de classificação e filtragem por finalidade para
materiais técnicos de Isolação e Fita.

Fonte única da verdade consumida por Orçamento, Cálculos, Máquinas e Cadastros.
"""

from __future__ import annotations

from typing import Iterable


FINALIDADES_ISOLACAO_CONHECIDAS: frozenset[str] = frozenset({
    "principal",
    "panqueca",
    "entre_espiras",
    "condutores",
    "ranhura",
    "entre_fases",
    "cabeceira",
    "blindagem",
    "desmolde",
    "estrutural",
    "entre_colunas",
})

FINALIDADES_FITA_CONHECIDAS: frozenset[str] = frozenset({
    "prepreg",
    "vpi",
    "cabeceira",
    "espiras",
    "condutiva",
    "semicondutiva",
    "sacrificio",
    "acabamento",
    "cadarco",
    "antiaderente",
})

# Mapeamento canônico por campo técnico (Isolacao e Fita)
FINALIDADES_ISOLACAO_PANQUECA_E_COLUNAS = frozenset({"panqueca", "entre_colunas"})

MAPA_FINALIDADES_CAMPO_TECNICO: dict[str, dict] = {
    "isolacao_principal": {
        "modelo": "Isolacao",
        "rotulo": "Isolação Principal",
        "finalidades": frozenset({"principal"}),
    },
    "isolacao_panqueca": {
        "modelo": "Isolacao",
        "rotulo": "Isolação da Panqueca (etapa preliminar)",
        "finalidades": FINALIDADES_ISOLACAO_PANQUECA_E_COLUNAS,
    },
    "isolacao_entre_colunas": {
        "modelo": "Isolacao",
        "rotulo": "Isolação entre colunas",
        "finalidades": FINALIDADES_ISOLACAO_PANQUECA_E_COLUNAS,
    },
    "isolacao_condutores": {
        "modelo": "Isolacao",
        "rotulo": "Isolação de Condutores (Transposição)",
        "finalidades": frozenset({"condutores", "entre_espiras"}),
    },
    "isolacao_antiaderente": {
        "modelo": "Isolacao",
        "rotulo": "Armalon adesivado",
        "finalidades": frozenset({"desmolde"}),
    },
    "protecao_forma_sem_adesivo": {
        "modelo": "Isolacao",
        "rotulo": "Armalon sem adesivo (protecao de forma)",
        "finalidades": frozenset({"desmolde"}),
    },
    "fita_condutiva": {
        "modelo": "Fita",
        "rotulo": "Fita Condutiva",
        "finalidades": frozenset({"condutiva"}),
    },
    "fita_semicondutiva": {
        "modelo": "Fita",
        "rotulo": "Fita Semicondutiva",
        "finalidades": frozenset({"semicondutiva"}),
    },
    "fita_sacrificio": {
        "modelo": "Fita",
        "rotulo": "Fita de Sacrifício",
        "finalidades": frozenset({"sacrificio"}),
    },
    "fita_acabamento": {
        "modelo": "Fita",
        "rotulo": "Fita de Acabamento",
        "finalidades": frozenset({"acabamento"}),
    },
    "cadarco_fibra_vidro": {
        "modelo": "Fita",
        "rotulo": "Cadarço / Fita Fibra de Vidro",
        "finalidades": frozenset({"cadarco", "acabamento"}),
    },
}

FINALIDADES_POR_LISTA_ISOLACAO: dict[str, frozenset[str]] = {
    "mat_isolacao_principal": MAPA_FINALIDADES_CAMPO_TECNICO["isolacao_principal"]["finalidades"],
    "mat_isolacao_panqueca": MAPA_FINALIDADES_CAMPO_TECNICO["isolacao_panqueca"]["finalidades"],
    "mat_isolacao_condutores": MAPA_FINALIDADES_CAMPO_TECNICO["isolacao_condutores"]["finalidades"],
    "mat_isolacao_entre_colunas": MAPA_FINALIDADES_CAMPO_TECNICO["isolacao_entre_colunas"]["finalidades"],
    "mat_iso_antiaderente": MAPA_FINALIDADES_CAMPO_TECNICO["isolacao_antiaderente"]["finalidades"],
    "mat_protecao_forma_sem_adesivo": MAPA_FINALIDADES_CAMPO_TECNICO["protecao_forma_sem_adesivo"]["finalidades"],
}

FINALIDADES_POR_LISTA_FITA: dict[str, frozenset[str]] = {
    "mat_fita_condutiva": MAPA_FINALIDADES_CAMPO_TECNICO["fita_condutiva"]["finalidades"],
    "mat_fita_semicondutiva": MAPA_FINALIDADES_CAMPO_TECNICO["fita_semicondutiva"]["finalidades"],
    "mat_fita_sacrificio": MAPA_FINALIDADES_CAMPO_TECNICO["fita_sacrificio"]["finalidades"],
    "mat_fita_acabamento": MAPA_FINALIDADES_CAMPO_TECNICO["fita_acabamento"]["finalidades"],
    "mat_cadarco": MAPA_FINALIDADES_CAMPO_TECNICO["cadarco_fibra_vidro"]["finalidades"],
}


def _identificar_familia_material(material) -> str | None:
    if material is None:
        return None
    cls_name = type(material).__name__
    if cls_name == "Isolacao":
        return "Isolacao"
    if cls_name == "Fita":
        return "Fita"
    # Suporte a objetos/mocks leves em testes que possuam atributo legado específico
    if hasattr(material, "aplicacao") and not hasattr(material, "finalidade"):
        return "Isolacao"
    if hasattr(material, "finalidade") and not hasattr(material, "aplicacao"):
        return "Fita"
    return None


def obter_finalidades_efetivas(material) -> set[str]:
    """
    Extrai os códigos de finalidade efetivos de uma instância de Isolacao ou Fita
    sem realizar consultas ao banco de dados:
    1. Se `finalidades` for uma lista não vazia, usa somente os códigos reconhecidos nela.
    2. Somente quando `finalidades` estiver vazia ou ausente, usa o campo singular legado
       (`aplicacao` para Isolacao; `finalidade` para Fita) se for um código reconhecido.
    3. Nunca consulta categoria física, substrato, nome ou código do material.
    """
    if material is None:
        return set()

    familia = _identificar_familia_material(material)
    if familia == "Isolacao":
        conhecidas = FINALIDADES_ISOLACAO_CONHECIDAS
        campo_legado = "aplicacao"
    elif familia == "Fita":
        conhecidas = FINALIDADES_FITA_CONHECIDAS
        campo_legado = "finalidade"
    else:
        return set()

    raw_fin = getattr(material, "finalidades", None)
    if isinstance(raw_fin, list) and len(raw_fin) > 0:
        return {
            item.strip()
            for item in raw_fin
            if isinstance(item, str) and item.strip() in conhecidas
        }

    # Se `finalidades` veio malformado (não-list e não-None), não assume finalidade
    if raw_fin is not None and not isinstance(raw_fin, list):
        return set()

    raw_legado = getattr(material, campo_legado, None)
    if isinstance(raw_legado, str):
        cod = raw_legado.strip()
        if cod in conhecidas:
            return {cod}

    return set()


def material_compativel_com_finalidades(
    material,
    finalidades_aceitas: Iterable[str],
    modelo_esperado: str | None = None,
) -> bool:
    if material is None:
        return False
    aceitas = frozenset(finalidades_aceitas)
    if not aceitas:
        return False
    if modelo_esperado is not None:
        familia = _identificar_familia_material(material)
        if familia != modelo_esperado:
            return False
    return bool(obter_finalidades_efetivas(material) & aceitas)


def obter_spec_campo_tecnico(nome_campo: str, posicao: str | None = None) -> dict | None:
    """
    Retorna a especificação de finalidade para um campo técnico.

    Quando `posicao` é informada (contexto por tipo de bobina no prontuário):
    - `isolacao_condutores` em Multiespiras (`posicao == "unica"`): aceita apenas `entre_espiras`.
    - `isolacao_condutores` em Roebel (`posicao != "unica"`): aceita apenas `condutores` (transposição).
    Sem `posicao`, preserva o mapeamento genérico de `MAPA_FINALIDADES_CAMPO_TECNICO`.
    """
    spec = MAPA_FINALIDADES_CAMPO_TECNICO.get(nome_campo)
    if not spec:
        return None
    if nome_campo == "isolacao_condutores" and posicao:
        if posicao == "unica":
            return {
                "modelo": spec["modelo"],
                "rotulo": "Isolação entre espiras",
                "finalidades": frozenset({"entre_espiras"}),
            }
        return {
            "modelo": spec["modelo"],
            "rotulo": "Isolação da transposição",
            "finalidades": frozenset({"condutores"}),
        }
    return spec


def material_compativel_com_campo(material, nome_campo: str, posicao: str | None = None) -> bool:
    spec = obter_spec_campo_tecnico(nome_campo, posicao=posicao)
    if not spec:
        return True
    compativel = material_compativel_com_finalidades(
        material,
        spec["finalidades"],
        modelo_esperado=spec["modelo"],
    )
    if not compativel:
        return False
    if nome_campo == "protecao_forma_sem_adesivo":
        # Cadastros antigos sem classificacao de adesivo seguem selecionaveis;
        # quando a flag existe, o campo sem adesivo exige False.
        adesivado = getattr(material, "adesivado", None)
        return adesivado is not True
    return True


def filtrar_materiais_por_finalidade(
    materiais: Iterable,
    finalidades_aceitas: Iterable[str],
    modelo_esperado: str | None = None,
) -> list:
    aceitas = frozenset(finalidades_aceitas)
    if not aceitas:
        return []
    filtrados = []
    vistos: set = set()
    for mat in materiais:
        mat_id = getattr(mat, "id", None)
        if mat_id is not None and mat_id in vistos:
            continue
        if material_compativel_com_finalidades(mat, aceitas, modelo_esperado=modelo_esperado):
            if mat_id is not None:
                vistos.add(mat_id)
            filtrados.append(mat)
    return filtrados


def filtrar_materiais_por_campo(
    materiais: Iterable,
    nome_campo: str,
    posicao: str | None = None,
) -> list:
    spec = obter_spec_campo_tecnico(nome_campo, posicao=posicao)
    if not spec:
        return list(materiais)
    filtrados = []
    vistos: set = set()
    for material in materiais:
        mat_id = getattr(material, "id", None)
        if mat_id is not None and mat_id in vistos:
            continue
        if material_compativel_com_campo(material, nome_campo, posicao=posicao):
            if mat_id is not None:
                vistos.add(mat_id)
            filtrados.append(material)
    return filtrados


def ids_compativeis_para_campo(queryset, nome_campo: str, posicao: str | None = None) -> list[int]:
    """Materializa o queryset uma única vez em Python e devolve os IDs compatíveis."""
    return [m.id for m in filtrar_materiais_por_campo(queryset, nome_campo, posicao=posicao)]


def descrever_incompatibilidade(material, nome_campo: str, posicao: str | None = None) -> str:
    spec = obter_spec_campo_tecnico(nome_campo, posicao=posicao)
    rotulo = spec["rotulo"] if spec else nome_campo
    aceitas_fmt = ", ".join(sorted(spec["finalidades"])) if spec else ""
    codigo = getattr(material, "codigo_material", "") or ""
    nome = getattr(material, "nome", str(material))
    ident = f"{codigo} — {nome}" if codigo else nome
    if aceitas_fmt:
        return (
            f"{rotulo}: o material '{ident}' não possui finalidade compatível "
            f"({aceitas_fmt}) e precisa ser substituído ou removido."
        )
    return f"{rotulo}: o material '{ident}' é incompatível com este campo."
