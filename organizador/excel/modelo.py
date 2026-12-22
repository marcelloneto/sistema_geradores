"""
Geração da planilha-modelo (.xlsx) no formato padrão da engenharia.
"""

from __future__ import annotations

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from ..models import Conjunto, OrdemServico


def gerar_modelo_planilha_excel(os_obj: OrdemServico, modelo: str = Conjunto.MODELO_2) -> openpyxl.Workbook:
    """Gera planilha modelo (.xlsx) idêntica ao formato padrão da engenharia."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "LISTA DE DOCUMENTOS"

    headers_m2 = [
        "ID (Código secundário)",
        "FILTRO PED",
        "EMPRESA AUTORA DO PROJETO",
        "DISCIPLINA",
        "TÍTULO 1",
        "TÍTULO 2",
        "TÍTULO 3",
        "TÍTULO 4",
        "TIPO DE DOCUMENTO",
        "OS",
        "N° DO CONJUNTO",
        "N° DO ITEM",
        "CÓDIGO COMPLETO",
        "REVISÃO",
        "STATUS",
        "ELABORADOR",
        "DATA PREVISTA PARA EMISSÃO INICIAL",
        "DATA CRONOGRAMA",
    ]
    headers_m1 = [
        "ID (Código secundário)",
        "FILTRO PED",
        "EMPRESA AUTORA DO PROJETO",
        "DISCIPLINA",
        "TÍTULO 1",
        "TÍTULO 2",
        "TÍTULO 3",
        "TÍTULO 4",
        "TIPO DE DOCUMENTO",
        "OS",
        "N° DO CONJUNTO",
        "N° DO SUBCONJUNTO",
        "N° DO ITEM",
        "CÓDIGO COMPLETO",
        "REVISÃO",
        "STATUS",
        "ELABORADOR",
        "DATA PREVISTA PARA EMISSÃO INICIAL",
        "DATA CRONOGRAMA",
    ]
    headers = headers_m1 if modelo == Conjunto.MODELO_1 else headers_m2

    ws.append([""] * len(headers))
    ws.merge_cells(start_row=1, start_column=9, end_row=1, end_column=14 if modelo == Conjunto.MODELO_1 else 13)
    cell_banner = ws.cell(row=1, column=9, value="CODIFICAÇÃO")
    cell_banner.font = Font(bold=True, color="FFFFFF", size=11)
    cell_banner.fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    cell_banner.alignment = Alignment(horizontal="center", vertical="center")

    ws.append(headers)
    thin = Border(
        left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin")
    )
    fill_hdr = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=2, column=col_idx)
        c.font = Font(bold=True, size=9, color="0F172A")
        c.fill = fill_hdr
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = thin

    yyyy = os_obj.numero_doc
    nome_os_up = os_obj.titulo_documentos.upper()
    if modelo == Conjunto.MODELO_1:
        exemplos = [
            ["0001", "Ativo", "INSIGHT", "ELÉTRICA", nome_os_up, "", "", "CRONOGRAMA", "CRO", yyyy, "01", "01", "01", f"CRO.{yyyy}.01.01.01", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
            ["0002", "Ativo", "INSIGHT", "ELÉTRICA", nome_os_up, "", "", "DATABOOK", "DB", yyyy, "01", "01", "01", f"DB.{yyyy}.01.01.01", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
            ["0003", "Ativo", "INSIGHT", "ELÉTRICA", "ESTATOR", "", "DIAGRAMA DE LIGAÇÃO", "DESENHO TÉCNICO", "DT", yyyy, "02", "01", "01", f"DT.{yyyy}.02.01.01", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
        ]
    else:
        exemplos = [
            ["0001", "Ativo", "INSIGHT", "ELÉTRICA", nome_os_up, "", "", "CRONOGRAMA", "CRO", yyyy, "001", "001", f"CRO.{yyyy}.001.001", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
            ["0002", "Ativo", "INSIGHT", "ELÉTRICA", nome_os_up, "", "", "DATABOOK", "DB", yyyy, "001", "001", f"DB.{yyyy}.001.001", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
            ["0003", "Ativo", "INSIGHT", "ELÉTRICA", nome_os_up, "ESTATOR", "DIAGRAMA DE LIGAÇÃO", "DESENHO TÉCNICO", "DT", yyyy, "002", "001", f"DT.{yyyy}.002.001", "R00", "Não iniciado", os_obj.criado_por or "", "", ""],
        ]

    for row_data in exemplos:
        ws.append(row_data)

    for col in ws.columns:
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = 22
    ws.row_dimensions[2].height = 30
    ws.auto_filter.ref = f"A2:{openpyxl.utils.get_column_letter(len(headers))}{len(exemplos) + 2}"
    return wb
