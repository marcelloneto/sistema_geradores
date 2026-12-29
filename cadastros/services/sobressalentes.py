def distribuir_sobressalentes_roebel(topo, fundo) -> tuple[int, int]:
    """Retorna (fundo, topo) e usa a divisão histórica onde não há valor por lado."""
    total_legado = int(
        getattr(topo, "sobressalente_bobinas", 0)
        or getattr(fundo, "sobressalente_bobinas", 0)
        or 0
    )
    fundo_legado = total_legado // 2
    topo_legado = total_legado - fundo_legado

    def quantidade(registro, posicao, padrao):
        if getattr(registro, "posicao", None) == posicao:
            valor = getattr(registro, "sobressalente_barras", None)
            if valor is not None:
                return valor
        return padrao

    return quantidade(fundo, "fundo", fundo_legado), quantidade(topo, "topo", topo_legado)
