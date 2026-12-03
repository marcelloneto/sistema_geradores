import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

import openpyxl
from django.core.exceptions import ValidationError
from django.db import transaction
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .models import (
    CRIADOR_CHOICES,
    Conjunto,
    DISCIPLINA_CHOICES,
    DocumentoItem,
    HistoricoDocumento,
    Item,
    OrdemServico,
    STATUS_DOCUMENTO_CHOICES,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
)


def _norm(texto) -> str:
    """Remove acentos, quebras de linha e pontuação leve para comparação robusta."""
    s = str(texto or "").replace("\r", " ").replace("\n", " ").strip()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("°", " ").replace("º", " ")
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


_CODIGOS_TIPO_VALIDOS = {cod.upper(): cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
_NOMES_TIPO_PARA_COD = {_norm(nome): cod for cod, nome in TIPO_DOCUMENTO_CHOICES}
_STATUS_POR_NORM = {_norm(st): st for st, _ in STATUS_DOCUMENTO_CHOICES}

_DISCIPLINA_ALIAS = {
    "ger": "GER",
    "geral": "GER",
    "mec": "MEC",
    "mecanica": "MEC",
    "ele": "ELE",
    "eletrica": "ELE",
}


def _resolver_aliases_header() -> dict[str, list[str]]:
    return {
        "filtro_ped": ["filtro ped", "filtro"],
        "empresa": ["empresa autora do projeto", "empresa autora", "empresa"],
        "disciplina": ["disciplina"],
        "titulo_1": ["titulo 1"],
        "titulo_2": ["titulo 2"],
        "titulo_3": ["titulo 3"],
        "titulo_4": ["titulo 4"],
        "tipo_documento": ["tipo de documento", "tipo documento", "tipo doc"],
        "os_codigo": ["os", "numero os", "n os"],
        "num_conjunto": [
            "n do conjunto",
            "numero do conjunto",
            "conjunto",
            "n do componente",
            "numero do componente",
            "componente",
        ],
        "num_subconjunto": [
            "n do subconjunto",
            "numero do subconjunto",
            "subconjunto",
        ],
        "num_item": ["n do item", "numero do item", "item"],
        "codigo_completo": ["codigo completo", "codigo"],
        "revisao": ["revisao", "rev"],
        "titulo_completo": ["titulo"],
        "data_cronograma": [
            "data cronograma",
            "data prevista final",
            "data entrega",
            "prazo final",
        ],
        "data_emissao_inicial": [
            "data prevista para emissao inicial",
            "data emissao inicial",
            "data inicial",
        ],
        "responsavel": ["elaborador", "responsavel"],
        "status": ["status", "etapa"],
    }


def _mapear_cabecalho(row_values: list) -> dict[str, int]:
    aliases = _resolver_aliases_header()
    mapa: dict[str, int] = {}
    norm_cells = [_norm(v) for v in row_values]

    for campo, candidatos in aliases.items():
        # Match exato primeiro
        for idx, cell_norm in enumerate(norm_cells):
            if not cell_norm:
                continue
            if cell_norm in candidatos:
                mapa[campo] = idx
                break
        if campo in mapa:
            continue
        # Match por prefixo / contém (evita colisões entre `titulo` e `titulo 1..4`)
        if campo == "titulo_completo":
            continue
        for idx, cell_norm in enumerate(norm_cells):
            if not cell_norm:
                continue
            if any(cand in cell_norm for cand in candidatos):
                mapa[campo] = idx
                break
    return mapa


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


def _normalizar_tipo_documento(valor_tipo, valor_t4, codigo_completo: str) -> str:
    if valor_tipo:
        cod = str(valor_tipo).strip().upper()
        if cod in _CODIGOS_TIPO_VALIDOS:
            return _CODIGOS_TIPO_VALIDOS[cod]
    if valor_t4:
        t4_norm = _norm(valor_t4)
        if t4_norm in _NOMES_TIPO_PARA_COD:
            return _NOMES_TIPO_PARA_COD[t4_norm]
    if codigo_completo:
        up = codigo_completo.strip().upper()
        for prefix in ("PO.PRO.", "IT.PRO."):
            if up.startswith(prefix):
                return prefix.rstrip(".")
        primeiro = up.split(".")[0]
        if primeiro in _CODIGOS_TIPO_VALIDOS:
            return _CODIGOS_TIPO_VALIDOS[primeiro]
    return ""


def _normalizar_revisao(valor) -> str:
    if valor is None or str(valor).strip() == "":
        return "R00"
    s = str(valor).strip().upper()
    if re.fullmatch(r"R\d{2}", s):
        num = int(s[1:])
        if 0 <= num <= 9:
            return s
        return "R09"
    dig = re.sub(r"\D", "", s)
    if dig:
        num = int(dig)
        if 0 <= num <= 9:
            return f"R{num:02d}"
        if num > 9:
            return "R09"
    return "R00"


def _normalizar_disciplina(valor) -> str:
    n = _norm(valor)
    return _DISCIPLINA_ALIAS.get(n, "MEC")


def _normalizar_status(valor_status, valor_filtro_ped) -> str:
    if _norm(valor_filtro_ped) == "cancelado":
        if not valor_status or _norm(valor_status) in ("", "nao iniciado"):
            return "Cancelado"
    if valor_status:
        st_norm = _norm(valor_status)
        if st_norm in _STATUS_POR_NORM:
            return _STATUS_POR_NORM[st_norm]
    if _norm(valor_filtro_ped) == "cancelado":
        return "Cancelado"
    return "Não iniciado"


def _normalizar_data(valor) -> date | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    s = str(valor).strip()
    if not s or s == "-":
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def _extrair_codigo_segmentos(tipo_doc: str, cod_comp: str, num_conj, num_sub, num_item):
    """
    Detecta se a linha pertence ao Modelo 1 (`VV.UU.TT`) ou Modelo 2 (`VVV.TTT`)
    e normaliza os acrônimos de Conjunto/Componente, Subconjunto e Item.
    """
    conj_str = str(num_conj).strip() if num_conj not in (None, "", "-") else ""
    sub_str = str(num_sub).strip() if num_sub not in (None, "", "-") else ""
    item_str = str(num_item).strip() if num_item not in (None, "", "-") else ""

    if cod_comp:
        partes = [p.strip() for p in str(cod_comp).strip().split(".") if p.strip()]
        cod_up = str(cod_comp).strip().upper()
        if cod_up.startswith(("PO.PRO.", "IT.PRO.")) and len(partes) >= 3:
            resto = partes[2:]
        elif len(partes) >= 2:
            resto = partes[1:]
        else:
            resto = []

        if len(resto) == 4:
            return (
                Conjunto.MODELO_1,
                conj_str or resto[1],
                sub_str or resto[2],
                item_str or resto[3],
            )
        if len(resto) == 3:
            return (
                Conjunto.MODELO_2,
                conj_str or resto[1],
                "000",
                item_str or resto[2],
            )

    if sub_str:
        if conj_str.isdigit() and len(conj_str) <= 2:
            conj_str = f"{int(conj_str):02d}"
        if sub_str.isdigit() and len(sub_str) <= 2:
            sub_str = f"{int(sub_str):02d}"
        if item_str.isdigit() and len(item_str) <= 2:
            item_str = f"{int(item_str):02d}"
        return Conjunto.MODELO_1, conj_str or "01", sub_str, item_str or "01"

    # Sem coluna de subconjunto -> Modelo 2 (ou se conj tiver 2 dígitos explícitos? 3 dígitos é padrão Modelo 2)
    if conj_str.isdigit():
        conj_str = f"{int(conj_str):03d}" if len(conj_str) <= 3 else conj_str
    if item_str.isdigit():
        item_str = f"{int(item_str):03d}" if len(item_str) <= 3 else item_str
    return Conjunto.MODELO_2, conj_str or "001", "000", item_str or "001"


def _resolver_responsavel(valor, opcoes_validas: list[str]) -> str | None:
    if not valor:
        return None
    s = str(valor).strip()
    if not s or s == "-":
        return None
    s_norm = _norm(s)
    for op in opcoes_validas:
        if _norm(op) == s_norm:
            return op
    return None


def _simular_titulo_formatado(
    os_obj: OrdemServico,
    modelo: str,
    conj_cod: str,
    titulo_conj: str,
    sub_cod: str,
    titulo_sub: str,
    item_titulo: str,
    tipo_doc: str,
    esconder_t2: bool,
    esconder_t3: bool,
    titulo_3_custom: str,
) -> str:
    dict_docs = dict(TIPO_DOCUMENTO_CHOICES)
    t_tipo = dict_docs.get(tipo_doc, tipo_doc)
    eh_conj_geral = conj_cod in ("01", "001", "1")
    eh_sub_geral = True if modelo == Conjunto.MODELO_2 else (sub_cod in ("01", "001", "1"))

    t_conj = "" if (esconder_t2 or eh_conj_geral) else titulo_conj
    t_sub = "" if (esconder_t2 or modelo == Conjunto.MODELO_2 or eh_sub_geral) else titulo_sub

    t_item = ""
    if not esconder_t3:
        if titulo_3_custom:
            t_item = titulo_3_custom
        else:
            eh_doc_geral = tipo_doc in TIPOS_DOCUMENTO_GERAIS and eh_conj_geral and eh_sub_geral
            if not eh_doc_geral and item_titulo.lower() not in ("geral", "item principal", "arquivos gerais"):
                t_item = item_titulo

    partes = [str(p).strip() for p in [os_obj.nome_os, t_conj, t_sub, t_item, t_tipo] if p and str(p).strip()]
    return " - ".join(partes).upper()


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

    # Documentos já existentes na OS indexados por (modelo, vv, uu, tt, tipo) e (vv, tt, tipo) para Modelo 2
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

        # Ignora linhas que não possuem nenhuma informação documental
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
            # No Excel Modelo 2: TÍTULO 1 = Nome OS; TÍTULO 2 = Componente (vvv); TÍTULO 3 = Item (ttt)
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
            # Modelo 1: VV . UU . TT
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

        # Validação da linha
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


@transaction.atomic
def executar_importacao_excel(
    os_obj: OrdemServico,
    resultado: ResultadoAnaliseExcel,
    criado_por: str,
    user=None,
) -> dict:
    criador = criado_por or CRIADOR_CHOICES[0][0]
    usuario_log = user if (user and getattr(user, "is_authenticated", False)) else None

    criados = 0
    atualizados = 0
    pulados = 0
    erros: list[str] = []

    conj_cache: dict[str, Conjunto] = {
        c.acronimo_vv.strip(): c for c in os_obj.conjuntos.all()
    }
    sub_cache: dict[tuple[int, str], Subconjunto] = {}
    item_cache: dict[tuple[int, str], Item] = {}

    for row in resultado.linhas:
        if row.acao == "erro":
            erros.append(f"Linha {row.linha_excel}: {row.motivo}")
            continue
        if row.acao == "pular":
            pulados += 1
            continue

        sid = transaction.savepoint()
        conj_keys_antes = set(conj_cache.keys())
        sub_keys_antes = set(sub_cache.keys())
        item_keys_antes = set(item_cache.keys())
        try:
            with transaction.atomic():
                # 0. Se a OS ainda não possui itens, alinha o modelo da OS ao da planilha
                if row.modelo_codigo and os_obj.modelo_codigo != row.modelo_codigo and not os_obj.possui_itens:
                    os_obj.modelo_codigo = row.modelo_codigo
                    os_obj.save()

                # 1. Conjunto / Componente
                conj = conj_cache.get(row.acronimo_vv)
                if conj is None:
                    titulo_conj_safe = row.titulo_conj
                    if titulo_conj_safe:
                        # Evita colisão de unicidade titulo_1 dentro da mesma OS caso outra planilha repita nome
                        conflito = any(
                            c.titulo_1 and c.titulo_1.strip().lower() == titulo_conj_safe.strip().lower()
                            for c in conj_cache.values()
                        )
                        if conflito:
                            titulo_conj_safe = f"{titulo_conj_safe} ({row.acronimo_vv})"

                    conj = Conjunto.objects.create(
                        os=os_obj,
                        acronimo_vv=row.acronimo_vv,
                        titulo_1=titulo_conj_safe,
                        disciplina=row.disciplina,
                        criado_por=criador,
                    )
                    conj_cache[row.acronimo_vv] = conj
                else:
                    alterado_c = False
                    if row.titulo_conj and not conj.titulo_1:
                        conj.titulo_1 = row.titulo_conj
                        alterado_c = True
                    if row.disciplina and conj.disciplina != row.disciplina:
                        conj.disciplina = row.disciplina
                        alterado_c = True
                    if alterado_c:
                        conj.save()

                # 2. Subconjunto
                uu_key = (conj.id, row.acronimo_uu)
                sub = sub_cache.get(uu_key)
                if sub is None:
                    sub = Subconjunto.objects.filter(conjunto=conj, acronimo_uu=row.acronimo_uu).first()
                    if sub is None:
                        sub = Subconjunto.objects.create(
                            conjunto=conj,
                            acronimo_uu=row.acronimo_uu,
                            titulo_2=row.titulo_sub,
                            criado_por=criador,
                        )
                    elif row.titulo_sub and not sub.titulo_2:
                        sub.titulo_2 = row.titulo_sub
                        sub.save()
                    sub_cache[uu_key] = sub

                # 3. Item
                it_key = (sub.id, row.acronimo_tt)
                item = item_cache.get(it_key)
                if item is None:
                    item = Item.objects.filter(subconjunto=sub, acronimo_tt=row.acronimo_tt).first()
                    if item is None:
                        titulo_item_safe = row.titulo_item
                        if titulo_item_safe and Item.objects.filter(
                            subconjunto=sub, titulo_3__iexact=titulo_item_safe
                        ).exists():
                            titulo_item_safe = f"{titulo_item_safe} ({row.acronimo_tt})"
                        item = Item.objects.create(
                            subconjunto=sub,
                            acronimo_tt=row.acronimo_tt,
                            titulo_3=titulo_item_safe,
                            criado_por=criador,
                        )
                    elif row.titulo_item and not item.titulo_3:
                        if not Item.objects.filter(
                            subconjunto=sub, titulo_3__iexact=row.titulo_item
                        ).exclude(pk=item.pk).exists():
                            item.titulo_3 = row.titulo_item
                            item.save()
                    item_cache[it_key] = item

                # 4. DocumentoItem
                doc = DocumentoItem.objects.filter(
                    item=item, tipo_documento=row.tipo_documento
                ).first()

                if doc is None:
                    doc = DocumentoItem.objects.create(
                        item=item,
                        tipo_documento=row.tipo_documento,
                        criado_por=criador,
                        esconder_titulo_2=row.esconder_t2,
                        esconder_titulo_3=row.esconder_t3,
                        titulo_3_custom=row.titulo_3_custom,
                        status=row.status,
                        revisao=row.revisao,
                        responsavel=row.responsavel,
                        data_emissao_inicial=row.data_emissao_inicial,
                        data_emissao_final=row.data_emissao_final,
                    )
                    HistoricoDocumento.objects.create(
                        documento=doc,
                        usuario=usuario_log,
                        acao=f"Cadastrado via importação de planilha Excel ({resultado.aba_utilizada})",
                    )
                    criados += 1
                else:
                    doc.status = row.status
                    doc.revisao = row.revisao
                    if row.responsavel:
                        doc.responsavel = row.responsavel
                    if row.data_emissao_inicial:
                        doc.data_emissao_inicial = row.data_emissao_inicial
                    if row.data_emissao_final:
                        doc.data_emissao_final = row.data_emissao_final
                    doc.esconder_titulo_2 = row.esconder_t2
                    doc.esconder_titulo_3 = row.esconder_t3
                    if row.titulo_3_custom:
                        doc.titulo_3_custom = row.titulo_3_custom
                    doc.save()
                    HistoricoDocumento.objects.create(
                        documento=doc,
                        usuario=usuario_log,
                        acao=f"Atualizado via importação de planilha Excel ({resultado.aba_utilizada})",
                    )
                    atualizados += 1
            transaction.savepoint_commit(sid)
        except (ValidationError, Exception) as exc:
            transaction.savepoint_rollback(sid)
            for k in set(conj_cache.keys()) - conj_keys_antes:
                conj_cache.pop(k, None)
            for k in set(sub_cache.keys()) - sub_keys_antes:
                sub_cache.pop(k, None)
            for k in set(item_cache.keys()) - item_keys_antes:
                item_cache.pop(k, None)
            erros.append(f"Linha {row.linha_excel} ({row.codigo_gerado}): {exc}")

    return {
        "criados": criados,
        "atualizados": atualizados,
        "pulados": pulados,
        "erros": erros,
    }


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

    # Linha 1: Faixa CODIFICAÇÃO (igual modelo da engenharia)
    ws.append([""] * len(headers))
    ws.merge_cells(start_row=1, start_column=9, end_row=1, end_column=14 if modelo == Conjunto.MODELO_1 else 13)
    cell_banner = ws.cell(row=1, column=9, value="CODIFICAÇÃO")
    cell_banner.font = Font(bold=True, color="FFFFFF", size=11)
    cell_banner.fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    cell_banner.alignment = Alignment(horizontal="center", vertical="center")

    # Linha 2: Cabeçalhos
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
    nome_os_up = os_obj.nome_os.upper()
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
