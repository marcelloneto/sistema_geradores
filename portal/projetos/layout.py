from .contexto import SECOES_EM_JANELA, ordens_recentes, registrar_os_recente, secoes_disponiveis, url_secao


def preparar_layout(request, secao, ordem=None, *, maquinas=(), maquina_id=None):
    """Expõe a navegação contextual aos templates sem alterar os dados do app."""
    secoes = secoes_disponiveis(request.user)
    os_id = ordem.pk if ordem else None
    if ordem:
        registrar_os_recente(request, os_id)
    secao_busca = secao if secao in secoes and secao not in SECOES_EM_JANELA else "visao-geral"
    request.navegacao_projeto = {
        "secao": secao,
        "titulo": secoes.get(secao, "Ordens de serviço"),
        "ordem": ordem,
        "menu": [
            (chave, rotulo, url_secao(chave, os_id))
            for chave, rotulo in secoes.items() if chave not in SECOES_EM_JANELA
        ],
        "url_todos": url_secao(secao_busca if secao in secoes else "documentos"),
        "secao_busca": secao_busca,
        "recentes": ordens_recentes(request),
        "maquinas": maquinas,
        "maquina_id": maquina_id,
    }
