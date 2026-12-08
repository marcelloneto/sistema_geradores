"""
Extração automática de Lista de Materiais (BOM) a partir de PDFs de desenhos técnicos
da Insight Energy usando recorte cirúrgico por formato (A3 / A4, padrão 180 DPI) e a
cadeia de modelos definida em `CADEIA_MODELOS_LM`.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Any

import pypdfium2 as pdfium
from google import genai
from PIL import Image

logger = logging.getLogger(__name__)


# Cadeia priorizada para mínimo consumo de tokens mantendo 100% de precisão OCR:
# 1º Gemma 4 26B MoE (minimal) -> 2º Gemma 4 31B (minimal) -> 3º Gemini 4 Hydrogen (low)
# Timeouts curtos por modelo evitam travamentos longos (fall back imediato se um modelo enfileirar).
CADEIA_MODELOS_LM: tuple[dict[str, Any], ...] = (
    {
        "model": "gemma-4-26b-a4b-it",
        "label": "Gemma 4 26B (primário)",
        "generation_config": {"thinking_level": "minimal"},
        "timeout": 22.0,
    },
    {
        "model": "gemma-4-31b-it",
        "label": "Gemma 4 31B (secundário)",
        "generation_config": {"thinking_level": "minimal"},
        "timeout": 20.0,
    },
    {
        "model": "gemini-4-hydrogen",
        "label": "Gemini 4 Hydrogen (low)",
        "generation_config": {"thinking_level": "low"},
        "resolution": "medium",
        "timeout": 40.0,
    },
)
MODELO_GEMINI_PADRAO = CADEIA_MODELOS_LM[0]["model"]


@dataclass
class ResultadoRecortePDF:
    formato: str  # "A3" ou "A4"
    tipo_sugerido: str  # "montagem" ou "peca"
    total_paginas: int
    pagina_analisada: int
    largura_mm: float
    altura_mm: float
    png_bytes: bytes
    largura_crop_px: int
    altura_crop_px: int
    area_relativa_pct: float
    box_fracao: tuple[float, float, float, float]  # (x0, y0, x1, y1) em frações da página


def _extrair_texto_pagina_pdfium(page) -> str:
    """Extrai o texto vetorial da página via PDFium (C++, ~10ms, nunca trava em PDFs CAD complexos)."""
    try:
        tp = page.get_textpage()
        try:
            return (tp.get_text_bounded() or "").upper()
        finally:
            tp.close()
    except Exception:
        return ""


def detectar_formato_e_tipo(
    largura_mm: float,
    altura_mm: float,
    texto_pagina: str,
) -> tuple[str, str, bool]:
    """
    Determina:
    - formato: 'A3' (folha paisagem / legenda na metade direita) ou 'A4' (folha retrato / legenda na largura total)
    - tipo_sugerido: 'montagem' (possui coluna Nº DA PEÇA) ou 'peca' (5 colunas sem Nº DA PEÇA)
    - tem_camada_texto: indica se o PDF possui texto vetorial confiável para otimizar ainda mais o recorte vertical
    """
    texto_limpo = (texto_pagina or "").upper()
    tem_camada_texto = len(texto_limpo.strip()) >= 40

    # Orientação é o indicador físico mais confiável (mesmo quando um A3 é exportado escalado em 297x210 mm)
    if largura_mm > altura_mm * 1.05:
        formato = "A3"
    else:
        formato = "A4"

    # Na tabela padrão Insight Energy, desenhos de montagem têm a coluna "Nº DA PEÇA"
    eh_montagem = any(
        marcador in texto_limpo
        for marcador in ("Nº DA PEÇA", "N° DA PEÇA", "N.º DA PEÇA", "DA PEÇA", "DA PECA")
    )
    tipo_sugerido = "montagem" if eh_montagem else "peca"

    return formato, tipo_sugerido, tem_camada_texto


def recortar_tabela_lm_pdf(
    caminho_pdf: str,
    pagina: int = 1,
    forcar_formato: str | None = None,
    forcar_tipo: str | None = None,
    dpi: int = 180,
) -> ResultadoRecortePDF:
    """
    Renderiza a página do PDF e recorta estritamente a região da tabela de Lista de Materiais
    acima da legenda, reduzindo drasticamente o consumo de tokens na análise multimodal.
    """
    if not caminho_pdf or not os.path.isfile(caminho_pdf):
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho_pdf}")

    doc = pdfium.PdfDocument(caminho_pdf)
    try:
        total_paginas = len(doc)
        if total_paginas == 0:
            raise ValueError("O PDF informado não possui páginas.")

        # A Lista de Materiais está sempre na página 1 por padrão (mesmo em PDFs multipágina)
        idx = max(0, min(int(pagina or 1) - 1, total_paginas - 1))
        page = doc[idx]
        w_pts, h_pts = page.get_size()
        largura_mm = round(w_pts * 25.4 / 72.0, 1)
        altura_mm = round(h_pts * 25.4 / 72.0, 1)

        texto_pagina = _extrair_texto_pagina_pdfium(page)
        formato_det, tipo_det, tem_texto = detectar_formato_e_tipo(largura_mm, altura_mm, texto_pagina)

        formato = (forcar_formato or formato_det).upper()
        if formato not in ("A3", "A4"):
            formato = formato_det

        tipo_sugerido = (forcar_tipo or tipo_det).lower()
        if tipo_sugerido not in ("montagem", "peca"):
            tipo_sugerido = tipo_det

        # Renderiza na resolução configurada (padrão 180 DPI) para leitura nítida de vírgulas, códigos e dimensões
        scale = dpi / 72.0
        bitmap = page.render(scale=scale)
        pil_img: Image.Image = bitmap.to_pil()
        if pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")
        page.close()
    finally:
        doc.close()

    img_w, img_h = pil_img.size

    # Coordenadas cirúrgicas (x0, y0, x1, y1) em fração da imagem renderizada:
    # A legenda da Insight Energy ocupa aproximadamente os 19% inferiores (y ≈ 0.81..1.00).
    if formato == "A3":
        # A3 (paisagem): tabela alinhada na metade direita, logo acima da legenda
        x0, x1 = 0.515, 0.995
        if tipo_sugerido == "peca" and tem_texto and not forcar_tipo:
            # Peça tem normalmente 1 a 4 linhas imediatamente acima da legenda
            y0, y1 = 0.64, 0.835
        else:
            # Montagem (ou PDF escaneado): pode crescer bastante acima da legenda (abaixo do quadro de tolerâncias)
            y0, y1 = 0.11, 0.835
    else:
        # A4 (retrato): tabela na largura útil inteira (à direita da faixa vertical de direitos autorais) acima da legenda
        x0, x1 = 0.085, 0.995
        if tipo_sugerido == "peca" and tem_texto and not forcar_tipo:
            y0, y1 = 0.70, 0.835
        else:
            y0, y1 = 0.36, 0.835

    left = max(0, int(round(img_w * x0)))
    top = max(0, int(round(img_h * y0)))
    right = min(img_w, int(round(img_w * x1)))
    bottom = min(img_h, int(round(img_h * y1)))

    crop = pil_img.crop((left, top, right, bottom))

    # Limita largura máxima a 1400px para manter nitidez de OCR economizando tokens
    max_w = 1400
    if crop.width > max_w:
        ratio = max_w / float(crop.width)
        crop = crop.resize((max_w, max(1, int(round(crop.height * ratio)))), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    crop.save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()

    area_pct = round(((right - left) * (bottom - top)) / float(img_w * img_h) * 100.0, 1)

    return ResultadoRecortePDF(
        formato=formato,
        tipo_sugerido=tipo_sugerido,
        total_paginas=total_paginas,
        pagina_analisada=idx + 1,
        largura_mm=largura_mm,
        altura_mm=altura_mm,
        png_bytes=png_bytes,
        largura_crop_px=crop.width,
        altura_crop_px=crop.height,
        area_relativa_pct=area_pct,
        box_fracao=(x0, y0, x1, y1),
    )


_SCHEMA_LISTA_MATERIAL: dict[str, Any] = {
    "type": "object",
    "properties": {
        "tipo_desenho": {"type": "string", "enum": ["montagem", "peca"]},
        "itens": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "pos": {"type": "string"},
                    "qtd": {"type": "string"},
                    "descricao": {"type": "string"},
                    "numero_peca": {"type": "string"},
                    "material": {"type": "string"},
                    "peso_kg": {"type": "string"},
                },
                "required": ["pos", "qtd", "descricao", "numero_peca", "material", "peso_kg"],
            },
        },
        "observacoes": {"type": "string"},
    },
    "required": ["tipo_desenho", "itens", "observacoes"],
}


def _selecionar_cadeia_modelos(forcar_modelo: str | None) -> list[dict[str, Any]]:
    alvo = (forcar_modelo or "").strip().lower()
    if alvo:
        for cfg in CADEIA_MODELOS_LM:
            if cfg["model"].lower() == alvo:
                return [cfg]
    return list(CADEIA_MODELOS_LM)


def extrair_lista_materiais_pdf(
    caminho_pdf: str,
    pagina: int = 1,
    forcar_formato: str | None = None,
    forcar_tipo: str | None = None,
    forcar_modelo: str | None = None,
    os_obj=None,
) -> dict[str, Any]:
    """
    Executa o pipeline completo com economia máxima de tokens:
    1) Detecta A3/A4 e Peça/Montagem e recorta apenas a área da tabela acima da legenda.
    2) Tenta em cascata: Gemma 4 26B (minimal) -> Gemma 4 31B (minimal) -> Gemini 4 Hydrogen (low).
    3) Enriquece itens mecânicos (chapa/barra/cantoneira/fixador) com código interno do catálogo.
    """
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError(
            "Chave GEMINI_API_KEY não configurada no arquivo .env do servidor."
        )

    recorte = recortar_tabela_lm_pdf(
        caminho_pdf=caminho_pdf,
        pagina=pagina,
        forcar_formato=forcar_formato,
        forcar_tipo=forcar_tipo,
    )

    prompt = (
        f"Extraia APENAS a tabela de Lista de Materiais acima da legenda ({recorte.formato}, pista: {recorte.tipo_sugerido}). "
        "Se houver coluna 'Nº DA PEÇA' (6 colunas), tipo_desenho='montagem'; senão (5 colunas) 'peca' com numero_peca=''. "
        "Ordene por POS. crescente, preserve códigos/dimensões/vírgulas exatamente, troque '-' por ''."
    )

    img_b64 = base64.b64encode(recorte.png_bytes).decode("ascii")
    client = genai.Client(api_key=api_key)
    cadeia = _selecionar_cadeia_modelos(forcar_modelo)

    interaction = None
    dados: dict[str, Any] | None = None
    modelo_usado = ""
    modelo_usado_label = ""
    erros_tentativas: list[str] = []
    tentativas_modelos: list[dict[str, Any]] = []

    for ordem_tentativa, cfg in enumerate(cadeia, start=1):
        modelo_atual = cfg["model"]
        label_atual = cfg.get("label") or modelo_atual
        t_inicio = time.perf_counter()
        img_part: dict[str, Any] = {
            "type": "image",
            "data": img_b64,
            "mime_type": "image/png",
        }
        if cfg.get("resolution"):
            img_part["resolution"] = cfg["resolution"]

        kwargs: dict[str, Any] = {
            "model": modelo_atual,
            "input": [{"type": "text", "text": prompt}, img_part],
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": _SCHEMA_LISTA_MATERIAL,
            },
            "store": False,
            "timeout": float(cfg.get("timeout", 30.0)),
        }
        if cfg.get("generation_config"):
            kwargs["generation_config"] = cfg["generation_config"]

        try:
            inter = client.interactions.create(**kwargs)
            raw_text = (inter.output_text or "").strip()
            if not raw_text:
                raise RuntimeError("resposta vazia")
            parsed = json.loads(raw_text)
            itens_brutos = parsed.get("itens") or []
            duracao_ms = int((time.perf_counter() - t_inicio) * 1000)
            # Se vier lista vazia e ainda houver modelo de fallback na cadeia, tenta o próximo
            if not itens_brutos and len(cadeia) > 1 and cfg is not cadeia[-1]:
                motivo_vazio = "nenhum item detectado"
                erros_tentativas.append(f"{modelo_atual}: {motivo_vazio}")
                tentativas_modelos.append(
                    {
                        "ordem": ordem_tentativa,
                        "model": modelo_atual,
                        "label": label_atual,
                        "status": "falha",
                        "motivo": motivo_vazio,
                        "duracao_ms": duracao_ms,
                    }
                )
                continue
            interaction = inter
            dados = parsed
            modelo_usado = modelo_atual
            modelo_usado_label = label_atual
            tentativas_modelos.append(
                {
                    "ordem": ordem_tentativa,
                    "model": modelo_atual,
                    "label": label_atual,
                    "status": "sucesso",
                    "motivo": "",
                    "duracao_ms": duracao_ms,
                }
            )
            break
        except Exception as exc:
            duracao_ms = int((time.perf_counter() - t_inicio) * 1000)
            motivo_erro = str(exc).strip() or exc.__class__.__name__
            erros_tentativas.append(f"{modelo_atual}: {motivo_erro}")
            tentativas_modelos.append(
                {
                    "ordem": ordem_tentativa,
                    "model": modelo_atual,
                    "label": label_atual,
                    "status": "falha",
                    "motivo": motivo_erro[:240],
                    "duracao_ms": duracao_ms,
                }
            )

    if dados is None or interaction is None:
        resumo_erros = " | ".join(erros_tentativas) or "nenhum modelo respondeu"
        raise RuntimeError(f"Falha em todos os modelos de extração ({resumo_erros}).")

    tipo_final = (dados.get("tipo_desenho") or recorte.tipo_sugerido).lower()
    if tipo_final not in ("montagem", "peca"):
        tipo_final = recorte.tipo_sugerido

    itens_limpos: list[dict[str, str]] = []
    vistos_linhas: set[tuple[str, str, str]] = set()
    for item in dados.get("itens") or []:
        if not isinstance(item, dict):
            continue
        limpo = {
            "pos": str(item.get("pos") or "").strip(),
            "qtd": str(item.get("qtd") or "").strip(),
            "descricao": str(item.get("descricao") or "").strip(),
            "numero_peca": str(item.get("numero_peca") or "").strip(),
            "material": str(item.get("material") or "").strip(),
            "peso_kg": str(item.get("peso_kg") or "").strip(),
        }
        # Normaliza traços vazios
        for campo in ("numero_peca", "material", "peso_kg"):
            if limpo[campo] in ("-", "—", "–"):
                limpo[campo] = ""
        if tipo_final == "peca":
            limpo["numero_peca"] = ""
        chave_dedup = (limpo["pos"].upper(), limpo["descricao"].upper(), limpo["numero_peca"].upper())
        if any(limpo.values()) and chave_dedup not in vistos_linhas:
            vistos_linhas.add(chave_dedup)
            itens_limpos.append(limpo)

    # Ordena numericamente por POS quando possível
    def _chave_pos(it: dict[str, str]) -> tuple[int, str]:
        p = it.get("pos", "")
        return (int(p), p) if p.isdigit() else (999999, p)

    itens_limpos.sort(key=_chave_pos)

    # Enriquece cada item extraído com identificação mecânica e vínculo com desenhos cadastrados
    try:
        from .identificador_mecanico import construir_mapa_documentos_os, identificar_item_mecanico
        mapa_docs = construir_mapa_documentos_os(os_obj) if os_obj is not None else None
        for it in itens_limpos:
            ident = identificar_item_mecanico(
                descricao=it.get("descricao", ""),
                material=it.get("material", ""),
                qtd=it.get("qtd", ""),
                peso_kg=it.get("peso_kg", ""),
                numero_peca=it.get("numero_peca", ""),
                os_obj=os_obj,
                mapa_documentos=mapa_docs,
            )
            it["documento_referencia_id"] = ident["documento_referencia_id"]
            it["documento_referencia_codigo"] = ident["documento_referencia_codigo"]
            it["material_catalogo_id"] = ident["material_catalogo_id"]
            it["material_catalogo_nome"] = ident["material_catalogo_nome"]
            it["material_catalogo_tipo"] = ident.get("material_catalogo_tipo", "")
            it["material_catalogo_tipo_display"] = ident.get("material_catalogo_tipo_display", "")
            it["codigo_interno"] = ident["codigo_interno"]
            it["tipo_item_mecanico"] = ident["tipo_item_mecanico"]
            it["categoria_item"] = ident["categoria_item"]
            it["bitola_identificada"] = ident["bitola_identificada"]
            it["dimensoes_mm"] = ident["dimensoes_mm"]
            # Quando houver material encontrado no catálogo, exibe o nome oficial do banco em `descricao`
            # preservando as dimensões separadas em `dimensoes_mm`
            if ident["material_catalogo_nome"]:
                it["descricao_pdf"] = it.get("descricao", "")
                it["descricao"] = ident["material_catalogo_nome"]
            it["area_unitaria_m2"] = (
                f"{ident['area_unitaria_m2']:.4f}".replace(".", ",")
                if ident["area_unitaria_m2"] is not None
                else ""
            )
            it["area_total_m2"] = (
                f"{ident['area_total_m2']:.4f}".replace(".", ",")
                if ident["area_total_m2"] is not None
                else ""
            )
            it["comprimento_unitario_m"] = (
                f"{ident['comprimento_unitario_m']:.3f}".rstrip("0").rstrip(".").replace(".", ",")
                if ident["comprimento_unitario_m"] is not None
                else ""
            )
            it["resumo_identificado"] = ident["resumo_identificado"]
            it["precisa_cadastro_catalogo"] = ident["precisa_cadastro_catalogo"]
            it["familia_sugerida_label"] = ident["familia_sugerida_label"]
            it["codigo_sugerido"] = ident.get("codigo_sugerido", "")
            it["dados_sugeridos"] = ident.get("dados_sugeridos") or {}
            it["url_cadastro_catalogo"] = ident["url_cadastro_catalogo"]
    except Exception:
        logger.warning("Falha ao enriquecer itens mecânicos extraídos da LM.", exc_info=True)

    usage_info: dict[str, int | None] = {
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
    }
    usage = getattr(interaction, "usage", None)
    if usage is not None:
        usage_info["input_tokens"] = getattr(usage, "total_input_tokens", None) or getattr(usage, "input_tokens", None)
        usage_info["output_tokens"] = getattr(usage, "total_output_tokens", None) or getattr(usage, "output_tokens", None)
        usage_info["total_tokens"] = getattr(usage, "total_tokens", None)

    return {
        "modelo": modelo_usado or MODELO_GEMINI_PADRAO,
        "modelo_label": modelo_usado_label or modelo_usado or MODELO_GEMINI_PADRAO,
        "modo_cascata": len(cadeia) > 1,
        "executou_fallback": len(erros_tentativas) > 0,
        "fallbacks_acionados": erros_tentativas,
        "tentativas_modelos": tentativas_modelos,
        "formato": recorte.formato,
        "tipo_desenho": tipo_final,
        "tipo_desenho_display": "Montagem" if tipo_final == "montagem" else "Peça",
        "pagina_analisada": recorte.pagina_analisada,
        "total_paginas": recorte.total_paginas,
        "largura_mm": recorte.largura_mm,
        "altura_mm": recorte.altura_mm,
        "crop_largura_px": recorte.largura_crop_px,
        "crop_altura_px": recorte.altura_crop_px,
        "area_recorte_pct": recorte.area_relativa_pct,
        "preview_recorte_data_url": f"data:image/png;base64,{img_b64}",
        "itens": itens_limpos,
        "observacoes": str(dados.get("observacoes") or "").strip(),
        "usage": usage_info,
    }
