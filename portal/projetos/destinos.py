def descrever_destino(secao, ordem):
    if ordem is None:
        return {"mensagem": "Selecione uma ordem de serviço para consultar esta seção."}
    if secao == "prontuarios":
        return {"mensagem": "Esta OS ainda não possui máquinas vinculadas."}
    return {}
