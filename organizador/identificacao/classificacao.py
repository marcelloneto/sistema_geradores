"""
Classificação do tipo de item da Lista de Materiais, cálculo de métricas
dimensionais, montagem de resumo e identificação final do item mecânico.
"""

from __future__ import annotations

import math
import re
from decimal import Decimal
from typing import Any

from materiais.services.config_service import (
    buscar_norma_por_texto,
    identificar_regra_por_texto,
)

from .catalogo import (
    _buscar_barra_chata_catalogo,
    _buscar_cantoneira_catalogo,
    _buscar_chapa_catalogo,
    _buscar_fixador_catalogo,
    _buscar_material_por_nome,
    sugerir_cadastro_catalogo,
)
from .documentos import buscar_documento_por_numero_peca
from .normalizacao import (
    _fmt_br,
    _parse_medida_mm,
    _parse_qtd_num,
    _sem_acentos,
    bitola_comercial_por_espessura,
    categoria_lm_para_tipo_catalogo,
    normalizar_liga_metalica,
    rotulo_tipo_material_catalogo,
)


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

    m_rect = re.match(r"^([0-9\.,]+)\s*[X×]\s*([0-9\.,]+)(?:\s*MM)?$", txt)
    if m_rect and tipo_item_mecanico in ("", "chapa"):
        d1 = _parse_medida_mm(m_rect.group(1))
        d2 = _parse_medida_mm(m_rect.group(2))
        if d1 and d2:
            return (d1 * d2 / Decimal("1000000")).quantize(Decimal("0.0001")), None

    m_circ = re.match(r"^[ØO]\s*([0-9\.,]+)(?:\s*MM)?$", txt)
    if m_circ and tipo_item_mecanico in ("", "chapa"):
        diam = _parse_medida_mm(m_circ.group(1))
        if diam:
            area = Decimal(str(math.pi * (float(diam) / 2.0) ** 2 / 1_000_000.0)).quantize(Decimal("0.0001"))
            return area, None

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
