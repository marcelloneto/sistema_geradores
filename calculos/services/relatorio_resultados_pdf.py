from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from calculos.services.lista_materiais_excel import (
    coletar_itens_lista_materiais,
    descrever_lote_exportacao,
)

# Números e títulos correspondem às etapas da aba Fabricação.
_ETAPAS_FABRICACAO = (
    ("01  Corte de condutores e limpeza de pontas", {"resultado_cobre", "insumos_corte_condutores"}),
    ("02  Montagem de barras", {
        "resultado_iso_panqueca", "resultado_iso_espiras", "resultado_iso_transposicao",
        "resultado_iso_entre_colunas",
    }),
    ("04  Cura dos condutores", {
        "resultado_resina_consolidacao", "resultado_protecao_forma_sem_adesivo", "ferramentas_cura",
    }),
    ("07  Isolação das barras", {"resultado_iso_principal", "resultado_iso_principal_cabeceira"}),
    ("10  Cura da isolação", {"resultado_armalon"}),
    ("14  Supressão de corona", {
        "resultado_verniz_condutivo", "resultado_fita_condutiva", "resultado_fita_semicondutiva",
        "resultado_fita_fibra_vidro", "resultado_resina_f", "resultado_tinta",
    }),
    ("16  Acabamento", {"resultado_silfoscoper"}),
)
_ETAPAS_BOBINAGEM = (
    ("Isolação das conexões", {"resultado_termoretratil"}),
    ("Impregnação", {"resultado_resina_cy"}),
    ("Massa condutiva", {"resultado_massa_condutiva"}),
)


def _numero_br(valor):
    if valor is None:
        return "—"
    numero = Decimal(str(valor)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    texto = f"{numero:,.4f}".rstrip("0").rstrip(".")
    return texto.translate(str.maketrans(",.", ".,"))


def _tabela_resultados(itens, estilos, etapa, secao=None):
    titulos = [(secao, "secao"), (etapa, "etapa")] if secao else [(etapa, "etapa")]
    linhas = [[Paragraph(texto, estilos[estilo]), "", "", ""] for texto, estilo in titulos]
    indice_colunas = len(linhas)
    linhas.append([
        Paragraph(titulo, estilos["cabecalho"])
        for titulo in ("Material e aplicação", "Calculada", "Recomendada", "Unidade")
    ])
    for item in itens:
        material = escape(item["material"])
        detalhes = list(item["aplicacoes"])
        if item.get("perda_metros"):
            detalhes.append(f"Reserva de perda de {_numero_br(item['perda_metros'])} m")
        aplicacao = escape(" · ".join(detalhes))
        linhas.append([
            Paragraph(f"<b>{material}</b><br/><font color='#475569'>{aplicacao}</font>", estilos["linha"]),
            Paragraph(_numero_br(item["quantidade"]), estilos["numero"]),
            Paragraph(_numero_br(item["recomendada"]), estilos["numero"]),
            Paragraph(escape(item["unidade"]), estilos["unidade"]),
        ])
    tabela = LongTable(
        linhas, colWidths=[101 * mm, 27 * mm, 31 * mm, 16 * mm],
        repeatRows=indice_colunas + 1, hAlign="LEFT",
    )
    primeira_linha = indice_colunas + 1
    tabela.setStyle(TableStyle([
        *(("SPAN", (0, linha), (-1, linha)) for linha in range(indice_colunas)),
        ("BACKGROUND", (0, indice_colunas), (-1, indice_colunas), colors.HexColor("#334155")),
        ("ROWBACKGROUNDS", (0, primeira_linha), (-1, -1), [colors.HexColor("#f1f5f9"), colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, primeira_linha), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
    ]))
    return tabela


def _secao(historia, titulo, etapas, itens, estilos):
    tem_etapas = False
    for etapa, origens in etapas:
        resultados = [item for item in itens if item["origem"] in origens]
        if resultados:
            historia.extend([
                _tabela_resultados(resultados, estilos, etapa, None if tem_etapas else titulo),
                Spacer(1, 3 * mm),
            ])
            tem_etapas = True
    if not tem_etapas:
        historia.extend([
            Paragraph(titulo, estilos["secao"]),
            Paragraph("Nenhum material com quantidade calculada.", estilos["linha"]),
        ])


def _rodape(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.line(15 * mm, 14 * mm, A4[0] - 15 * mm, 14 * mm)
    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(15 * mm, 9 * mm, "Cálculos de materiais")
    canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, f"Página {doc.page}")
    canvas.restoreState()


def gerar_relatorio_resultados_pdf(calculos, ordem_numero, projeto_nome="", ferramentas=None, *, maquina_serie="") -> bytes:
    itens = coletar_itens_lista_materiais(calculos, ferramentas=ferramentas)
    arquivo = BytesIO()
    titulo = f"Resultados de cálculo — OS {ordem_numero}"
    doc = SimpleDocTemplate(
        arquivo, pagesize=A4, title=titulo, leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=20 * mm,
    )
    base = getSampleStyleSheet()
    estilos = {
        "titulo": ParagraphStyle("Titulo", parent=base["Heading1"], fontSize=18, leading=22, spaceAfter=9),
        "secao": ParagraphStyle("Secao", parent=base["Heading2"], spaceBefore=12, keepWithNext=True),
        "etapa": ParagraphStyle("Etapa", parent=base["Heading3"], textColor=colors.HexColor("#334155"), keepWithNext=True),
        "linha": ParagraphStyle("Linha", parent=base["Normal"], fontSize=9, leading=12, spaceAfter=3),
        "cabecalho": ParagraphStyle("Cabecalho", parent=base["Normal"], fontName="Helvetica-Bold", textColor=colors.white, fontSize=8),
    }
    estilos["numero"] = ParagraphStyle("Numero", parent=estilos["linha"], alignment=TA_RIGHT)
    estilos["unidade"] = ParagraphStyle("Unidade", parent=estilos["linha"], alignment=TA_CENTER)
    historia = [Paragraph(escape(titulo), estilos["titulo"])]
    lote = descrever_lote_exportacao(calculos)
    for texto in (projeto_nome, f"Máquina: {maquina_serie}" if maquina_serie else "", lote):
        if texto:
            historia.append(Paragraph(escape(texto), estilos["linha"]))
    eletrica = calculos.get("eletrica") or {}
    indicadores = [
        f"{rotulo}  {_numero_br(eletrica[chave])} {unidade}"
        for chave, rotulo, unidade in (
            ("densidade_corrente_a_mm2", "Densidade de corrente", "A/mm²"),
            ("campo_eletrico_kv_mm", "Campo elétrico", "kV/mm"),
        )
        if eletrica.get(chave)
    ]
    if indicadores:
        historia.append(Paragraph(" &nbsp; | &nbsp; ".join(indicadores), estilos["linha"]))
    _secao(historia, "Fabricação", _ETAPAS_FABRICACAO, itens, estilos)
    _secao(historia, "Bobinagem", _ETAPAS_BOBINAGEM, itens, estilos)
    doc.build(historia, onFirstPage=_rodape, onLaterPages=_rodape)
    return arquivo.getvalue()
