"""Segunda etapa do formulário e validação das configurações selecionadas."""

from dataclasses import dataclass

from django.core import signing

from .geracao import GeracaoIncompleta, configuracoes_do_template
from .modelos_cad import ModeloCAD
from .propriedades import NomeArquivoForm, PecaCAD, PropriedadesConfiguracaoForm, usuarios_responsaveis

SAL = "solidworks.configuracoes"


@dataclass
class ModeloFormulario:
    modelo: ModeloCAD
    nome: NomeArquivoForm
    configuracoes: tuple[tuple[str, PropriedadesConfiguracaoForm], ...]


def montar_etapa(modelos, desenhos, piloto, *, dados=None, token=None):
    escopo = [piloto.projeto.pk, piloto.maquina.pk, [modelo.chave for modelo in modelos]]
    if token:
        try:
            retrato = signing.loads(token, salt=SAL, max_age=3600)
            if retrato["escopo"] != escopo:
                raise ValueError
            configuracoes = retrato["configuracoes"]
        except (signing.BadSignature, ValueError, KeyError) as exc:
            raise GeracaoIncompleta("A seleção mudou ou expirou. Revise as medidas antes de continuar.") from exc
    else:
        configuracoes = {modelo.chave: configuracoes_do_template(modelo) for modelo in modelos}
        token = signing.dumps({"escopo": escopo, "configuracoes": configuracoes}, salt=SAL)

    usuarios = usuarios_responsaveis()
    grupos = []
    for modelo in modelos:
        nomes = configuracoes[modelo.chave]
        prefixo = modelo.chave
        numero_os = piloto.ordem.numero.replace("/", "-").replace("\\", "-")
        sugestao = f"{modelo.titulo.lower()} - {numero_os}"
        arquivo = NomeArquivoForm(dados, prefix=prefixo, sugestao=sugestao)
        formularios = tuple(
            (nome, PropriedadesConfiguracaoForm(
                dados, desenhos=desenhos, usuarios=usuarios, prefix=f"{prefixo}-{indice}",
            ))
            for indice, nome in enumerate(nomes)
        )
        grupos.append(ModeloFormulario(modelo, arquivo, formularios))
    return grupos, token


def validar_pecas(grupos, desenhos):
    pecas = {}
    valido = True
    for grupo in grupos:
        resultados = [grupo.nome.is_valid(), *[form.is_valid() for _, form in grupo.configuracoes]]
        if not all(resultados):
            valido = False
            continue
        configs = tuple(form.configuracao(nome) for nome, form in grupo.configuracoes)
        selecionados = {config.desenho_id for config in configs if config.desenho_id}
        nome = grupo.nome.cleaned_data["nome"]
        if not nome:
            base = desenhos[next(iter(selecionados))]["nome"] if len(selecionados) == 1 else grupo.nome.sugestao
            nome = grupo.nome.validar_sugestao(base)
            if not nome:
                valido = False
                continue
        pecas[grupo.modelo] = PecaCAD(nome, configs)
    return pecas if valido else None
