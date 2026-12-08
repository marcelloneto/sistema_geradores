"""Constantes, expressões regulares e utilitários compartilhados pelos modelos do Organizador."""

from __future__ import annotations

import os
import re
import shutil
from datetime import datetime

from django.contrib.auth.models import User

CRIADOR_CHOICES = [
    ('Rebeca Palma', 'Rebeca Palma'),
    ('Marcello Neto', 'Marcello Neto'),
    ('Alexandre Oliveira', 'Alexandre Oliveira'),
    ('Fábio Watanabe', 'Fábio Watanabe'),
    ('Ricardo Ferreira', 'Ricardo Ferreira'),
    ('Bruno Romano', 'Bruno Romano'),
]

DISCIPLINA_CHOICES = [
    ('GER', 'Geral'),
    ('MEC', 'Mecânica'),
    ('ELE', 'Elétrica'),
]

TIPO_DOCUMENTO_CHOICES = [
    ('RT', 'Relatório técnico'),
    ('DT', 'Desenho técnico'),
    ('CRO', 'Cronograma'),
    ('PRO', 'Procedimento'),
    ('PO.PRO', 'Procedimento da produção'),
    ('IT.PRO', 'Instrução de trabalho da produção'),
    ('LM', 'Lista de Materiais'),
    ('PIT', 'Plano de Inspeção e teste'),
    ('DB', 'DataBook'),
    ('MC', 'Memorial de cálculo'),
]

EXTENSOES_EDITAVEIS_PERMITIDAS = {
    'RT': ['.docx', '.doc'],
    'DT': ['.slddrw', '.sldprt', '.sldasm', '.idw', '.dwg', '.dxf'],
    'CRO': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc', '.pptx', '.ppt'],
    'PRO': ['.docx', '.doc'],
    'PO.PRO': ['.docx', '.doc'],
    'IT.PRO': ['.docx', '.doc'],
    'LM': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'PIT': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'DB': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'MC': ['.docx', '.doc', '.xlsx', '.xls', '.xlsm', '.mpp'],
}

STATUS_DOCUMENTO_CHOICES = [
    ('Não iniciado', 'Não iniciado'),
    ('Em elaboração', 'Em elaboração'),
    ('Em revisão', 'Em revisão'),
    ('Em análise', 'Em análise'),
    ('Para aprovação', 'Para aprovação'),
    ('Aprovado', 'Aprovado'),
    ('Em fabricação', 'Em fabricação'),
    ('Cancelado', 'Cancelado'),
]

REVISAO_CHOICES = [(f"R{i:02d}", f"R{i:02d}") for i in range(10)]
REVISOES_VALIDAS = {cod for cod, _ in REVISAO_CHOICES}

_REGEX_CODIGO_E_REVISAO = re.compile(
    r"^(?P<codigo>(?:PO\.PRO|IT\.PRO|[A-Z]+)\.[A-Z0-9]+\.\d+\.\d+(?:\.\d+)?)"
    r"(?:\s*(?:[-_]\s*R(?P<r1>\d{1,2})|=R?(?P<r2>\d{1,2})|-(?P<r3>\d{1,2}))(?=$|[\s_\-]))?",
    re.IGNORECASE,
)

_REGEX_SUFIXO_REVISAO = re.compile(
    r"(?:[-_\s]R(\d{1,2})|=R?(\d{1,2})|-(\d{1,2}))$",
    re.IGNORECASE,
)


def decompor_nome_revisao_arquivo(nome_arquivo: str) -> tuple[str, str | None]:
    """
    Separa o nome-base (sem extensão) em `(codigo_base, revisao_normalizada)`.
    """
    if not nome_arquivo:
        return "", None
    stem = os.path.splitext(os.path.basename(str(nome_arquivo)))[0].strip()

    m_full = _REGEX_CODIGO_E_REVISAO.match(stem)
    if m_full:
        codigo_base = m_full.group("codigo").strip()
        dig = m_full.group("r1") or m_full.group("r2") or m_full.group("r3")
        if dig is not None:
            return codigo_base, f"R{int(dig):02d}"
        return codigo_base, None

    m = _REGEX_SUFIXO_REVISAO.search(stem)
    if not m:
        return stem, None
    dig = m.group(1) or m.group(2) or m.group(3)
    num = int(dig)
    codigo_base = stem[:m.start()].strip()
    return codigo_base, f"R{num:02d}"


