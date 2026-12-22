import datetime
import io
import os
import shutil
import zipfile

import openpyxl
from django.conf import settings
from django.db.models import Count, Q
from django.template.loader import get_template
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from xhtml2pdf import pisa  # type: ignore

from .models import (
    ArquivoAdicionalDocumento,
    DocumentoItem,
    HistoricoDocumento,
    REVISOES_VALIDAS,
    TIPO_DOCUMENTO_CHOICES,
    extrair_revisao_nome_arquivo,
    sanitizar_segmento_pasta,
)


def criar_pasta_se_nao_existir(caminho):
    """Cria a pasta no Windows Explorer se ela não existir."""
    if caminho and not os.path.exists(caminho):
        os.makedirs(caminho, exist_ok=True)
    return caminho


def obter_caminho_os(numero_os, nome_os, cliente="SEM CLIENTE", usina=""):
    """Retorna e cria o caminho da OS: base / NOME CLIENTE / [USINA /] número OS - nome OS / Projetos."""
    pasta_cliente = sanitizar_segmento_pasta(cliente, "SEM CLIENTE").upper()
    pasta_usina = sanitizar_segmento_pasta(usina, "").upper() if str(usina or "").strip() else ""
    pasta_os = f"{sanitizar_segmento_pasta(numero_os, 'OS')} - {sanitizar_segmento_pasta(nome_os, 'Projeto')}"
    partes = [settings.CAMINHO_BASE_PROJETOS, pasta_cliente]
    if pasta_usina:
        partes.append(pasta_usina)
    partes.extend([pasta_os, "Projetos"])
    return criar_pasta_se_nao_existir(os.path.join(*partes))


def obter_caminho_conjunto(caminho_os, numero_conjunto, nome_conjunto):
    """Retorna e cria o caminho do Conjunto: Número do conjunto - Nome do Conjunto."""
    nome_pasta = f"{numero_conjunto} - {nome_conjunto}".upper()
    caminho = os.path.join(caminho_os, nome_pasta)
    return criar_pasta_se_nao_existir(caminho)


def obter_caminho_tipo_documento(caminho_conjunto, acronimo_tipo, nome_tipo):
    """Retorna e cria o caminho do Tipo de Documento: Acrônimo - Nome do tipo de documento."""
    nome_pasta = f"{acronimo_tipo} - {nome_tipo}".upper()
    caminho = os.path.join(caminho_conjunto, nome_pasta)
    return criar_pasta_se_nao_existir(caminho)


def obter_caminho_subconjunto(caminho_tipo_doc, numero_subconjunto, nome_subconjunto=None):
    """
    Retorna e cria o caminho do Subconjunto.
    Se o título do subconjunto estiver em branco, NÃO cria pasta e retorna o caminho anterior.
    """
    if not nome_subconjunto or not str(nome_subconjunto).strip():
        return caminho_tipo_doc

    nome_pasta = f"{numero_subconjunto} - {nome_subconjunto}".upper()
    caminho = os.path.join(caminho_tipo_doc, nome_pasta)
    return criar_pasta_se_nao_existir(caminho)


def gerenciar_upload_arquivo_explorer(pasta_destino, arquivo_origem_path, codigo_revisao_esperado):
    if not arquivo_origem_path:
        extensoes_possiveis = ['.docx', '.doc', '.pdf', '.xlsx', '.xls', '.slddrw', '.idw', '.dwg', '.dxf']
        for ext in extensoes_possiveis:
            caminho_potencial = os.path.join(pasta_destino, f"{codigo_revisao_esperado}{ext}")
            if os.path.exists(caminho_potencial):
                return caminho_potencial
        return None

    nome_arquivo_completo = os.path.basename(arquivo_origem_path)
    nome_base, ext = os.path.splitext(nome_arquivo_completo)
    ext = ext.lower()

    if nome_base.upper() != codigo_revisao_esperado.upper():
        raise ValueError(
            f"O nome do arquivo ('{nome_arquivo_completo}') não confere com o padrão obrigatório: '{codigo_revisao_esperado}{ext}'"
        )

    criar_pasta_se_nao_existir(pasta_destino)
    caminho_destino_final = os.path.join(pasta_destino, f"{codigo_revisao_esperado}{ext}")

    if os.path.exists(caminho_destino_final):
        pasta_obsoleto = os.path.join(pasta_destino, "OBSOLETO")
        criar_pasta_se_nao_existir(pasta_obsoleto)

        timestamp = datetime.datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_arq, extensao = os.path.splitext(os.path.basename(caminho_destino_final))
        novo_nome_obsoleto = f"{nome_arq}_{timestamp}{extensao}"
        caminho_obsoleto_final = os.path.join(pasta_obsoleto, novo_nome_obsoleto)

        shutil.move(caminho_destino_final, caminho_obsoleto_final)

    shutil.copy2(arquivo_origem_path, caminho_destino_final)
    return caminho_destino_final


