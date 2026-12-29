"""Resolve a OS do piloto e fornece medidas sem inicializar registros."""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from cadastros.models import CalcoRanhura, DadosConstrutivosBobina, DadosGeometricosMaquina, Maquina, OrdemServico
from calculos.calculos.compilador import CompiladorCalculos
from organizador.models import OrdemServico as Projeto

from .medidas_cavalete import medidas_cavalete
from .modelos_cad import CAVALETE, ModeloCAD, modelo_do_estator

NUMERO_OS = "2920.03-2026"
SERIE_PILOTO = "70010014301"


@dataclass(frozen=True)
class ContextoPiloto:
    ordem: OrdemServico
    projeto: Projeto
    maquina: Maquina
    modelo: ModeloCAD

    @property
    def barras_iguais(self):
        return self.maquina.dados_estator.barras_topo_fundo_iguais

    @property
    def nome_usina(self):
        return self.projeto.nome_usina_pasta

    @property
    def pasta(self):
        return Path(self.projeto.caminho_pasta)


class PilotoIndisponivel(ValueError):
    pass


def carregar_piloto():
    ordem = OrdemServico.objects.filter(numero=NUMERO_OS).first()
    if ordem is None:
        raise PilotoIndisponivel(f"OS {NUMERO_OS} não encontrada.")
    projetos = list(ordem.documentos_organizador.all()[:2])
    if len(projetos) != 1:
        raise PilotoIndisponivel("A OS deve ter um único projeto no Organizador.")
    maquina = next((m for m in ordem.maquinas_escopo if m.numero_serie == SERIE_PILOTO), None)
    if maquina is None:
        raise PilotoIndisponivel("A máquina do piloto não está vinculada à OS.")
    modelo = modelo_do_estator(getattr(maquina, "dados_estator", None))
    if modelo is None:
        raise PilotoIndisponivel("O tipo de bobina ou barra cadastrado ainda não tem um template neste app.")
    return ContextoPiloto(ordem, projetos[0], maquina, modelo)


def _espessuras_calcos(maquina):
    totais = {}
    calcos = CalcoRanhura.objects.filter(dados_perifericos__maquina=maquina).values_list(
        "posicao", "espessura_mm", "quantidade",
    )
    for posicao, espessura, quantidade in calcos:
        totais[posicao] = totais.get(posicao, Decimal(0)) + espessura * quantidade
    return totais


