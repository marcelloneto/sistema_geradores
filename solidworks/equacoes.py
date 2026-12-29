"""Leitura e geração de equações do piloto a partir da referência do projeto."""

from dataclasses import dataclass
from decimal import Decimal
import re

from django.conf import settings

from .modelos_cad import CAVALETE, ROEBEL


LINHA_VARIAVEL = re.compile(r'^\s*"(?P<nome>[^"]+)"\s*=\s*(?P<valor>.*?)\s*$')
NUMERO = re.compile(r"[+-]?\d+(?:\.\d+)?")
CONTAGENS = {"N_RANHURAS", "N_COLUNAS_CONDUTOR", "N_CONDUTOR_TOPO", "N_CONDUTOR_FUNDO", "PASSO", "N_CONDUTOR_ESPIRA", "N_ESPIRA_BOBINA", "N_COLUNAS_CONDUTORES"}
GRUPOS = {
    "ESPESSURA_CALCO": "Ranhura e calços",
    "N_RANHURAS": "Ranhura e calços",
    "RANHURA": "Ranhura e calços",
    "CUNHA": "Ranhura e calços",
    "DIAMETRO_INTERNO": "Ranhura e calços",
    "CONDUTOR": "Condutores e isolação",
    "N_COLUNAS_CONDUTOR": "Condutores e isolação",
    "N_CONDUTOR": "Condutores e isolação",
    "ISO": "Condutores e isolação",
}
ROTULOS = {
    "ISO_TRANSPOSICAO": "Espessura da isolação da transposição",
    "ISO_CONDUTORES": "Espessura da isolação entre colunas",
    "ESPESSURA_ISOLACAO": "Parede da isolação principal",
    "ESPESSURA_CONDUTOR_TOPO": "Espessura do condutor isolado de topo",
    "ESPESSURA_CONDUTOR_FUNDO": "Espessura do condutor isolado de fundo",
    "LARGURA_CONDUTOR_TOPO": "Largura do condutor isolado de topo",
    "LARGURA_CONDUTOR_FUNDO": "Largura do condutor isolado de fundo",
    "PONTA_CONEXAO": "Comprimento da ponta de conexão",
    "COMPRIMENTO_FORMA_FUNDO": "Comprimento da forma de Fundo",
    "COMPRIMENTO_FORMA_TOPO": "Comprimento da forma de Topo",
    "ESPESSURA_CALCO_COMPENSACAO": "Espessura do calço de compensação",
    "ESPESSURA_ISO_ESPIRA": "Espessura da isolação entre espiras",
    "N_CONDUTOR_ESPIRA": "Condutores por espira",
    "N_ESPIRA_BOBINA": "Espiras por bobina",
    "CALCO_FUNDO": "Espessura do calço de fundo",
    "ABERTURA_RANHURA": "Largura da boca da ranhura (E)",
    "DENTE_RANHURA": "Dente da ranhura (D)",
    "PARTE_RETA": "Parte reta geral",
    "RAIO_INTERNO_ESTATOR": "Raio interno do estator",
    "DISTANCIA_ARCOS": "Distância entre arcos",
    "RAIO_CABECEIRA_HORIZONTAL": "Raio horizontal da cabeceira",
    "PASSO": "Passo",
    "RAIO_DESLOC_RADIAL": "Raio do deslocamento radial",
    "RAIO_TANGENCIAL_EXT": "Raio tangencial externo",
    "RAIO_TANGENCIAL_INT": "Raio tangencial interno",
    "ANGULO_DESLOC_RADIAL": "Ângulo do deslocamento radial",
    "DESLOC_RADIAL": "Deslocamento radial de referência",
    "DESLOC_RADIAL_DIF": "Diferença absoluta de deslocamento radial",
    "DESLOC_TANGENCIAL": "Deslocamento tangencial",
    "COMPRIMENTO_TOTAL_TRANSPOSICAO": "Comprimento total da região transposta",
    "COMPRIMENTO_TOTAL_FEIXE_CONDUTOR": "Comprimento total do feixe de condutores",
    "COMPRIMENTO_PONTA_LIGACAO": "Comprimento da ponta do lado da ligação",
    "COMPRIMENTO_TRANSPOSICAO": "Comprimento de uma transposição",
    "ANGULO_TRANSPOSICAO": "Ângulo da transposição",
    "N_COLUNAS_CONDUTORES": "Colunas de condutores",
    "N_CONDUTORES": "Condutores por barra",
    "LARGURA_CONDUTOR_ISOLADO": "Largura do condutor isolado",
    "ESPESSURA_CONDUTOR_ISOLADO": "Espessura do condutor isolado",
}
ACEITAM_ZERO = {
    "ESPESSURA_CALCO_FUNDO", "ESPESSURA_CALCO_MEIO", "CALCO_FUNDO",
    "ESPESSURA_ISOLACAO", "ISO_TRANSPOSICAO", "ISO_CONDUTORES",
    "PONTA_CONEXAO", "DESLOC_RADIAL_DIF",
}
DESLOCAMENTOS = {"DESLOC_RADIAL", "DESLOC_TANGENCIAL", "ANGULO_DESLOC_RADIAL"}
GRUPOS_COMPLEMENTARES = {
    "COMPRIMENTO_FORMA_FUNDO": "Comprimentos da forma",
    "COMPRIMENTO_FORMA_TOPO": "Comprimentos da forma",
}
FIXOS_ROEBEL = {"N_COLUNAS_CONDUTOR": 2, "GAP_CURVAS_1": 2, "GAP_CURVAS_2": 2}


