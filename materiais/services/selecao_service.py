"""Serviço centralizado de seleção de materiais por tipo concreto, categoria física, busca e medidas.

Substitui a restrição por finalidade nos fluxos de seleção de engenharia, mantendo
validação estrita de tipo concreto, status ativo (preservando vínculo inativo atual)
e requisitos técnicos verificáveis independentes de finalidade (ex.: sem adesivo).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Iterable
import unicodedata

from django.db.models import Q, QuerySet

from materiais.models import (
    AptidaoTecnicaMaterial,
    BarraChata,
    Calco,
    Cantoneira,
    Chapa,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Fixador,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
    TipoFitaIsolante,
    TransmissaoMovimentacao,
    TuboPerfil,
    eh_fita_isolante_elegivel,
    rotulo_tipo_fita_isolante,
)
from materiais.services.aptidoes_tecnicas import (
    aplicacao_usa_tipo_fita_isolante,
    avaliar_aptidao_material,
    eh_revestimento_anticorona_puro,
    filtrar_queryset_por_aptidao,
    filtro_estrito_ativo_para_contexto,
    obter_aplicacao_por_campo,
)
from materiais.services.catalogo_service import RELACOES_SELECT_RELATED

_REGEX_DECIMAL_POSITIVO = re.compile(r"^\s*\d+(?:[.,]\d+)?\s*$")
_OPERADORES_VALIDOS = frozenset({"igual", "min", "max"})

PAGE_SIZE_PADRAO = 25
PAGE_SIZE_MAX = 50


@dataclass(frozen=True)
class MedidaFiltroSpec:
    campo: str
    rotulo: str
    unidade: str
    casas_decimais: int
    categorias_restritas: tuple[str, ...] = ()
    formas_restritas: tuple[str, ...] = ()


@dataclass(frozen=True)
class ContextoSelecaoSpec:
    codigo: str
    rotulo: str
    modelo: type[Material]
    sem_adesivo_obrigatorio: bool = False
    excluir_parte_sistema: bool = False
    suporta_busca_medidas: bool = False
    suporta_filtro_adesivo: bool = False
    medidas: tuple[MedidaFiltroSpec, ...] = ()


_MEDIDAS_ISOLACAO: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("espessura_mm", "Espessura", "mm", 3),
    MedidaFiltroSpec("largura_mm", "Largura", "mm", 2),
    MedidaFiltroSpec("comprimento_rolo_m", "Comprimento do rolo / chapa", "m", 2),
    MedidaFiltroSpec(
        "metros_por_kg",
        "Metros por kg",
        "m/kg",
        4,
        categorias_restritas=("isolacao:papel_filme",),
    ),
)

_MEDIDAS_FITA: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("espessura_mm", "Espessura", "mm", 3),
    MedidaFiltroSpec("largura_mm", "Largura", "mm", 2),
    MedidaFiltroSpec("comprimento_rolo_m", "Comprimento do rolo", "m", 2),
)

_MEDIDAS_CONDUTOR: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("largura_mm", "Largura cobre nu", "mm", 3, formas_restritas=("retangular",)),
    MedidaFiltroSpec("altura_mm", "Altura cobre nu", "mm", 3, formas_restritas=("retangular",)),
    MedidaFiltroSpec("largura_isolacao_mm", "Largura com isolação", "mm", 3, formas_restritas=("retangular",)),
    MedidaFiltroSpec("altura_isolacao_mm", "Altura com isolação", "mm", 3, formas_restritas=("retangular",)),
    MedidaFiltroSpec("lado_mm", "Lado cobre nu", "mm", 3, formas_restritas=("quadrado",)),
    MedidaFiltroSpec("lado_isolacao_mm", "Lado com isolação", "mm", 3, formas_restritas=("quadrado",)),
    MedidaFiltroSpec("diametro_mm", "Diâmetro cobre nu", "mm", 3, formas_restritas=("redondo",)),
    MedidaFiltroSpec("diametro_isolacao_mm", "Diâmetro com isolação", "mm", 3, formas_restritas=("redondo",)),
)

_MEDIDAS_TERMORRETRATIL: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("diametro_fornecido_mm", "Ø interno expandido", "mm", 2),
    MedidaFiltroSpec("diametro_contraido_mm", "Ø após contração", "mm", 2),
    MedidaFiltroSpec("comprimento_rolo_m", "Comprimento do rolo", "m", 2),
)

_MEDIDAS_CALCO: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("espessura_mm", "Espessura", "mm", 2),
    MedidaFiltroSpec("largura_mm", "Largura", "mm", 2),
)

_MEDIDAS_CUNHA: tuple[MedidaFiltroSpec, ...] = (
    MedidaFiltroSpec("espessura_mm", "Espessura", "mm", 2),
    MedidaFiltroSpec("largura_mm", "Largura", "mm", 2),
)

CONTEXTOS_SELECAO: dict[str, ContextoSelecaoSpec] = {
    "condutor": ContextoSelecaoSpec(
        codigo="condutor",
        rotulo="Condutores",
        modelo=Condutor,
        suporta_busca_medidas=True,
        medidas=_MEDIDAS_CONDUTOR,
    ),
    "isolacao": ContextoSelecaoSpec(
        codigo="isolacao",
        rotulo="Isolações e Mantas",
        modelo=Isolacao,
        suporta_busca_medidas=True,
        suporta_filtro_adesivo=True,
        medidas=_MEDIDAS_ISOLACAO,
    ),
    "isolacao_sem_adesivo": ContextoSelecaoSpec(
        codigo="isolacao_sem_adesivo",
        rotulo="Isolações sem Adesivo",
        modelo=Isolacao,
        sem_adesivo_obrigatorio=True,
        suporta_busca_medidas=True,
        suporta_filtro_adesivo=False,
        medidas=_MEDIDAS_ISOLACAO,
    ),
    "fita": ContextoSelecaoSpec(
        codigo="fita",
        rotulo="Fitas e Cadarços",
        modelo=Fita,
        suporta_busca_medidas=True,
        suporta_filtro_adesivo=True,
        medidas=_MEDIDAS_FITA,
    ),
    "termorretratil": ContextoSelecaoSpec(
        codigo="termorretratil",
        rotulo="Termorretráteis",
        modelo=Termorretratil,
        suporta_busca_medidas=True,
        medidas=_MEDIDAS_TERMORRETRATIL,
    ),
    "resina_verniz": ContextoSelecaoSpec(
        codigo="resina_verniz",
        rotulo="Resinas, Vernizes, Tintas e Massas",
        modelo=ResinaVerniz,
        excluir_parte_sistema=True,
        suporta_busca_medidas=False,
    ),
    "resina_componente": ContextoSelecaoSpec(
        codigo="resina_componente",
        rotulo="Componentes de Mistura (Resinas / Catalisadores)",
        modelo=ResinaVerniz,
        excluir_parte_sistema=False,
        suporta_busca_medidas=False,
    ),
    "solda": ContextoSelecaoSpec(
        codigo="solda",
        rotulo="Materiais de Solda / Brasagem",
        modelo=MaterialSolda,
        suporta_busca_medidas=False,
    ),
    "cordao_pavio": ContextoSelecaoSpec(
        codigo="cordao_pavio",
        rotulo="Cordões, Pavios e Aros",
        modelo=CordaoPavio,
        suporta_busca_medidas=False,
    ),
    "calco": ContextoSelecaoSpec(
        codigo="calco",
        rotulo="Calços",
        modelo=Calco,
        suporta_busca_medidas=True,
        medidas=_MEDIDAS_CALCO,
    ),
    "cunha": ContextoSelecaoSpec(
        codigo="cunha",
        rotulo="Cunhas",
        modelo=Cunha,
        suporta_busca_medidas=True,
        medidas=_MEDIDAS_CUNHA,
    ),
    "sensor": ContextoSelecaoSpec(
        codigo="sensor",
        rotulo="Sensores de Temperatura",
        modelo=SensorTemperatura,
        suporta_busca_medidas=False,
    ),
    "auxiliar": ContextoSelecaoSpec(
        codigo="auxiliar",
        rotulo="Materiais Auxiliares / Conexões",
        modelo=MaterialAuxiliar,
        suporta_busca_medidas=False,
    ),
    "catalogo_geral": ContextoSelecaoSpec(
        codigo="catalogo_geral",
        rotulo="Catálogo Geral de Materiais",
        modelo=Material,
        suporta_busca_medidas=False,
    ),
}

# Mapeamento dos campos técnicos de Prontuário / Orçamento / Cálculos -> contexto enumerado
CONTEXTO_POR_CAMPO_TECNICO: dict[str, str] = {
    "condutor": "condutor",
    "condutor_fundo": "condutor",
    "condutor_topo": "condutor",
    "fundo_condutor": "condutor",
    "topo_condutor": "condutor",
    "isolacao_principal": "isolacao",
    "isolacao_principal_cabeceira": "isolacao",
    "isolacao_panqueca": "isolacao",
    "isolacao_condutores": "isolacao",
    "isolacao_entre_colunas": "isolacao",
    "isolacao_antiaderente": "isolacao",
    "protecao_forma_sem_adesivo": "isolacao_sem_adesivo",
    "fita_condutiva": "fita",
    "fita_semicondutiva": "fita",
    "fita_sacrificio": "fita",
    "cadarco_fibra_vidro": "fita",
    "fita_acabamento": "fita",
    "termorretratil": "termorretratil",
    "consolidacao_condutores": "resina_verniz",
    "resina_impregnacao": "resina_verniz",
    "resina_acabamento": "resina_verniz",
    "tinta_acabamento": "resina_verniz",
    "verniz_condutivo": "resina_verniz",
    "verniz_semicondutivo": "resina_verniz",
    "massa_enchimento": "resina_verniz",
    "massa_condutiva": "resina_verniz",
    "material_solda": "solda",
    "lamina_solda": "solda",
    "pavio_central": "cordao_pavio",
    "aros_amarracao": "cordao_pavio",
    "calcos_radiais": "calco",
    "calcos_tangenciais": "calco",
    "cunhagem": "cunha",
    "sensor": "sensor",
    "conexoes": "auxiliar",
    "barramentos_ligacao": "auxiliar",
}

CONTEXTO_POR_MODELO: dict[type[Material], str] = {
    Condutor: "condutor",
    Isolacao: "isolacao",
    Fita: "fita",
    Termorretratil: "termorretratil",
    ResinaVerniz: "resina_verniz",
    MaterialSolda: "solda",
    CordaoPavio: "cordao_pavio",
    Calco: "calco",
    Cunha: "cunha",
    SensorTemperatura: "sensor",
    MaterialAuxiliar: "auxiliar",
}


class ErroConsultaSelecao(ValueError):
    """Erro de validação na consulta GET de seleção de materiais."""

    def __init__(self, mensagem: str, erros_campos: dict[str, str] | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.erros_campos = erros_campos or {}


def obter_contexto_por_campo(nome_campo: str, model_cls: type[Material] | None = None) -> str | None:
    if nome_campo in CONTEXTO_POR_CAMPO_TECNICO:
        return CONTEXTO_POR_CAMPO_TECNICO[nome_campo]
    if model_cls is not None and model_cls in CONTEXTO_POR_MODELO:
        return CONTEXTO_POR_MODELO[model_cls]
    return None


def obter_spec_contexto(contexto: str) -> ContextoSelecaoSpec | None:
    return CONTEXTOS_SELECAO.get((contexto or "").strip())


# ==============================================================================
# NORMALIZAÇÃO DE BUSCA EQUIVALENTE ENTRE PYTHON E TYPESCRIPT
# ==============================================================================
def _remover_acentos(texto: str) -> str:
    nfd = unicodedata.normalize("NFD", texto)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def normalizar_texto_busca_material(texto: str) -> str:
    """Normaliza acentos, caixa, vírgula decimal entre dígitos e separadores x/× entre medidas."""
    if not texto:
        return ""
    s = _remover_acentos(str(texto)).lower()
    # Vírgula decimal entre dígitos -> ponto
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)
    # Separador x ou × entre medidas -> espaços separados
    s = re.sub(r"(\d)\s*[x×]\s*(\d)", r"\1 x \2", s)
    s = s.replace("×", " x ")
    # Normaliza múltiplos espaços
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _normalizar_numero_token(tok: str) -> str:
    """Remove zeros decimais supérfluos de tokens numéricos (ex.: 0.120 -> 0.12, 25.00 -> 25)."""
    if re.fullmatch(r"\d+\.\d+", tok):
        limpo = tok.rstrip("0").rstrip(".")
        return limpo or "0"
    return tok


def tokenizar_busca_material(consulta: str) -> list[str]:
    """Divide consulta em tokens normalizados (todos obrigatórios, em qualquer ordem)."""
    norm = normalizar_texto_busca_material(consulta)
    if not norm:
        return []
    brutos = norm.split(" ")
    tokens: list[str] = []
    for idx, tok in enumerate(brutos):
        if not tok:
            continue
        # Ignora separador isolado 'x' entre números (ex.: "0.12 x 25" -> ["0.12", "25"])
        if tok == "x":
            ant_num = idx > 0 and bool(re.search(r"\d$", brutos[idx - 1]))
            prox_num = idx + 1 < len(brutos) and bool(re.match(r"^\d", brutos[idx + 1]))
            if ant_num and prox_num:
                continue
        tokens.append(_normalizar_numero_token(tok))
    return tokens


def _fmt_decimal_canonico(valor: Any) -> str | None:
    if valor is None or valor == "":
        return None
    try:
        dec = valor if isinstance(valor, Decimal) else Decimal(str(valor))
        if not dec.is_finite():
            return None
        return format(dec, "f")
    except (InvalidOperation, TypeError, ValueError):
        return None


def _fmt_decimal_curto_br(valor: Any) -> str:
    canon = _fmt_decimal_canonico(valor)
    if canon is None:
        return ""
    if "." in canon:
        canon = canon.rstrip("0").rstrip(".")
    return canon.replace(".", ",")


def _fmt_decimal_curto_ponto(valor: Any) -> str:
    canon = _fmt_decimal_canonico(valor)
    if canon is None:
        return ""
    if "." in canon:
        canon = canon.rstrip("0").rstrip(".")
    return canon


# ==============================================================================
# CATEGORIAS FÍSICAS QUALIFICADAS POR TIPO CONCRETO
# ==============================================================================
def obter_categoria_fisica(instancia: Material) -> tuple[str, str]:
    """Retorna (codigo_estavel_qualificado, rotulo) da categoria física do registro."""
    inst = instancia.instancia_especifica if isinstance(instancia, Material) else instancia
    if isinstance(inst, Isolacao):
        cod = inst.categoria or ""
        return (f"isolacao:{cod}", inst.get_categoria_display() if cod else "Isolação / Manta")
    if isinstance(inst, Fita):
        cod = inst.categoria or ""
        return (f"fita:{cod}", inst.get_categoria_display() if cod else "Fita / Cadarço")
    if isinstance(inst, Condutor):
        cod = inst.forma or ""
        return (f"condutor:{cod}", f"Condutor {inst.get_forma_display()}" if cod else "Condutor")
    if isinstance(inst, ResinaVerniz):
        cod = inst.categoria_quimica or ""
        return (f"resina_verniz:{cod}", inst.get_categoria_quimica_display() if cod else "Químico")
    if isinstance(inst, Termorretratil):
        cod = inst.propriedade_eletrica or ""
        return (
            f"termorretratil:{cod}",
            f"Termorretrátil — {inst.get_propriedade_eletrica_display()}" if cod else "Termorretrátil",
        )
    if isinstance(inst, MaterialSolda):
        cod = getattr(inst, "tipo_solda", "") or "geral"
        label = inst.get_tipo_solda_display() if hasattr(inst, "get_tipo_solda_display") and cod != "geral" else "Solda / Brasagem"
        return (f"solda:{cod}", label)
    if isinstance(inst, CordaoPavio):
        cod = getattr(inst, "tipo_item", "") or "geral"
        label = inst.get_tipo_item_display() if hasattr(inst, "get_tipo_item_display") and cod != "geral" else "Cordão / Pavio / Aro"
        return (f"cordao_pavio:{cod}", label)
    if isinstance(inst, Calco):
        cod = getattr(inst, "tipo_calco", "") or "geral"
        label = inst.get_tipo_calco_display() if hasattr(inst, "get_tipo_calco_display") and cod != "geral" else "Calço"
        return (f"calco:{cod}", label)
    if isinstance(inst, Cunha):
        cod = getattr(inst, "perfil", "") or "geral"
        label = inst.get_perfil_display() if hasattr(inst, "get_perfil_display") and cod != "geral" else "Cunha"
        return (f"cunha:{cod}", label)
    if isinstance(inst, SensorTemperatura):
        cod = getattr(inst, "tipo_sensor", "") or "geral"
        label = inst.get_tipo_sensor_display() if hasattr(inst, "get_tipo_sensor_display") and cod != "geral" else "Sensor de Temperatura"
        return (f"sensor:{cod}", label)
    if isinstance(inst, MaterialAuxiliar):
        cod = getattr(inst, "subtipo", "") or "geral"
        label = inst.get_subtipo_display() if hasattr(inst, "get_subtipo_display") and cod != "geral" else "Material Auxiliar"
        return (f"auxiliar:{cod}", label)
    tipo = getattr(inst, "tipo_material", "material")
    label = inst.get_tipo_material_display() if hasattr(inst, "get_tipo_material_display") else str(tipo)
    return (f"{tipo}:geral", label)


def listar_categorias_contexto(contexto: str) -> list[dict[str, str]]:
    """Lista as opções de categoria física estáveis para o seletor único do modal."""
    spec = obter_spec_contexto(contexto)
    if spec is None:
        return []
    model_cls = spec.modelo
    if model_cls is Isolacao:
        return [{"codigo": f"isolacao:{c}", "label": lbl} for c, lbl in Isolacao.Categoria.choices]
    if model_cls is Fita:
        return [{"codigo": f"fita:{c}", "label": lbl} for c, lbl in Fita.Categoria.choices]
    if model_cls is Condutor:
        return [{"codigo": f"condutor:{c}", "label": f"Condutor {lbl}"} for c, lbl in Condutor.Forma.choices]
    if model_cls is ResinaVerniz:
        return [{"codigo": f"resina_verniz:{c}", "label": lbl} for c, lbl in ResinaVerniz.CategoriaQuimica.choices]
    if model_cls is Termorretratil:
        return [
            {"codigo": f"termorretratil:{c}", "label": f"Termorretrátil — {lbl}"}
            for c, lbl in Termorretratil.PropriedadeEletrica.choices
        ]
    if model_cls is Material:
        return [{"codigo": f"{c}:geral", "label": lbl} for c, lbl in Material.TipoMaterial.choices]
    # Demais subclasses com choices próprios
    for attr_choices, prefixo in (
        ("TipoSolda", "solda"),
        ("TipoItem", "cordao_pavio"),
        ("TipoCalco", "calco"),
        ("Perfil", "cunha"),
        ("TipoSensor", "sensor"),
        ("Subtipo", "auxiliar"),
    ):
        choices_cls = getattr(model_cls, attr_choices, None)
        if choices_cls is not None:
            return [{"codigo": f"{prefixo}:{c}", "label": lbl} for c, lbl in choices_cls.choices]
    return []


# ==============================================================================
# SERIALIZAÇÃO DE OPÇÕES E TEXTO DE BUSCA
# ==============================================================================
def _extrair_medidas_canonicas(inst: Material) -> dict[str, str | None]:
    campos_possiveis = (
        "espessura_mm",
        "largura_mm",
        "altura_mm",
        "lado_mm",
        "diametro_mm",
        "largura_isolacao_mm",
        "altura_isolacao_mm",
        "lado_isolacao_mm",
        "diametro_isolacao_mm",
        "comprimento_rolo_m",
        "metros_por_kg",
        "diametro_fornecido_mm",
        "diametro_contraido_mm",
    )
    medidas: dict[str, str | None] = {}
    for campo in campos_possiveis:
        if hasattr(inst, campo):
            medidas[campo] = _fmt_decimal_canonico(getattr(inst, campo, None))
    return medidas


def _construir_resumo_curto(inst: Material) -> str:
    partes: list[str] = []
    if isinstance(inst, (Isolacao, Fita)):
        rotulo_tfi = rotulo_tipo_fita_isolante(inst)
        if rotulo_tfi:
            partes.append(rotulo_tfi)
        dims: list[str] = []
        if getattr(inst, "espessura_mm", None) is not None:
            dims.append(f"{_fmt_decimal_curto_br(inst.espessura_mm)} mm")
        if getattr(inst, "largura_mm", None) is not None:
            dims.append(f"{_fmt_decimal_curto_br(inst.largura_mm)} mm")
        if dims:
            partes.append(" × ".join(dims))
        if getattr(inst, "comprimento_rolo_m", None) is not None:
            partes.append(f"rolo de {_fmt_decimal_curto_br(inst.comprimento_rolo_m)} m")
        if isinstance(inst, Isolacao) and inst.categoria == Isolacao.Categoria.PAPEL_FILME and getattr(inst, "metros_por_kg", None):
            partes.append(f"{_fmt_decimal_curto_br(inst.metros_por_kg)} m/kg")
        adesivo_flag = getattr(inst, "adesivado", None) if isinstance(inst, Isolacao) else getattr(inst, "adesivada", None)
        if adesivo_flag is True:
            partes.append("adesivado")
        elif adesivo_flag is False:
            partes.append("sem adesivo")
    elif isinstance(inst, Condutor):
        if inst.forma == Condutor.Forma.RETANGULAR:
            if inst.largura_mm and inst.altura_mm:
                partes.append(f"nu {_fmt_decimal_curto_br(inst.largura_mm)} × {_fmt_decimal_curto_br(inst.altura_mm)} mm")
            if inst.largura_isolacao_mm and inst.altura_isolacao_mm:
                partes.append(f"iso {_fmt_decimal_curto_br(inst.largura_isolacao_mm)} × {_fmt_decimal_curto_br(inst.altura_isolacao_mm)} mm")
        elif inst.forma == Condutor.Forma.QUADRADO:
            if inst.lado_mm:
                partes.append(f"nu {_fmt_decimal_curto_br(inst.lado_mm)} mm")
            if inst.lado_isolacao_mm:
                partes.append(f"iso {_fmt_decimal_curto_br(inst.lado_isolacao_mm)} mm")
        elif inst.forma == Condutor.Forma.REDONDO:
            if inst.diametro_mm:
                partes.append(f"nu Ø {_fmt_decimal_curto_br(inst.diametro_mm)} mm")
            if inst.diametro_isolacao_mm:
                partes.append(f"iso Ø {_fmt_decimal_curto_br(inst.diametro_isolacao_mm)} mm")
    elif isinstance(inst, Termorretratil):
        if inst.diametro_fornecido_mm:
            partes.append(f"Ø {_fmt_decimal_curto_br(inst.diametro_fornecido_mm)} mm")
        if inst.diametro_contraido_mm:
            partes.append(f"contr. {_fmt_decimal_curto_br(inst.diametro_contraido_mm)} mm")
        if inst.comprimento_rolo_m:
            partes.append(f"rolo de {_fmt_decimal_curto_br(inst.comprimento_rolo_m)} m")
    elif isinstance(inst, (Calco, Cunha)):
        dims = []
        if getattr(inst, "espessura_mm", None):
            dims.append(f"e={_fmt_decimal_curto_br(inst.espessura_mm)} mm")
        if getattr(inst, "largura_mm", None):
            dims.append(f"L={_fmt_decimal_curto_br(inst.largura_mm)} mm")
        if dims:
            partes.append(" × ".join(dims))
    elif isinstance(inst, ResinaVerniz):
        if inst.categoria_quimica:
            partes.append(inst.get_categoria_quimica_display())
        if getattr(inst, "proporcao_mistura", ""):
            partes.append(f"prop. {inst.proporcao_mistura}")
        if getattr(inst, "quantidade_embalagem", None):
            partes.append(f"emb. {_fmt_decimal_curto_br(inst.quantidade_embalagem)}")
    else:
        for campo_ref in ("bitola_comercial", "liga_metalica", "norma", "especificacao_dimensional"):
            v = getattr(inst, campo_ref, "")
            if v:
                partes.append(str(v))
    return " · ".join(partes)


def _extrair_referencia_tecnica(inst: Material) -> str:
    partes = []
    for attr in (
        "tipo_isolacao",
        "material_base",
        "codigo_referencia",
        "fabricante_marca",
        "bitola_comercial",
        "norma",
    ):
        val = getattr(inst, attr, "")
        if val and str(val).strip():
            partes.append(str(val).strip())
    return " · ".join(partes)


def _extrair_propriedades_verificaveis(inst: Material) -> dict[str, str]:
    props: dict[str, str] = {}
    if hasattr(inst, "classe_termica"):
        val = getattr(inst, "classe_termica", "") or ""
        props["classe_termica"] = inst.get_classe_termica_display() if val else "Propriedade não informada"
    if hasattr(inst, "propriedade_eletrica"):
        val = getattr(inst, "propriedade_eletrica", "") or ""
        props["propriedade_eletrica"] = inst.get_propriedade_eletrica_display() if val else "Propriedade não informada"
    if hasattr(inst, "tensao_maxima_kv"):
        val = getattr(inst, "tensao_maxima_kv", None)
        props["tensao_maxima_kv"] = f"{_fmt_decimal_curto_br(val)} kV" if val else "Propriedade não informada"
    if hasattr(inst, "tensao_isolacao_kv"):
        val = getattr(inst, "tensao_isolacao_kv", None)
        props["tensao_isolacao_kv"] = f"{_fmt_decimal_curto_br(val)} kV" if val else "Propriedade não informada"
    return props


def serializar_opcao_selecao(
    material: Material,
    *,
    aplicacao: str | None = None,
    processo: str = "",
    registros_aptidao: list[AptidaoTecnicaMaterial] | None = None,
) -> dict[str, Any]:
    """Serializa uma opção de material para o contrato comum de seleção (sem dados comerciais)."""
    inst = material.instancia_especifica if isinstance(material, Material) else material
    cat_codigo, cat_label = obter_categoria_fisica(inst)
    codigo = getattr(inst, "codigo_material", "") or ""
    nome = getattr(inst, "nome", str(inst))
    medidas = _extrair_medidas_canonicas(inst)
    adesivado: bool | None = None
    if isinstance(inst, Isolacao):
        adesivado = bool(inst.adesivado)
    elif isinstance(inst, Fita):
        adesivado = bool(inst.adesivada)

    familia = getattr(inst, "familia", None)
    familia_id = getattr(inst, "familia_id", None)
    familia_nome = getattr(familia, "nome", "") if familia is not None else ""
    if isinstance(inst, (Isolacao, Fita)):
        tipo_fita_isolante = (
            (getattr(inst, "tipo_fita_isolante", "") or "")
            if eh_fita_isolante_elegivel(inst)
            else ""
        )
        tipo_fita_isolante_label = rotulo_tipo_fita_isolante(inst)
    else:
        tipo_fita_isolante = ""
        tipo_fita_isolante_label = ""

    payload: dict[str, Any] = {
        "id": inst.pk,
        "codigo": codigo,
        "nome": nome,
        "label": f"[{codigo}] {nome}" if codigo else nome,
        "tipo_material": getattr(inst, "tipo_material", ""),
        "tipo_display": inst.get_tipo_material_display() if hasattr(inst, "get_tipo_material_display") else "",
        "categoria_codigo": cat_codigo,
        "categoria_label": cat_label,
        "tipo_fita_isolante": tipo_fita_isolante,
        "tipo_fita_isolante_label": tipo_fita_isolante_label,
        "ativo": bool(getattr(inst, "ativo", True)),
        "resumo_curto": _construir_resumo_curto(inst),
        "referencia": _extrair_referencia_tecnica(inst),
        "forma": getattr(inst, "forma", "") if isinstance(inst, Condutor) else "",
        "adesivado": adesivado,
        "medidas": medidas,
        "propriedades": _extrair_propriedades_verificaveis(inst),
        "familia_id": familia_id,
        "familia_nome": familia_nome,
    }
    if aplicacao:
        av = avaliar_aptidao_material(
            inst,
            aplicacao,
            processo=processo,
            registros_precarregados=registros_aptidao,
        )
        payload["aptidao_status"] = av["decisao"]
        payload["aptidao_motivo"] = av["motivo"]
        payload["aptidao_revisao_ficha"] = av["revisao_ficha"]
    return payload


def construir_texto_pesquisavel(inst: Material) -> str:
    """Constrói o texto pesquisável normalizado (nome, código, referência, categoria, modelo e medidas)."""
    inst = inst.instancia_especifica if isinstance(inst, Material) else inst
    _, cat_label = obter_categoria_fisica(inst)
    partes: list[str] = [
        getattr(inst, "nome", "") or "",
        getattr(inst, "codigo_material", "") or "",
        _extrair_referencia_tecnica(inst),
        cat_label,
        rotulo_tipo_fita_isolante(inst) if isinstance(inst, (Isolacao, Fita)) else "",
        getattr(inst, "tipo_fita_isolante", "") or "",
        inst.get_tipo_material_display() if hasattr(inst, "get_tipo_material_display") else "",
    ]
    familia = getattr(inst, "familia", None)
    if familia is not None:
        partes.append(getattr(familia, "nome", "") or "")
        partes.append(getattr(familia, "identificador", "") or "")

    medidas = _extrair_medidas_canonicas(inst)
    dims_curtas: list[str] = []
    for val_str in medidas.values():
        if val_str is not None:
            curto = _fmt_decimal_curto_ponto(val_str)
            if curto:
                dims_curtas.append(curto)
                partes.append(curto)
    if len(dims_curtas) >= 2:
        partes.append(" x ".join(dims_curtas))
    return normalizar_texto_busca_material(" ".join(p for p in partes if p))


def corresponde_busca_material(inst: Material, tokens: list[str]) -> tuple[bool, int]:
    """
    Avalia se o material corresponde a todos os tokens e retorna `(corresponde, score_match)`.
    Score menor = melhor correspondência (ex.: match exato no código/nome antes de match parcial).
    """
    if not tokens:
        return True, 0
    haystack = construir_texto_pesquisavel(inst)
    for tok in tokens:
        if tok not in haystack:
            return False, 999

    nome_norm = normalizar_texto_busca_material(getattr(inst, "nome", "") or "")
    cod_norm = normalizar_texto_busca_material(getattr(inst, "codigo_material", "") or "")
    consulta_unida = " ".join(tokens)

    if cod_norm and (cod_norm == consulta_unida or all(t == cod_norm for t in tokens)):
        return True, 0
    if nome_norm.startswith(consulta_unida) or (cod_norm and cod_norm.startswith(consulta_unida)):
        return True, 1
    if all(t in nome_norm or (cod_norm and t in cod_norm) for t in tokens):
        return True, 2
    return True, 3


# ==============================================================================
# ELEGIBILIDADE E VALIDAÇÃO DE SALVAMENTO (SEM RESTRIÇÃO POR FINALIDADE)
# ==============================================================================
def queryset_elegivel_contexto(
    contexto: str,
    *,
    incluir_atual_id: int | None = None,
    prefetch_precos: bool = False,
    tipo_fita_isolante: str | None = None,
    aplicacao: str | None = None,
    processo: str = "",
    filtro_estrito: bool | None = None,
) -> QuerySet:
    spec = obter_spec_contexto(contexto)
    if spec is None:
        raise ValueError(f"Contexto de seleção desconhecido: {contexto}")

    model_cls = spec.modelo
    filtro_ativo = Q(ativo=True)
    if incluir_atual_id:
        filtro_ativo = filtro_ativo | Q(pk=incluir_atual_id)

    qs = model_cls.objects.filter(filtro_ativo)
    if model_cls is Material:
        qs = qs.select_related(*RELACOES_SELECT_RELATED)
    if hasattr(model_cls, "familia"):
        qs = qs.select_related("familia")

    if spec.sem_adesivo_obrigatorio:
        if incluir_atual_id:
            qs = qs.filter(Q(adesivado=False) | Q(pk=incluir_atual_id))
        else:
            qs = qs.filter(adesivado=False)

    app_limpa = (aplicacao or "").strip()
    tipo_fita_limpo = (tipo_fita_isolante or "").strip()
    aplicar_tipo_fita = bool(
        tipo_fita_limpo
        and model_cls in (Isolacao, Fita)
        and (not app_limpa or aplicacao_usa_tipo_fita_isolante(app_limpa))
    )
    if aplicar_tipo_fita:
        if tipo_fita_limpo not in TipoFitaIsolante.values:
            raise ValueError(f"Tipo de fita isolante inválido: {tipo_fita_limpo}")
        filtro_fita = Q(tipo_fita_isolante=tipo_fita_limpo, categoria=model_cls.Categoria.FITA_MICA)
        if incluir_atual_id:
            qs = qs.filter(filtro_fita | Q(pk=incluir_atual_id))
        else:
            qs = qs.filter(filtro_fita)

    if spec.excluir_parte_sistema and model_cls is ResinaVerniz:
        if incluir_atual_id:
            qs = qs.filter(
                ~Q(sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA)
                | Q(pk=incluir_atual_id)
            )
        else:
            qs = qs.exclude(sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA)

    if app_limpa:
        qs, _ = filtrar_queryset_por_aptidao(
            qs,
            app_limpa,
            processo=processo,
            incluir_atual_id=incluir_atual_id,
            filtro_estrito=filtro_estrito,
        )

    if prefetch_precos:
        qs = qs.prefetch_related("precos_fornecedores__fornecedor", "precos_fornecedores__unidade_preco")

    return qs.order_by("codigo_material", "nome", "id")


def validar_material_para_contexto(
    material_id: int | str | None,
    contexto: str,
    *,
    atual_id: int | None = None,
    rotulo_campo: str | None = None,
    tipo_fita_isolante: str | None = None,
    aplicacao: str | None = None,
    processo: str = "",
    filtro_estrito: bool | None = None,
) -> tuple[Material | None, str | None]:
    """
    Valida no servidor um ID de material escolhido para um contexto enumerado:
    - Rejeita ID inexistente ou tipo concreto incompatível.
    - Rejeita material inativo como nova escolha (preservando se for o mesmo `atual_id` já vinculado).
    - Rejeita violação de requisito técnico explícito (ex.: `isolacao_sem_adesivo` exige `adesivado=False`,
      ou `tipo_fita_isolante` exigido exclusivamente na isolação principal de mica).
    - Exclui partes avulsas e revestimentos anti-corona em `impregnacao_principal`.
    - Quando o filtro estrito de aptidão estiver ativado para o lote, exige decisão `APTO` para `(aplicacao, processo)`.
    """
    if material_id in (None, "", "-1"):
        return None, None

    spec = obter_spec_contexto(contexto)
    if spec is None:
        return None, f"Contexto de seleção inválido: {contexto}."

    prefixo = f"{rotulo_campo}: " if rotulo_campo else ""
    try:
        pk = int(str(material_id).strip())
    except (TypeError, ValueError):
        return None, f"{prefixo}ID de material inválido."

    obj = spec.modelo.objects.filter(pk=pk).first()
    if obj is None:
        return None, f"{prefixo}O material selecionado (ID {pk}) não existe ou não é do tipo aceito ({spec.rotulo})."

    if not obj.ativo and pk != atual_id:
        return None, f"{prefixo}O material '{obj.nome}' está inativo e não pode ser escolhido como nova seleção."

    if spec.sem_adesivo_obrigatorio and getattr(obj, "adesivado", None) is True:
        return None, f"{prefixo}Selecione um material sem adesivo."

    app_limpa = (aplicacao or "").strip()
    if (
        app_limpa == AptidaoTecnicaMaterial.Aplicacao.IMPREGNACAO_PRINCIPAL
        and isinstance(obj, ResinaVerniz)
        and pk != atual_id
    ):
        if obj.sistema_componentes == ResinaVerniz.SistemaComponentes.PARTE_SISTEMA:
            return (
                None,
                f"{prefixo}O material '{obj.nome}' é parte de sistema (componente avulso) e não pode ser selecionado para impregnação principal.",
            )
        if eh_revestimento_anticorona_puro(obj):
            return (
                None,
                f"{prefixo}O material '{obj.nome}' é revestimento anti-corona, tinta ou catalisador e não pode ser selecionado para impregnação principal.",
            )

    tipo_fita_limpo = (tipo_fita_isolante or "").strip()
    exigir_tipo_fita = bool(
        tipo_fita_limpo
        and spec.modelo in (Isolacao, Fita)
        and (not app_limpa or aplicacao_usa_tipo_fita_isolante(app_limpa))
    )
    if exigir_tipo_fita:
        if tipo_fita_limpo not in TipoFitaIsolante.values:
            return None, f"{prefixo}Classificação de fita isolante inválida."
        valor_obj = (
            (getattr(obj, "tipo_fita_isolante", "") or "")
            if eh_fita_isolante_elegivel(obj)
            else ""
        )
        rotulo_esperado = dict(TipoFitaIsolante.choices).get(tipo_fita_limpo, tipo_fita_limpo)
        if not valor_obj:
            return (
                None,
                f"{prefixo}O material '{obj.nome}' não está classificado como {rotulo_esperado}. "
                f"Classifique a fita no catálogo ou selecione uma fita do tipo {rotulo_esperado}.",
            )
        if valor_obj != tipo_fita_limpo:
            rotulo_atual = dict(TipoFitaIsolante.choices).get(valor_obj, valor_obj)
            return (
                None,
                f"{prefixo}O material '{obj.nome}' está classificado como {rotulo_atual}, "
                f"mas o processo exige {rotulo_esperado}.",
            )

    if (
        app_limpa
        and pk != atual_id
        and filtro_estrito_ativo_para_contexto(app_limpa, processo, override=filtro_estrito)
    ):
        av = avaliar_aptidao_material(obj, app_limpa, processo=processo)
        if av["decisao"] != AptidaoTecnicaMaterial.Decisao.APTO:
            return None, f"{prefixo}{av['motivo']}"

    return obj, None


def validar_material_para_campo(
    material_id: int | str | None,
    nome_campo: str,
    *,
    atual_id: int | None = None,
    rotulo_campo: str | None = None,
    model_cls: type[Material] | None = None,
    tipo_fita_isolante: str | None = None,
    aplicacao: str | None = None,
    processo: str = "",
    familia_construtiva: str = "",
    filtro_estrito: bool | None = None,
) -> tuple[Material | None, str | None]:
    contexto = obter_contexto_por_campo(nome_campo, model_cls=model_cls)
    if contexto is None:
        return None, None
    app_efetiva = (aplicacao or "").strip() or obter_aplicacao_por_campo(
        nome_campo, familia_construtiva=familia_construtiva
    )
    return validar_material_para_contexto(
        material_id,
        contexto,
        atual_id=atual_id,
        rotulo_campo=rotulo_campo or nome_campo,
        tipo_fita_isolante=tipo_fita_isolante,
        aplicacao=app_efetiva or None,
        processo=processo,
        filtro_estrito=filtro_estrito,
    )


# ==============================================================================
# CONSULTA PAGINADA COM FILTROS DE CATEGORIA, BUSCA, MEDIDAS E SUGESTÕES
# ==============================================================================
def _parsear_medida_consulta(raw: Any, spec: MedidaFiltroSpec) -> Decimal:
    if isinstance(raw, bool):
        raise ValueError("Informe um número decimal positivo.")
    texto = str(raw or "").strip()
    if not texto or not _REGEX_DECIMAL_POSITIVO.fullmatch(texto):
        raise ValueError("Informe um número decimal positivo (use vírgula ou ponto, sem separador de milhar).")
    try:
        dec = Decimal(texto.replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError("Número decimal inválido.") from exc
    if not dec.is_finite() or dec <= 0:
        raise ValueError("Informe um valor maior que zero.")
    exp = dec.as_tuple().exponent
    if isinstance(exp, int) and -exp > spec.casas_decimais:
        raise ValueError(f"Use no máximo {spec.casas_decimais} casas decimais.")
    return dec


def _aplicar_filtro_categoria_qs(qs: QuerySet, spec: ContextoSelecaoSpec, categoria: str) -> QuerySet:
    if not categoria:
        return qs
    if ":" not in categoria:
        raise ErroConsultaSelecao(
            "Categoria inválida.",
            erros_campos={"categoria": "Categoria física não reconhecida."},
        )
    prefixo, valor = categoria.split(":", 1)
    model_cls = spec.modelo
    if model_cls is Isolacao and prefixo == "isolacao":
        validos = {c for c, _ in Isolacao.Categoria.choices}
        if valor not in validos:
            raise ErroConsultaSelecao("Categoria de isolação inválida.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(categoria=valor)
    if model_cls is Fita and prefixo == "fita":
        validos = {c for c, _ in Fita.Categoria.choices}
        if valor not in validos:
            raise ErroConsultaSelecao("Categoria de fita inválida.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(categoria=valor)
    if model_cls is Condutor and prefixo == "condutor":
        validos = {c for c, _ in Condutor.Forma.choices}
        if valor not in validos:
            raise ErroConsultaSelecao("Forma de condutor inválida.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(forma=valor)
    if model_cls is ResinaVerniz and prefixo == "resina_verniz":
        validos = {c for c, _ in ResinaVerniz.CategoriaQuimica.choices}
        if valor not in validos:
            raise ErroConsultaSelecao("Categoria química inválida.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(categoria_quimica=valor)
    if model_cls is Termorretratil and prefixo == "termorretratil":
        validos = {c for c, _ in Termorretratil.PropriedadeEletrica.choices}
        if valor not in validos:
            raise ErroConsultaSelecao("Categoria de termorretrátil inválida.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(propriedade_eletrica=valor)
    if model_cls is Material and valor == "geral":
        validos = {c for c, _ in Material.TipoMaterial.choices}
        if prefixo not in validos:
            raise ErroConsultaSelecao("Tipo de material inválido.", erros_campos={"categoria": "Categoria inválida."})
        return qs.filter(tipo_material=prefixo)

    for attr_field, attr_choices, pref_esp in (
        ("tipo_solda", "TipoSolda", "solda"),
        ("tipo_item", "TipoItem", "cordao_pavio"),
        ("tipo_calco", "TipoCalco", "calco"),
        ("perfil", "Perfil", "cunha"),
        ("tipo_sensor", "TipoSensor", "sensor"),
        ("subtipo", "Subtipo", "auxiliar"),
    ):
        if prefixo == pref_esp and hasattr(model_cls, attr_choices):
            validos = {c for c, _ in getattr(model_cls, attr_choices).choices}
            if valor not in validos:
                raise ErroConsultaSelecao("Categoria inválida.", erros_campos={"categoria": "Categoria inválida."})
            return qs.filter(**{attr_field: valor})

    raise ErroConsultaSelecao(
        "Categoria incompatível com o contexto selecionado.",
        erros_campos={"categoria": "Categoria incompatível com este campo."},
    )


def consultar_materiais_selecao(
    *,
    contexto: str,
    q: str = "",
    categoria: str = "",
    adesivado: str = "",
    tipo_fita_isolante: str = "",
    aplicacao: str = "",
    processo: str = "",
    filtro_estrito: bool | None = None,
    familia_id: int | str | None = None,
    criterios_medidas_raw: dict[str, tuple[str, str]] | None = None,
    modo: str = "sugestoes",
    atual_id: int | str | None = None,
    page: int = 1,
    page_size: int = PAGE_SIZE_PADRAO,
) -> dict[str, Any]:
    """
    Executa consulta de seleção para o modal/seletor comum.
    Separa sugestões compatíveis com todas as medidas de outras opções do catálogo.
    """
    spec = obter_spec_contexto(contexto)
    if spec is None:
        raise ErroConsultaSelecao(
            "Contexto de seleção não reconhecido.",
            erros_campos={"contexto": "Contexto inválido."},
        )

    page = max(1, int(page or 1))
    page_size = min(PAGE_SIZE_MAX, max(1, int(page_size or PAGE_SIZE_PADRAO)))
    categoria = (categoria or "").strip()
    adesivado_limpo = (adesivado or "").strip().lower()
    tipo_fita_limpo = (tipo_fita_isolante or "").strip()
    aplicacao_limpa = (aplicacao or "").strip()
    processo_limpo = (processo or "").strip()
    modo_limpo = "outras" if (modo or "").strip().lower() == "outras" else "sugestoes"

    erros_campos: dict[str, str] = {}

    if adesivado_limpo and adesivado_limpo not in ("true", "false"):
        erros_campos["adesivado"] = "Valor inválido para filtro de adesivo."

    if tipo_fita_limpo and tipo_fita_limpo not in TipoFitaIsolante.values:
        erros_campos["tipo_fita_isolante"] = "Tipo de fita isolante inválido (use prepreg ou mica_seca)."

    if aplicacao_limpa and aplicacao_limpa not in AptidaoTecnicaMaterial.Aplicacao.values:
        erros_campos["aplicacao"] = "Aplicação técnica não reconhecida."

    if processo_limpo and processo_limpo not in AptidaoTecnicaMaterial.ProcessoAplicacao.values:
        erros_campos["processo"] = "Processo de aplicação não reconhecido."

    # Ignora tipo_fita_isolante fora da isolação principal de mica
    if aplicacao_limpa and not aplicacao_usa_tipo_fita_isolante(aplicacao_limpa):
        tipo_fita_limpo = ""

    familia_pk: int | None = None
    sem_familia = False
    if familia_id not in (None, ""):
        if str(familia_id).strip() == "sem_modelo":
            sem_familia = True
        else:
            try:
                familia_pk = int(str(familia_id).strip())
            except (TypeError, ValueError):
                erros_campos["familia_id"] = "Modelo / família inválido."

    # Valida critérios de medidas aplicáveis ao contexto e categoria atual
    specs_por_campo = {m.campo: m for m in spec.medidas}
    criterios_validados: list[tuple[MedidaFiltroSpec, str, Decimal]] = []
    for campo, (op_raw, val_raw) in (criterios_medidas_raw or {}).items():
        if val_raw is None or str(val_raw).strip() == "":
            continue
        mspec = specs_por_campo.get(campo)
        if mspec is None:
            continue
        # Ignora medida que não se aplica à categoria/forma selecionada
        if categoria and mspec.categorias_restritas and categoria not in mspec.categorias_restritas:
            continue
        if categoria and mspec.formas_restritas:
            forma_cat = categoria.split(":", 1)[1] if ":" in categoria else ""
            if forma_cat and forma_cat not in mspec.formas_restritas:
                continue

        op = (op_raw or "igual").strip().lower()
        if op not in _OPERADORES_VALIDOS:
            erros_campos[campo] = "Operador de comparação inválido (use igual, min ou max)."
            continue
        try:
            dec_val = _parsear_medida_consulta(val_raw, mspec)
        except ValueError as exc:
            erros_campos[campo] = str(exc)
            continue
        criterios_validados.append((mspec, op, dec_val))

    if erros_campos:
        raise ErroConsultaSelecao(
            "Corrija os filtros informados antes de pesquisar.",
            erros_campos=erros_campos,
        )

    # Sempre busca apenas registros ATIVOS para nova escolha
    qs = queryset_elegivel_contexto(
        contexto,
        incluir_atual_id=None,
        tipo_fita_isolante=tipo_fita_limpo or None,
    )
    politica_contexto: dict[str, Any] = {
        "aplicacao": aplicacao_limpa,
        "processo": processo_limpo or AptidaoTecnicaMaterial.ProcessoAplicacao.GERAL,
        "filtro_estrito_ativo": False,
        "modo_transicao": True,
        "sem_candidatos_aprovados": False,
        "motivo_contexto": "",
    }
    if aplicacao_limpa:
        qs, politica_contexto = filtrar_queryset_por_aptidao(
            qs,
            aplicacao_limpa,
            processo=processo_limpo,
            incluir_atual_id=None,
            filtro_estrito=filtro_estrito,
        )
    if categoria:
        qs = _aplicar_filtro_categoria_qs(qs, spec, categoria)

    if spec.suporta_filtro_adesivo and adesivado_limpo in ("true", "false"):
        flag = adesivado_limpo == "true"
        if spec.modelo is Isolacao:
            qs = qs.filter(adesivado=flag)
        elif spec.modelo is Fita:
            qs = qs.filter(adesivada=flag)

    tokens = tokenizar_busca_material(q)

    # Materializa a lista filtrada por tipo/categoria/adesivo e aplica busca textual antes do recorte de modelo
    candidatos_antes_familia: list[tuple[int, Material]] = []
    for obj in qs:
        if (
            aplicacao_limpa == AptidaoTecnicaMaterial.Aplicacao.IMPREGNACAO_PRINCIPAL
            and isinstance(obj, ResinaVerniz)
            and eh_revestimento_anticorona_puro(obj)
        ):
            continue
        ok_texto, score_texto = corresponde_busca_material(obj, tokens)
        if ok_texto:
            candidatos_antes_familia.append((score_texto, obj))

    if hasattr(spec.modelo, "familia"):
        if sem_familia:
            candidatos_texto = [
                (sc, obj) for sc, obj in candidatos_antes_familia if not getattr(obj, "familia_id", None)
            ]
        elif familia_pk is not None:
            candidatos_texto = [
                (sc, obj) for sc, obj in candidatos_antes_familia if getattr(obj, "familia_id", None) == familia_pk
            ]
        else:
            candidatos_texto = candidatos_antes_familia
    else:
        candidatos_texto = candidatos_antes_familia

    tem_criterios_medida = len(criterios_validados) > 0

    aptidoes_por_mat: dict[int, list[AptidaoTecnicaMaterial]] = {}
    if aplicacao_limpa and candidatos_texto:
        ids_cand = [obj.pk for _, obj in candidatos_texto]
        for reg in AptidaoTecnicaMaterial.objects.filter(material_id__in=ids_cand, aplicacao=aplicacao_limpa):
            aptidoes_por_mat.setdefault(reg.material_id, []).append(reg)

    sugestoes_ranqueadas: list[tuple[tuple, dict[str, Any]]] = []
    outras_ranqueadas: list[tuple[tuple, dict[str, Any]]] = []

    for score_texto, obj in candidatos_texto:
        item = serializar_opcao_selecao(
            obj,
            aplicacao=aplicacao_limpa or None,
            processo=processo_limpo,
            registros_aptidao=aptidoes_por_mat.get(obj.pk, []) if aplicacao_limpa else None,
        )
        nome_ord = normalizar_texto_busca_material(item["nome"])

        if not tem_criterios_medida:
            sugestoes_ranqueadas.append(((score_texto, nome_ord, item["id"]), item))
            continue

        distancia_total = Decimal("0")
        divergencias: list[dict[str, Any]] = []
        atende_todos = True

        for mspec, op, alvo_dec in criterios_validados:
            val_bruto = getattr(obj, mspec.campo, None)
            val_dec: Decimal | None = None
            if val_bruto is not None and val_bruto != "":
                try:
                    val_dec = val_bruto if isinstance(val_bruto, Decimal) else Decimal(str(val_bruto))
                except InvalidOperation:
                    val_dec = None

            if val_dec is None or val_dec <= 0:
                atende_todos = False
                divergencias.append({
                    "campo": mspec.campo,
                    "rotulo": mspec.rotulo,
                    "unidade": mspec.unidade,
                    "valor_atual": None,
                    "motivo": "Medida não cadastrada",
                })
                continue

            if op == "igual":
                atende = val_dec == alvo_dec
            elif op == "min":
                atende = val_dec >= alvo_dec
            else:  # max
                atende = val_dec <= alvo_dec

            if atende:
                # Proximidade normalizada quando o operador admite intervalo (min/max)
                if op in ("min", "max") and alvo_dec > 0:
                    distancia_total += abs(val_dec - alvo_dec) / alvo_dec
            else:
                atende_todos = False
                divergencias.append({
                    "campo": mspec.campo,
                    "rotulo": mspec.rotulo,
                    "unidade": mspec.unidade,
                    "valor_atual": _fmt_decimal_canonico(val_dec),
                    "motivo": f"Cadastrado: {_fmt_decimal_curto_br(val_dec)} {mspec.unidade}",
                })

        if atende_todos:
            sugestoes_ranqueadas.append(((score_texto, distancia_total, nome_ord, item["id"]), item))
        else:
            item["divergencias"] = divergencias
            outras_ranqueadas.append(((score_texto, nome_ord, item["id"]), item))

    sugestoes_ranqueadas.sort(key=lambda par: par[0])
    outras_ranqueadas.sort(key=lambda par: par[0])

    lista_alvo = outras_ranqueadas if (tem_criterios_medida and modo_limpo == "outras") else sugestoes_ranqueadas
    total_alvo = len(lista_alvo)
    inicio = (page - 1) * page_size
    fim = inicio + page_size
    pagina_itens = [par[1] for par in lista_alvo[inicio:fim]]

    # Metadados separados do valor atual (mesmo se inativo ou fora dos filtros atuais)
    valor_atual_meta: dict[str, Any] | None = None
    if atual_id not in (None, "", "-1"):
        try:
            atual_pk = int(str(atual_id).strip())
            obj_atual = Material.objects.select_related(*RELACOES_SELECT_RELATED).filter(pk=atual_pk).first()
            if obj_atual is not None:
                valor_atual_meta = serializar_opcao_selecao(
                    obj_atual,
                    aplicacao=aplicacao_limpa or None,
                    processo=processo_limpo,
                )
        except (TypeError, ValueError):
            valor_atual_meta = None

    medidas_disponiveis = []
    for mspec in spec.medidas:
        if categoria and mspec.categorias_restritas and categoria not in mspec.categorias_restritas:
            continue
        if categoria and mspec.formas_restritas:
            forma_cat = categoria.split(":", 1)[1] if ":" in categoria else ""
            if forma_cat and forma_cat not in mspec.formas_restritas:
                continue
        medidas_disponiveis.append({
            "campo": mspec.campo,
            "rotulo": mspec.rotulo,
            "unidade": mspec.unidade,
            "casas_decimais": mspec.casas_decimais,
        })

    # Facetas de navegação hierárquica (Categoria -> Modelo -> Espessura -> Largura)
    familias_disponiveis: list[dict[str, Any]] = []
    tem_sem_modelo = False
    if hasattr(spec.modelo, "familia"):
        mapa_fam: dict[int, dict[str, Any]] = {}
        for _, obj in candidatos_antes_familia:
            fid = getattr(obj, "familia_id", None)
            if fid:
                if fid not in mapa_fam:
                    fam = getattr(obj, "familia", None)
                    mapa_fam[fid] = {
                        "id": fid,
                        "nome": getattr(fam, "nome", "") if fam else "",
                        "identificador": getattr(fam, "identificador", "") if fam else "",
                        "quantidade": 0,
                    }
                mapa_fam[fid]["quantidade"] += 1
            else:
                tem_sem_modelo = True
        familias_disponiveis = sorted(
            mapa_fam.values(),
            key=lambda f: (normalizar_texto_busca_material(f["nome"]), f["id"]),
        )

    return {
        "contexto": spec.codigo,
        "rotulo_contexto": spec.rotulo,
        "suporta_busca_medidas": spec.suporta_busca_medidas,
        "suporta_filtro_adesivo": spec.suporta_filtro_adesivo,
        "sem_adesivo_obrigatorio": spec.sem_adesivo_obrigatorio,
        "categorias": listar_categorias_contexto(spec.codigo),
        "medidas_disponiveis": medidas_disponiveis,
        "familias_disponiveis": familias_disponiveis,
        "tem_sem_modelo": tem_sem_modelo,
        "tem_criterios_medida": tem_criterios_medida,
        "modo": modo_limpo if tem_criterios_medida else "catalogo",
        "itens": pagina_itens,
        "total": total_alvo,
        "total_sugestoes": len(sugestoes_ranqueadas),
        "total_outras_opcoes": len(outras_ranqueadas),
        "page": page,
        "page_size": page_size,
        "has_more": fim < total_alvo,
        "valor_atual": valor_atual_meta,
        "politica_contexto": politica_contexto,
    }