def extrair_revisao_nome_arquivo(nome_arquivo: str) -> str | None:
    """Extrai e normaliza a revisão (ex.: 'R00', 'R01') do nome de um arquivo."""
    _, rev = decompor_nome_revisao_arquivo(nome_arquivo)
    return rev


def obter_choices_usuarios(
    incluir_vazio: bool = False,
    valor_atual: str | None = None,
    incluir_legado: bool = False,
    rotulo_vazio: str = "---------",
) -> list[tuple[str, str]]:
    """Retorna lista de tuplas (nome_valor, rotulo_exibicao) dos usuários ativos do sistema."""
    choices: list[tuple[str, str]] = []
    if incluir_vazio:
        choices.append(("", rotulo_vazio))

    vistos: set[str] = set()
    try:
        usuarios = (
            User.objects.filter(is_active=True)
            .select_related("perfil")
            .order_by("first_name", "last_name", "username")
        )
        for u in usuarios:
            perfil = getattr(u, "perfil", None)
            if perfil is not None and not perfil.ativo_responsavel:
                continue
            nome = u.get_full_name().strip() or u.username
            if not nome or nome in vistos:
                continue
            funcao = (perfil.funcao or "").strip() if perfil is not None else ""
            rotulo = f"{nome} — {funcao}" if funcao else nome
            choices.append((nome, rotulo))
            vistos.add(nome)
    except Exception:
        pass

    if incluir_legado:
        for nome, rotulo in CRIADOR_CHOICES:
            if nome not in vistos:
                choices.append((nome, rotulo))
                vistos.add(nome)

    if valor_atual and valor_atual not in vistos:
        choices.append((valor_atual, f"{valor_atual} (registro anterior)"))

    return choices


MODELO_CODIGO_CHOICES = [
    ('modelo_1', 'Modelo 1 — Conjunto / Subconjunto / Item (XX.YYYY.VV.UU.TT)'),
    ('modelo_2', 'Modelo 2 — Componente / Item (XX.YYYY.VVV.TTT)'),
]

TIPOS_DOCUMENTO_GERAIS = {'DB', 'LM', 'CRO', 'IT.PRO', 'PO.PRO', 'PIT', 'MC'}

_CHARS_INVALIDOS_PASTA = re.compile(r'[<>:"/\\|?*]+')


def sanitizar_segmento_pasta(texto: str, padrao: str = "SEM DEFINICAO") -> str:
    """Remove caracteres inválidos de nomes de pastas no Windows preservando acentos e caixa."""
    limpo = _CHARS_INVALIDOS_PASTA.sub("-", str(texto or "")).strip().rstrip(".")
    limpo = re.sub(r"\s+", " ", limpo)
    return limpo or padrao


def garantir_pasta(caminho: str) -> str:
    """Verifica se a pasta existe e cria sob demanda caso não exista."""
    if caminho and not os.path.exists(caminho):
        os.makedirs(caminho, exist_ok=True)
    return caminho


def executar_backup_e_exclusao_pasta(caminho_pasta_alvo):
    if caminho_pasta_alvo and os.path.exists(caminho_pasta_alvo):
        diretorio_pai = os.path.dirname(caminho_pasta_alvo)
        nome_pasta_original = os.path.basename(caminho_pasta_alvo)
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_pasta_backup = f"{nome_pasta_original}_{timestamp}"
        caminho_backup = os.path.join(diretorio_pai, nome_pasta_backup)
        try:
            shutil.copytree(caminho_pasta_alvo, caminho_backup)
            shutil.rmtree(caminho_pasta_alvo)
            return caminho_backup
        except Exception as e:
            print(f"Erro ao realizar backup físico no Explorer: {e}")
    return None


def _proximo_codigo_sequencial(codigos_existentes, digitos: int) -> str:
    """Retorna o próximo número sequencial formatado com zeros à esquerda."""
    maior = 0
    for cod in codigos_existentes:
        texto = str(cod or "").strip()
        if texto.isdigit():
            valor = int(texto)
            if valor > maior:
                maior = valor
    return f"{maior + 1:0{digitos}d}"
