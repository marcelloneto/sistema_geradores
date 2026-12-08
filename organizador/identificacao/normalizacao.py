"""
Normalização de texto/código, mapeamento de famílias do catálogo para categorias
da Lista de Materiais, extração e formatação de dimensões, roscas e especificações.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from materiais.models import Material
from materiais.services.config_service import (
    buscar_norma_por_texto,
    normalizar_liga_por_texto,
    obter_bitola_chapa_por_espessura,
)

TIPOS_CATALOGO_ESTRUTURAL: frozenset[str] = frozenset(
    tipo.value if hasattr(tipo, "value") else str(tipo)
    for tipo, grupo in Material.GRUPO_PADRAO_POR_TIPO.items()
    if grupo == Material.GrupoMaterial.ESTRUTURAL_METALICO
)
TIPOS_CATALOGO_FIXADOR: frozenset[str] = frozenset(
    tipo.value if hasattr(tipo, "value") else str(tipo)
    for tipo, grupo in Material.GRUPO_PADRAO_POR_TIPO.items()
    if grupo == Material.GrupoMaterial.FIXACAO
)
TIPOS_CATALOGO_TRANSMISSAO: frozenset[str] = frozenset(
    tipo.value if hasattr(tipo, "value") else str(tipo)
    for tipo, grupo in Material.GRUPO_PADRAO_POR_TIPO.items()
    if grupo == Material.GrupoMaterial.TRANSMISSAO_MOVIMENTACAO
)
TIPOS_CATALOGO_MATERIA_PRIMA: frozenset[str] = frozenset(
    tipo.value
    for tipo in Material.TipoMaterial
    if tipo.value not in TIPOS_CATALOGO_ESTRUTURAL
    and tipo.value not in TIPOS_CATALOGO_FIXADOR
    and tipo.value not in TIPOS_CATALOGO_TRANSMISSAO
)
ROTULOS_TIPO_MATERIAL_CATALOGO: dict[str, str] = dict(Material.TipoMaterial.choices)


def rotulo_tipo_material_catalogo(tipo_material: str) -> str:
    """Retorna o rótulo oficial da família no catálogo (`Material.TipoMaterial`)."""
    chave = (tipo_material or "").strip().lower()
    return ROTULOS_TIPO_MATERIAL_CATALOGO.get(chave, "")


def categoria_lm_para_tipo_catalogo(tipo_material: str) -> str:
    """
    Mapeia uma família oficial do catálogo (`Material.TipoMaterial`) para a
    categoria correspondente na Lista de Materiais, sem confundir os conceitos.
    """
    chave = (tipo_material or "").strip().lower()
    if not chave:
        return ""
    if chave in TIPOS_CATALOGO_FIXADOR:
        return "fixador"
    if chave in TIPOS_CATALOGO_TRANSMISSAO:
        return "transmissao"
    if chave in TIPOS_CATALOGO_ESTRUTURAL:
        return "estrutural"
    if chave in TIPOS_CATALOGO_MATERIA_PRIMA:
        return "materia_prima"
    return ""


def tipos_catalogo_para_categoria_lm(categoria_lm: str) -> frozenset[str]:
    """Retorna as famílias oficiais do catálogo priorizadas para uma categoria da LM."""
    cat = (categoria_lm or "").strip().lower()
    if cat == "fixador":
        return TIPOS_CATALOGO_FIXADOR
    if cat == "transmissao":
        return TIPOS_CATALOGO_TRANSMISSAO
    if cat == "estrutural":
        return TIPOS_CATALOGO_ESTRUTURAL
    if cat == "materia_prima":
        return TIPOS_CATALOGO_MATERIA_PRIMA
    return frozenset()


def _sem_acentos(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _fmt_br(valor: Decimal | float | None, casas: int = 4, strip_zeros: bool = True) -> str:
    if valor is None:
        return ""
    d = Decimal(str(valor))
    q = Decimal("1").scaleb(-casas)
    s = f"{d.quantize(q):f}"
    if strip_zeros and "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def _parse_qtd_num(qtd_str: str) -> Decimal | None:
    s = (qtd_str or "").strip().replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if not m:
        return None
    try:
        return Decimal(m.group(1))
    except InvalidOperation:
        return None


def _parse_medida_mm(token: str) -> Decimal | None:
    """
    Converte medida em mm ou polegada fracionária para Decimal em mm.
    Exemplos: '9,52' -> 9.52, '3/8"' -> 9.525, '1.1/4"' -> 31.75, '1346' -> 1346.
    """
    t = (token or "").strip().replace(",", ".")
    t = re.sub(r"\s*mm$", "", t, flags=re.IGNORECASE).strip()
    if not t:
        return None

    m_mista = re.match(r'^(\d+)[\.\s]+(\d+)\s*/\s*(\d+)\s*(?:"|pol)?$', t, flags=re.IGNORECASE)
    if m_mista:
        inteiro = Decimal(m_mista.group(1))
        num = Decimal(m_mista.group(2))
        den = Decimal(m_mista.group(3))
        if den != 0:
            return ((inteiro + num / den) * Decimal("25.4")).quantize(Decimal("0.001"))

    m_frac = re.match(r'^(\d+)\s*/\s*(\d+)\s*(?:"|pol)?$', t, flags=re.IGNORECASE)
    if m_frac:
        num = Decimal(m_frac.group(1))
        den = Decimal(m_frac.group(2))
        if den != 0:
            return ((num / den) * Decimal("25.4")).quantize(Decimal("0.001"))

    m_pol = re.match(r'^(\d+(?:\.\d+)?)\s*(?:"|pol)$', t, flags=re.IGNORECASE)
    if m_pol:
        return (Decimal(m_pol.group(1)) * Decimal("25.4")).quantize(Decimal("0.001"))

    m_num = re.match(r"^(\d+(?:\.\d+)?)$", t)
    if m_num:
        try:
            return Decimal(m_num.group(1))
        except InvalidOperation:
            return None
    return None


def normalizar_liga_metalica(texto_material: str) -> str:
    """Converte o texto da coluna MATERIAL do desenho usando a tabela LigaMetalicaConfig."""
    return normalizar_liga_por_texto(texto_material)


def bitola_comercial_por_espessura(esp_mm: Decimal) -> str:
    """Mapeia uma espessura em mm (ex.: 9,52) para a bitola comercial na tabela BitolaComercial."""
    rotulo = obter_bitola_chapa_por_espessura(esp_mm)
    if rotulo:
        return rotulo
    return f"{_fmt_br(esp_mm, casas=2)} mm"


def _normalizar_chave_nome(texto: str) -> str:
    """Normaliza nome para comparação tolerante (sem acentos, travessões/hífens e espaços extras)."""
    s = _sem_acentos(texto or "").upper()
    s = re.sub(r"[—–\-_/:,;()]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _extrair_rosca_e_comp_fixador(texto_full: str) -> tuple[str, Decimal | None, str]:
    """Extrai (rosca/bitola, comprimento_mm, norma) consultando a tabela NormaTecnica."""
    m_rosca = re.search(r"\b(M\d{1,2})(?=\b|[X×\-\s])", texto_full)
    rosca = m_rosca.group(1) if m_rosca else ""

    norma_cfg = buscar_norma_por_texto(texto_full, categoria_lm="fixador")
    norma = norma_cfg["codigo"] if norma_cfg else ""
    if not norma:
        m_norma = re.search(r"\b((?:ISO|DIN|ABNT|NBR|ASTM|ANSI)\s*[A-Z]?\d+)\b", texto_full)
        norma = re.sub(r"\s+", " ", m_norma.group(1)) if m_norma else ""

    comp_mm: Decimal | None = None
    if rosca:
        m_passo_comp = re.search(
            rf"\b{rosca}\s*[X×]\s*\d+(?:[\.,]\d+)?\s*[-–]\s*(\d+(?:[\.,]\d+)?)",
            texto_full,
        )
        if m_passo_comp:
            comp_mm = Decimal(m_passo_comp.group(1).replace(",", "."))
        else:
            m_comp = re.search(rf"\b{rosca}\s*[X×]\s*(\d+(?:[\.,]\d+)?)", texto_full)
            if m_comp:
                comp_mm = Decimal(m_comp.group(1).replace(",", "."))
    elif "ANEL ELASTICO" in texto_full or (norma_cfg and norma_cfg.get("prefixo_codigo") == "AE"):
        m_anel = re.search(r"\b([EI]\s*\d{1,4})\b", texto_full)
        if m_anel:
            rosca = re.sub(r"\s+", " ", m_anel.group(1)).strip()

    return rosca, comp_mm, norma


def _slug_codigo(texto: str, max_len: int = 24) -> str:
    s = _sem_acentos(texto or "").upper().strip()
    s = s.replace('"', "POL").replace(",", ".").replace("×", "X")
    s = re.sub(r"[^A-Z0-9/\.\-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-/")
    return s[:max_len]


def _extrair_variante_especificacao(material: str, descricao: str, liga: str) -> str:
    """
    Extrai especificação técnica complementar da mesma liga (ex.: 'GNO M250-50A E105'
    em 'Aço Silício GNO M250-50A E105') para diferenciar materiais distintos no catálogo.
    """
    fontes = [material or "", descricao or ""]
    padrao_espec = re.compile(
        r"\b((?:GNO|GO)\s+[A-Z0-9\-]+(?:\s+[A-Z0-9\-]+)?|M\d{2,4}(?:-\d{2}[A-Z])?(?:\s+E\d{2,4})?|E\d{3,4}|C-\d+)\b",
        re.IGNORECASE,
    )
    for fonte in fontes:
        m = padrao_espec.search(_sem_acentos(fonte).upper())
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()

    if material and liga:
        mat_norm = _sem_acentos(material).upper()
        liga_norm = _sem_acentos(liga).upper()
        resto = mat_norm.replace(liga_norm, "").replace("ACO SILICIO", "").replace("ACO CARBONO", "").replace("ACO INOX", "")
        resto = re.sub(r"[\-–—:/,]+", " ", resto).strip()
        if len(resto) >= 3:
            return re.sub(r"\s+", " ", resto)[:40]
    return ""
