"""Registra os arquivos gerados e seus vínculos documentais."""

from django.db import transaction

from .models import ConfiguracaoGerada, GeracaoCAD


def registrar_geracao(piloto, usuario, resultado, pecas):
    with transaction.atomic():
        geracao = GeracaoCAD.objects.create(
            projeto=piloto.projeto, maquina=piloto.maquina, usuario=usuario,
            numero_os=piloto.ordem.numero, numero_serie=piloto.maquina.numero_serie,
            arquivo_equacoes="",
        )
        ConfiguracaoGerada.objects.bulk_create([
            ConfiguracaoGerada(
                geracao=geracao, desenho_id=config.desenho_id,
                codigo_desenho=config.propriedades.get("N° do Desenho", "") if config.desenho_id else "",
                nome_arquivo=caminho.name, arquivo_equacoes=equacoes.name,
                configuracao=config.nome, propriedades=config.propriedades,
            )
            for caminho, equacoes, peca in zip(resultado.pecas, resultado.equacoes, pecas.values(), strict=True)
            for config in peca.configuracoes
        ])
    return geracao
