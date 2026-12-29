"""Templates verificados e convenção de nomes das peças do SolidWorks."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModeloCAD:
    chave: str
    titulo: str
    prefixo_peca: str
    arquivo_template: str
    referencia_equacoes: str
    nomes_formulario: tuple[tuple[str, str], ...] = ()

    def nome_no_formulario(self, variavel):
        return next((campo for nome, campo in self.nomes_formulario if nome == variavel), variavel)


ROEBEL = ModeloCAD(
    "roebel", "Barra Roebel ondulada", "barra_roebel",
    "BARRA ROEBEL ONDULADA.PRTDOT", "variaveis_solidworks_roebel.txt",
)
CAVALETE = ModeloCAD(
    "cavalete", "Bobina Cavalete", "bobina_cavalete",
    "BOBINA - CAVALETE.PRTDOT", "variaveis_solidworks_cavalete.txt",
)
ENCHIMENTO = ModeloCAD(
    "enchimento", "Enchimento de ranhura", "enchimento_ranhura",
    "ENCHIMENTO DE RANHURA.PRTDOT", "variaveis_solidworks_enchimento.txt",
)


FORMA = ModeloCAD(
    "forma", "Forma da barra Roebel", "forma_barra_roebel",
    "FORMA_BARRA_ROEBEL.PRTDOT", "variaveis_solidworks_forma.txt",
)


def _transposicao_alinhada(lado=None):
    sufixo_cadastro = (lado or "topo").upper()
    sufixo = f"_{lado.upper()}" if lado else ""
    chave = f"transposicao_{lado or 'alinhada'}"
    titulo = f"Transposição alinhada de {lado.capitalize()}" if lado else "Transposição alinhada"
    prefixo = f"transposicao_alinhada_{lado}" if lado else chave
    return ModeloCAD(
        chave, titulo, prefixo,
        "TRANSPOSICAO ALINHADA.PRTDOT", "variaveis_solidworks_transposicao_alinhada.txt",
        (
            ("COMPRIMENTO_TOTAL_TRANSPOSICAO", f"COMPRIMENTO_TOTAL_TRANSPOSICAO{sufixo}"),
            ("COMPRIMENTO_TOTAL_FEIXE_CONDUTOR", f"COMPRIMENTO_TOTAL_FEIXE_CONDUTOR{sufixo}"),
            ("COMPRIMENTO_PONTA_LIGACAO", f"COMPRIMENTO_PONTA_LIGACAO{sufixo}"),
            ("COMPRIMENTO_TRANSPOSICAO", f"COMPRIMENTO_TRANSPOSICAO_{sufixo_cadastro}"),
            ("ANGULO_TRANSPOSICAO", f"ANGULO_TRANSPOSICAO{sufixo}"),
            ("N_CONDUTORES", f"N_CONDUTOR_{sufixo_cadastro}"),
            ("N_COLUNAS_CONDUTORES", f"N_COLUNAS_CONDUTORES{sufixo}"),
            ("LARGURA_CONDUTOR_ISOLADO", f"LARGURA_CONDUTOR_{sufixo_cadastro}"),
            ("ESPESSURA_CONDUTOR_ISOLADO", f"ESPESSURA_CONDUTOR_{sufixo_cadastro}"),
        ),
    )


TRANSPOSICAO_ALINHADA = _transposicao_alinhada()
TRANSPOSICAO_TOPO = _transposicao_alinhada("topo")
TRANSPOSICAO_FUNDO = _transposicao_alinhada("fundo")


def modelos_disponiveis(modelo, *, barras_iguais=False):
    if modelo == ROEBEL:
        transposicoes = (TRANSPOSICAO_ALINHADA,) if barras_iguais else (TRANSPOSICAO_TOPO, TRANSPOSICAO_FUNDO)
        return (ROEBEL, ENCHIMENTO, FORMA, *transposicoes)
    return (modelo,)


def modelo_do_estator(estator):
    tipo = getattr(estator, "tipo_bobina", None)
    bobinado = getattr(estator, "tipo_bobinado", None)
    if tipo == "barra_roebel" and bobinado == "ondulado":
        return ROEBEL
    if tipo == "multiespiras" and bobinado == "cavalete":
        return CAVALETE
    return None