def medidas_do_projeto(maquina, modelo, *, avisos=None):
    estator = maquina.dados_estator
    geometria = DadosGeometricosMaquina.objects.filter(maquina=maquina).first()
    croqui = DadosConstrutivosBobina.objects.filter(maquina=maquina).first()
    calculo = CompiladorCalculos(maquina=maquina).executar() or {}
    calcos = _espessuras_calcos(maquina)
    if modelo == CAVALETE:
        return medidas_cavalete(
            maquina, estator, geometria, croqui, calculo,
            calcos.get(CalcoRanhura.Posicao.FUNDO), avisos if avisos is not None else [],
        )
    materiais = {
        linha.posicao: linha
        for linha in maquina.materiais_bobinagem.filter(posicao__in=("topo", "fundo"))
        .select_related("condutor", "isolacao_condutores", "isolacao_entre_colunas")
    }
    larguras_cunha = [getattr(geometria, "calco_a", None)]
    tipo_cunha = getattr(geometria, "tipo_calco", "")
    if tipo_cunha in {"trapezoidal", "calco1"}:
        larguras_cunha.append(geometria.calco_b)
    paredes = {getattr(calculo.get(lado), "parede_isolacao_mm", None) for lado in ("fundo", "topo")}
    parede = next(iter(paredes)) if len(paredes) == 1 else None
    pontas = {
        valor for lado in ("fundo", "topo") for cota in ("c", "d")
        if (valor := getattr(croqui, f"{lado}_{cota}", None)) is not None
    }
    ponta = getattr(croqui, "croqui_ponta", None)
    if ponta is None and len(pontas) == 1:
        ponta = next(iter(pontas))
    qtd_fundo = estator.numero_barras_fundo
    qtd_topo = qtd_fundo if estator.barras_topo_fundo_iguais else estator.numero_barras_topo
    n_ranhuras = None
    if qtd_fundo and qtd_topo and (qtd_fundo + qtd_topo) % 2 == 0:
        n_ranhuras = (qtd_fundo + qtd_topo) // 2
    valores = {
        "PASSO": estator.passo,
        "N_RANHURAS": n_ranhuras,
        "PONTA_CONEXAO": ponta,
        "ESPESSURA_ISOLACAO": parede if parede and parede > 0 else None,
        "COMPRIMENTO_TOTAL": getattr(croqui, "comprimento_total_roebel_mm", None),
        "LARGURA_MAXIMA_CUNHA": max((v for v in larguras_cunha if v is not None), default=None),
        "ALTURA_CUNHA_EXTERNA": getattr(geometria, "calco_b" if tipo_cunha in {"retangular", "oblongo", "calco3", "calco4"} else "calco_c", None),
        "DIAMETRO_INTERNO_ESTATOR": estator.diametro_interno_nucleo,
        "LARGURA_RANHURA": getattr(geometria, "ranhura_b", None),
        "ALTURA_UTIL_RANHURA": getattr(geometria, "ranhura_c", None),
        "ALTURA_TOTAL_RANHURA": getattr(geometria, "ranhura_a", None),
    }
    valores.update({
        campo.upper(): getattr(croqui, campo, None)
        for campo in DadosConstrutivosBobina.COTAS_CURVAS_ROEBEL
        if campo not in {"topo_desloc_radial", "fundo_desloc_radial"}
    })
    desloc_topo = getattr(croqui, "topo_desloc_radial", None)
    desloc_fundo = getattr(croqui, "fundo_desloc_radial", None)
    deslocamentos = [valor for valor in (desloc_topo, desloc_fundo) if valor is not None]
    valores["DESLOC_RADIAL"] = min(deslocamentos, default=None)
    if desloc_topo is not None and desloc_fundo is not None:
        valores["DESLOC_RADIAL_DIF"] = abs(desloc_topo - desloc_fundo)
    for posicao in ("fundo", "topo"):
        sufixo = posicao.upper()
        material = materiais.get(posicao)
        condutor = getattr(material, "condutor", None)
        parte_reta = getattr(croqui, f"{posicao}_l", None)
        valores.update({
            f"N_CONDUTOR_{sufixo}": getattr(estator, f"condutores_barra_{posicao}"),
            f"COMPRIMENTO_PARTE_RETA_{sufixo}": parte_reta,
            f"COMPRIMENTO_FORMA_{sufixo}": parte_reta + Decimal("50") if parte_reta and parte_reta > 0 else None,
            f"COMPRIMENTO_TRANSPOSICAO_{sufixo}": getattr(material, "comprimento_transposicao_mm", None),
            f"LARGURA_CONDUTOR_{sufixo}": getattr(condutor, "largura_isolacao_mm", None),
            f"ESPESSURA_CONDUTOR_{sufixo}": getattr(condutor, "altura_isolacao_mm", None),
        })

    if estator.barras_topo_fundo_iguais:
        for nome in ("N_CONDUTOR", "COMPRIMENTO_TRANSPOSICAO", "LARGURA_CONDUTOR", "ESPESSURA_CONDUTOR"):
            if valores[f"{nome}_TOPO"] is None:
                valores[f"{nome}_TOPO"] = valores[f"{nome}_FUNDO"]

    # O template só aceita uma espessura por tipo de isolação para os dois lados.
    for nome, campo in (
        ("ISO_TRANSPOSICAO", "isolacao_condutores"),
        ("ISO_CONDUTORES", "isolacao_entre_colunas"),
    ):
        fundo, topo = (
            getattr(getattr(materiais.get(lado), campo, None), "espessura_mm", None)
            for lado in ("fundo", "topo")
        )
        if fundo is not None and fundo == topo:
            valores[nome] = fundo

    campos_calcos = {
        CalcoRanhura.Posicao.FUNDO: "ESPESSURA_CALCO_FUNDO",
        CalcoRanhura.Posicao.MEIO: "ESPESSURA_CALCO_MEIO",
        CalcoRanhura.Posicao.TOPO: "ESPESSURA_CALCO_COMPENSACAO",
    }
    for posicao, campo in campos_calcos.items():
        valores[campo] = calcos.get(posicao)
    return {nome: valor for nome, valor in valores.items() if valor is not None}