def executar_backup_e_exclusao_pasta(caminho_pasta_alvo):
    if caminho_pasta_alvo and os.path.exists(caminho_pasta_alvo):
        diretorio_pai = os.path.dirname(caminho_pasta_alvo)
        nome_pasta_original = os.path.basename(caminho_pasta_alvo)

        timestamp = datetime.datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_pasta_backup = f"{nome_pasta_original}_{timestamp}"
        caminho_backup = os.path.join(diretorio_pai, nome_pasta_backup)

        shutil.copytree(caminho_pasta_alvo, caminho_backup)
        shutil.rmtree(caminho_pasta_alvo)
        return caminho_backup
    return None


def gerar_relatorio_excel_os(ordem_servico):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "LISTA DE DOCUMENTOS"

    headers = [
        "ID", "FILTRO PED", "DOC. PRIORITÁRIOS", "EMPRESA AUTORA DO PROJETO",
        "DISCIPLINA", "TÍTULO 1", "TÍTULO 2", "TÍTULO 3", "TÍTULO 4",
        "TIPO DE DOCUMENTO", "OS", "N° DO CONJUNTO", "N° DO SUBCONJUNTO",
        "N° DO ITEM", "CÓDIGO COMPLETO", "REVISÃO", "TÍTULO",
        "DATA CRONOGRAMA", "DATA PREVISTA PARA EMISSÃO INICIAL", "ELABORADOR",
        "STATUS",
    ]
    ws.append(headers)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    alignment_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    alignment_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin'),
    )

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = alignment_center
        cell.border = thin_border

    documentos = DocumentoItem.objects.filter(
        item__subconjunto__conjunto__os=ordem_servico
    ).select_related(
        'item', 'item__subconjunto', 'item__subconjunto__conjunto'
    ).order_by(
        'item__subconjunto__conjunto__acronimo_vv',
        'item__subconjunto__acronimo_uu',
        'item__acronimo_tt',
        'tipo_documento',
    )

    dict_docs = dict(TIPO_DOCUMENTO_CHOICES)

    for i, doc in enumerate(documentos, start=1):
        conjunto = doc.item.subconjunto.conjunto
        subconjunto = doc.item.subconjunto
        item = doc.item

        if conjunto.eh_modelo_2:
            t1 = ordem_servico.titulo_documentos
            t2 = "" if doc.esconder_titulo_2 else (
                doc.titulo_2_custom
                if (doc.titulo_2_custom and str(doc.titulo_2_custom).strip())
                else (conjunto.titulo_1 or "")
            )
            t3 = "" if doc.esconder_titulo_3 else (
                doc.titulo_3_custom
                if (doc.titulo_3_custom and str(doc.titulo_3_custom).strip())
                else (item.titulo_3 or "")
            )
            sub_codigo_excel = "-"
        else:
            t1 = conjunto.titulo_1 if conjunto.titulo_1 else ordem_servico.titulo_documentos

            if doc.esconder_titulo_2:
                t2 = ""
            else:
                t2 = (
                    doc.titulo_2_custom
                    if (doc.titulo_2_custom and str(doc.titulo_2_custom).strip())
                    else subconjunto.titulo_2
                )

            if doc.esconder_titulo_3:
                t3 = ""
            else:
                t3 = (
                    doc.titulo_3_custom
                    if (doc.titulo_3_custom and str(doc.titulo_3_custom).strip())
                    else item.titulo_3
                )
            sub_codigo_excel = subconjunto.acronimo_uu

        t4 = dict_docs.get(doc.tipo_documento, doc.tipo_documento)

        data_final = doc.data_emissao_final.strftime("%d/%m/%Y") if doc.data_emissao_final else ""
        data_inicial = doc.data_emissao_inicial.strftime("%d/%m/%Y") if doc.data_emissao_inicial else ""
        disciplina_nome = conjunto.get_disciplina_display().upper() if conjunto.disciplina else "MECÂNICA"

        row = [
            i,
            "Ativo",
            "-",
            "INSIGHT",
            disciplina_nome,
            t1.upper() if t1 else "",
            t2.upper() if t2 else "",
            t3.upper() if t3 else "",
            t4.upper() if t4 else "",
            doc.tipo_documento,
            ordem_servico.numero_os,
            conjunto.acronimo_vv,
            sub_codigo_excel,
            item.acronimo_tt,
            doc.codigo_completo,
            doc.revisao,
            doc.nome_completo_formatado,
            data_final,
            data_inicial,
            doc.responsavel or "",
            doc.status,
        ]
        ws.append(row)

        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=i + 1, column=col_num)
            cell.border = thin_border
            if col_num in [6, 7, 8, 9, 15, 17, 20]:
                cell.alignment = alignment_left
            else:
                cell.alignment = alignment_center

    larguras = {
        'A': 5, 'B': 12, 'C': 18, 'D': 30, 'E': 15,
        'F': 30, 'G': 25, 'H': 25, 'I': 25, 'J': 18,
        'K': 10, 'L': 15, 'M': 18, 'N': 12, 'O': 18,
        'P': 10, 'Q': 75, 'R': 20, 'S': 20, 'T': 20,
        'U': 18,
    }
    for col, width in larguras.items():
        ws.column_dimensions[col].width = width

    return wb


