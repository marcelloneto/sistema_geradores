"""Equivalência entre o Prontuário de Cavalete e as entradas do template CAD."""

MAX_VARIACOES = 5


def _passo_inteiro(passo):
    try:
        valor = int(passo)
    except (TypeError, ValueError):
        return None
    return valor if valor > 0 else None


def _dente_ranhura(geometria):
    d = getattr(geometria, "ranhura_d", None)
    if d and d > 0:
        return d
    if getattr(geometria, "tipo_ranhura", None) in {"ranhura1", "ranhura2"}:
        a, c = geometria.ranhura_a, geometria.ranhura_c
        if a is not None and c is not None and a > c > 0:
            return a - c
    return None


def _medidas_croqui(estator, croqui, avisos):
    parte_reta = getattr(croqui, "croqui_k", None)
    passo = _passo_inteiro(estator.passo)
    if not estator.possui_varios_tamanhos_bobina:
        medidas = {
            "parte_reta": parte_reta,
            "passo": passo,
            "passo_1": passo,
            "raio_cabeceira_1": getattr(croqui, "raio_cabeceira_cavalete_mm", None),
        }
        return {nome: valor for nome, valor in medidas.items() if valor is not None and valor > 0}

    variacoes = list(estator.variacoes_bobinas.all())
    retas = {v.parte_reta_mm for v in variacoes if v.parte_reta_mm and v.parte_reta_mm > 0}
    medidas = {}
    if len(retas) > 1:
        medidas["parte_reta"] = None
        avisos.append(
            "As bobinas têm partes retas diferentes. O template usa uma única parte reta. "
            "Informe o valor que deve ser usado no modelo."
        )
    else:
        parte_reta = next(iter(retas), parte_reta)
        if parte_reta and parte_reta > 0:
            medidas["parte_reta"] = parte_reta

    passos = []
    for variacao in variacoes:
        if not 1 <= variacao.ordem <= MAX_VARIACOES:
            continue
        passo_variacao = _passo_inteiro(variacao.passo)
        if passo_variacao:
            passos.append(passo_variacao)
            medidas[f"passo_{variacao.ordem}"] = passo_variacao
        else:
            avisos.append(f"Bobina {variacao.ordem}: revise o passo. O SolidWorks exige um inteiro positivo.")
        if variacao.raio_cabeceira_mm and variacao.raio_cabeceira_mm > 0:
            medidas[f"raio_cabeceira_{variacao.ordem}"] = variacao.raio_cabeceira_mm

    if any(not 1 <= v.ordem <= MAX_VARIACOES for v in variacoes):
        avisos.append("O template Cavalete possui campos numerados somente da Bobina 1 à Bobina 5.")
    passo_geral = passos[-1] if passos else passo
    if passo_geral:
        medidas["passo"] = passo_geral
    return medidas


def medidas_cavalete(maquina, estator, geometria, croqui, calculo, calco_fundo, avisos):
    materiais = maquina.materiais_bobinagem.filter(posicao="unica").select_related(
        "condutor", "isolacao_condutores",
    ).first()
    condutor = getattr(materiais, "condutor", None)
    diametro = estator.diametro_interno_nucleo
    parede = getattr(calculo.get("fundo"), "parede_isolacao_mm", None)
    croqui_cad = _medidas_croqui(estator, croqui, avisos)

    medidas = {
        "largura_condutor": getattr(condutor, "largura_isolacao_mm", None),
        "espessura_condutor": getattr(condutor, "altura_isolacao_mm", None),
        "espessura_iso_espira": getattr(getattr(materiais, "isolacao_condutores", None), "espessura_mm", None),
        "espessura_isolacao": parede if parede and parede > 0 else None,
        "n_condutor_espira": estator.numero_condutores_por_espira,
        "n_espira_bobina": estator.numero_espiras_por_bobina,
        "n_ranhuras": estator.numero_bobinas * 2 if estator.numero_bobinas else None,
        "raio_interno_estator": diametro / 2 if diametro else None,
        "diametro_externo_estator": estator.diametro_externo_nucleo,
        "altura_nucleo": estator.comprimento_nucleo_magnetico,
        "abertura_ranhura": getattr(geometria, "ranhura_e", None),
        "altura_ranhura": getattr(geometria, "ranhura_a", None),
        "largura_ranhura": getattr(geometria, "ranhura_b", None),
        "dente_ranhura": _dente_ranhura(geometria),
        "calco_fundo": calco_fundo,
    }
    return {nome: valor for nome, valor in medidas.items() if valor is not None and valor > 0} | croqui_cad
