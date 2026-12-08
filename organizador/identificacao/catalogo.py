"""
Busca de materiais mecânicos no catálogo, geração e garantia de unicidade
de código interno e montagem de sugestões pré-preenchidas de cadastro.
"""

from __future__ import annotations

import re
from decimal import Decimal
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
)
from materiais.services.config_service import (
    buscar_norma_por_texto,
    identificar_regra_por_texto,
    obter_densidade_liga,
    obter_norma,
    obter_regra_por_subtipo,
    obter_sigla_liga,
)

from .normalizacao import (
    _extrair_rosca_e_comp_fixador,
    _extrair_variante_especificacao,
    _normalizar_chave_nome,
    _sem_acentos,
    _slug_codigo,
    normalizar_liga_metalica,
    rotulo_tipo_material_catalogo,
)


def _buscar_chapa_catalogo(esp_mm: Decimal, liga: str) -> Chapa | None:
    qs = Chapa.objects.filter(ativo=True)
    candidatos = list(qs.filter(liga_metalica=liga)) if liga else []
    if not candidatos:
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


def _buscar_fixador_catalogo(descricao: str, numero_peca: str) -> Fixador | None:
    texto_full = _sem_acentos(f"{descricao} {numero_peca}").upper()
    rosca, comp_mm, norma = _extrair_rosca_e_comp_fixador(texto_full)
    if not rosca:
        return None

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

    if desc_up in ("MONTAGEM", "CONJUNTO", "SUBCONJUNTO") and not nro and not mat:
        return vazio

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