def gerar_pdf_relatorio_os(ordem_servico):
    documentos = DocumentoItem.objects.filter(item__subconjunto__conjunto__os=ordem_servico)
    total_docs = documentos.count()

    if total_docs == 0:
        return None

    status_distintos = list(documentos.values_list('status', flat=True).distinct().order_by('status'))
    lista_status_gerais = [st if st else 'Não Definido' for st in status_distintos]

    # 1. GERAL
    status_geral_qs = documentos.values('status').annotate(total=Count('id')).order_by('-total')
    status_geral_data = []
    for s in status_geral_qs:
        nome_st = s['status'] if s['status'] else 'Não Definido'
        status_geral_data.append({
            'nome': nome_st,
            'total': s['total'],
            'pct': round((s['total'] / total_docs) * 100, 1),
        })

    def calcular_evolucao(valores_qs, formatador_nome):
        dados_brutos = {}
        for item in valores_qs:
            nome = formatador_nome(item)
            if nome not in dados_brutos:
                dados_brutos[nome] = {'nome': nome, 'total': 0, 'status_dict': {}}
            nome_status = item['status'] if item['status'] else 'Não Definido'
            qtd = item['total']
            dados_brutos[nome]['total'] += qtd
            dados_brutos[nome]['status_dict'][nome_status] = qtd

        resultado = []
        for _, info in dados_brutos.items():
            status_list = []
            is_100_aprovado = False
            for st in lista_status_gerais:
                qtd = info['status_dict'].get(st, 0)
                pct = round((qtd / info['total']) * 100, 1) if info['total'] > 0 else 0
                status_list.append({'nome': st, 'qtd': qtd, 'pct': pct})
                if st and st.strip().lower() == 'aprovado' and pct == 100.0:
                    is_100_aprovado = True

            info['status_list'] = status_list
            info['is_100_aprovado'] = is_100_aprovado
            resultado.append(info)

        return sorted(resultado, key=lambda x: x['nome'])

    # 2. CONJUNTOS
    conjuntos_qs = documentos.values(
        'item__subconjunto__conjunto__acronimo_vv',
        'item__subconjunto__conjunto__titulo_1',
        'status',
    ).annotate(total=Count('id'))
    conjuntos_data = calcular_evolucao(
        conjuntos_qs,
        lambda x: f"{x['item__subconjunto__conjunto__acronimo_vv']} - {x['item__subconjunto__conjunto__titulo_1'] or 'Sem título'}",
    )

    # 3. SUBCONJUNTOS
    subconjuntos_qs = documentos.values(
        'item__subconjunto__conjunto__acronimo_vv',
        'item__subconjunto__acronimo_uu',
        'item__subconjunto__titulo_2',
        'status',
    ).annotate(total=Count('id'))
    subconjuntos_data = calcular_evolucao(
        subconjuntos_qs,
        lambda x: f"{x['item__subconjunto__conjunto__acronimo_vv']}.{x['item__subconjunto__acronimo_uu']} - {x['item__subconjunto__titulo_2'] or 'Sem título'}",
    )

    # 4. TIPOS DE DOCUMENTO
    tipos_qs = documentos.values('tipo_documento', 'status').annotate(total=Count('id'))
    tipos_data = calcular_evolucao(
        tipos_qs,
        lambda x: x['tipo_documento'] or 'Sem Tipo',
    )

    context = {
        'os': ordem_servico,
        'data_geracao': datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
        'total_docs': total_docs,
        'lista_status_gerais': lista_status_gerais,
        'status_geral_data': status_geral_data,
        'conjuntos_data': conjuntos_data,
        'subconjuntos_data': subconjuntos_data,
        'tipos_data': tipos_data,
    }

    template = get_template('organizador/relatorio_pdf.html')
    html = template.render(context)

    resultado_pdf = io.BytesIO()
    pdf = pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), resultado_pdf)

    if not pdf.err:
        return resultado_pdf.getvalue()

    return None


