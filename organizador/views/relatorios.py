from django.http import FileResponse, Http404, HttpResponse, JsonResponse

from ..models import CRIADOR_CHOICES, Conjunto, DISCIPLINA_CHOICES, DocumentoItem, Item, MODELO_CODIGO_CHOICES, OrdemServico, REVISAO_CHOICES, STATUS_DOCUMENTO_CHOICES, Subconjunto, TIPO_DOCUMENTO_CHOICES, TIPOS_DOCUMENTO_GERAIS, obter_choices_usuarios

from datetime import datetime

from ..utils import gerar_pdf_relatorio_os, processar_upload_lote

from ..utils import gerar_relatorio_excel_os

from django.shortcuts import get_object_or_404, redirect, render


def exportar_relatorio_pdf(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    pdf_bytes = gerar_pdf_relatorio_os(os_obj)

    if not pdf_bytes:
        return HttpResponse(
            "Erro ao gerar o PDF ou a Ordem de Serviço não possui documentos cadastrados.",
            status=400,
        )

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    agora = datetime.now().strftime("%d-%m-%Y_%Hh%M")
    response['Content-Disposition'] = f'attachment; filename="RELATORIO_{os_obj.numero_os}_{agora}.pdf"'
    return response


def exportar_relatorio_excel(request, os_id):
    os_obj = get_object_or_404(OrdemServico, id=os_id)
    wb = gerar_relatorio_excel_os(os_obj)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    agora = datetime.now().strftime("%d-%m-%Y - %Hh%M")
    nome_base = (os_obj.nome_os or os_obj.descricao or f"{os_obj.numero_os}").upper()
    response['Content-Disposition'] = f'attachment; filename="{nome_base} - {agora}.xlsx"'

    wb.save(response)
    return response
