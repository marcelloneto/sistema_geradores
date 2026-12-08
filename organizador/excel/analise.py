"""
Detecção da aba/cabeçalho da planilha Excel e geração da prévia estruturada
(`LinhaExcelPreview` e `ResultadoAnaliseExcel`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import openpyxl

from ..models import (
    CRIADOR_CHOICES,
    Conjunto,
    DISCIPLINA_CHOICES,
    DocumentoItem,
    OrdemServico,
    TIPOS_DOCUMENTO_GERAIS,
)
from .normalizacao import (
    _extrair_codigo_segmentos,
    _mapear_cabecalho,
    _norm,
    _normalizar_data,
    _normalizar_disciplina,
    _normalizar_revisao,
    _normalizar_status,
    _normalizar_tipo_documento,
    _resolver_responsavel,
    _simular_titulo_formatado,
)


def _detectar_aba_e_cabecalho(wb, aba_escolhida: str | None = None):
    if aba_escolhida and aba_escolhida in wb.sheetnames:
        ws = wb[aba_escolhida]
    else:
        ws = None
        for nome in wb.sheetnames:
            if "lista" in _norm(nome) and "doc" in _norm(nome):
                ws = wb[nome]
                break
        if ws is None:
            ws = wb.active

    max_linhas_busca = min(ws.max_row or 1, 20)
    for r_idx in range(1, max_linhas_busca + 1):
        valores = [ws.cell(row=r_idx, column=c).value for c in range(1, (ws.max_column or 1) + 1)]
        mapa = _mapear_cabecalho(valores)
        chaves_principais = {"tipo_documento", "codigo_completo", "num_conjunto", "num_item", "titulo_1"}
        if len(chaves_principais.intersection(mapa.keys())) >= 3:
            return ws, r_idx, mapa

    raise ValueError(
        "Não foi possível localizar a linha de cabeçalho padrão da planilha "
        "(colunas como TIPO DE DOCUMENTO, CÓDIGO COMPLETO, N° DO CONJUNTO, N° DO ITEM, TÍTULO 1)."
    )


@dataclass
class LinhaExcelPreview:
    linha_excel: int
    acao: str  # 'criar' | 'atualizar' | 'pular' | 'erro'
    motivo: str
    modelo_codigo: str
    acronimo_vv: str
    titulo_conj: str
    disciplina: str
    acronimo_uu: str
    titulo_sub: str
    acronimo_tt: str
    titulo_item: str
    tipo_documento: str
    codigo_gerado: str
    codigo_planilha: str
    revisao: str
    status: str
    responsavel: str | None
    data_emissao_inicial: date | None
    data_emissao_final: date | None
    esconder_t2: bool
    esconder_t3: bool
    titulo_3_custom: str
    titulo_formatado: str
    filtro_ped: str = ""
    os_planilha: str = ""
    disciplina_display: str = ""


@dataclass
class ResultadoAnaliseExcel:
    aba_utilizada: str
    abas_disponiveis: list[str]
    os_planilha_detectados: list[str] = field(default_factory=list)
    linhas: list[LinhaExcelPreview] = field(default_factory=list)
    total_criar: int = 0
    total_atualizar: int = 0
    total_pular: int = 0
    total_erros: int = 0
    modelos_detectados: set[str] = field(default_factory=set)


def analisar_planilha_excel(
    os_obj: OrdemServico,
    arquivo_excel,
    aba_escolhida: str | None = None,
    ignorar_cancelados: bool = False,
    atualizar_existentes: bool = True,
    opcoes_responsaveis: list[str] | None = None,
) -> ResultadoAnaliseExcel:
    wb = openpyxl.load_workbook(arquivo_excel, data_only=True)
    ws, header_row, mapa = _detectar_aba_e_cabecalho(wb, aba_escolhida=aba_escolhida)

    opcoes_resp = opcoes_responsaveis or [c[0] for c in CRIADOR_CHOICES]
    resp_excel_map = {str(r): r for r in opcoes_resp}

    docs_existentes_m1: dict[tuple, DocumentoItem] = {}
    docs_existentes_m2: dict[tuple, DocumentoItem] = {}
    for d in DocumentoItem.objects.filter(
        item__subconjunto__conjunto__os=os_obj
    ).select_related("item", "item__subconjunto", "item__subconjunto__conjunto"):
        c = d.item.subconjunto.conjunto
        if c.eh_modelo_2:
            docs_existentes_m2[(c.acronimo_vv.strip(), d.item.acronimo_tt.strip(), d.tipo_documento)] = d
        else:
            docs_existentes_m1[
                (
                    c.acronimo_vv.strip(),
                    d.item.subconjunto.acronimo_uu.strip(),
                    d.item.acronimo_tt.strip(),
                    d.tipo_documento,
                )
            ] = d

    res = ResultadoAnaliseExcel(
        aba_utilizada=ws.title,
        abas_disponiveis=list(wb.sheetnames),
    )
    os_vistos: set[str] = set()
    chaves_na_planilha: set[tuple] = set()

    def _get(row_vals, key):
        idx = mapa.get(key)
        if idx is None or idx >= len(row_vals):
            return None
        return row_vals[idx]

    for r_idx in range(header_row + 1, (ws.max_row or 0) + 1):
        row_vals = [ws.cell(row=r_idx, column=c).value for c in range(1, (ws.max_column or 1) + 1)]
        if not any(v is not None and str(v).strip() != "" for v in row_vals):
            continue

        val_tipo = _get(row_vals, "tipo_documento")
        val_t4 = _get(row_vals, "titulo_4")
        val_cod = _get(row_vals, "codigo_completo")
        val_os = _get(row_vals, "os_codigo")
        val_conj = _get(row_vals, "num_conjunto")
        val_sub = _get(row_vals, "num_subconjunto")
        val_item = _get(row_vals, "num_item")
        val_filtro = _get(row_vals, "filtro_ped")
        val_t1 = _get(row_vals, "titulo_1")
        val_t2 = _get(row_vals, "titulo_2")
        val_t3 = _get(row_vals, "titulo_3")
        val_disc = _get(row_vals, "disciplina")
        val_rev = _get(row_vals, "revisao")
        val_status = _get(row_vals, "status")
        val_resp = _get(row_vals, "responsavel")
        val_dt_final = _get(row_vals, "data_cronograma")
        val_dt_ini = _get(row_vals, "data_emissao_inicial")

        if not any([val_tipo, val_cod, val_t4, val_conj, val_item]):
            continue

        cod_planilha_str = str(val_cod or "").strip()
        tipo_doc = _normalizar_tipo_documento(val_tipo, val_t4, cod_planilha_str)
        modelo, vv, uu, tt = _extrair_codigo_segmentos(
            tipo_doc, cod_planilha_str, val_conj, val_sub, val_item
        )

        os_plan_str = str(val_os).strip() if val_os not in (None, "") else ""
        if os_plan_str:
            os_vistos.add(os_plan_str)

        disciplina = _normalizar_disciplina(val_disc)
        disciplina_disp = dict(DISCIPLINA_CHOICES).get(disciplina, disciplina)
        revisao = _normalizar_revisao(val_rev)
        filtro_str = str(val_filtro or "").strip()
        status = _normalizar_status(val_status, filtro_str)
        responsavel = _resolver_responsavel(val_resp, list(resp_excel_map.values()))
        dt_ini = _normalizar_data(val_dt_ini)
        dt_final = _normalizar_data(val_dt_final)

        t1_str = str(val_t1 or "").strip()
        t2_str = str(val_t2 or "").strip()
        t3_str = str(val_t3 or "").strip()

        if modelo == Conjunto.MODELO_2:
            eh_comp_geral = vv in ("001", "01", "1")
            titulo_conj = "" if (eh_comp_geral and not t2_str) else t2_str
            titulo_sub = ""
            titulo_item = t3_str
            codigo_gerado = f"{tipo_doc or '?'}.{os_obj.numero_doc}.{vv}.{tt}"
            esconder_t2 = eh_comp_geral and not t2_str
            esconder_t3 = not bool(t3_str)
            titulo_3_custom = (
                t3_str
                if (t3_str and eh_comp_geral and tipo_doc in TIPOS_DOCUMENTO_GERAIS)
                else ""
            )
        else:
            eh_conj_geral = vv in ("01", "001", "1")
            eh_sub_geral = uu in ("01", "001", "1")
            titulo_conj = "" if eh_conj_geral else t1_str
            titulo_sub = "" if eh_sub_geral else t2_str
            titulo_item = t3_str
            codigo_gerado = f"{tipo_doc or '?'}.{os_obj.numero_doc}.{vv}.{uu}.{tt}"
            esconder_t2 = eh_conj_geral and eh_sub_geral
            esconder_t3 = not bool(t3_str)
            titulo_3_custom = (
                t3_str
                if (t3_str and eh_conj_geral and eh_sub_geral and tipo_doc in TIPOS_DOCUMENTO_GERAIS)
                else ""
            )

        titulo_fmt = _simular_titulo_formatado(
            os_obj=os_obj,
            modelo=modelo,
            conj_cod=vv,
            titulo_conj=titulo_conj,
            sub_cod=uu,
            titulo_sub=titulo_sub,
            item_titulo=titulo_item,
            tipo_doc=tipo_doc,
            esconder_t2=esconder_t2,
            esconder_t3=esconder_t3,
            titulo_3_custom=titulo_3_custom,
        )

        acao = "criar"
        motivo = "Novo documento"

        if not tipo_doc:
            acao = "erro"
            motivo = f"Tipo de documento '{val_tipo or val_t4 or ''}' não reconhecido."
        elif ignorar_cancelados and _norm(filtro_str) == "cancelado":
            acao = "pular"
            motivo = "Ignorado (FILTRO PED = Cancelado)."
        else:
            chave = (modelo, vv, uu if modelo == Conjunto.MODELO_1 else "000", tt, tipo_doc)
            if chave in chaves_na_planilha:
                acao = "erro"
                motivo = f"Código duplicado dentro da própria planilha ({codigo_gerado})."
            else:
                chaves_na_planilha.add(chave)
                existente = (
                    docs_existentes_m2.get((vv, tt, tipo_doc))
                    if modelo == Conjunto.MODELO_2
                    else docs_existentes_m1.get((vv, uu, tt, tipo_doc))
                )
                if existente:
                    if atualizar_existentes:
                        acao = "atualizar"
                        motivo = f"Já cadastrado ({existente.codigo_completo}) — atualizar metadados."
                    else:
                        acao = "pular"
                        motivo = f"Já cadastrado ({existente.codigo_completo}) — ignorado."

        res.modelos_detectados.add(modelo)
        if acao == "criar":
            res.total_criar += 1
        elif acao == "atualizar":
            res.total_atualizar += 1
        elif acao == "pular":
            res.total_pular += 1
        else:
            res.total_erros += 1

        res.linhas.append(
            LinhaExcelPreview(
                linha_excel=r_idx,
                acao=acao,
                motivo=motivo,
                modelo_codigo=modelo,
                acronimo_vv=vv,
                titulo_conj=titulo_conj,
                disciplina=disciplina,
                acronimo_uu=uu,
                titulo_sub=titulo_sub,
                acronimo_tt=tt,
                titulo_item=titulo_item,
                tipo_documento=tipo_doc,
                codigo_gerado=codigo_gerado,
                codigo_planilha=cod_planilha_str,
                revisao=revisao,
                status=status,
                responsavel=responsavel,
                data_emissao_inicial=dt_ini,
                data_emissao_final=dt_final,
                esconder_t2=esconder_t2,
                esconder_t3=esconder_t3,
                titulo_3_custom=titulo_3_custom,
                titulo_formatado=titulo_fmt,
                filtro_ped=filtro_str,
                os_planilha=os_plan_str,
                disciplina_display=disciplina_disp,
            )
        )

    res.os_planilha_detectados = sorted(os_vistos)
    return res