def processar_upload_lote(os_obj, metadata, arquivos, user=None):
    sucessos = 0
    erros = []
    usuario_log = user if (user and getattr(user, "is_authenticated", False)) else None

    for item in metadata:
        codigo = item.get('codigo')
        if not codigo:
            continue

        partes = codigo.split('.')
        codigo_up = codigo.upper()
        if codigo_up.startswith(('PO.PRO.', 'IT.PRO.')) and len(partes) >= 3:
            tipo_doc_xxx = ".".join(partes[:2])
            resto = partes[2:]
        elif len(partes) >= 2:
            tipo_doc_xxx = partes[0]
            resto = partes[1:]
        else:
            tipo_doc_xxx = ""
            resto = []

        if len(resto) == 4:
            # Modelo 1: TIPO.YYYY.VV.UU.TT
            conjunto_vv = resto[1]
            subconjunto_uu = resto[2]
            item_tt = resto[3]
            doc = DocumentoItem.objects.filter(
                tipo_documento__iexact=tipo_doc_xxx,
                item__acronimo_tt=item_tt,
                item__subconjunto__acronimo_uu=subconjunto_uu,
                item__subconjunto__conjunto__acronimo_vv=conjunto_vv,
                item__subconjunto__conjunto__modelo_codigo='modelo_1',
                item__subconjunto__conjunto__os=os_obj,
            ).first()
        elif len(resto) == 3:
            # Modelo 2: TIPO.YYYY.VVV.TTT
            componente_vvv = resto[1]
            item_ttt = resto[2]
            doc = DocumentoItem.objects.filter(
                tipo_documento__iexact=tipo_doc_xxx,
                item__acronimo_tt=item_ttt,
                item__subconjunto__conjunto__acronimo_vv=componente_vvv,
                item__subconjunto__conjunto__modelo_codigo='modelo_2',
                item__subconjunto__conjunto__os=os_obj,
            ).first()
        else:
            doc = None

        if doc:
            status_antigo = doc.status
            responsavel_antigo = doc.responsavel
            revisao_antiga = doc.revisao

            status_novo = (item.get('status') or '').strip()
            resp_novo = (item.get('responsavel') or '').strip()

            pdf_filename = item.get('pdf_file')
            pdf_key = item.get('pdf_key') or pdf_filename
            pdfs_anteriores_meta = item.get('pdfs_anteriores') or []
            editavel_filename = item.get('editavel_file')
            editavel_key = item.get('editavel_key') or editavel_filename
            adicional_filename = item.get('adicional_file')
            adicionais_meta = item.get('adicionais') or []

            # Detecta revisão: prioridade para metadata explícita; fallback para nome do PDF/arquivo enviado
            revisao_nova = (item.get('revisao') or '').strip().upper()
            if not revisao_nova and pdf_filename:
                revisao_nova = extrair_revisao_nome_arquivo(pdf_filename) or ""
            if not revisao_nova and adicional_filename:
                revisao_nova = extrair_revisao_nome_arquivo(adicional_filename) or ""
            if not revisao_nova:
                for ad_info in adicionais_meta:
                    fn_ad = ad_info.get('file_name') or ad_info.get('file_key') or ''
                    rev_ad = extrair_revisao_nome_arquivo(fn_ad)
                    if rev_ad:
                        revisao_nova = rev_ad
                        break

            if revisao_nova and revisao_nova not in REVISOES_VALIDAS:
                # Se o arquivo antigo tiver revisão > R09 e o usuário não fixou outra, normaliza para o teto R09
                revisao_nova = "R09"

            # Valida também revisões de PDFs anteriores enviados no mesmo lote
            rev_ant_invalida = None
            for pdf_ant in pdfs_anteriores_meta:
                rev_a = (pdf_ant.get('revisao') or '').strip().upper()
                if not rev_a:
                    rev_a = extrair_revisao_nome_arquivo(pdf_ant.get('file_name') or pdf_ant.get('file_key') or '') or ''
                if rev_a and rev_a not in REVISOES_VALIDAS:
                    rev_ant_invalida = rev_a
                    break
            if rev_ant_invalida:
                erros.append(
                    f"Erro em {codigo}: revisão anterior '{rev_ant_invalida}' fora do limite permitido (R00 até R09)."
                )
                continue

            status_alterado = bool(status_novo and status_novo != status_antigo)
            resp_alterado = bool(resp_novo and resp_novo != responsavel_antigo)
            revisao_alterada = bool(revisao_nova and revisao_nova != revisao_antiga)

            if status_alterado:
                doc.status = status_novo
            if resp_alterado:
                doc.responsavel = resp_novo
            if revisao_alterada:
                doc.revisao = revisao_nova

            try:
                # Valida finalidades de todos os adendos antes de gravar qualquer arquivo
                finalidades_validas = dict(ArquivoAdicionalDocumento.Finalidade.choices)
                for ad_info in adicionais_meta:
                    f_key = ad_info.get('file_key')
                    fin = (ad_info.get('finalidade') or '').strip()
                    if f_key and f_key in arquivos and (not fin or fin not in finalidades_validas):
                        raise ValueError(
                            f"É obrigatório selecionar a finalidade para o arquivo adicional '{arquivos[f_key].name}'."
                        )

                acoes_realizadas = ["Realizou upload em lote"]

                if status_alterado:
                    acoes_realizadas.append(f"Alterou a etapa de '{status_antigo}' para '{doc.status}'")
                if revisao_alterada:
                    acoes_realizadas.append(f"Alterou a revisão de '{revisao_antiga}' para '{doc.revisao}'")
                if resp_alterado:
                    acoes_realizadas.append(
                        f"Alterou o responsável de '{responsavel_antigo or 'Nenhum'}' para '{doc.responsavel or 'Nenhum'}'"
                    )

                # Arquiva revisões anteriores do mesmo PDF na subpasta OBSOLETO (ordenadas da menor para a maior)
                for pdf_ant in sorted(
                    pdfs_anteriores_meta,
                    key=lambda x: (x.get('revisao') or ''),
                ):
                    f_key = pdf_ant.get('file_key')
                    rev_a = (pdf_ant.get('revisao') or '').strip().upper()
                    if f_key and f_key in arquivos:
                        doc.salvar_pdf_revisao_obsoleta(arquivos[f_key], revisao_arq=rev_a)
                        acoes_realizadas.append(
                            f"Arquivou revisão anterior do PDF em OBSOLETO ({rev_a or 'anterior'})"
                        )

                pdf_upload = arquivos.get(pdf_key) if pdf_key else None
                if pdf_upload is not None:
                    caminho = doc.tratar_upload_arquivo(pdf_upload, tipo_campo='pdf')
                    if caminho:
                        doc.caminho_pdf = caminho
                        acoes_realizadas.append(f"Fez upload de um novo arquivo PDF ({doc.revisao})")

                editavel_upload = arquivos.get(editavel_key) if editavel_key else None
                if not doc.eh_desenho_tecnico and editavel_upload is not None:
                    caminho = doc.tratar_upload_arquivo(editavel_upload, tipo_campo='editavel')
                    if caminho:
                        doc.caminho_editavel = caminho
                        acoes_realizadas.append("Fez upload de um novo arquivo Editável")

                if adicional_filename and adicional_filename in arquivos:
                    caminho = doc.tratar_upload_arquivo(arquivos[adicional_filename], tipo_campo='adicional')
                    if caminho:
                        doc.caminho_adicional = caminho
                        acoes_realizadas.append("Fez upload de um novo arquivo Adicional")

                doc.save()

                for ad_info in adicionais_meta:
                    f_key = ad_info.get('file_key')
                    fin = (ad_info.get('finalidade') or '').strip()
                    desc = (ad_info.get('descricao') or '').strip()
                    if f_key and f_key in arquivos:
                        ad_obj = doc.adicionar_arquivo_adicional(
                            arquivos[f_key], finalidade=fin, descricao=desc, user=user
                        )
                        if ad_obj:
                            acoes_realizadas.append(
                                f"Anexou adendo [{ad_obj.get_finalidade_display()}]: {ad_obj.nome_arquivo}"
                            )

                HistoricoDocumento.objects.create(
                    documento=doc,
                    usuario=usuario_log,
                    acao=" | ".join(acoes_realizadas),
                )

                sucessos += 1
            except Exception as e:
                erros.append(f"Erro ao salvar arquivo do {codigo}: {str(e)}")
        else:
            erros.append(f"Código {codigo} não encontrado na OS.")

    return sucessos, erros


