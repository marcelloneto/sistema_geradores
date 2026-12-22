"""
Base estrutural para geração de Relatório Fotográfico em PDF.

Este módulo já coleta os dados estruturados da OS/serviços/fotos e gera um PDF
rascunho funcional via ReportLab. Os parâmetros de layout (`ConfiguracaoRelatorioFotos`)
e o renderizador foram isolados para facilitar a adequação futura ao padrão
visual oficial da empresa (logotipo, cabeçalho/rodapé institucional, código de
documento, revisão e assinaturas).
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from django.core.exceptions import ValidationError
from django.utils import timezone
from PIL import Image, ImageOps

from fotos.constants import ETAPAS
from fotos.models import FotoOS
from fotos.services.storage_service import caminho_contido


_ROTULOS_ETAPA = dict(ETAPAS)


@dataclass(frozen=True)
class ConfiguracaoRelatorioFotos:
    """Parâmetros de conteúdo e layout (ponto de extensão para o padrão da empresa)."""

    titulo: str = "Relatório Fotográfico"
    subtitulo: str = "Rascunho preliminar — layout sujeito à adequação institucional"
    apenas_destaques: bool = False
    servico_id: int | None = None
    foto_ids: tuple[int, ...] | None = None
    fotos_por_pagina: int = 4  # 2 ou 4
    incluir_legenda: bool = True
    incluir_fotografo: bool = True
    incluir_etapa: bool = True
    metadados_empresa: dict[str, Any] = field(default_factory=dict)


def coletar_dados_relatorio_os(ordem_servico, config: ConfiguracaoRelatorioFotos | None = None) -> dict[str, Any]:
    """
    Reúne os dados prontos para renderização de relatório (ReportLab ou HTML/PDF).
    Considera apenas imagens existentes no disco; vídeos são contabilizados à parte.
    """
    cfg = config or ConfiguracaoRelatorioFotos()
    qs = (
        FotoOS.objects.filter(servico__ordem_servico=ordem_servico)
        .select_related("servico")
        .order_by("servico__nome_normalizado", "data_referencia", "sequencial_dia", "id")
    )
    if cfg.servico_id is not None:
        qs = qs.filter(servico_id=cfg.servico_id)
    if cfg.apenas_destaques:
        qs = qs.filter(destaque_relatorio=True)
    if cfg.foto_ids is not None:
        qs = qs.filter(pk__in=cfg.foto_ids)

    servicos_mapa: dict[int, dict[str, Any]] = {}
    videos_ignorados = 0
    total_imagens = 0

    for foto in qs:
        if foto.tipo_midia != "imagem":
            videos_ignorados += 1
            continue
        caminho = caminho_contido(foto.caminho_arquivo)
        if not Path(caminho).is_file():
            continue
        bloco = servicos_mapa.setdefault(
            foto.servico_id,
            {
                "servico_id": foto.servico_id,
                "nome": foto.servico.nome,
                "descricao": foto.servico.descricao,
                "fotos": [],
            },
        )
        bloco["fotos"].append(
            {
                "id": foto.pk,
                "nome_arquivo": foto.nome_arquivo,
                "caminho_arquivo": caminho,
                "data_referencia": foto.data_referencia,
                "etapa": _ROTULOS_ETAPA.get(foto.etapa, foto.etapa) if foto.etapa else "",
                "fotografo_nome": foto.fotografo_nome or "",
                "legenda": foto.legenda or "",
                "destaque_relatorio": foto.destaque_relatorio,
            }
        )
        total_imagens += 1

    return {
        "os": {
            "id": ordem_servico.pk,
            "numero": ordem_servico.numero,
            "nome": ordem_servico.nome,
            "cliente": ordem_servico.cliente.nome if ordem_servico.cliente_id else "",
            "unidade": ordem_servico.unidade_fabril or "",
            "usinas": [usina.nome for usina in ordem_servico.usinas_escopo],
        },
        "emitido_em": timezone.localtime(),
        "total_imagens": total_imagens,
        "videos_ignorados": videos_ignorados,
        "servicos": list(servicos_mapa.values()),
    }


def _carregar_imagem_para_pdf(caminho: str, max_px: int = 1200) -> io.BytesIO:
    with Image.open(caminho) as img:
        orientada = ImageOps.exif_transpose(img).convert("RGB")
        orientada.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        saida = io.BytesIO()
        orientada.save(saida, format="JPEG", quality=85, optimize=True)
        saida.seek(0)
        return saida


def gerar_pdf_relatorio_fotos(
    ordem_servico,
    config: ConfiguracaoRelatorioFotos | None = None,
) -> tuple[io.BytesIO, str]:
    """
    Gera o PDF rascunho do relatório fotográfico da OS.
    Levanta ValidationError se não houver imagens válidas para o filtro escolhido.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    cfg = config or ConfiguracaoRelatorioFotos()
    dados = coletar_dados_relatorio_os(ordem_servico, cfg)
    if dados["total_imagens"] == 0:
        if cfg.apenas_destaques:
            raise ValidationError("Não há fotos marcadas como destaque para gerar o relatório.")
        raise ValidationError("Não há imagens disponíveis nesta OS para gerar o relatório.")

    buffer = io.BytesIO()
    largura_pag, altura_pag = A4
    margem_x = 15 * mm
    margem_topo = 16 * mm
    margem_rodape = 14 * mm
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(f"{cfg.titulo} — OS {ordem_servico.numero}")

    por_pagina = 2 if cfg.fotos_por_pagina == 2 else 4
    colunas = 1 if por_pagina == 2 else 2
    linhas = 2
    gap_x = 6 * mm
    gap_y = 6 * mm

    itens_planos: list[tuple[str, dict[str, Any]]] = [
        (bloco["nome"], foto)
        for bloco in dados["servicos"]
        for foto in bloco["fotos"]
    ]
    total_paginas = (len(itens_planos) + por_pagina - 1) // por_pagina
    emitido_txt = dados["emitido_em"].strftime("%d/%m/%Y %H:%M")
    local_parts = [dados["os"]["cliente"], *dados["os"]["usinas"], dados["os"]["unidade"]]
    local_txt = " · ".join(parte for parte in local_parts if parte)

    for pagina_idx in range(total_paginas):
        if pagina_idx > 0:
            pdf.showPage()

        # Cabeçalho base (ponto de substituição pelo cabeçalho institucional da empresa)
        y_topo = altura_pag - margem_topo
        pdf.setFillColor(colors.HexColor("#0f172a"))
        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawString(margem_x, y_topo, f"{cfg.titulo} — OS {dados['os']['numero']}")
        pdf.setFont("Helvetica", 8.5)
        pdf.setFillColor(colors.HexColor("#475569"))
        pdf.drawRightString(largura_pag - margem_x, y_topo, f"Emitido em {emitido_txt}")
        pdf.drawString(margem_x, y_topo - 4.8 * mm, (dados["os"]["nome"] or local_txt)[:110])
        if dados["os"]["nome"] and local_txt:
            pdf.drawString(margem_x, y_topo - 9.0 * mm, local_txt[:110])
        pdf.setStrokeColor(colors.HexColor("#cbd5e1"))
        linha_y = y_topo - 12 * mm
        pdf.line(margem_x, linha_y, largura_pag - margem_x, linha_y)

        area_y_topo = linha_y - 4 * mm
        area_altura = area_y_topo - (margem_rodape + 6 * mm)
        area_largura = largura_pag - 2 * margem_x
        largura_card = (area_largura - gap_x * (colunas - 1)) / colunas
        altura_card = (area_altura - gap_y * (linhas - 1)) / linhas

        fatia = itens_planos[pagina_idx * por_pagina : (pagina_idx + 1) * por_pagina]
        for idx_local, (nome_servico, foto) in enumerate(fatia):
            col = idx_local % colunas
            lin = idx_local // colunas
            x = margem_x + col * (largura_card + gap_x)
            y_base = area_y_topo - (lin + 1) * altura_card - lin * gap_y

            pdf.setStrokeColor(colors.HexColor("#e2e8f0"))
            pdf.setFillColor(colors.white)
            pdf.roundRect(x, y_base, largura_card, altura_card, 2 * mm, stroke=1, fill=1)

            altura_texto = 18 * mm
            caixa_img_x = x + 2.5 * mm
            caixa_img_y = y_base + altura_texto
            caixa_img_w = largura_card - 5 * mm
            caixa_img_h = altura_card - altura_texto - 2.5 * mm

            img_buf = _carregar_imagem_para_pdf(foto["caminho_arquivo"])
            reader = ImageReader(img_buf)
            iw, ih = reader.getSize()
            escala = min(caixa_img_w / max(iw, 1), caixa_img_h / max(ih, 1))
            dw, dh = iw * escala, ih * escala
            dx = caixa_img_x + (caixa_img_w - dw) / 2
            dy = caixa_img_y + (caixa_img_h - dh) / 2
            pdf.drawImage(reader, dx, dy, width=dw, height=dh, preserveAspectRatio=True, mask="auto")

            pdf.setFillColor(colors.HexColor("#0f172a"))
            pdf.setFont("Helvetica-Bold", 8)
            titulo_item = f"{nome_servico} — {foto['nome_arquivo']}"
            pdf.drawString(x + 3 * mm, y_base + altura_texto - 4.2 * mm, titulo_item[:65])

            meta_partes = [foto["data_referencia"].strftime("%d/%m/%Y")]
            if cfg.incluir_etapa and foto["etapa"]:
                meta_partes.append(foto["etapa"])
            if cfg.incluir_fotografo and foto["fotografo_nome"]:
                meta_partes.append(foto["fotografo_nome"])
            pdf.setFillColor(colors.HexColor("#475569"))
            pdf.setFont("Helvetica", 7.5)
            pdf.drawString(x + 3 * mm, y_base + altura_texto - 8.4 * mm, " · ".join(meta_partes)[:72])

            if cfg.incluir_legenda and foto["legenda"]:
                pdf.setFillColor(colors.HexColor("#1e293b"))
                pdf.setFont("Helvetica", 7.5)
                pdf.drawString(x + 3 * mm, y_base + 3.2 * mm, foto["legenda"][:72])

        # Rodapé base
        pdf.setFont("Helvetica", 7.5)
        pdf.setFillColor(colors.HexColor("#64748b"))
        pdf.drawString(margem_x, margem_rodape - 4 * mm, cfg.subtitulo)
        pdf.drawRightString(
            largura_pag - margem_x,
            margem_rodape - 4 * mm,
            f"Página {pagina_idx + 1} de {total_paginas}",
        )

    pdf.save()
    buffer.seek(0)
    numero = str(ordem_servico.numero).replace("/", "-")
    sufixo = "_destaques" if cfg.apenas_destaques else ""
    return buffer, f"relatorio_fotos_OS_{numero}{sufixo}.pdf"
