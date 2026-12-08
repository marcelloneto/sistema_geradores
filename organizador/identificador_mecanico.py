"""
Parser e identificador de itens mecânicos extraídos de Listas de Materiais (BOM) de PDFs:
converte strings como `CH 9,52x1346x607` (AISI 1020, QTD 2, 30,18 kg) em:
  - Vínculo com o item do Catálogo de Materiais (`materiais.Material`) e seu Código Interno
  - Bitola comercial identificada (ex.: `Chapa 3/8"`)
  - Dimensões de corte (ex.: `1346 × 607 mm`)
  - Área unitária e total em m² (chapas) ou comprimento em m (barras/cantoneiras/tubos)
  - Resumo estruturado pronto para exibição e consolidação de compras/orçamento.
"""

from __future__ import annotations

import math
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlencode

from django.urls import reverse

from materiais.models import (
    BarraChata,
    Cantoneira,
    Chapa,
    Fixador,
    LigaMetalica,
    Material,
    TuboPerfil,
)
from materiais.services.config_service import (
    buscar_norma_por_texto,
    identificar_regra_por_texto,
    normalizar_liga_por_texto,
    obter_bitola_chapa_por_espessura,
    obter_norma,
    obter_regra_por_subtipo,
    obter_sigla_liga,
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

    # Polegada mista: 1.1/2" ou 1 1/2"
    m_mista = re.match(r'^(\d+)[\.\s]+(\d+)\s*/\s*(\d+)\s*(?:"|pol)?$', t, flags=re.IGNORECASE)
    if m_mista:
        inteiro = Decimal(m_mista.group(1))
        num = Decimal(m_mista.group(2))
        den = Decimal(m_mista.group(3))
        if den != 0:
            return ((inteiro + num / den) * Decimal("25.4")).quantize(Decimal("0.001"))

    # Fração simples em polegadas: 3/8" ou 1/4
    m_frac = re.match(r'^(\d+)\s*/\s*(\d+)\s*(?:"|pol)?$', t, flags=re.IGNORECASE)
    if m_frac:
        num = Decimal(m_frac.group(1))
        den = Decimal(m_frac.group(2))
        if den != 0:
            return ((num / den) * Decimal("25.4")).quantize(Decimal("0.001"))

    # Polegada inteira explícita: 1", 2"
    m_pol = re.match(r'^(\d+(?:\.\d+)?)\s*(?:"|pol)$', t, flags=re.IGNORECASE)
    if m_pol:
        return (Decimal(m_pol.group(1)) * Decimal("25.4")).quantize(Decimal("0.001"))

    # Milímetro numérico simples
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


def _buscar_chapa_catalogo(esp_mm: Decimal, liga: str) -> Chapa | None:
    qs = Chapa.objects.filter(ativo=True)
    candidatos = list(qs.filter(liga_metalica=liga)) if liga else []
    if not candidatos:
        # Fallback para AISI 1020 se a liga não foi informada no desenho
        if not liga:
            candidatos = list(qs.filter(liga_metalica=LigaMetalica.AISI_1020))
        if not candidatos:
            candidatos = list(qs)

    melhor: Chapa | None = None
    melhor_score = (999.0, 999999)
    val = float(esp_mm)
    for ch in candidatos:
        if ch.espessura_mm is None:
            continue
        diff = abs(float(ch.espessura_mm) - val)
        if diff <= 0.25:
            score = (round(diff, 4), ch.id)
            if score < melhor_score:
                melhor_score = score
                melhor = ch
    return melhor


def _buscar_barra_chata_catalogo(esp_mm: Decimal, larg_mm: Decimal, liga: str) -> BarraChata | None:
    qs = BarraChata.objects.filter(ativo=True)
    candidatos = list(qs.filter(liga_metalica=liga)) if liga else list(qs)
    if not candidatos:
        candidatos = list(qs)
    melhor: BarraChata | None = None
    melhor_score = (999.0, 999999)
    e_val, l_val = float(esp_mm), float(larg_mm)
    for bc in candidatos:
        if bc.espessura_mm is None or bc.largura_mm is None:
            continue
        diff_e = abs(float(bc.espessura_mm) - e_val)
        diff_l = abs(float(bc.largura_mm) - l_val)
        if diff_e <= 0.35 and diff_l <= 1.0:
            score = (round(diff_e + diff_l, 4), bc.id)
            if score < melhor_score:
                melhor_score = score
                melhor = bc
    return melhor


def _buscar_cantoneira_catalogo(aba_mm: Decimal, esp_mm: Decimal, liga: str) -> Cantoneira | None:
    qs = Cantoneira.objects.filter(ativo=True)
    candidatos = list(qs.filter(liga_metalica=liga)) if liga else list(qs)
    if not candidatos:
        candidatos = list(qs)
    melhor: Cantoneira | None = None
    melhor_score = (999.0, 999999)
    a_val, e_val = float(aba_mm), float(esp_mm)
    for ct in candidatos:
        if ct.aba_a_mm is None or ct.espessura_mm is None:
            continue
        diff_a = abs(float(ct.aba_a_mm) - a_val)
        diff_e = abs(float(ct.espessura_mm) - e_val)
        if diff_a <= 1.2 and diff_e <= 0.35:
            score = (round(diff_a + diff_e, 4), ct.id)
            if score < melhor_score:
                melhor_score = score
                melhor = ct
    return melhor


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
        # Formato com passo: M20x2,5-50 ou M10x1.5-20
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


def _buscar_fixador_catalogo(descricao: str, numero_peca: str) -> Fixador | None:
    texto_full = _sem_acentos(f"{descricao} {numero_peca}").upper()
    rosca, comp_mm, norma = _extrair_rosca_e_comp_fixador(texto_full)
    if not rosca:
        return None

    # Tolera espaços variados em rosca_bitola (ex.: "E 170" vs "E170")
    rosca_compacta = re.sub(r"\s+", "", rosca)
    qs = Fixador.objects.filter(ativo=True)
    candidatos_rosca = [
        f for f in qs
        if re.sub(r"\s+", "", _sem_acentos(f.rosca_bitola or "").upper()) == rosca_compacta
    ]
    if not candidatos_rosca:
        return None

    ids_rosca = [f.id for f in candidatos_rosca]
    qs = Fixador.objects.filter(id__in=ids_rosca)

    norma_cfg = obter_norma(norma) or buscar_norma_por_texto(texto_full, categoria_lm="fixador")
    regra_fix = identificar_regra_por_texto(texto_full, tipo_material="fixador")

    # Filtra pelo tipo de fixador configurado na NormaTecnica ou na RegraCodificacaoMaterial
    if norma_cfg and norma_cfg.get("prefixo_codigo") == "PASC":
        qs_norma = qs.filter(norma__icontains=norma_cfg["numero"]) if norma_cfg.get("numero") else qs
        if qs_norma.exists():
            qs = qs_norma
    elif norma_cfg and norma_cfg.get("tipo_fixador_padrao"):
        qs_tipo = qs.filter(tipo_fixador=norma_cfg["tipo_fixador_padrao"])
        if qs_tipo.exists():
            qs = qs_tipo
    elif regra_fix:
        sub = regra_fix["subtipo"]
        if sub in ("anel_elastico", "chaveta", "pino_chaveta"):
            sub_tipo = Fixador.TipoFixador.PINO_CHAVETA
        elif sub == "parafuso_sem_cabeca":
            sub_tipo = Fixador.TipoFixador.PARAFUSO_ALLEN
        else:
            sub_tipo = sub
        qs_tipo = qs.filter(tipo_fixador=sub_tipo)
        if qs_tipo.exists():
            qs = qs_tipo

    if comp_mm is not None:
        exato = qs.filter(comprimento_mm=comp_mm)
        if norma:
            com_norma = exato.filter(norma__iexact=norma).first()
            if com_norma:
                return com_norma
        if exato.exists():
            return exato.order_by("id").first()
        return None

    if norma:
        com_norma = qs.filter(norma__iexact=norma).first()
        if com_norma:
            return com_norma
    return qs.order_by("id").first()


def _buscar_material_por_nome(descricao: str, numero_peca: str = "") -> Material | None:
    """Fallback geral: busca qualquer Material ativo cujo nome normalizado coincida com a descrição/norma do PDF."""
    chave_desc = _normalizar_chave_nome(descricao)
    if not chave_desc or chave_desc in ("MONTAGEM", "CONJUNTO", "SUBCONJUNTO"):
        return None
    chave_nro = _normalizar_chave_nome(numero_peca)
    chaves_alvo = {chave_desc}
    if chave_nro and chave_nro not in chave_desc:
        chaves_alvo.add(f"{chave_desc} {chave_nro}".strip())

    for mat in Material.objects.filter(ativo=True).only("id", "codigo_material", "nome", "tipo_material").order_by("id"):
        chave_mat = _normalizar_chave_nome(mat.nome)
        if chave_mat in chaves_alvo:
            return mat
    return None


def _slug_codigo(texto: str, max_len: int = 24) -> str:
    s = _sem_acentos(texto or "").upper().strip()
    s = s.replace('"', "POL").replace(",", ".").replace("×", "X")
    s = re.sub(r"[^A-Z0-9/\.\-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-/")
    return s[:max_len]


def _garantir_codigo_unico(codigo_base: str) -> str:
    cod = (codigo_base or "").strip().upper()[:140]
    if not cod:
        return ""
    if not Material.objects.filter(codigo_material=cod).exists():
        return cod
    idx = 2
    while Material.objects.filter(codigo_material=f"{cod}-{idx}").exists():
        idx += 1
    return f"{cod}-{idx}"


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

    # Fallback: se o texto de material contém algo relevante além da própria liga
    if material and liga:
        mat_norm = _sem_acentos(material).upper()
        liga_norm = _sem_acentos(liga).upper()
        resto = mat_norm.replace(liga_norm, "").replace("ACO SILICIO", "").replace("ACO CARBONO", "").replace("ACO INOX", "")
        resto = re.sub(r"[\-–—:/,]+", " ", resto).strip()
        if len(resto) >= 3:
            return re.sub(r"\s+", " ", resto)[:40]
    return ""


def sugerir_codigo_interno(
    familia: str,
    descricao: str,
    numero_peca: str = "",
    liga: str = "",
    bitola_comercial: str = "",
    tipo_fixador: str = "",
    rosca: str = "",
    comp_mm: Decimal | None = None,
    norma: str = "",
    especificacao: str = "",
) -> str:
    """
    Gera código sugerido consultando as tabelas LigaMetalicaConfig, NormaTecnica
    e RegraCodificacaoMaterial no banco de dados.
    """
    desc_up = _sem_acentos(descricao or "").upper()
    nro_up = _sem_acentos(numero_peca or "").upper()
    texto_full = f"{desc_up} {nro_up}"
    sigla_liga = obter_sigla_liga(liga, default="GER")

    if familia == "fixador":
        comp_str = ""
        if comp_mm is not None:
            comp_str = (
                f"{comp_mm.normalize():f}".rstrip("0").rstrip(".")
                if "." in f"{comp_mm.normalize():f}"
                else f"{comp_mm.normalize():f}"
            )
        rosca_limpa = re.sub(r"\s+", "", (rosca or "").upper())

        norma_cfg = obter_norma(norma) or buscar_norma_por_texto(texto_full, categoria_lm="fixador")
        regra = identificar_regra_por_texto(texto_full, tipo_material="fixador")
        if not regra and tipo_fixador:
            regra = obter_regra_por_subtipo("fixador", tipo_fixador)

        # Prioriza prefixo/sufixo da NormaTecnica quando presente; senão da RegraCodificacaoMaterial
        if norma_cfg and norma_cfg.get("prefixo_codigo"):
            prefixo = f"FIX-{norma_cfg['prefixo_codigo']}"
            sufixo = norma_cfg.get("sufixo_codigo") or ""
        elif regra:
            prefixo = regra["prefixo"]
            sufixo = regra.get("sufixo") or ""
        else:
            prefixo = "FIX-PN"
            sufixo = ""

        if prefixo == "FIX-AE":
            suf = rosca_limpa or _slug_codigo(desc_up.replace("ANEL ELASTICO", ""), 14)
            return _garantir_codigo_unico(f"FIX-AE-{suf}" if suf else "FIX-AE")

        if prefixo == "FIX-CHV":
            m_dim = re.search(r"(\d+(?:[\.,]\d+)?)\s*[X×]\s*(\d+(?:[\.,]\d+)?)", texto_full)
            if m_dim:
                suf = f"{m_dim.group(1).replace(',', '.')}X{m_dim.group(2).replace(',', '.')}"
            else:
                resto = re.sub(r"\bCHAVETA\b|\bDA\b|\bDO\b|\bDE\b", "", desc_up).strip()
                suf = _slug_codigo(resto, 16)
            return _garantir_codigo_unico(f"FIX-CHV-{suf}" if suf else "FIX-CHV")

        if rosca_limpa:
            corpo = f"{rosca_limpa}X{comp_str}" if comp_str else rosca_limpa
        else:
            corpo = _slug_codigo(desc_up, 16)
        return _garantir_codigo_unico(f"{prefixo}-{corpo}{sufixo}")

    if familia == "chapa":
        regra_ch = obter_regra_por_subtipo("chapa", "")
        pref = regra_ch["prefixo"] if regra_ch else "CH"
        bit_slug = _slug_codigo((bitola_comercial or "").replace(" mm", "MM").replace("MM", "MM"), 12)
        if not bit_slug:
            m_esp = re.match(r"^(?:CHAPA|CH\.?)\s+([0-9\.,/\"']+)", desc_up)
            if m_esp:
                raw_esp = m_esp.group(1)
                bit_slug = _slug_codigo(raw_esp + ("" if ("/" in raw_esp or '"' in raw_esp) else "MM"), 12)
        esp_slug = _slug_codigo(especificacao, 16) if especificacao else ""
        base_cod = f"{pref}-{sigla_liga}-{bit_slug or 'ESP'}"
        if esp_slug:
            base_cod = f"{base_cod}-{esp_slug}"
        return _garantir_codigo_unico(base_cod)

    if familia == "barra_chata":
        regra_bc = obter_regra_por_subtipo("barra_chata", "")
        pref = regra_bc["prefixo"] if regra_bc else "BC"
        m_bc = re.match(r"^(?:BARRA\s+CHATA|B\.?\s*CHATA|BC\.?)\s+([0-9\.,/\"']+)\s*[X×]\s*([0-9\.,/\"']+)", desc_up)
        suf = f"{_slug_codigo(m_bc.group(1), 8)}X{_slug_codigo(m_bc.group(2), 8)}" if m_bc else _slug_codigo(desc_up, 14)
        return _garantir_codigo_unico(f"{pref}-{sigla_liga}-{suf}")

    if familia == "cantoneira":
        regra_ct = obter_regra_por_subtipo("cantoneira", "")
        pref = regra_ct["prefixo"] if regra_ct else "CANT"
        m_ct = re.match(r"^(?:CANTONEIRA|CANT\.?|PERFIL\s+L)\s+([0-9\.,/\"']+)\s*[X×]\s*([0-9\.,/\"']+)", desc_up)
        suf = f"{_slug_codigo(m_ct.group(1), 8)}X{_slug_codigo(m_ct.group(2), 8)}" if m_ct else _slug_codigo(desc_up, 14)
        return _garantir_codigo_unico(f"{pref}-{sigla_liga}-{suf}")

    if familia == "tubo_perfil":
        regra_tp = identificar_regra_por_texto(desc_up, tipo_material="tubo_perfil")
        pref = regra_tp["prefixo"] if regra_tp else "TP-PF"
        suf = _slug_codigo(re.sub(r"\b(?:TUBO|METALON|PERFIL|TARUGO|BARRA|REDONDA|QUADRADA)\b", "", desc_up), 14)
        return _garantir_codigo_unico(f"{pref}-{sigla_liga}-{suf or 'STD'}")

    if familia == "transmissao_movimentacao":
        regra_tm = identificar_regra_por_texto(texto_full, tipo_material="transmissao_movimentacao")
        pref = regra_tm["prefixo"] if regra_tm else "TM-ELM"
        base_ref = nro_up if nro_up and nro_up not in ("-", "—") else re.sub(
            r"\b(?:ROLAMENTO|MANCAL|RETENTOR|VEDACAO|ENGRENAGEM|POLIA|CORREIA|CORRENTE|ACOPLAMENTO|BUCHA|GUIA|LINEAR|DE|DO|DA)\b",
            "",
            desc_up,
        )
        suf = _slug_codigo(base_ref, 16)
        return _garantir_codigo_unico(f"{pref}-{suf or 'STD'}")

    regra_aux = obter_regra_por_subtipo("auxiliar", "")
    pref_aux = regra_aux["prefixo"] if regra_aux else "AUX"
    return _garantir_codigo_unico(f"{pref_aux}-{_slug_codigo(desc_up, 18)}")


def sugerir_cadastro_catalogo(
    descricao: str,
    material: str = "",
    numero_peca: str = "",
    tipo_item_mecanico: str = "",
    bitola_identificada: str = "",
    tem_catalogo: bool = False,
    tem_doc_referencia: bool = False,
) -> dict[str, Any]:
    """
    Quando um item da Lista de Materiais não é um desenho do Organizador e não foi encontrado
    no Catálogo de Materiais, retorna a família sugerida e a URL pré-preenchida de cadastro.
    """
    vazio = {
        "precisa_cadastro_catalogo": False,
        "familia_sugerida": "",
        "familia_sugerida_label": "",
        "codigo_sugerido": "",
        "dados_sugeridos": {},
        "url_cadastro_catalogo": "",
    }
    if tem_catalogo or tem_doc_referencia:
        return vazio

    desc = (descricao or "").strip()
    nro = (numero_peca or "").strip()
    mat = (material or "").strip()
    desc_up = _sem_acentos(desc).upper()
    nro_up = _sem_acentos(nro).upper()

    if not desc:
        return vazio

    # Linhas de cabeçalho/resumo da própria montagem (ex.: POS 1 MONTAGEM sem material nem nº peça)
    if desc_up in ("MONTAGEM", "CONJUNTO", "SUBCONJUNTO") and not nro and not mat:
        return vazio

    # Se Nº DA PEÇA tem cara de código interno de desenho técnico (ex.: DT.2788.003.041), é desenho, não matéria-prima
    if re.match(r"^(?:DT|RT|CRO|PRO|LM|MC)\.[A-Z0-9]+\.\d+\.\d+", nro_up):
        return vazio

    liga = normalizar_liga_metalica(mat)
    texto_full = f"{desc_up} {nro_up}"
    params: dict[str, str] = {"nome": desc}
    if liga:
        params["liga_metalica"] = liga
    if mat:
        params["descricao"] = f"Origem BOM PDF — {desc}" + (f" ({nro})" if nro else "") + f" — Material: {mat}"
    elif nro:
        params["descricao"] = f"Origem BOM PDF — {desc} ({nro})"

    familia = Material.TipoMaterial.AUXILIAR.value
    label = rotulo_tipo_material_catalogo(familia)

    norma_fix_cfg = buscar_norma_por_texto(texto_full, categoria_lm="fixador")
    regra_fix_cfg = identificar_regra_por_texto(texto_full, tipo_material="fixador")
    regra_tm_cfg = identificar_regra_por_texto(texto_full, tipo_material="transmissao_movimentacao")
    regra_tp_cfg = identificar_regra_por_texto(desc_up, tipo_material="tubo_perfil")

    if tipo_item_mecanico == "chapa" or re.match(r"^(?:CHAPA|CH\.?)\s+", desc_up):
        familia = "chapa"
        label = "Chapa Metálica"
        if bitola_identificada:
            params["bitola_comercial"] = bitola_identificada.replace("Chapa ", "").strip()
        m_esp_num = re.search(r"(\d+(?:[\.,]\d+)?)\s*MM\b", f"{desc_up} {bitola_identificada.upper()}")
        if m_esp_num:
            params["espessura_mm"] = m_esp_num.group(1).replace(",", ".")
        espec_var = _extrair_variante_especificacao(mat, desc, liga)
        if espec_var:
            params["especificacao_tecnica"] = espec_var
            if espec_var not in _sem_acentos(params["nome"]).upper():
                params["nome"] = f"{params['nome']} — {espec_var}"[:150]
        from materiais.services.config_service import obter_densidade_liga
        dens_ch = obter_densidade_liga(liga or LigaMetalica.AISI_1020)
        params["densidade_kg_m3"] = f"{dens_ch:.2f}"
        if params.get("espessura_mm"):
            try:
                esp_dec = Decimal(params["espessura_mm"])
                params["peso_especifico_kg_m2"] = f"{((esp_dec / Decimal('1000')) * dens_ch):.3f}"
            except Exception:
                pass
    elif tipo_item_mecanico == "barra_chata" or re.match(r"^(?:BARRA\s+CHATA|B\.?\s*CHATA|BC\.?)\s+", desc_up):
        familia = "barra_chata"
        label = "Barra Chata"
    elif tipo_item_mecanico == "cantoneira" or re.match(r"^(?:CANTONEIRA|CANT\.?|PERFIL\s+L)\s+", desc_up):
        familia = "cantoneira"
        label = "Cantoneira"
    elif norma_fix_cfg or regra_fix_cfg:
        familia = "fixador"
        label = "Fixador"
        rosca, comp_mm, norma = _extrair_rosca_e_comp_fixador(texto_full)
        if norma:
            params["norma"] = norma
            params["nome"] = f"{desc} — {norma}"
        if rosca:
            params["rosca_bitola"] = rosca
        elif "ANEL ELASTICO" in texto_full:
            m_anel = re.search(r"ANEL\s+ELASTICO\s+([EI]\s*\d+)", texto_full)
            if m_anel:
                params["rosca_bitola"] = m_anel.group(1)
        if comp_mm is not None:
            params["comprimento_mm"] = str(comp_mm)
        if norma_fix_cfg and norma_fix_cfg.get("tipo_fixador_padrao"):
            params["tipo_fixador"] = norma_fix_cfg["tipo_fixador_padrao"]
        elif regra_fix_cfg:
            sub = regra_fix_cfg["subtipo"]
            if sub in ("anel_elastico", "chaveta", "pino_chaveta"):
                params["tipo_fixador"] = Fixador.TipoFixador.PINO_CHAVETA
            elif sub == "parafuso_sem_cabeca":
                params["tipo_fixador"] = Fixador.TipoFixador.PARAFUSO_ALLEN
            else:
                params["tipo_fixador"] = sub or Fixador.TipoFixador.PARAFUSO_ALLEN
        else:
            params["tipo_fixador"] = Fixador.TipoFixador.PARAFUSO_ALLEN
    elif regra_tm_cfg or buscar_norma_por_texto(texto_full, categoria_lm="transmissao"):
        familia = "transmissao_movimentacao"
        label = "Transmissão / Movimentação"
        if nro:
            params["codigo_referencia"] = nro
        params["subtipo"] = (regra_tm_cfg["subtipo"] if regra_tm_cfg and regra_tm_cfg.get("subtipo") else "outro")
    elif regra_tp_cfg:
        familia = "tubo_perfil"
        label = "Tubo / Perfil / Barra"

    rosca_cod, comp_cod, norma_cod = _extrair_rosca_e_comp_fixador(texto_full)
    codigo_sugerido = sugerir_codigo_interno(
        familia=familia,
        descricao=desc,
        numero_peca=nro,
        liga=liga,
        bitola_comercial=params.get("bitola_comercial", ""),
        tipo_fixador=params.get("tipo_fixador", ""),
        rosca=params.get("rosca_bitola", "") or rosca_cod,
        comp_mm=comp_cod,
        norma=params.get("norma", "") or norma_cod,
        especificacao=params.get("especificacao_tecnica", ""),
    )
    if codigo_sugerido:
        params["codigo_material"] = codigo_sugerido

    label = rotulo_tipo_material_catalogo(familia) or label
    params["tipo"] = familia
    try:
        base_url = reverse("materiais:material_novo")
    except Exception:
        base_url = "/materiais/novo/"

    return {
        "precisa_cadastro_catalogo": True,
        "familia_sugerida": familia,
        "familia_sugerida_label": label,
        "codigo_sugerido": codigo_sugerido,
        "dados_sugeridos": dict(params),
        "url_cadastro_catalogo": f"{base_url}?{urlencode(params)}",
    }


def _montar_resumo_identificado(
    codigo_interno: str,
    bitola_identificada: str,
    dimensoes_mm: str,
    area_unitaria_m2: Decimal | None,
    comprimento_unitario_m: Decimal | None,
    peso_kg: str,
    material: str,
    qtd: str,
) -> str:
    partes: list[str] = []
    if codigo_interno:
        partes.append(codigo_interno)
    if bitola_identificada:
        partes.append(bitola_identificada)
    if dimensoes_mm:
        partes.append(f"Dimensão(mm) {dimensoes_mm}")
    qtd_num = _parse_qtd_num(qtd)
    if area_unitaria_m2 is not None:
        area_u_str = _fmt_br(area_unitaria_m2, casas=4, strip_zeros=False)
        if qtd_num and qtd_num > 1:
            area_t_str = _fmt_br(area_unitaria_m2 * qtd_num, casas=4, strip_zeros=False)
            partes.append(f"Área {area_u_str} m² (total {area_t_str} m²)")
        else:
            partes.append(f"Área {area_u_str} m²")
    elif comprimento_unitario_m is not None:
        comp_u_str = _fmt_br(comprimento_unitario_m, casas=3, strip_zeros=True)
        if qtd_num and qtd_num > 1:
            comp_t_str = _fmt_br(comprimento_unitario_m * qtd_num, casas=3, strip_zeros=True)
            partes.append(f"Comp. {comp_u_str} m (total {comp_t_str} m)")
        else:
            partes.append(f"Comp. {comp_u_str} m")
    if peso_kg:
        partes.append(f"Peso {peso_kg} kg")
    if material:
        partes.append(f"Material {material}")
    if qtd:
        sufixo = "peça" if qtd_num == 1 else "peças"
        partes.append(f"Quantidade {qtd} {sufixo}")
    return " — ".join(partes)


def buscar_documento_por_numero_peca(numero_peca: str, os_obj=None, mapa_codigos: dict | None = None):
    """
    Resolve o campo `Nº DA PEÇA` de uma montagem (ex.: `DT.2788.003.011=0`, `DT.2788.005.014-R00`)
    para o respectivo `DocumentoItem` cadastrado no Organizador (priorizando a mesma OS).
    """
    raw = (numero_peca or "").strip()
    if not raw or raw in ("-", "—"):
        return None

    from organizador.models import DocumentoItem, _REGEX_CODIGO_E_REVISAO

    # Remove extensão real de arquivo se houver (não usar splitext direto pois `.011=0` parece extensão)
    limpo = re.sub(r"\.(?:pdf|sldprt|sldasm|slddrw|dwg|dxf)$", "", raw, flags=re.IGNORECASE).strip()
    m = _REGEX_CODIGO_E_REVISAO.match(limpo)
    chave = (m.group("codigo") if m else limpo).strip().upper()
    if not chave or "." not in chave:
        return None

    if mapa_codigos is not None:
        return mapa_codigos.get(chave)

    qs_base = DocumentoItem.objects.select_related("item__subconjunto__conjunto__os")
    if os_obj is not None:
        for d in qs_base.filter(item__subconjunto__conjunto__os=os_obj):
            if d.codigo_completo.upper() == chave:
                return d

    for d in qs_base.all():
        if d.codigo_completo.upper() == chave:
            return d
    return None


def construir_mapa_documentos_os(os_obj=None) -> dict:
    """Constrói um dicionário `{CODIGO_UPPER: DocumentoItem}` para resolução rápida em lote."""
    from organizador.models import DocumentoItem

    mapa: dict = {}
    qs = DocumentoItem.objects.select_related("item__subconjunto__conjunto__os")
    if os_obj is not None:
        for d in qs.filter(item__subconjunto__conjunto__os=os_obj):
            mapa[d.codigo_completo.upper()] = d
    return mapa


def classificar_categoria_item(
    descricao: str,
    numero_peca: str = "",
    tipo_item_mecanico: str = "",
    tem_doc_referencia: bool = False,
) -> str:
    """
    Classifica o item da Lista de Materiais em uma das categorias oficiais:
      - 'submontagem': qualquer montagem/subconjunto presente
      - 'peca': peça própria com desenho registrado (DT...)
      - 'fixador': parafusos, porcas, arruelas, anéis elásticos, chavetas comerciais
      - 'transmissao': rolamentos, mancais, retentores, acoplamentos, etc.
      - 'estrutural': chapas, barras chatas, cantoneiras, tubos, perfis, tarugos
      - 'materia_prima': demais famílias do catálogo (elétricas, químicas, térmicas e auxiliares)
    """
    desc_up = _sem_acentos(descricao or "").upper().strip()
    nro_up = _sem_acentos(numero_peca or "").upper().strip()
    texto_full = f"{desc_up} {nro_up}"
    eh_codigo_desenho = bool(re.match(r"^(?:DT|RT|CRO|PRO|LM|MC)\.[A-Z0-9]+\.\d+\.\d+", nro_up))

    cat_por_tipo = categoria_lm_para_tipo_catalogo(tipo_item_mecanico)
    if cat_por_tipo:
        return cat_por_tipo

    if re.match(r"^(?:CHAPA|CH\.?|BARRA\s+CHATA|B\.?\s*CHATA|BC\.?|CANTONEIRA|CANT\.?|PERFIL|TUBO|METALON|TARUGO)\s+", desc_up):
        return "estrutural"

    if not tem_doc_referencia and not eh_codigo_desenho:
        if (
            identificar_regra_por_texto(texto_full, categoria_lm="transmissao")
            or buscar_norma_por_texto(texto_full, categoria_lm="transmissao")
        ):
            return "transmissao"
        if (
            identificar_regra_por_texto(texto_full, categoria_lm="fixador")
            or buscar_norma_por_texto(texto_full, categoria_lm="fixador")
        ):
            return "fixador"
        if (
            identificar_regra_por_texto(texto_full, categoria_lm="materia_prima")
            or buscar_norma_por_texto(texto_full, categoria_lm="materia_prima")
        ):
            return "materia_prima"

    if "MONTAGEM" in desc_up or "CONJUNTO" in desc_up:
        return "submontagem"

    if tem_doc_referencia or eh_codigo_desenho:
        return "peca"

    if tipo_item_mecanico:
        return "materia_prima"
    return "peca"


def calcular_metricas_por_dimensoes(
    dimensoes_mm: str,
    tipo_item_mecanico: str = "",
) -> tuple[Decimal | None, Decimal | None]:
    """
    Recalcula `(area_unitaria_m2, comprimento_unitario_m)` a partir do campo `dimensoes_mm`
    editado pelo usuário (ex.: `1346 × 607`, `Ø 432`, `L = 1200`).
    """
    txt = _sem_acentos(dimensoes_mm or "").upper().strip()
    if not txt:
        return None, None

    # Retangular: 1346 x 607 ou 1346 × 607
    m_rect = re.match(r"^([0-9\.,]+)\s*[X×]\s*([0-9\.,]+)(?:\s*MM)?$", txt)
    if m_rect and tipo_item_mecanico in ("", "chapa"):
        d1 = _parse_medida_mm(m_rect.group(1))
        d2 = _parse_medida_mm(m_rect.group(2))
        if d1 and d2:
            return (d1 * d2 / Decimal("1000000")).quantize(Decimal("0.0001")), None

    # Circular: Ø 432
    m_circ = re.match(r"^[ØO]\s*([0-9\.,]+)(?:\s*MM)?$", txt)
    if m_circ and tipo_item_mecanico in ("", "chapa"):
        diam = _parse_medida_mm(m_circ.group(1))
        if diam:
            area = Decimal(str(math.pi * (float(diam) / 2.0) ** 2 / 1_000_000.0)).quantize(Decimal("0.0001"))
            return area, None

    # Comprimento linear: L = 1200 ou 1200 mm
    m_lin = re.match(r"^(?:L\s*=?\s*)?([0-9\.,]+)(?:\s*MM)?$", txt)
    if m_lin:
        comp = _parse_medida_mm(m_lin.group(1))
        if comp:
            return None, (comp / Decimal("1000")).quantize(Decimal("0.001"))

    return None, None


def identificar_item_mecanico(
    descricao: str,
    material: str = "",
    qtd: str = "",
    peso_kg: str = "",
    numero_peca: str = "",
    os_obj=None,
    mapa_documentos: dict | None = None,
) -> dict[str, Any]:
    """
    Analisa uma linha da Lista de Materiais e retorna o vínculo com o catálogo mecânico,
    com o desenho referenciado (em montagens) e os metadados dimensionais/área/comprimento.
    """
    resultado: dict[str, Any] = {
        "documento_referencia_id": None,
        "documento_referencia_codigo": "",
        "documento_referencia_tem_pdf": False,
        "material_catalogo_id": None,
        "codigo_interno": "",
        "material_catalogo_nome": "",
        "material_catalogo_tipo": "",
        "material_catalogo_tipo_display": "",
        "tipo_item_mecanico": "",
        "categoria_item": "peca",
        "bitola_identificada": "",
        "dimensoes_mm": "",
        "area_unitaria_m2": None,
        "area_total_m2": None,
        "comprimento_unitario_m": None,
        "resumo_identificado": "",
        "precisa_cadastro_catalogo": False,
        "familia_sugerida": "",
        "familia_sugerida_label": "",
        "url_cadastro_catalogo": "",
    }

    def _finalizar(res: dict[str, Any]) -> dict[str, Any]:
        if res.get("material_catalogo_id") and not res.get("material_catalogo_tipo") and res.get("tipo_item_mecanico"):
            res["material_catalogo_tipo"] = res["tipo_item_mecanico"]
            res["material_catalogo_tipo_display"] = rotulo_tipo_material_catalogo(res["tipo_item_mecanico"])
        res["categoria_item"] = classificar_categoria_item(
            descricao=descricao,
            numero_peca=numero_peca,
            tipo_item_mecanico=res.get("tipo_item_mecanico", ""),
            tem_doc_referencia=bool(res.get("documento_referencia_id")),
        )
        sug = sugerir_cadastro_catalogo(
            descricao=descricao,
            material=material,
            numero_peca=numero_peca,
            tipo_item_mecanico=res.get("tipo_item_mecanico", ""),
            bitola_identificada=res.get("bitola_identificada", ""),
            tem_catalogo=bool(res.get("material_catalogo_id")),
            tem_doc_referencia=bool(res.get("documento_referencia_id")),
        )
        res.update(sug)
        return res

    # 0) Verifica se Nº DA PEÇA referencia outro desenho cadastrado no Organizador
    doc_ref = buscar_documento_por_numero_peca(
        numero_peca=numero_peca,
        os_obj=os_obj,
        mapa_codigos=mapa_documentos,
    )
    if doc_ref is not None:
        resultado["documento_referencia_id"] = doc_ref.id
        resultado["documento_referencia_codigo"] = doc_ref.codigo_completo
        resultado["documento_referencia_tem_pdf"] = bool(doc_ref.nome_arquivo_pdf_atual)

    desc = (descricao or "").strip()
    desc_upper = _sem_acentos(desc).upper()
    liga = normalizar_liga_metalica(material)
    qtd_num = _parse_qtd_num(qtd)

    # 1) CHAPA: "CH 9,52x1346x607", "CHAPA 3/8\" x 1346 x 607", "CH 6,35 x Ø432"
    m_chapa_rect = re.match(
        r"^(?:CHAPA|CH\.?)\s+([0-9\.,/\"']+(?:\s*(?:MM|POL))?)\s*[X×]\s*([0-9\.,]+)\s*[X×]\s*([0-9\.,]+)",
        desc_upper,
    )
    if m_chapa_rect:
        esp = _parse_medida_mm(m_chapa_rect.group(1))
        d1 = _parse_medida_mm(m_chapa_rect.group(2))
        d2 = _parse_medida_mm(m_chapa_rect.group(3))
        if esp is not None and d1 is not None and d2 is not None:
            chapa = _buscar_chapa_catalogo(esp, liga)
            bitola = chapa.bitola_comercial if chapa else bitola_comercial_por_espessura(esp)
            area_u = (d1 * d2 / Decimal("1000000")).quantize(Decimal("0.0001"))
            area_t = (area_u * qtd_num).quantize(Decimal("0.0001")) if qtd_num else None
            dim_txt = f"{_fmt_br(d1, casas=2)} × {_fmt_br(d2, casas=2)}"

            resultado["tipo_item_mecanico"] = "chapa"
            resultado["bitola_identificada"] = f"Chapa {bitola}"
            resultado["dimensoes_mm"] = dim_txt
            resultado["area_unitaria_m2"] = area_u
            resultado["area_total_m2"] = area_t
            if chapa:
                resultado["material_catalogo_id"] = chapa.id
                resultado["codigo_interno"] = chapa.codigo_material or ""
                resultado["material_catalogo_nome"] = chapa.nome
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=resultado["bitola_identificada"],
                dimensoes_mm=dim_txt,
                area_unitaria_m2=area_u,
                comprimento_unitario_m=None,
                peso_kg=peso_kg,
                material=material or (chapa.liga_metalica if chapa else ""),
                qtd=qtd,
            )
            return _finalizar(resultado)

    # Chapa circular: "CH 6,35 Ø432" ou "CH 6,35 x Ø432"
    m_chapa_circ = re.match(
        r"^(?:CHAPA|CH\.?)\s+([0-9\.,/\"']+(?:\s*(?:MM|POL))?)\s*(?:[X×]\s*)?[ØO]\s*([0-9\.,]+)",
        desc_upper,
    )
    if m_chapa_circ:
        esp = _parse_medida_mm(m_chapa_circ.group(1))
        diam = _parse_medida_mm(m_chapa_circ.group(2))
        if esp is not None and diam is not None:
            chapa = _buscar_chapa_catalogo(esp, liga)
            bitola = chapa.bitola_comercial if chapa else bitola_comercial_por_espessura(esp)
            area_u = Decimal(str(math.pi * (float(diam) / 2.0) ** 2 / 1_000_000.0)).quantize(Decimal("0.0001"))
            area_t = (area_u * qtd_num).quantize(Decimal("0.0001")) if qtd_num else None
            dim_txt = f"Ø {_fmt_br(diam, casas=2)}"

            resultado["tipo_item_mecanico"] = "chapa"
            resultado["bitola_identificada"] = f"Chapa {bitola}"
            resultado["dimensoes_mm"] = dim_txt
            resultado["area_unitaria_m2"] = area_u
            resultado["area_total_m2"] = area_t
            if chapa:
                resultado["material_catalogo_id"] = chapa.id
                resultado["codigo_interno"] = chapa.codigo_material or ""
                resultado["material_catalogo_nome"] = chapa.nome
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=resultado["bitola_identificada"],
                dimensoes_mm=dim_txt,
                area_unitaria_m2=area_u,
                comprimento_unitario_m=None,
                peso_kg=peso_kg,
                material=material or (chapa.liga_metalica if chapa else ""),
                qtd=qtd,
            )
            return _finalizar(resultado)

    # 2) BARRA CHATA: "BC 6,35x50,8x1200" ou "BARRA CHATA 1/4\"x2\"x600"
    m_bc = re.match(
        r"^(?:BARRA\s+CHATA|B\.?\s*CHATA|BC\.?)\s+([0-9\.,/\"']+)\s*[X×]\s*([0-9\.,/\"']+)\s*(?:[X×]\s*([0-9\.,]+))?",
        desc_upper,
    )
    if m_bc:
        m1 = _parse_medida_mm(m_bc.group(1))
        m2 = _parse_medida_mm(m_bc.group(2))
        comp_mm = _parse_medida_mm(m_bc.group(3)) if m_bc.group(3) else None
        if m1 is not None and m2 is not None:
            esp, larg = (m1, m2) if m1 <= m2 else (m2, m1)
            bc = _buscar_barra_chata_catalogo(esp, larg, liga)
            bitola = bc.bitola_comercial if bc and bc.bitola_comercial else f"{_fmt_br(esp, 2)} × {_fmt_br(larg, 2)} mm"
            comp_m = (comp_mm / Decimal("1000")).quantize(Decimal("0.001")) if comp_mm else None
            dim_txt = f"L = {_fmt_br(comp_mm, 2)}" if comp_mm else f"{_fmt_br(esp, 2)} × {_fmt_br(larg, 2)}"

            resultado["tipo_item_mecanico"] = "barra_chata"
            resultado["bitola_identificada"] = f"Barra Chata {bitola}"
            resultado["dimensoes_mm"] = dim_txt
            resultado["comprimento_unitario_m"] = comp_m
            if bc:
                resultado["material_catalogo_id"] = bc.id
                resultado["codigo_interno"] = bc.codigo_material or ""
                resultado["material_catalogo_nome"] = bc.nome
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=resultado["bitola_identificada"],
                dimensoes_mm=dim_txt,
                area_unitaria_m2=None,
                comprimento_unitario_m=comp_m,
                peso_kg=peso_kg,
                material=material or (bc.liga_metalica if bc else ""),
                qtd=qtd,
            )
            return _finalizar(resultado)

    # 3) CANTONEIRA: "CANT 50,8x50,8x6,35x1000" ou "CANTONEIRA 2\"x1/4\"x1200"
    m_cant = re.match(
        r"^(?:CANTONEIRA|CANT\.?|PERFIL\s+L)\s+([0-9\.,/\"']+)\s*[X×]\s*([0-9\.,/\"']+)\s*(?:[X×]\s*([0-9\.,/\"']+))?\s*(?:[X×]\s*([0-9\.,]+))?",
        desc_upper,
    )
    if m_cant:
        vals = [_parse_medida_mm(g) for g in m_cant.groups() if g]
        vals = [v for v in vals if v is not None]
        if len(vals) >= 2:
            if len(vals) == 4:
                aba, esp, comp_mm = vals[0], vals[2], vals[3]
            elif len(vals) == 3:
                # Pode ser aba x aba x esp ou aba x esp x comp
                if vals[0] == vals[1]:
                    aba, esp, comp_mm = vals[0], vals[2], None
                else:
                    aba, esp, comp_mm = vals[0], vals[1], vals[2]
            else:
                aba, esp, comp_mm = vals[0], vals[1], None

            ct = _buscar_cantoneira_catalogo(aba, esp, liga)
            bitola = ct.bitola_comercial if ct and ct.bitola_comercial else f"{_fmt_br(aba, 2)} × {_fmt_br(esp, 2)} mm"
            comp_m = (comp_mm / Decimal("1000")).quantize(Decimal("0.001")) if comp_mm else None
            dim_txt = f"L = {_fmt_br(comp_mm, 2)}" if comp_mm else ""

            resultado["tipo_item_mecanico"] = "cantoneira"
            resultado["bitola_identificada"] = f"Cantoneira {bitola}"
            resultado["dimensoes_mm"] = dim_txt
            resultado["comprimento_unitario_m"] = comp_m
            if ct:
                resultado["material_catalogo_id"] = ct.id
                resultado["codigo_interno"] = ct.codigo_material or ""
                resultado["material_catalogo_nome"] = ct.nome
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=resultado["bitola_identificada"],
                dimensoes_mm=dim_txt,
                area_unitaria_m2=None,
                comprimento_unitario_m=comp_m,
                peso_kg=peso_kg,
                material=material or (ct.liga_metalica if ct else ""),
                qtd=qtd,
            )
            return _finalizar(resultado)

    # 4) FIXADOR (Parafuso, Arruela, Porca, Prisioneiro, Anel Elástico, Chaveta)
    if any(
        p in desc_upper
        for p in ("PARAFUSO", "ARRUELA", "PORCA", "PRISIONEIRO", "ANEL ELASTICO", "CHAVETA")
    ) or re.search(
        r"\b(?:ISO\s*4762|ISO\s*10642|DIN\s*912|DIN\s*916|DIN\s*933|DIN\s*125|DIN\s*471|DIN\s*472)\b",
        _sem_acentos(numero_peca or "").upper(),
    ):
        fix = _buscar_fixador_catalogo(desc, numero_peca)
        if fix:
            resultado["tipo_item_mecanico"] = "fixador"
            resultado["material_catalogo_id"] = fix.id
            resultado["codigo_interno"] = fix.codigo_material or ""
            resultado["material_catalogo_nome"] = fix.nome
            comp_txt = f" × {_fmt_br(fix.comprimento_mm, 2)} mm" if fix.comprimento_mm else ""
            norma_txt = f" ({fix.norma})" if fix.norma else ""
            resultado["bitola_identificada"] = f"{fix.nome}" if not fix.comprimento_mm and "ANEL" in desc_upper else f"{fix.get_tipo_fixador_display()} {fix.rosca_bitola}{comp_txt}{norma_txt}"
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=resultado["bitola_identificada"],
                dimensoes_mm="",
                area_unitaria_m2=None,
                comprimento_unitario_m=None,
                peso_kg=peso_kg,
                material=material,
                qtd=qtd,
            )
            return _finalizar(resultado)

    # 5) FALLBACK GERAL: busca por nome normalizado em qualquer família do Catálogo de Materiais
    if not resultado["documento_referencia_id"]:
        mat_cat = _buscar_material_por_nome(desc, numero_peca)
        if mat_cat:
            resultado["tipo_item_mecanico"] = mat_cat.tipo_material
            resultado["material_catalogo_id"] = mat_cat.id
            resultado["codigo_interno"] = mat_cat.codigo_material or ""
            resultado["material_catalogo_nome"] = mat_cat.nome
            resultado["bitola_identificada"] = mat_cat.nome
            resultado["resumo_identificado"] = _montar_resumo_identificado(
                codigo_interno=resultado["codigo_interno"],
                bitola_identificada=mat_cat.nome,
                dimensoes_mm="",
                area_unitaria_m2=None,
                comprimento_unitario_m=None,
                peso_kg=peso_kg,
                material=material,
                qtd=qtd,
            )
            return _finalizar(resultado)

    return _finalizar(resultado)