@dataclass(frozen=True)
class Entrada:
    nome: str
    referencia: Decimal
    grupo: str
    rotulo: str
    unidade: str
    minimo: Decimal


def _linhas(referencia):
    arquivo = settings.BASE_DIR / "arquivos_auxiliares" / "exemplos" / referencia
    return tuple(arquivo.read_text(encoding="utf-8-sig").splitlines())


def entradas(modelo=ROEBEL):
    resultado = []
    for linha in _linhas(modelo.referencia_equacoes):
        variavel = LINHA_VARIAVEL.fullmatch(linha)
        if not variavel or not NUMERO.fullmatch(variavel["valor"]):
            continue
        nome = variavel["nome"]
        chave = nome.upper()
        if chave in FIXOS_ROEBEL:
            continue
        grupo = next((rotulo for trecho, rotulo in GRUPOS.items() if trecho in chave), "Comprimentos e curvas")
        if chave in GRUPOS_COMPLEMENTARES:
            grupo = GRUPOS_COMPLEMENTARES[chave]
        campo = modelo.nome_no_formulario(nome)
        eh_contagem = campo.upper() in CONTAGENS or chave in CONTAGENS or re.fullmatch(r"PASSO_[0-9]+", chave)
        unidade = "°" if chave.startswith("ANGULO_") else "" if eh_contagem else "mm"
        minimo = Decimal("-99999999") if chave in DESLOCAMENTOS else Decimal(0) if chave in ACEITAM_ZERO else Decimal("0.000001")
        rotulo = ROTULOS.get(chave, ROTULOS.get(campo, campo.replace("_", " ").capitalize()))
        if modelo == CAVALETE:
            if indice := re.fullmatch(r"(PASSO|RAIO_CABECEIRA)_([1-5])", chave):
                grupo = f"Bobina {indice[2]}"
                rotulo = "Passo" if indice[1] == "PASSO" else "Raio da cabeceira"
            elif chave in {"CALCO_FUNDO", "RAIO_INTERNO_ESTATOR"}:
                grupo = "Ranhura e calços"
            elif chave == "PASSO":
                rotulo = "Passo geral do template"
        resultado.append(Entrada(campo, Decimal(variavel["valor"]), grupo, rotulo, unidade, minimo))

    if modelo == CAVALETE:
        ordem = ("Comprimentos e curvas", "Condutores e isolação", "Ranhura e calços")
        resultado.sort(key=lambda entrada: (0, ordem.index(entrada.grupo)) if entrada.grupo in ordem else (1, entrada.grupo))
    return resultado


def gerar_texto(valores, modelo=ROEBEL):
    linhas = []
    if modelo != CAVALETE:
        valores = {**valores, **FIXOS_ROEBEL}
    for linha in _linhas(modelo.referencia_equacoes):
        variavel = LINHA_VARIAVEL.fullmatch(linha)
        if variavel:
            nome = variavel["nome"]
            campo = modelo.nome_no_formulario(nome)
            if campo in valores:
                numero = format(Decimal(valores[campo]).normalize(), "f")
                linha = f'"{nome}"= {numero}'
        linhas.append(linha)
    return "\r\n".join(linhas) + "\r\n"
