"""Serviço controlado de prévia, auditoria e carga da revisão do catálogo técnico.

Lê a planilha `catalogo_materiais_revisado_atualizacao.xlsx` (e opcionalmente
`revisao_catalogo_materiais.xlsx` para auditoria), valida cabeçalhos por nome,
vincula registros por `(ID, modelo)`, detecta lacunas de taxonomia, edições
concorrentes e divergências de ficha, separa a carga em 5 lotes controlados e
calcula a cobertura de candidatos aprovados por contexto.

Regras inegociáveis:
- Modo padrão é somente leitura (0 escritas).
- Nunca deduz ou converte rótulos fora dos mapeamentos declarados.
- Nunca interpreta colunas textuais de instrução como números ou aprovações.
- `tipo_fita_isolante` é restrito exclusivamente às fitas de mica para isolação principal.
- `--aplicar` roda em transação única com `select_for_update()` e é idempotente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from typing import Any
import unicodedata

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from calculos.calculos.quimicos import validar_mistura_quimica
from materiais.models import (
    AptidaoTecnicaMaterial,
    ClasseTermica,
    ComponenteMistura,
    FamiliaMaterial,
    Fita,
    Isolacao,
    Material,
    ResinaVerniz,
    TipoFitaIsolante,
    eh_fita_isolante_elegivel,
)

Aplicacao = AptidaoTecnicaMaterial.Aplicacao
ProcessoAplicacao = AptidaoTecnicaMaterial.ProcessoAplicacao
Decisao = AptidaoTecnicaMaterial.Decisao

LOTES_VALIDOS: tuple[str, ...] = (
    "categoria_familia",
    "ficha_dimensional",
    "classificacao_fita",
    "aptidao",
    "integridade_mistura",
    "todos",
)

ABA_FITAS = "Fitas e isolantes"
ABA_RESINAS = "Resinas vernizes tintas"
ABA_MISTURAS = "Componentes das misturas"
ABA_PENDENCIAS = "Pendencias Ficha Tecnica"

COLUNAS_OBRIGATORIAS_FITAS: tuple[str, ...] = (
    "ID",
    "Código",
    "Material",
    "Modelo no sistema",
    "Situação",
    "Categoria cadastrada",
    "Categoria sugerida",
    "Fabricante sugerido",
    "Família sugerida",
    "Classe da fita cadastrada",
    "Classe da fita revisada",
    "Substrato cadastrado",
    "Substrato revisado",
    "Classe térmica cadastrada",
    "Classe térmica revisada",
    "Tensão máx. cadastrada (kV)",
    "Tensão máx. sugerida (kV)",
    "Espessura cadastrada (mm)",
    "Espessura ficha (mm)",
    "Largura cadastrada (mm)",
    "Largura ficha (mm)",
    "Rolo cadastrado (m)",
    "Rolo ficha (m)",
    "Rendimento (m/kg)",
    "Finalidades / Aplicações confirmadas",
    "Status revisão",
    "Referência da ficha / revisão",
    "Observações da revisão",
)

COLUNAS_OBRIGATORIAS_RESINAS: tuple[str, ...] = (
    "ID",
    "Código",
    "Material",
    "Situação",
    "Categoria cadastrada",
    "Categoria revisada",
    "Fabricante sugerido",
    "Família sugerida",
    "Base química cadastrada",
    "Base química revisada",
    "Sistema aplicação cadastrado",
    "Sistema aplicação revisado",
    "Modo de cura cadastrado",
    "Modo de cura revisado",
    "Classe térmica cadastrada",
    "Classe térmica revisada",
    "Apto para VPI",
    "Apto para impregnação manual",
    "Outras aplicações confirmadas",
    "Embalagem (kg/L)",
    "Proporção cadastrada",
    "Viscosidade da ficha",
    "Cura / mistura da ficha",
    "Status revisão",
    "Referência da ficha / revisão",
    "Observações da revisão",
)

COLUNAS_OBRIGATORIAS_MISTURAS: tuple[str, ...] = (
    "Código sistema",
    "Sistema / produto",
    "ID sistema",
    "Código componente",
    "Componente",
    "ID componente",
    "Categoria componente",
    "Situação componente",
    "Papel na mistura",
    "Partes cadastradas",
    "Base",
    "Proporção / instrução revisada",
    "Status revisão",
    "Referência da ficha / revisão",
    "Observações da revisão",
)

CONTEXTOS_COBERTURA_CRITICOS: tuple[tuple[str, str, str], ...] = (
    (Aplicacao.ISOLACAO_RETA, ProcessoAplicacao.RESIN_RICH, "Isolação principal — Parte reta (Resin Rich)"),
    (Aplicacao.ISOLACAO_RETA, ProcessoAplicacao.VPI, "Isolação principal — Parte reta (VPI)"),
    (Aplicacao.ISOLACAO_RETA, ProcessoAplicacao.MANUAL, "Isolação principal — Parte reta (Manual)"),
    (Aplicacao.ISOLACAO_CABECEIRAS, ProcessoAplicacao.GERAL, "Isolação principal — Cabeceiras"),
    (Aplicacao.IMPREGNACAO_PRINCIPAL, ProcessoAplicacao.VPI, "Resina de impregnação principal (VPI)"),
    (Aplicacao.IMPREGNACAO_PRINCIPAL, ProcessoAplicacao.MANUAL, "Resina de impregnação principal (Manual)"),
    (Aplicacao.CONSOLIDACAO, ProcessoAplicacao.GERAL, "Resina de consolidação"),
    (Aplicacao.ANTICORONA_CONDUTIVA, ProcessoAplicacao.GERAL, "Anti-corona condutiva"),
    (Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO, ProcessoAplicacao.GERAL, "Controle de campo / Semicondutivo"),
    (Aplicacao.ACABAMENTO, ProcessoAplicacao.GERAL, "Acabamento / Proteção"),
    (Aplicacao.AMARRACAO_CADARCO, ProcessoAplicacao.GERAL, "Amarração / Cadarço"),
    (Aplicacao.ANTIADERENTE, ProcessoAplicacao.GERAL, "Antiaderente / Desmolde"),
)


class ErroPlanilhaRevisao(ValueError):
    """Erro estrutural na planilha de revisão (aba ou cabeçalho inválido)."""


def _norm(texto: Any) -> str:
    if texto is None:
        return ""
    s = unicodedata.normalize("NFD", str(texto))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def _str_limpo(val: Any) -> str:
    if val is None:
        return ""
    return str(val).strip()


def _parse_int_estrito(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if val.is_integer():
            return int(val)
        return None
    s = str(val).strip()
    if re.fullmatch(r"\d+", s):
        return int(s)
    return None


def _parse_decimal_estrito(val: Any) -> tuple[Decimal | None, bool]:
    """
    Retorna `(valor_decimal_positivo, eh_invalido_ou_textual)`.
    Aceita apenas número puro positivo (com vírgula ou ponto); nunca extrai número de texto misto.
    """
    if val is None or str(val).strip() in ("", "—", "-", "N/A", "n/a"):
        return None, False
    if isinstance(val, bool):
        return None, True
    if isinstance(val, (int, float, Decimal)):
        try:
            d = Decimal(str(val))
            if d.is_finite() and d > 0:
                return d, False
            return None, True
        except InvalidOperation:
            return None, True
    s = str(val).strip()
    if re.fullmatch(r"\d+(?:[.,]\d+)?", s):
        try:
            d = Decimal(s.replace(",", "."))
            if d.is_finite() and d > 0:
                return d, False
        except InvalidOperation:
            return None, True
    return None, True


def _slug_identificador_familia(nome: str) -> str:
    base = _norm(nome)
    slug = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return slug[:120]


# ==============================================================================
# MAPEAMENTOS EXPLÍCITOS E DECLARADOS (SEM COERÇÃO DE LACUNAS DE TAXONOMIA)
# ==============================================================================
MAPA_MODELO_SISTEMA: dict[str, type[Material]] = {
    "isolacao": Isolacao,
    "isolacao (manta / papel / mica)": Isolacao,
    "fita": Fita,
    "fita / cadarco": Fita,
}

MAPA_CATEGORIA_ISOLACAO: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in Isolacao.Categoria.choices
}
MAPA_CATEGORIA_ISOLACAO.update({
    "fita de mica": Isolacao.Categoria.FITA_MICA,
    "fita / rolo de mica": Isolacao.Categoria.FITA_MICA,
    "folha / manta de mica": Isolacao.Categoria.FOLHA_MANTA_MICA,
    "papel / filme isolante": Isolacao.Categoria.PAPEL_FILME,
    "papel / filme isolante (nomex, poliester, poliimida, dmd/nmn)": Isolacao.Categoria.PAPEL_FILME,
    "tecido / falso tecido / manta flexivel": Isolacao.Categoria.TECIDO_MANTA,
    "tecido / manta de fibra de vidro": Isolacao.Categoria.TECIDO_MANTA,
    "pelicula / manta antiaderente (ptfe / teflon / armalon)": Isolacao.Categoria.PELICULA_ANTIADERENTE,
    "manta / filme antiaderente (ptfe / armalon)": Isolacao.Categoria.PELICULA_ANTIADERENTE,
    "antiaderente / desmolde (ptfe / armalon / siliconado)": Isolacao.Categoria.PELICULA_ANTIADERENTE,
    "placa / laminado rigido (tve g11, hgw, matex, delpormat)": Isolacao.Categoria.PLACA_LAMINADO,
    "chapa / laminado estrutural": Isolacao.Categoria.PLACA_LAMINADO,
})

# Lacunas explícitas de taxonomia: nunca coagir silenciosamente para outra categoria
LACUNAS_TAXONOMIA_ISOLACAO: frozenset[str] = frozenset({
    "fita / manta condutiva",
    "placa / folha de mica (micanite)",
})

MAPA_CATEGORIA_FITA: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in Fita.Categoria.choices
}
MAPA_CATEGORIA_FITA.update({
    "fita isolante / eletrica": Fita.Categoria.FITA_ISOLANTE,
    "fita isolante / geral": Fita.Categoria.FITA_ISOLANTE,
    "fita de mica": Fita.Categoria.FITA_MICA,
    "fita condutiva / semicondutiva": Fita.Categoria.FITA_CONDUTIVA,
    "fita condutiva": Fita.Categoria.FITA_CONDUTIVA,
    "fita semicondutiva": Fita.Categoria.FITA_CONDUTIVA,
    "fita termorretatil / sacrificio": Fita.Categoria.FITA_CONTRATIL,
    "fita termorretratil / sacrificio": Fita.Categoria.FITA_CONTRATIL,
    "fita de sacrificio / contracao": Fita.Categoria.FITA_CONTRATIL,
    "fita antiaderente (ptfe / armalon / crossflon)": Fita.Categoria.FITA_TEFLON,
    "cadarco / fita trancada": Fita.Categoria.CADARCO,
    "cadarco / fita de amarracao": Fita.Categoria.CADARCO,
})

MAPA_CATEGORIA_RESINA: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in ResinaVerniz.CategoriaQuimica.choices
}
MAPA_CATEGORIA_RESINA.update({
    "resina": ResinaVerniz.CategoriaQuimica.RESINA,
    "resina epoxi / poliester": ResinaVerniz.CategoriaQuimica.RESINA,
    "verniz": ResinaVerniz.CategoriaQuimica.VERNIZ,
    "verniz isolante / condutivo": ResinaVerniz.CategoriaQuimica.VERNIZ,
    "tinta": ResinaVerniz.CategoriaQuimica.TINTA,
    "tinta / esmalte": ResinaVerniz.CategoriaQuimica.TINTA,
    "tinta de acabamento / anti-corona": ResinaVerniz.CategoriaQuimica.TINTA,
    "tinta / revestimento anti-corona": ResinaVerniz.CategoriaQuimica.TINTA,
    "massa": ResinaVerniz.CategoriaQuimica.MASSA,
    "massa / pasta": ResinaVerniz.CategoriaQuimica.MASSA,
    "massa / putty": ResinaVerniz.CategoriaQuimica.MASSA,
    "endurecedor / catalisador": ResinaVerniz.CategoriaQuimica.ENDURECEDOR_CATALISADOR,
    "catalisador / endurecedor": ResinaVerniz.CategoriaQuimica.ENDURECEDOR_CATALISADOR,
    "diluente / solvente": ResinaVerniz.CategoriaQuimica.DILUENTE_SOLVENTE,
    "solvente / diluente": ResinaVerniz.CategoriaQuimica.DILUENTE_SOLVENTE,
    "carga / aditivo": ResinaVerniz.CategoriaQuimica.CARGA_ADITIVO,
    "carga mineral / desmoldante / aditivo": ResinaVerniz.CategoriaQuimica.CARGA_ADITIVO,
})

MAPA_BASE_QUIMICA: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in ResinaVerniz.BaseQuimica.choices
}
MAPA_BASE_QUIMICA.update({
    "epoxi": ResinaVerniz.BaseQuimica.EPOXI,
    "poliester": ResinaVerniz.BaseQuimica.POLIESTER,
    "poliester insaturado": ResinaVerniz.BaseQuimica.POLIESTER,
    "poliester / poliester-imida": ResinaVerniz.BaseQuimica.POLIESTER,
    "ester vinilica": ResinaVerniz.BaseQuimica.ESTER_VINILICA,
    "silicone": ResinaVerniz.BaseQuimica.SILICONE,
    "alquidica": ResinaVerniz.BaseQuimica.ALQUIDICA,
    "alquidica / fenolica / sintetica": ResinaVerniz.BaseQuimica.ALQUIDICA,
    "poliuretano": ResinaVerniz.BaseQuimica.POLIURETANO,
    "base carbono / grafite / metalica": ResinaVerniz.BaseQuimica.CARBONO_GRAFITE,
    "silica / mineral / solvente organico": ResinaVerniz.BaseQuimica.SILICA_SOLVENTE,
    "outra": ResinaVerniz.BaseQuimica.OUTRA,
})

MAPA_SISTEMA_APLICACAO: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in ResinaVerniz.SistemaComponentes.choices
}
MAPA_SISTEMA_APLICACAO.update({
    "monocomponente": ResinaVerniz.SistemaComponentes.MONOCOMPONENTE,
    "monocomponente (pronto para uso)": ResinaVerniz.SistemaComponentes.MONOCOMPONENTE,
    "bicomponente": ResinaVerniz.SistemaComponentes.BICOMPONENTE,
    "bicomponente (base + endurecedor)": ResinaVerniz.SistemaComponentes.BICOMPONENTE,
    "bicomponente (base + catalisador/endurecedor)": ResinaVerniz.SistemaComponentes.BICOMPONENTE,
    "multicomponente": ResinaVerniz.SistemaComponentes.MULTICOMPONENTE,
    "multicomponente (3+ componentes)": ResinaVerniz.SistemaComponentes.MULTICOMPONENTE,
    "multicomponente (3 ou mais partes)": ResinaVerniz.SistemaComponentes.MULTICOMPONENTE,
    "parte de sistema": ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
    "componente individual (parte de sistema)": ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
    "componente individual (parte a, b ou diluente)": ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
})

MAPA_MODO_CURA: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in ResinaVerniz.ModoCura.choices
}
MAPA_MODO_CURA.update({
    "ambiente": ResinaVerniz.ModoCura.AMBIENTE,
    "secagem ao ar / ambiente": ResinaVerniz.ModoCura.AMBIENTE,
    "estufa": ResinaVerniz.ModoCura.ESTUFA,
    "cura em estufa (termica)": ResinaVerniz.ModoCura.ESTUFA,
    "estufa / termica": ResinaVerniz.ModoCura.ESTUFA,
    "quimica": ResinaVerniz.ModoCura.QUIMICA,
    "cura quimica (reacao a+b em temperatura ambiente)": ResinaVerniz.ModoCura.QUIMICA,
    "mista": ResinaVerniz.ModoCura.MISTA,
    "reacao quimica + pos-cura em estufa": ResinaVerniz.ModoCura.MISTA,
})

MAPA_CLASSE_TERMICA: dict[str, str] = {}
for cod, lbl in ClasseTermica.choices:
    MAPA_CLASSE_TERMICA[_norm(cod)] = cod
    MAPA_CLASSE_TERMICA[_norm(lbl)] = cod
    if cod:
        MAPA_CLASSE_TERMICA[f"classe {_norm(cod)}"] = cod

MAPA_SUBSTRATO_ISOLACAO: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in Isolacao.Substrato.choices
}
MAPA_SUBSTRATO_FITA: dict[str, str] = {
    _norm(lbl): cod for cod, lbl in Fita.SubstratoFita.choices
}

# Classe da fita isolante: SOMENTE correspondência exata!
MAPA_CLASSE_FITA_EXATA: dict[str, str] = {
    "prepreg": TipoFitaIsolante.PREPREG,
    "fita de mica seca": TipoFitaIsolante.MICA_SECA,
}

# Mapeamento explícito de aplicações declaradas nas colunas de finalidades/outras aplicações
MAPA_APLICACOES_TEXTO: dict[str, str] = {
    "principal": Aplicacao.ISOLACAO_RETA,
    "isolacao principal": Aplicacao.ISOLACAO_RETA,
    "isolacao principal (parte reta)": Aplicacao.ISOLACAO_RETA,
    "isolacao da parte reta": Aplicacao.ISOLACAO_RETA,
    "isolacao de cabeceiras": Aplicacao.ISOLACAO_CABECEIRAS,
    "isolacao das cabeceiras": Aplicacao.ISOLACAO_CABECEIRAS,
    "cabeceira": Aplicacao.ISOLACAO_CABECEIRAS,
    "cabeceiras": Aplicacao.ISOLACAO_CABECEIRAS,
    "consolidacao": Aplicacao.CONSOLIDACAO,
    "consolidacao de condutores": Aplicacao.CONSOLIDACAO,
    "consolidacao de barras": Aplicacao.CONSOLIDACAO,
    "anti-corona condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "anticorona condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "protecao condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "condutiva": Aplicacao.ANTICORONA_CONDUTIVA,
    "condutivo": Aplicacao.ANTICORONA_CONDUTIVA,
    "controle de campo": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "semicondutiva": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "semicondutivo": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "protecao semicondutiva": Aplicacao.CONTROLE_CAMPO_SEMICONDUTIVO,
    "acabamento": Aplicacao.ACABAMENTO,
    "acabamento / protecao": Aplicacao.ACABAMENTO,
    "espiras": Aplicacao.ENTRE_ESPIRAS,
    "entre_espiras": Aplicacao.ENTRE_ESPIRAS,
    "entre espiras": Aplicacao.ENTRE_ESPIRAS,
    "isolacao entre espiras": Aplicacao.ENTRE_ESPIRAS,
    "condutores": Aplicacao.TRANSPOSICAO,
    "transposicao": Aplicacao.TRANSPOSICAO,
    "isolacao da transposicao": Aplicacao.TRANSPOSICAO,
    "entre_colunas": Aplicacao.ENTRE_COLUNAS,
    "entre colunas": Aplicacao.ENTRE_COLUNAS,
    "isolacao entre colunas": Aplicacao.ENTRE_COLUNAS,
    "panqueca": Aplicacao.PANQUECA,
    "amarracao": Aplicacao.AMARRACAO_CADARCO,
    "amarracao / cadarco": Aplicacao.AMARRACAO_CADARCO,
    "cadarco": Aplicacao.AMARRACAO_CADARCO,
    "sacrificio": Aplicacao.SACRIFICIO,
    "sacrificio / contracao": Aplicacao.SACRIFICIO,
    "antiaderente": Aplicacao.ANTIADERENTE,
    "antiaderente / desmolde": Aplicacao.ANTIADERENTE,
    "desmolde": Aplicacao.ANTIADERENTE,
    "termorretratil": Aplicacao.TERMORRETRATIL,
    "autofusao": Aplicacao.AUTOFUSAO,
    "conformacao": Aplicacao.CONFORMACAO,
}


def caminho_planilha_padrao() -> Path:
    base_django = Path(settings.BASE_DIR)
    candidatos = [
        base_django.parent / "outputs" / "revisao-materiais-impregnacao" / "catalogo_materiais_revisado_atualizacao.xlsx",
        base_django / "outputs" / "revisao-materiais-impregnacao" / "catalogo_materiais_revisado_atualizacao.xlsx",
    ]
    for c in candidatos:
        if c.exists():
            return c
    return candidatos[0]


def _ler_aba_por_cabecalho(wb, nome_aba: str, colunas_obrigatorias: tuple[str, ...]) -> list[dict[str, Any]]:
    if nome_aba not in wb.sheetnames:
        raise ErroPlanilhaRevisao(f"Aba obrigatória ausente na planilha: '{nome_aba}'.")
    ws = wb[nome_aba]
    linha_cabecalho = None
    indice_por_coluna: dict[str, int] = {}

    for row_idx in range(1, min(ws.max_row, 10) + 1):
        valores = [_str_limpo(ws.cell(row=row_idx, column=c).value) for c in range(1, ws.max_column + 1)]
        mapa = {v: idx for idx, v in enumerate(valores, start=1) if v}
        if all(col in mapa for col in colunas_obrigatorias):
            linha_cabecalho = row_idx
            indice_por_coluna = mapa
            break

    if linha_cabecalho is None:
        # Coleta colunas presentes na linha 4/5 para diagnosticar
        encontradas = []
        for r in (4, 5, 1):
            if r <= ws.max_row:
                vals = [_str_limpo(ws.cell(row=r, column=c).value) for c in range(1, ws.max_column + 1)]
                if any(vals):
                    encontradas = [v for v in vals if v]
                    break
        faltantes = [c for c in colunas_obrigatorias if c not in encontradas]
        raise ErroPlanilhaRevisao(
            f"Cabeçalho inválido na aba '{nome_aba}'. Colunas obrigatórias ausentes: {', '.join(faltantes)}."
        )

    linhas: list[dict[str, Any]] = []
    for row_idx in range(linha_cabecalho + 1, ws.max_row + 1):
        reg = {
            col: ws.cell(row=row_idx, column=col_idx).value
            for col, col_idx in indice_por_coluna.items()
        }
        if not any(v is not None and str(v).strip() != "" for v in reg.values()):
            continue
        reg["_linha"] = row_idx
        linhas.append(reg)
    return linhas


def _status_confirmado(status_txt: str) -> bool:
    s = _norm(status_txt)
    if not s:
        return False
    if any(p in s for p in ("pendente", "revisar", "inconclusivo", "diverg", "verificar", "conferir", "aguardando", "nao confirm", "inativo", "erro", "conflito")):
        return False
    return any(p in s for p in ("confirm", "aprov", "valid", "corrigido", "ok", "conclu", "revisado"))


def _interpretar_decisao_celula(valor: Any) -> str | None:
    """Interpreta células explícitas de 'Apto para VPI' / 'Apto para impregnação manual'."""
    s = _norm(valor)
    if not s or s in ("-", "—", "n/a"):
        return None
    if any(p in s for p in ("pendente", "confirmar", "conferir", "verificar", "revisar", "depende", "consultar", "conflito")):
        return Decisao.PENDENTE
    if s in ("sim", "apto", "aprovado") or s.startswith("sim ("):
        return Decisao.APTO
    if s.startswith("nao") or s.startswith("inapto") or "nao aplicavel" in s or "nao recomendado" in s:
        return Decisao.INAPTO
    return Decisao.PENDENTE


def _resolver_token_aplicacao(tok: str) -> tuple[str | None, bool]:
    """
    Resolve token textual de aplicação; retorna `(codigo_aplicacao, tem_conflito_ou_pendencia)`.
    Aceita nota explicativa entre parênteses (ex.: 'condutivo (parte reta)') desde que não indique conflito/pendência.
    """
    n = _norm(tok)
    if not n:
        return None, False
    tem_pend = any(p in n for p in ("conflito", "conferir", "pendente", "verificar", "revisar"))
    if n in MAPA_APLICACOES_TEXTO:
        return MAPA_APLICACOES_TEXTO[n], tem_pend
    base = re.sub(r"\s*\([^)]*\)\s*", " ", n).strip()
    if base in MAPA_APLICACOES_TEXTO:
        return MAPA_APLICACOES_TEXTO[base], tem_pend
    return None, tem_pend


def _valores_equivalentes_texto(atual: str, snapshot_planilha: str, mapa: dict[str, str] | None = None) -> bool:
    sn = _norm(snapshot_planilha)
    if not sn or sn in ("-", "—", "vazio", "nao informado", "nao classificada", "nao aplicavel"):
        return not _norm(atual)
    at = _norm(atual)
    if at == sn:
        return True
    if mapa and mapa.get(sn) and _norm(mapa[sn]) == at:
        return True
    return False


def _valores_equivalentes_decimal(atual: Decimal | None, snapshot_planilha: Any) -> bool:
    snap_dec, invalido = _parse_decimal_estrito(snapshot_planilha)
    if invalido:
        return True  # Não acusa edição concorrente se o snapshot era textual
    if snap_dec is None:
        return atual is None
    if atual is None:
        return False
    return abs(atual - snap_dec) < Decimal("0.0005")


@dataclass
class AcaoRevisao:
    lote: str
    material_id: int
    modelo: str
    codigo: str
    nome: str
    campo: str
    valor_atual: Any
    valor_proposto: Any
    aplicavel: bool = True
    requer_aprovacao_explicita: bool = False
    motivo: str = ""
    linha: int = 0
    aba: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


def _calcular_cobertura_atual_e_projetada(acoes_aptidao: list[AcaoRevisao]) -> list[dict[str, Any]]:
    ativos_ids = set(Material.objects.filter(ativo=True).values_list("id", flat=True))
    estado_atual: dict[tuple[int, str, str], str] = {}
    for mat_id, app, proc, dec in AptidaoTecnicaMaterial.objects.filter(material_id__in=ativos_ids).values_list(
        "material_id", "aplicacao", "processo", "decisao"
    ):
        estado_atual[(mat_id, app, proc)] = dec

    estado_proj = dict(estado_atual)
    for acao in acoes_aptidao:
        if not acao.aplicavel:
            continue
        if acao.material_id in ativos_ids:
            app = acao.extra.get("aplicacao", "")
            proc = acao.extra.get("processo", ProcessoAplicacao.GERAL)
            dec = acao.extra.get("decisao", Decisao.PENDENTE)
            if app:
                estado_proj[(acao.material_id, app, proc)] = dec

    def _contar(mapa: dict[tuple[int, str, str], str], app: str, proc: str) -> int:
        ids_mat = {mid for (mid, a, _) in mapa.keys() if a == app}
        total = 0
        for mid in ids_mat:
            dec_esp = mapa.get((mid, app, proc))
            if dec_esp is not None:
                if dec_esp == Decisao.APTO:
                    total += 1
            elif app != Aplicacao.IMPREGNACAO_PRINCIPAL and proc != ProcessoAplicacao.GERAL:
                if mapa.get((mid, app, ProcessoAplicacao.GERAL)) == Decisao.APTO:
                    total += 1
        return total

    cobertura = []
    for app, proc, rotulo in CONTEXTOS_COBERTURA_CRITICOS:
        atual_qtd = _contar(estado_atual, app, proc)
        proj_qtd = _contar(estado_proj, app, proc)
        cobertura.append({
            "aplicacao": app,
            "processo": proc,
            "rotulo": rotulo,
            "aprovados_atual": atual_qtd,
            "aprovados_projetado": proj_qtd,
            "sem_cobertura_projetada": proj_qtd == 0,
        })
    return cobertura


def analisar_planilha_revisao(
    *,
    caminho_arquivo: str | Path | None = None,
    caminho_original: str | Path | None = None,
    lote: str = "todos",
    aprovados_ids: set[int] | None = None,
) -> dict[str, Any]:
    """
    Executa análise completa (somente leitura) da planilha contra o banco atual.
    Retorna relatório estruturado com todas as ações, bloqueios, lacunas, divergências,
    edições concorrentes, erros de mistura e cobertura por contexto.
    """
    if lote not in LOTES_VALIDOS:
        raise ValueError(f"Lote inválido: '{lote}'. Opções: {', '.join(LOTES_VALIDOS)}.")

    path = Path(caminho_arquivo) if caminho_arquivo else caminho_planilha_padrao()
    if not path.exists():
        raise ErroPlanilhaRevisao(f"Arquivo de revisão não encontrado: {path}")

    wb = load_workbook(path, data_only=True, read_only=False)
    try:
        linhas_fitas = _ler_aba_por_cabecalho(wb, ABA_FITAS, COLUNAS_OBRIGATORIAS_FITAS)
        linhas_resinas = _ler_aba_por_cabecalho(wb, ABA_RESINAS, COLUNAS_OBRIGATORIAS_RESINAS)
        linhas_misturas = _ler_aba_por_cabecalho(wb, ABA_MISTURAS, COLUNAS_OBRIGATORIAS_MISTURAS)
        pendencias_aux = []
        if ABA_PENDENCIAS in wb.sheetnames:
            try:
                pendencias_aux = _ler_aba_por_cabecalho(
                    wb, ABA_PENDENCIAS, ("Aba origem", "ID", "Código", "Material", "Prioridade", "Tipo de pendência", "Ação necessária")
                )
            except ErroPlanilhaRevisao:
                pendencias_aux = []
    finally:
        wb.close()

    # Auditoria opcional contra arquivo original (somente leitura)
    auditoria_original: dict[str, Any] = {"informado": False, "diferencas_ids": []}
    if caminho_original:
        orig_path = Path(caminho_original)
        if not orig_path.exists():
            raise ErroPlanilhaRevisao(f"Arquivo original de referência não encontrado: {orig_path}")
        auditoria_original["informado"] = True
        wb_orig = load_workbook(orig_path, data_only=True, read_only=False)
        try:
            orig_ids_fitas = set()
            if ABA_FITAS in wb_orig.sheetnames:
                ws_o = wb_orig[ABA_FITAS]
                for r in range(1, ws_o.max_row + 1):
                    pid = _parse_int_estrito(ws_o.cell(row=r, column=1).value)
                    if pid:
                        orig_ids_fitas.add(pid)
            rev_ids_fitas = {_parse_int_estrito(l["ID"]) for l in linhas_fitas if _parse_int_estrito(l["ID"])}
            auditoria_original["diferencas_ids"] = sorted(rev_ids_fitas ^ orig_ids_fitas)
        finally:
            wb_orig.close()

    aprovados_set = set(aprovados_ids or set())
    acoes: list[AcaoRevisao] = []
    erros_vinculo: list[dict[str, Any]] = []
    lacunas_taxonomia: list[dict[str, Any]] = []
    edicoes_concorrentes: list[dict[str, Any]] = []
    divergencias_ficha: list[dict[str, Any]] = []
    revisoes_nominais_sem_codigo: list[dict[str, Any]] = []
    pendencias_revisao: list[dict[str, Any]] = []
    erros_mistura: list[dict[str, Any]] = []

    # Cache dos modelos atuais no banco
    isolacoes_db = {obj.pk: obj for obj in Isolacao.objects.select_related("familia").all()}
    fitas_db = {obj.pk: obj for obj in Fita.objects.select_related("familia").all()}
    resinas_db = {obj.pk: obj for obj in ResinaVerniz.objects.select_related("familia").all()}
    familias_por_nome = {_norm(f.nome): f for f in FamiliaMaterial.objects.all()}

    aptidoes_db: dict[tuple[int, str, str], AptidaoTecnicaMaterial] = {
        (a.material_id, a.aplicacao, a.processo): a
        for a in AptidaoTecnicaMaterial.objects.all()
    }

    def _adicionar_acao_aptidao(
        *,
        mat_id: int,
        modelo_nome: str,
        codigo: str,
        nome: str,
        aplicacao: str,
        processo: str,
        decisao: str,
        evidencia: str,
        revisao_ficha: str,
        linha: int,
        aba: str,
    ):
        existente = aptidoes_db.get((mat_id, aplicacao, processo))
        if (
            existente is not None
            and existente.decisao == decisao
            and (existente.revisao_ficha or "") == (revisao_ficha or "")
            and (existente.evidencia or "") == (evidencia or "")
        ):
            return
        acoes.append(AcaoRevisao(
            lote="aptidao",
            material_id=mat_id,
            modelo=modelo_nome,
            codigo=codigo,
            nome=nome,
            campo=f"aptidao:{aplicacao}:{processo}",
            valor_atual=existente.decisao if existente else "(inexistente)",
            valor_proposto=decisao,
            aplicavel=True,
            motivo=evidencia or f"Aptidão {decisao} para {aplicacao} ({processo})",
            linha=linha,
            aba=aba,
            extra={
                "aplicacao": aplicacao,
                "processo": processo,
                "decisao": decisao,
                "evidencia": evidencia,
                "revisao_ficha": revisao_ficha,
            },
        ))

    # ==========================================================================
    # 1. ABA: FITAS E ISOLANTES
    # ==========================================================================
    for row in linhas_fitas:
        linha_num = row["_linha"]
        mat_id = _parse_int_estrito(row["ID"])
        modelo_raw = _str_limpo(row["Modelo no sistema"])
        modelo_cls = MAPA_MODELO_SISTEMA.get(_norm(modelo_raw))
        codigo_plan = _str_limpo(row["Código"])
        nome_plan = _str_limpo(row["Material"])
        status_rev = _str_limpo(row["Status revisão"])
        ref_ficha = _str_limpo(row["Referência da ficha / revisão"])[:160]
        obs_rev = _str_limpo(row["Observações da revisão"])

        if mat_id is None or modelo_cls is None:
            erros_vinculo.append({
                "aba": ABA_FITAS,
                "linha": linha_num,
                "id": row["ID"],
                "modelo": modelo_raw,
                "material": nome_plan,
                "motivo": "ID ausente/inválido ou 'Modelo no sistema' não reconhecido (esperado Isolacao ou Fita).",
            })
            continue

        obj = isolacoes_db.get(mat_id) if modelo_cls is Isolacao else fitas_db.get(mat_id)
        if obj is None:
            erros_vinculo.append({
                "aba": ABA_FITAS,
                "linha": linha_num,
                "id": mat_id,
                "modelo": modelo_raw,
                "material": nome_plan,
                "motivo": f"Registro ID {mat_id} não encontrado no modelo {modelo_cls.__name__}.",
            })
            continue

        cod_db = (obj.codigo_material or "").strip()
        if not cod_db and not codigo_plan:
            revisoes_nominais_sem_codigo.append({
                "aba": ABA_FITAS,
                "linha": linha_num,
                "id": mat_id,
                "modelo": modelo_cls.__name__,
                "material_banco": obj.nome,
                "material_planilha": nome_plan,
            })

        # --- LOTE 1: categoria_familia ---
        cat_sug_raw = _str_limpo(row["Categoria sugerida"])
        cat_cad_raw = _str_limpo(row["Categoria cadastrada"])
        mapa_cat = MAPA_CATEGORIA_ISOLACAO if modelo_cls is Isolacao else MAPA_CATEGORIA_FITA
        cat_atual = obj.categoria or ""
        cat_alvo = cat_atual
        if cat_sug_raw:
            cat_norm = _norm(cat_sug_raw)
            if modelo_cls is Isolacao and cat_norm in LACUNAS_TAXONOMIA_ISOLACAO:
                lacunas_taxonomia.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "modelo": modelo_cls.__name__,
                    "material": obj.nome,
                    "categoria_sugerida": cat_sug_raw,
                    "motivo": "Categoria sugerida não existe no enum atual de Isolacao; mantida em revisão sem coerção.",
                })
            elif cat_norm not in mapa_cat:
                lacunas_taxonomia.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "modelo": modelo_cls.__name__,
                    "material": obj.nome,
                    "categoria_sugerida": cat_sug_raw,
                    "motivo": f"Categoria '{cat_sug_raw}' não mapeada em {modelo_cls.__name__}.Categoria.",
                })
            else:
                cat_nova = mapa_cat[cat_norm]
                cat_alvo = cat_nova
                if cat_nova != cat_atual:
                    if not _valores_equivalentes_texto(cat_atual, cat_cad_raw, mapa_cat):
                        edicoes_concorrentes.append({
                            "aba": ABA_FITAS,
                            "linha": linha_num,
                            "id": mat_id,
                            "campo": "categoria",
                            "banco": cat_atual,
                            "snapshot_planilha": cat_cad_raw,
                            "proposto": cat_nova,
                        })
                    else:
                        acoes.append(AcaoRevisao(
                            lote="categoria_familia",
                            material_id=mat_id,
                            modelo=modelo_cls.__name__,
                            codigo=cod_db,
                            nome=obj.nome,
                            campo="categoria",
                            valor_atual=cat_atual,
                            valor_proposto=cat_nova,
                            linha=linha_num,
                            aba=ABA_FITAS,
                        ))

        # Família sugerida (reaproveita FamiliaMaterial existente ou cria nova)
        fam_sug_raw = _str_limpo(row["Família sugerida"])
        fab_sug_raw = _str_limpo(row["Fabricante sugerido"])
        if fam_sug_raw and _norm(fam_sug_raw) not in ("-", "—", "n/a", "revisar", "pendente", "sem familia"):
            fam_atual_nome = obj.familia.nome if obj.familia_id and obj.familia else ""
            if _norm(fam_atual_nome) != _norm(fam_sug_raw):
                acoes.append(AcaoRevisao(
                    lote="categoria_familia",
                    material_id=mat_id,
                    modelo=modelo_cls.__name__,
                    codigo=cod_db,
                    nome=obj.nome,
                    campo="familia",
                    valor_atual=fam_atual_nome or "(sem família)",
                    valor_proposto=fam_sug_raw,
                    linha=linha_num,
                    aba=ABA_FITAS,
                    extra={"familia_nome": fam_sug_raw[:120], "fabricante": fab_sug_raw[:120]},
                ))

        # Substrato e Classe térmica
        mapa_sub = MAPA_SUBSTRATO_ISOLACAO if modelo_cls is Isolacao else MAPA_SUBSTRATO_FITA
        sub_rev_raw = _str_limpo(row["Substrato revisado"])
        if sub_rev_raw and _norm(sub_rev_raw) in mapa_sub:
            sub_novo = mapa_sub[_norm(sub_rev_raw)]
            if sub_novo != (obj.substrato or ""):
                acoes.append(AcaoRevisao(
                    lote="categoria_familia",
                    material_id=mat_id,
                    modelo=modelo_cls.__name__,
                    codigo=cod_db,
                    nome=obj.nome,
                    campo="substrato",
                    valor_atual=obj.substrato or "",
                    valor_proposto=sub_novo,
                    linha=linha_num,
                    aba=ABA_FITAS,
                ))

        ct_rev_raw = _str_limpo(row["Classe térmica revisada"])
        if ct_rev_raw and _norm(ct_rev_raw) in MAPA_CLASSE_TERMICA:
            ct_nova = MAPA_CLASSE_TERMICA[_norm(ct_rev_raw)]
            if ct_nova != (obj.classe_termica or ""):
                acoes.append(AcaoRevisao(
                    lote="categoria_familia",
                    material_id=mat_id,
                    modelo=modelo_cls.__name__,
                    codigo=cod_db,
                    nome=obj.nome,
                    campo="classe_termica",
                    valor_atual=obj.classe_termica or "",
                    valor_proposto=ct_nova,
                    linha=linha_num,
                    aba=ABA_FITAS,
                ))

        # --- LOTE 2: ficha_dimensional ---
        campos_num_fitas = [
            ("espessura_mm", "Espessura cadastrada (mm)", "Espessura ficha (mm)"),
            ("largura_mm", "Largura cadastrada (mm)", "Largura ficha (mm)"),
            ("comprimento_rolo_m", "Rolo cadastrado (m)", "Rolo ficha (m)"),
        ]
        if modelo_cls is Isolacao:
            campos_num_fitas.append(("tensao_maxima_kv", "Tensão máx. cadastrada (kV)", "Tensão máx. sugerida (kV)"))
            if cat_alvo == Isolacao.Categoria.PAPEL_FILME:
                campos_num_fitas.append(("metros_por_kg", "", "Rendimento (m/kg)"))

        for campo_db, col_cad, col_ficha in campos_num_fitas:
            ficha_dec, ficha_textual = _parse_decimal_estrito(row.get(col_ficha))
            if ficha_textual:
                pendencias_revisao.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "campo": campo_db,
                    "valor": _str_limpo(row.get(col_ficha)),
                    "motivo": f"Valor não numérico puro em '{col_ficha}'; ignorado na carga automática.",
                })
                continue
            if ficha_dec is None:
                continue

            atual_dec = getattr(obj, campo_db, None)
            if atual_dec is not None and abs(atual_dec - ficha_dec) < Decimal("0.0005"):
                continue

            if col_cad and not _valores_equivalentes_decimal(atual_dec, row.get(col_cad)):
                edicoes_concorrentes.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "campo": campo_db,
                    "banco": str(atual_dec),
                    "snapshot_planilha": _str_limpo(row.get(col_cad)),
                    "proposto": str(ficha_dec),
                })
                continue

            divergente_existente = atual_dec is not None and abs(atual_dec - ficha_dec) >= Decimal("0.0005")
            if divergente_existente:
                divergencias_ficha.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "modelo": modelo_cls.__name__,
                    "material": obj.nome,
                    "campo": campo_db,
                    "banco": str(atual_dec),
                    "ficha": str(ficha_dec),
                    "motivo": "Divergência entre valor atual no banco e ficha técnica; exige aprovação explícita (--aprovados-ids).",
                })
            acoes.append(AcaoRevisao(
                lote="ficha_dimensional",
                material_id=mat_id,
                modelo=modelo_cls.__name__,
                codigo=cod_db,
                nome=obj.nome,
                campo=campo_db,
                valor_atual=str(atual_dec) if atual_dec is not None else "(vazio)",
                valor_proposto=str(ficha_dec),
                aplicavel=(not divergente_existente) or (mat_id in aprovados_set),
                requer_aprovacao_explicita=divergente_existente,
                motivo="Preenchimento de campo vazio" if not divergente_existente else "Divergência banco x ficha (exige --aprovados-ids)",
                linha=linha_num,
                aba=ABA_FITAS,
                extra={"decimal_val": ficha_dec},
            ))

        # --- LOTE 3: classificacao_fita (escopo estrito: somente mica de isolação principal!) ---
        classe_rev_raw = _str_limpo(row["Classe da fita revisada"])
        classe_cad_raw = _str_limpo(row["Classe da fita cadastrada"])
        classe_atual = obj.tipo_fita_isolante or ""
        classe_rev_norm = _norm(classe_rev_raw)

        # Verifica se o registro é elegível para tipo_fita_isolante (fita de mica para isolação principal)
        fins_plan_norm = _norm(row["Finalidades / Aplicações confirmadas"])
        eh_mica_principal = (
            cat_alvo == (Isolacao.Categoria.FITA_MICA if modelo_cls is Isolacao else Fita.Categoria.FITA_MICA)
            and (
                eh_fita_isolante_elegivel(obj)
                or "principal" in fins_plan_norm
                or "cabeceira" in fins_plan_norm
            )
        )

        if classe_rev_raw:
            if classe_rev_norm.startswith("nao aplicavel"):
                if classe_atual:
                    acoes.append(AcaoRevisao(
                        lote="classificacao_fita",
                        material_id=mat_id,
                        modelo=modelo_cls.__name__,
                        codigo=cod_db,
                        nome=obj.nome,
                        campo="tipo_fita_isolante",
                        valor_atual=classe_atual,
                        valor_proposto="",
                        motivo="Limpeza de valor legado indevido em fita fora da isolação principal de mica.",
                        linha=linha_num,
                        aba=ABA_FITAS,
                    ))
            elif classe_rev_norm in MAPA_CLASSE_FITA_EXATA:
                novo_tipo = MAPA_CLASSE_FITA_EXATA[classe_rev_norm]
                if not eh_mica_principal:
                    pendencias_revisao.append({
                        "aba": ABA_FITAS,
                        "linha": linha_num,
                        "id": mat_id,
                        "campo": "tipo_fita_isolante",
                        "valor": classe_rev_raw,
                        "motivo": "Recusado: tipo_fita_isolante só se aplica a fitas de mica destinadas à isolação principal.",
                    })
                elif novo_tipo != classe_atual:
                    mapa_tfi = {
                        "prepreg": TipoFitaIsolante.PREPREG,
                        "fita de mica seca": TipoFitaIsolante.MICA_SECA,
                    }
                    if not _valores_equivalentes_texto(classe_atual, classe_cad_raw, mapa_tfi):
                        edicoes_concorrentes.append({
                            "aba": ABA_FITAS,
                            "linha": linha_num,
                            "id": mat_id,
                            "campo": "tipo_fita_isolante",
                            "banco": classe_atual,
                            "snapshot_planilha": classe_cad_raw,
                            "proposto": novo_tipo,
                        })
                    else:
                        acoes.append(AcaoRevisao(
                            lote="classificacao_fita",
                            material_id=mat_id,
                            modelo=modelo_cls.__name__,
                            codigo=cod_db,
                            nome=obj.nome,
                            campo="tipo_fita_isolante",
                            valor_atual=classe_atual or "(vazio)",
                            valor_proposto=novo_tipo,
                            motivo=f"Classificação confirmada ({classe_rev_raw}).",
                            linha=linha_num,
                            aba=ABA_FITAS,
                        ))
            else:
                # Ex.: "Prepreg (estágio B — semicondutiva RR/VPI)" ou pendência textual -> NUNCA mapear!
                pendencias_revisao.append({
                    "aba": ABA_FITAS,
                    "linha": linha_num,
                    "id": mat_id,
                    "campo": "tipo_fita_isolante",
                    "valor": classe_rev_raw,
                    "motivo": "Rótulo fora do domínio exato ('Prepreg' / 'Fita de mica seca' / 'Não aplicável'); mantido em revisão.",
                })

        # --- LOTE 4: aptidao (fitas/isolantes) ---
        if row["Finalidades / Aplicações confirmadas"]:
            tokens_app = [t.strip() for t in re.split(r"[;|,]", str(row["Finalidades / Aplicações confirmadas"])) if t.strip()]
            confirmado = _status_confirmado(status_rev)
            for tok in tokens_app:
                app_cod, tok_pend = _resolver_token_aplicacao(tok)
                if not app_cod:
                    continue
                dec_fita = Decisao.APTO if (confirmado and not tok_pend) else Decisao.PENDENTE
                if app_cod == Aplicacao.ISOLACAO_RETA:
                    tipo_efetivo = (
                        MAPA_CLASSE_FITA_EXATA.get(classe_rev_norm)
                        if (classe_rev_norm in MAPA_CLASSE_FITA_EXATA and eh_mica_principal)
                        else (classe_atual if eh_mica_principal else "")
                    )
                    if tipo_efetivo == TipoFitaIsolante.PREPREG:
                        _adicionar_acao_aptidao(
                            mat_id=mat_id, modelo_nome=modelo_cls.__name__, codigo=cod_db, nome=obj.nome,
                            aplicacao=app_cod, processo=ProcessoAplicacao.RESIN_RICH, decisao=dec_fita,
                            evidencia=obs_rev or f"Revisão planilha ({status_rev})", revisao_ficha=ref_ficha,
                            linha=linha_num, aba=ABA_FITAS,
                        )
                    elif tipo_efetivo == TipoFitaIsolante.MICA_SECA:
                        for proc_ms in (ProcessoAplicacao.VPI, ProcessoAplicacao.MANUAL):
                            _adicionar_acao_aptidao(
                                mat_id=mat_id, modelo_nome=modelo_cls.__name__, codigo=cod_db, nome=obj.nome,
                                aplicacao=app_cod, processo=proc_ms, decisao=dec_fita,
                                evidencia=obs_rev or f"Revisão planilha ({status_rev})", revisao_ficha=ref_ficha,
                                linha=linha_num, aba=ABA_FITAS,
                            )
                    else:
                        _adicionar_acao_aptidao(
                            mat_id=mat_id, modelo_nome=modelo_cls.__name__, codigo=cod_db, nome=obj.nome,
                            aplicacao=app_cod, processo=ProcessoAplicacao.GERAL, decisao=Decisao.PENDENTE,
                            evidencia="Fita de isolação principal pendente de classificação (Prepreg ou Mica seca).",
                            revisao_ficha=ref_ficha, linha=linha_num, aba=ABA_FITAS,
                        )
                else:
                    _adicionar_acao_aptidao(
                        mat_id=mat_id, modelo_nome=modelo_cls.__name__, codigo=cod_db, nome=obj.nome,
                        aplicacao=app_cod, processo=ProcessoAplicacao.GERAL, decisao=dec_fita,
                        evidencia=obs_rev or f"Revisão planilha ({status_rev})", revisao_ficha=ref_ficha,
                        linha=linha_num, aba=ABA_FITAS,
                    )

    # ==========================================================================
    # 2. ABA: RESINAS, VERNIZES E TINTAS
    # ==========================================================================
    for row in linhas_resinas:
        linha_num = row["_linha"]
        mat_id = _parse_int_estrito(row["ID"])
        codigo_plan = _str_limpo(row["Código"])
        nome_plan = _str_limpo(row["Material"])
        status_rev = _str_limpo(row["Status revisão"])
        ref_ficha = _str_limpo(row["Referência da ficha / revisão"])[:160]
        obs_rev = _str_limpo(row["Observações da revisão"])

        if mat_id is None:
            erros_vinculo.append({
                "aba": ABA_RESINAS, "linha": linha_num, "id": row["ID"],
                "modelo": "ResinaVerniz", "material": nome_plan,
                "motivo": "ID ausente ou inválido na aba de resinas.",
            })
            continue

        obj = resinas_db.get(mat_id)
        if obj is None:
            erros_vinculo.append({
                "aba": ABA_RESINAS, "linha": linha_num, "id": mat_id,
                "modelo": "ResinaVerniz", "material": nome_plan,
                "motivo": f"Registro ID {mat_id} não encontrado em ResinaVerniz.",
            })
            continue

        cod_db = (obj.codigo_material or "").strip()
        if not cod_db and not codigo_plan:
            revisoes_nominais_sem_codigo.append({
                "aba": ABA_RESINAS, "linha": linha_num, "id": mat_id,
                "modelo": "ResinaVerniz", "material_banco": obj.nome, "material_planilha": nome_plan,
            })

        # --- LOTE 1: categoria_familia ---
        for campo_db, col_cad, col_rev, mapa in (
            ("categoria_quimica", "Categoria cadastrada", "Categoria revisada", MAPA_CATEGORIA_RESINA),
            ("base_quimica", "Base química cadastrada", "Base química revisada", MAPA_BASE_QUIMICA),
            ("sistema_componentes", "Sistema aplicação cadastrado", "Sistema aplicação revisado", MAPA_SISTEMA_APLICACAO),
            ("modo_cura", "Modo de cura cadastrado", "Modo de cura revisado", MAPA_MODO_CURA),
            ("classe_termica", "Classe térmica cadastrada", "Classe térmica revisada", MAPA_CLASSE_TERMICA),
        ):
            rev_raw = _str_limpo(row.get(col_rev))
            if not rev_raw or _norm(rev_raw) in ("-", "—", "n/a", "revisar", "pendente"):
                continue
            rev_norm = _norm(rev_raw)
            if rev_norm not in mapa:
                pendencias_revisao.append({
                    "aba": ABA_RESINAS, "linha": linha_num, "id": mat_id,
                    "campo": campo_db, "valor": rev_raw,
                    "motivo": f"Rótulo '{rev_raw}' fora do mapeamento exato de {campo_db}; mantido em revisão.",
                })
                continue
            val_novo = mapa[rev_norm]
            val_atual = getattr(obj, campo_db, "") or ""
            if val_novo != val_atual:
                cad_raw = _str_limpo(row.get(col_cad))
                if not _valores_equivalentes_texto(val_atual, cad_raw, mapa):
                    edicoes_concorrentes.append({
                        "aba": ABA_RESINAS, "linha": linha_num, "id": mat_id,
                        "campo": campo_db, "banco": val_atual,
                        "snapshot_planilha": cad_raw, "proposto": val_novo,
                    })
                else:
                    acoes.append(AcaoRevisao(
                        lote="categoria_familia",
                        material_id=mat_id,
                        modelo="ResinaVerniz",
                        codigo=cod_db,
                        nome=obj.nome,
                        campo=campo_db,
                        valor_atual=val_atual or "(vazio)",
                        valor_proposto=val_novo,
                        linha=linha_num,
                        aba=ABA_RESINAS,
                    ))

        fam_sug_raw = _str_limpo(row["Família sugerida"])
        fab_sug_raw = _str_limpo(row["Fabricante sugerido"])
        if fam_sug_raw and _norm(fam_sug_raw) not in ("-", "—", "n/a", "revisar", "pendente", "sem familia"):
            fam_atual_nome = obj.familia.nome if obj.familia_id and obj.familia else ""
            if _norm(fam_atual_nome) != _norm(fam_sug_raw):
                acoes.append(AcaoRevisao(
                    lote="categoria_familia",
                    material_id=mat_id,
                    modelo="ResinaVerniz",
                    codigo=cod_db,
                    nome=obj.nome,
                    campo="familia",
                    valor_atual=fam_atual_nome or "(sem família)",
                    valor_proposto=fam_sug_raw,
                    linha=linha_num,
                    aba=ABA_RESINAS,
                    extra={"familia_nome": fam_sug_raw[:120], "fabricante": fab_sug_raw[:120]},
                ))

        # --- LOTE 4: aptidao (VPI e Manual separados + outras aplicações) ---
        dec_vpi = _interpretar_decisao_celula(row.get("Apto para VPI"))
        if dec_vpi is not None:
            if dec_vpi == Decisao.APTO and not _status_confirmado(status_rev):
                dec_vpi = Decisao.PENDENTE
            _adicionar_acao_aptidao(
                mat_id=mat_id, modelo_nome="ResinaVerniz", codigo=cod_db, nome=obj.nome,
                aplicacao=Aplicacao.IMPREGNACAO_PRINCIPAL, processo=ProcessoAplicacao.VPI,
                decisao=dec_vpi,
                evidencia=_str_limpo(row.get("Apto para VPI")) + (f" — {obs_rev}" if obs_rev else ""),
                revisao_ficha=ref_ficha, linha=linha_num, aba=ABA_RESINAS,
            )

        dec_manual = _interpretar_decisao_celula(row.get("Apto para impregnação manual"))
        if dec_manual is not None:
            if dec_manual == Decisao.APTO and not _status_confirmado(status_rev):
                dec_manual = Decisao.PENDENTE
            _adicionar_acao_aptidao(
                mat_id=mat_id, modelo_nome="ResinaVerniz", codigo=cod_db, nome=obj.nome,
                aplicacao=Aplicacao.IMPREGNACAO_PRINCIPAL, processo=ProcessoAplicacao.MANUAL,
                decisao=dec_manual,
                evidencia=_str_limpo(row.get("Apto para impregnação manual")) + (f" — {obs_rev}" if obs_rev else ""),
                revisao_ficha=ref_ficha, linha=linha_num, aba=ABA_RESINAS,
            )

        outras_raw = _str_limpo(row.get("Outras aplicações confirmadas"))
        if outras_raw:
            confirmado_res = _status_confirmado(status_rev)
            for tok in [t.strip() for t in re.split(r"[;|,]", outras_raw) if t.strip()]:
                app_cod, tok_pend = _resolver_token_aplicacao(tok)
                if not app_cod or app_cod == Aplicacao.IMPREGNACAO_PRINCIPAL:
                    continue
                dec_outra = Decisao.APTO if (confirmado_res and not tok_pend) else Decisao.PENDENTE
                _adicionar_acao_aptidao(
                    mat_id=mat_id, modelo_nome="ResinaVerniz", codigo=cod_db, nome=obj.nome,
                    aplicacao=app_cod, processo=ProcessoAplicacao.GERAL,
                    decisao=dec_outra,
                    evidencia=obs_rev or f"Revisão planilha ({status_rev})",
                    revisao_ficha=ref_ficha, linha=linha_num, aba=ABA_RESINAS,
                )

    # ==========================================================================
    # 3. ABA: COMPONENTES DAS MISTURAS + AUDITORIA DO BANCO ATUAL
    # ==========================================================================
    sistemas_auditados: set[int] = set()
    for row in linhas_misturas:
        linha_num = row["_linha"]
        sis_id = _parse_int_estrito(row["ID sistema"])
        comp_id = _parse_int_estrito(row["ID componente"])
        sis_nome = _str_limpo(row["Sistema / produto"])
        comp_nome = _str_limpo(row["Componente"])
        instr_rev = _str_limpo(row["Proporção / instrução revisada"])

        if sis_id is None or comp_id is None:
            erros_mistura.append({
                "aba": ABA_MISTURAS, "linha": linha_num, "sistema_id": row["ID sistema"],
                "componente_id": row["ID componente"], "tipo": "id_invalido",
                "motivo": "ID de sistema ou componente ausente/inválido.",
            })
            continue

        sistemas_auditados.add(sis_id)
        if sis_id not in resinas_db:
            erros_mistura.append({
                "aba": ABA_MISTURAS, "linha": linha_num, "sistema_id": sis_id,
                "componente_id": comp_id, "tipo": "sistema_inexistente",
                "motivo": f"Sistema ID {sis_id} ({sis_nome}) não encontrado em ResinaVerniz.",
            })
        if comp_id not in resinas_db:
            erros_mistura.append({
                "aba": ABA_MISTURAS, "linha": linha_num, "sistema_id": sis_id,
                "componente_id": comp_id, "tipo": "componente_inexistente",
                "motivo": f"Componente ID {comp_id} ({comp_nome}) não encontrado em ResinaVerniz.",
            })

        if sis_id == comp_id:
            erros_mistura.append({
                "aba": ABA_MISTURAS, "linha": linha_num, "sistema_id": sis_id,
                "componente_id": comp_id, "tipo": "autorreferencia",
                "motivo": f"Autorreferência: sistema ID {sis_id} ({sis_nome}) referencia a si mesmo.",
            })
            if ComponenteMistura.objects.filter(sistema_id=sis_id, componente_id=comp_id).exists():
                acoes.append(AcaoRevisao(
                    lote="integridade_mistura",
                    material_id=sis_id,
                    modelo="ComponenteMistura",
                    codigo=_str_limpo(row["Código sistema"]),
                    nome=sis_nome,
                    campo="remover_autorreferencia",
                    valor_atual=f"sistema={sis_id} -> componente={comp_id}",
                    valor_proposto="(remover vínculo inválido)",
                    aplicavel=(sis_id in aprovados_set),
                    requer_aprovacao_explicita=True,
                    motivo="Remoção de vínculo autorreferente exige aprovação explícita (--aprovados-ids).",
                    linha=linha_num,
                    aba=ABA_MISTURAS,
                    extra={"sistema_id": sis_id, "componente_id": comp_id},
                ))
        elif instr_rev:
            # Nunca converte instrução textual em número automaticamente
            pendencias_revisao.append({
                "aba": ABA_MISTURAS, "linha": linha_num, "id": sis_id,
                "campo": "proporcao_instrucao",
                "valor": instr_rev,
                "motivo": "Instrução textual de mistura mantida para revisão manual no cadastro (não convertida automaticamente).",
            })

    # Audita também todos os sistemas com ComponenteMistura no banco
    for sis_id_db in set(ComponenteMistura.objects.values_list("sistema_id", flat=True)):
        sis_obj = resinas_db.get(sis_id_db)
        if sis_obj is None:
            continue
        val_m = validar_mistura_quimica(sis_obj)
        if not val_m["valida"]:
            for err_txt in val_m["erros"]:
                erros_mistura.append({
                    "aba": "Banco (ComponenteMistura)",
                    "linha": 0,
                    "sistema_id": sis_id_db,
                    "componente_id": None,
                    "tipo": "validacao_banco",
                    "motivo": err_txt,
                })

    # Filtra pelo lote solicitado (mantendo todas as ações de aptidão para projeção de cobertura)
    acoes_aptidao_todas = [a for a in acoes if a.lote == "aptidao"]
    acoes_lote = acoes if lote == "todos" else [a for a in acoes if a.lote == lote]

    contagem_por_lote: dict[str, dict[str, int]] = {}
    for nome_lote in ("categoria_familia", "ficha_dimensional", "classificacao_fita", "aptidao", "integridade_mistura"):
        do_lote = [a for a in acoes if a.lote == nome_lote]
        contagem_por_lote[nome_lote] = {
            "total": len(do_lote),
            "aplicaveis": sum(1 for a in do_lote if a.aplicavel),
            "aguardando_aprovacao": sum(1 for a in do_lote if not a.aplicavel),
        }

    cobertura = _calcular_cobertura_atual_e_projetada(acoes_aptidao_todas)

    return {
        "arquivo": str(path),
        "lote": lote,
        "linhas_lidas": {
            "fitas_isolantes": len(linhas_fitas),
            "resinas_vernizes_tintas": len(linhas_resinas),
            "componentes_misturas": len(linhas_misturas),
            "pendencias_auxiliares": len(pendencias_aux),
        },
        "auditoria_original": auditoria_original,
        "contagem_por_lote": contagem_por_lote,
        "acoes": acoes_lote,
        "erros_vinculo": erros_vinculo,
        "lacunas_taxonomia": lacunas_taxonomia,
        "edicoes_concorrentes": edicoes_concorrentes,
        "divergencias_ficha": divergencias_ficha,
        "revisoes_nominais_sem_codigo": revisoes_nominais_sem_codigo,
        "pendencias_revisao": pendencias_revisao,
        "erros_mistura": erros_mistura,
        "cobertura_contextos": cobertura,
        "familias_cache": familias_por_nome,
    }


def aplicar_revisao_catalogo(
    *,
    caminho_arquivo: str | Path | None = None,
    caminho_original: str | Path | None = None,
    lote: str = "todos",
    aprovados_ids: set[int] | None = None,
    responsavel: str = "revisar_catalogo_materiais",
) -> dict[str, Any]:
    """
    Aplica em transação única com `select_for_update()` apenas as ações elegíveis
    do lote informado (e os IDs explicitamente autorizados em `aprovados_ids` para
    divergências de ficha e remoções de autorreferência). É idempotente.
    """
    analise = analisar_planilha_revisao(
        caminho_arquivo=caminho_arquivo,
        caminho_original=caminho_original,
        lote=lote,
        aprovados_ids=aprovados_ids,
    )
    acoes_aplicaveis = [a for a in analise["acoes"] if a.aplicavel]
    aplicadas = 0
    ignoradas = len(analise["acoes"]) - len(acoes_aplicaveis)

    if not acoes_aplicaveis:
        return {**analise, "aplicado": True, "acoes_aplicadas": 0, "acoes_ignoradas": ignoradas}

    agora = timezone.now()
    with transaction.atomic():
        ids_travar = sorted({a.material_id for a in acoes_aplicaveis})
        list(Material.objects.select_for_update().filter(pk__in=ids_travar))

        familias_por_nome = {_norm(f.nome): f for f in FamiliaMaterial.objects.select_for_update().all()}

        for acao in acoes_aplicaveis:
            if acao.lote in ("categoria_familia", "ficha_dimensional", "classificacao_fita"):
                model_cls = {"Isolacao": Isolacao, "Fita": Fita, "ResinaVerniz": ResinaVerniz}.get(acao.modelo)
                if model_cls is None:
                    continue
                obj = model_cls.objects.select_for_update().filter(pk=acao.material_id).first()
                if obj is None:
                    continue

                if acao.campo == "familia":
                    fam_nome = acao.extra["familia_nome"]
                    fab_nome = acao.extra.get("fabricante", "")
                    fam_obj = familias_por_nome.get(_norm(fam_nome))
                    if fam_obj is None:
                        slug = _slug_identificador_familia(fam_nome) or f"familia-{acao.material_id}"
                        base_slug = slug
                        sufixo = 1
                        while FamiliaMaterial.objects.filter(identificador=slug).exists():
                            sufixo += 1
                            slug = f"{base_slug[:110]}-{sufixo}"
                        fam_obj = FamiliaMaterial.objects.create(
                            nome=fam_nome,
                            identificador=slug,
                            fabricante=fab_nome,
                            ativo=True,
                        )
                        familias_por_nome[_norm(fam_nome)] = fam_obj
                    if obj.familia_id != fam_obj.pk:
                        obj.familia = fam_obj
                        obj.save(update_fields=["familia"])
                        aplicadas += 1
                elif acao.lote == "ficha_dimensional":
                    dec_val = acao.extra["decimal_val"]
                    if getattr(obj, acao.campo, None) != dec_val:
                        setattr(obj, acao.campo, dec_val)
                        obj.save(update_fields=[acao.campo])
                        aplicadas += 1
                else:
                    if getattr(obj, acao.campo, None) != acao.valor_proposto:
                        setattr(obj, acao.campo, acao.valor_proposto)
                        obj.save(update_fields=[acao.campo])
                        aplicadas += 1

            elif acao.lote == "aptidao":
                app = acao.extra["aplicacao"]
                proc = acao.extra["processo"]
                dec = acao.extra["decisao"]
                evid = acao.extra.get("evidencia", "")
                rev_f = acao.extra.get("revisao_ficha", "")
                reg, created = AptidaoTecnicaMaterial.objects.get_or_create(
                    material_id=acao.material_id,
                    aplicacao=app,
                    processo=proc,
                    defaults={
                        "decisao": dec,
                        "evidencia": evid,
                        "revisao_ficha": rev_f,
                        "responsavel": responsavel,
                        "data_decisao": agora,
                    },
                )
                if created:
                    aplicadas += 1
                else:
                    alterou = (
                        reg.decisao != dec
                        or (reg.evidencia or "") != evid
                        or (reg.revisao_ficha or "") != rev_f
                    )
                    if alterou:
                        reg.decisao = dec
                        reg.evidencia = evid
                        reg.revisao_ficha = rev_f
                        reg.responsavel = responsavel
                        reg.data_decisao = agora
                        reg.save(update_fields=["decisao", "evidencia", "revisao_ficha", "responsavel", "data_decisao", "data_atualizacao"])
                        aplicadas += 1

            elif acao.lote == "integridade_mistura" and acao.campo == "remover_autorreferencia":
                removidos, _ = ComponenteMistura.objects.filter(
                    sistema_id=acao.extra["sistema_id"],
                    componente_id=acao.extra["componente_id"],
                ).delete()
                if removidos:
                    aplicadas += 1

    # Recalcula cobertura pós-aplicação
    analise_pos = analisar_planilha_revisao(
        caminho_arquivo=caminho_arquivo,
        caminho_original=caminho_original,
        lote=lote,
        aprovados_ids=aprovados_ids,
    )
    return {
        **analise_pos,
        "aplicado": True,
        "acoes_aplicadas": aplicadas,
        "acoes_ignoradas": ignoradas,
    }