def gerar_zip_documentos(
    os_obj,
    conjuntos_ids,
    subconjuntos_ids,
    tipos_docs_selecionados=None,
    extensoes_selecionadas=None,
    responsaveis_selecionados=None,
):
    documentos = DocumentoItem.objects.filter(
        item__subconjunto__conjunto__os=os_obj
    ).select_related('item__subconjunto__conjunto').prefetch_related('arquivos_adicionais')

    docs_para_baixar = documentos.filter(
        Q(item__subconjunto__conjunto_id__in=conjuntos_ids)
        | Q(item__subconjunto_id__in=subconjuntos_ids)
    )

    if tipos_docs_selecionados:
        docs_para_baixar = docs_para_baixar.filter(tipo_documento__in=tipos_docs_selecionados)

    if responsaveis_selecionados:
        docs_para_baixar = docs_para_baixar.filter(responsavel__in=responsaveis_selecionados)

    docs_para_baixar = docs_para_baixar.distinct()

    baixar_pdf = 'pdf' in extensoes_selecionadas if extensoes_selecionadas else True
    baixar_editavel = 'editavel' in extensoes_selecionadas if extensoes_selecionadas else True
    baixar_adicional = 'adicional' in extensoes_selecionadas if extensoes_selecionadas else True

    zip_buffer = io.BytesIO()
    arquivos_adicionados = 0
    docs_incluidos = []

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for doc in docs_para_baixar:
            pasta_tipo = doc.nome_pasta_tipo_documento

            adicionou_doc = False
            if baixar_pdf and doc.caminho_pdf and os.path.exists(doc.caminho_pdf):
                zip_file.write(doc.caminho_pdf, f"Projetos/{pasta_tipo}/{os.path.basename(doc.caminho_pdf)}")
                arquivos_adicionados += 1
                adicionou_doc = True

            if baixar_editavel and doc.caminho_editavel and os.path.exists(doc.caminho_editavel):
                zip_file.write(doc.caminho_editavel, f"Projetos/{pasta_tipo}/{os.path.basename(doc.caminho_editavel)}")
                arquivos_adicionados += 1
                adicionou_doc = True

            if baixar_adicional and doc.caminho_adicional and os.path.exists(doc.caminho_adicional):
                zip_file.write(doc.caminho_adicional, f"Projetos/{pasta_tipo}/{os.path.basename(doc.caminho_adicional)}")
                arquivos_adicionados += 1
                adicionou_doc = True

            if baixar_adicional:
                for ad in doc.arquivos_adicionais.all():
                    if ad.caminho_arquivo and os.path.isfile(ad.caminho_arquivo):
                        zip_file.write(
                            ad.caminho_arquivo,
                            f"Projetos/{pasta_tipo}/{ad.pasta_finalidade_nome}/{os.path.basename(ad.caminho_arquivo)}",
                        )
                        arquivos_adicionados += 1
                        adicionou_doc = True

            if adicionou_doc:
                docs_incluidos.append(doc)

    if arquivos_adicionados == 0:
        return None, []

    return zip_buffer.getvalue(), docs_incluidos
