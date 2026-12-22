"""
Catálogo declarativo de setores, itens, dependências geométricas e presets
para o Orçamento Modular por Setores.

Fonte única da verdade compartilhada entre backend (CompiladorCalculos, custos,
validação) e frontend (etapas 2, 3, 4+ e resultados).
"""

from __future__ import annotations

from materiais.services.finalidades_service import (
    FINALIDADES_ISOLACAO_CONHECIDAS,
    FINALIDADES_POR_LISTA_FITA,
    FINALIDADES_POR_LISTA_ISOLACAO,
    MAPA_FINALIDADES_CAMPO_TECNICO,
    filtrar_materiais_por_finalidade,
    material_compativel_com_finalidades,
    obter_finalidades_efetivas,
)

# Wrappers de compatibilidade delegando integralmente ao serviço compartilhado
FINALIDADES_POR_CAMPO_ISOLACAO: dict[str, tuple[str, frozenset[str]]] = {
    campo: (spec["rotulo"], spec["finalidades"])
    for campo, spec in MAPA_FINALIDADES_CAMPO_TECNICO.items()
    if spec["modelo"] == "Isolacao"
}


def obter_finalidades_efetivas_isolacao(material) -> set[str]:
    return obter_finalidades_efetivas(material)


def isolacao_compativel_com_finalidades(
    material,
    finalidades_aceitas: set[str] | frozenset[str],
) -> bool:
    return material_compativel_com_finalidades(
        material, finalidades_aceitas, modelo_esperado="Isolacao"
    )


def filtrar_isolacoes_por_finalidade(
    materiais,
    finalidades_aceitas: set[str] | frozenset[str],
) -> list:
    return filtrar_materiais_por_finalidade(
        materiais, finalidades_aceitas, modelo_esperado="Isolacao"
    )


SETORES_CATALOGO: list[dict] = [
    {
        "id": "condutor",
        "nome": "Condutor (Cobre)",
        "descricao": "Barras de fundo/topo (Roebel) ou bobinas multiespiras e cálculo de massa de cobre.",
        "ordem": 1,
    },
    {
        "id": "isolacao",
        "nome": "Isolação Elétrica",
        "descricao": "Isolação principal (Mica/Prepreg), isolação entre espiras/panqueca e transposição de condutores.",
        "ordem": 2,
    },
    {
        "id": "condutivo_semicondutivo",
        "nome": "Condutivo & Semicondutivo",
        "descricao": "Fitas, vernizes e massa para proteção contra efeito corona na parte reta e cabeceiras.",
        "ordem": 3,
    },
    {
        "id": "acabamento_processo",
        "nome": "Acabamento, Proteção & Processo",
        "descricao": "Cadarço/fita de fibra de vidro, fita de acabamento, sacrifício, antiaderente e termorretrátil.",
        "ordem": 4,
    },
    {
        "id": "quimicos",
        "nome": "Químicos (Resinas, Vernizes & Massas)",
        "descricao": "Consolidação de condutores, resina de impregnação, resina/tinta de acabamento e massa de enchimento.",
        "ordem": 5,
    },
    {
        "id": "solda_acessorios",
        "nome": "Solda & Acessórios Mecânicos",
        "descricao": "Vareta de solda/brasagem e componentes complementares (calços, cunhas, sensores, amarração).",
        "ordem": 6,
    },
]


ITENS_CATALOGO: list[dict] = [
    # --- 1. CONDUTOR ---
    {
        "id": "condutor_fundo",
        "setor": "condutor",
        "nome": "Condutor — Barra de Fundo",
        "descricao": "Cobre e dimensões construtivas da barra de fundo.",
        "tipos_bobina": ["barra_roebel"],
        "campo_material": None,
        "lista_materiais": "condutores",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_roebel_fundo"],
    },
    {
        "id": "condutor_topo",
        "setor": "condutor",
        "nome": "Condutor — Barra de Topo",
        "descricao": "Cobre e dimensões construtivas da barra de topo.",
        "tipos_bobina": ["barra_roebel"],
        "campo_material": None,
        "lista_materiais": "condutores",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_roebel_topo"],
    },
    {
        "id": "condutor_multiespira",
        "setor": "condutor",
        "nome": "Condutor — Bobina Multiespira",
        "descricao": "Cobre, espiras, condutores por espira e croqui da bobina multiespira.",
        "tipos_bobina": ["multiespiras"],
        "campo_material": None,
        "lista_materiais": "condutores",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_multiespira"],
    },
    {
        "id": "fita_crepe",
        "setor": "ferramentas_fabricacao",
        "nome": "Fita crepe",
        "descricao": "Consumo automático por lote: 1 rolo a cada 10 barras Roebel ou a cada 5 bobinas Multiespiras/Cavalete.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": None,
        "lista_materiais": "",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "escova_rotativa",
        "setor": "ferramentas_fabricacao",
        "nome": "Escova rotativa",
        "descricao": "Consumo automático por lote em unidades (exclusivo Roebel): 2 un. por par a cada 300 condutores físicos.",
        "tipos_bobina": ["barra_roebel"],
        "campo_material": None,
        "lista_materiais": "",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    # --- 2. ISOLAÇÃO ---
    {
        "id": "isolacao_principal",
        "setor": "isolacao",
        "nome": "Isolação Principal (Mica / Prepreg)",
        "descricao": "Cálculo de camadas, metros e rolos da isolação principal.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "isolacao_principal",
        "lista_materiais": "mat_isolacao_principal",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base", "ranhura", "feixe_ou_condutor", "param_iso_principal"],
    },
    {
        "id": "isolacao_panqueca",
        "setor": "isolacao",
        "nome": "Isolação da Panqueca (etapa preliminar)",
        "descricao": "Aplicação em todo o comprimento da bobina, com uma camada e sobreposição ajustável.",
        "tipos_bobina": ["multiespiras"],
        "campo_material": "isolacao_panqueca",
        "lista_materiais": "mat_isolacao_panqueca",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_multiespira", "feixe_ou_condutor"],
    },
    {
        "id": "isolacao_condutores",
        "setor": "isolacao",
        "nome": "Isolação entre espiras / transposição",
        "descricao": "Separador entre espiras em Multiespiras; material de transposição em barras Roebel.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "isolacao_condutores",
        "lista_materiais": "mat_isolacao_condutores",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "isolacao_entre_colunas",
        "setor": "isolacao",
        "nome": "Isolação entre colunas (Roebel)",
        "descricao": "Separador entre as colunas de condutores da barra Roebel: quantitativo técnico automático em metros (corte longitudinal com +5% transversal); quantidade comercial para custo permanece manual.",
        "tipos_bobina": ["barra_roebel"],
        "campo_material": "isolacao_entre_colunas",
        "lista_materiais": "mat_isolacao_entre_colunas",
        "modo_calculo": "manual_extensivel",
        "requisitos": ["croqui_base", "feixe_ou_condutor", "ranhura"],
    },
    # --- 3. CONDUTIVO & SEMICONDUTIVO ---
    {
        "id": "fita_condutiva",
        "setor": "condutivo_semicondutivo",
        "nome": "Fita Condutiva",
        "descricao": "Proteção corona na parte reta com fita condutiva.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "fita_condutiva",
        "lista_materiais": "mat_fita_condutiva",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base", "ranhura", "feixe_ou_condutor"],
    },
    {
        "id": "verniz_condutivo",
        "setor": "condutivo_semicondutivo",
        "nome": "Verniz Condutivo",
        "descricao": "Aplicação de verniz condutivo na parte reta.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "verniz_condutivo",
        "lista_materiais": "mat_verniz",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base"],
    },
    {
        "id": "fita_semicondutiva",
        "setor": "condutivo_semicondutivo",
        "nome": "Fita Semicondutiva",
        "descricao": "Gradiente de potencial nas saídas da ranhura / cabeceiras.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "fita_semicondutiva",
        "lista_materiais": "mat_fita_semicondutiva",
        "modo_calculo": "automatico",
        "requisitos": ["ranhura", "feixe_ou_condutor", "param_semicondutiva"],
    },
    {
        "id": "verniz_semicondutivo",
        "setor": "condutivo_semicondutivo",
        "nome": "Verniz Semicondutivo",
        "descricao": "Verniz semicondutivo nas regiões de saída da ranhura.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "verniz_semicondutivo",
        "lista_materiais": "mat_verniz",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "massa_condutiva",
        "setor": "condutivo_semicondutivo",
        "nome": "Massa Condutiva",
        "descricao": "Massa condutiva (com suporte a sistema A+B).",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "massa_condutiva",
        "lista_materiais": "mat_massa_condutiva",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    # --- 4. ACABAMENTO, PROTEÇÃO & PROCESSO ---
    {
        "id": "cadarco_fibra_vidro",
        "setor": "acabamento_processo",
        "nome": "Cadarço de fibra de vidro / Fita de acabamento",
        "descricao": "Enfaixamento de proteção mecânica nas cabeceiras.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "cadarco_fibra_vidro",
        "lista_materiais": "mat_cadarco",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base", "ranhura", "feixe_ou_condutor", "param_fibra_vidro"],
    },
    {
        "id": "fita_acabamento",
        "setor": "acabamento_processo",
        "nome": "Fita de Acabamento",
        "descricao": "Fita externa de acabamento nas cabeceiras/bobinas.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "fita_acabamento",
        "lista_materiais": "mat_fita_acabamento",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base", "ranhura", "feixe_ou_condutor", "param_fibra_vidro"],
    },
    {
        "id": "fita_sacrificio",
        "setor": "acabamento_processo",
        "nome": "Fita de Sacrifício",
        "descricao": "Fita contrátil/sacrifício utilizada durante prensagem/cura.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "fita_sacrificio",
        "lista_materiais": "mat_fita_sacrificio",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "isolacao_antiaderente",
        "setor": "acabamento_processo",
        "nome": "Isolação Antiaderente (Armalon / Teflon)",
        "descricao": "Manta/fita antiaderente de desmolde na parte reta.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "isolacao_antiaderente",
        "lista_materiais": "mat_iso_antiaderente",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base"],
    },
    {
        "id": "termorretratil",
        "setor": "acabamento_processo",
        "nome": "Tubo Termorretrátil",
        "descricao": "Tubo termorretrátil de proteção para processo/pontas.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "termorretratil",
        "lista_materiais": "mat_termoretratil",
        "modo_calculo": "automatico",
        "requisitos": ["croqui_base"],
    },
    # --- 5. QUÍMICOS ---
    {
        "id": "consolidacao_condutores",
        "setor": "quimicos",
        "nome": "Resina para consolidação",
        "descricao": "Resina de consolidação do pacote de condutores.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "consolidacao_condutores",
        "lista_materiais": "mat_resina",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "resina_impregnacao",
        "setor": "quimicos",
        "nome": "Resina de Impregnação (Resina CY)",
        "descricao": "Resina de impregnação principal / VPI.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "resina_impregnacao",
        "lista_materiais": "mat_resina",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "resina_acabamento",
        "setor": "quimicos",
        "nome": "Resina de acabamento",
        "descricao": "Resina de acabamento final.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "resina_acabamento",
        "lista_materiais": "mat_tinta_acabamento",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "massa_enchimento",
        "setor": "quimicos",
        "nome": "Massa de Enchimento",
        "descricao": "Massa isolante de enchimento / nivelamento.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "massa_enchimento",
        "lista_materiais": "mat_massa_isolante",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    # --- 6. SOLDA & ACESSÓRIOS ---
    {
        "id": "material_solda",
        "setor": "solda_acessorios",
        "nome": "Vareta de Solda / Brasagem (Silfoscoper)",
        "descricao": "Cálculo automático de varetas e massa de solda por barra.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "material_solda",
        "lista_materiais": "mat_solda",
        "modo_calculo": "automatico",
        "requisitos": [],
    },
    {
        "id": "pavio_central",
        "setor": "solda_acessorios",
        "nome": "Pavio Central",
        "descricao": "Cordão / pavio de amarração e preenchimento.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "pavio_central",
        "lista_materiais": "mat_pavio",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "aros_amarracao",
        "setor": "solda_acessorios",
        "nome": "Aros de Amarração",
        "descricao": "Aros / cordões para amarração de cabeças de bobina.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "aros_amarracao",
        "lista_materiais": "mat_aro",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "calcos_radiais",
        "setor": "solda_acessorios",
        "nome": "Calços Radiais",
        "descricao": "Calços de ajuste radial na ranhura / cabeceira.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "calcos_radiais",
        "lista_materiais": "mat_calco",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "calcos_tangenciais",
        "setor": "solda_acessorios",
        "nome": "Calços Tangenciais",
        "descricao": "Calços espaçadores tangenciais entre bobinas.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "calcos_tangenciais",
        "lista_materiais": "mat_calco",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "cunhagem",
        "setor": "solda_acessorios",
        "nome": "Cunhagem",
        "descricao": "Cunhas de fechamento de ranhura.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "cunhagem",
        "lista_materiais": "mat_cunha",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "conexoes",
        "setor": "solda_acessorios",
        "nome": "Conexões",
        "descricao": "Terminais, conectores e luvas de ligação.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "conexoes",
        "lista_materiais": "mat_conexao",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "barramentos_ligacao",
        "setor": "solda_acessorios",
        "nome": "Barramentos de Ligação",
        "descricao": "Barramentos / anéis coletores de interligação.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "barramentos_ligacao",
        "lista_materiais": "mat_barramento",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
    {
        "id": "sensor",
        "setor": "solda_acessorios",
        "nome": "Sensor de Temperatura (PT-100 / RTD)",
        "descricao": "Sensores de temperatura instalados nas ranhuras.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "sensor",
        "lista_materiais": "mat_sensor",
        "modo_calculo": "manual_extensivel",
        "requisitos": [],
    },
]

# Ferramentas de oficina registradas no orcamento como dados de processo.
SETORES_CATALOGO.append({
    "id": "ferramentas_fabricacao",
    "nome": "Ferramentas de Fabrica\u00e7\u00e3o",
    "descricao": "Ferramentas e quantidades auxiliares das etapas de fabrica\u00e7\u00e3o.",
    "ordem": 7,
    "grupo_processo": "ferramentas",
})

ETAPAS_FABRICACAO = {
    1: "Corte de condutores + Limpeza de pontas",
    2: "Montagem de barras",
    3: "Identifica\u00e7\u00e3o",
    4: "Cura dos condutores",
    5: "Acabamento dos condutores p\u00f3s-cura",
    6: "Confer\u00eancia dos dimensionais ap\u00f3s a cura",
    7: "Isola\u00e7\u00e3o das barras",
    8: "Confer\u00eancia dos dimensionais antes da cura",
    9: "Prepara\u00e7\u00e3o para cura",
    10: "Cura da isola\u00e7\u00e3o",
    11: "Confer\u00eancia de dimensionais ap\u00f3s a cura",
    12: "Acabamento p\u00f3s-cura",
    13: "Confer\u00eancia dos dimensionais",
    14: "Supress\u00e3o de corona - Condutiva e Semicondutiva",
    15: "Ensaios",
    16: "Acabamento",
}

ITENS_CATALOGO.extend([
    {
        "id": "protecao_forma_sem_adesivo", "setor": "acabamento_processo",
        "nome": "Armalon sem adesivo (prote\u00e7\u00e3o de forma)",
        "descricao": "Prote\u00e7\u00e3o de forma durante a cura dos condutores.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "protecao_forma_sem_adesivo",
        "lista_materiais": "mat_protecao_forma_sem_adesivo", "modo_calculo": "automatico",
        "requisitos": ["croqui_base"],
    },
    {
        "id": "tinta_acabamento", "setor": "quimicos", "nome": "Tinta",
        "descricao": "Tinta de acabamento; c\u00e1lculo independente da resina de consolida\u00e7\u00e3o.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "tinta_acabamento", "lista_materiais": "mat_tinta_acabamento",
        "modo_calculo": "automatico", "requisitos": [],
    },
    {
        "id": "lamina_solda", "setor": "solda_acessorios", "nome": "L\u00e2mina Silfoscoper",
        "descricao": "L\u00e2mina para brasagem, com quantidade informada manualmente.",
        "tipos_bobina": ["barra_roebel", "multiespiras"],
        "campo_material": "lamina_solda", "lista_materiais": "mat_lamina_solda",
        "modo_calculo": "manual_extensivel", "requisitos": [],
    },
    {
        "id": "ferr_etiquetas", "setor": "ferramentas_fabricacao", "nome": "Etiquetas",
        "descricao": "Uma etiqueta por barra Roebel ou por bobina multiespira; ajuste manual opcional.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campo_ferramenta": "etiquetas_qtd_manual",
    },
    {
        "id": "ferr_cura_condutores", "setor": "ferramentas_fabricacao", "nome": "Cura dos condutores",
        "descricao": 'Pote pl\u00e1stico, formas e fixa\u00e7\u00f5es (em Roebel: Barra roscada 1" = 6/lote e Porca 1" = 96/lote de 50 barras, com ajuste manual opcional).',
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campos_ferramenta": ["cura_cond_pote_plastico_qtd", "cura_cond_barra_roscada_qtd", "cura_cond_porca_qtd", "cura_cond_formas_qtd"],
    },
    {
        "id": "ferr_acab_condutores", "setor": "ferramentas_fabricacao", "nome": "Acabamento dos condutores p\u00f3s-cura",
        "descricao": "Gabarito manual e lixas: uma por barra Roebel ou duas por bobina multiespira.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campos_ferramenta": ["acab_cond_gabarito_qtd", "acab_cond_lixas_qtd_manual"],
    },
    {
        "id": "ferr_conf_cura_cond", "setor": "ferramentas_fabricacao", "nome": "Confer\u00eancia ap\u00f3s cura dos condutores",
        "descricao": "Quantidade de gabaritos usados na confer\u00eancia.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campos_ferramenta": ["conf_cura_cond_gabarito_qtd"],
    },
    {
        "id": "ferr_fixacoes_cura_iso", "setor": "ferramentas_fabricacao", "nome": "Fixa\u00e7\u00f5es da cura da isola\u00e7\u00e3o",
        "descricao": "Lista de barras roscadas e porcas com tamanho, comprimento opcional e quantidade.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campo_ferramenta": "fixacoes_cura_isolacao",
    },
    {
        "id": "ferr_conf_cura_iso", "setor": "ferramentas_fabricacao", "nome": "Confer\u00eancia ap\u00f3s cura da isola\u00e7\u00e3o",
        "descricao": "Quantidade de gabaritos usados na confer\u00eancia.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campos_ferramenta": ["conf_cura_iso_gabarito_qtd"],
    },
    {
        "id": "ferr_acab_iso_lixa", "setor": "ferramentas_fabricacao", "nome": "Lixa do acabamento p\u00f3s-cura",
        "descricao": "Quantidade de lixas para acabamento da isola\u00e7\u00e3o.",
        "tipos_bobina": ["barra_roebel", "multiespiras"], "campo_material": None,
        "lista_materiais": "", "modo_calculo": "manual", "requisitos": [],
        "campos_ferramenta": ["acab_iso_lixa_qtd"],
    },
])

ETAPAS_POR_ITEM = {
    "condutor_fundo": 1, "condutor_topo": 1, "condutor_multiespira": 1,
    "fita_crepe": 1, "escova_rotativa": 1,
    "isolacao_panqueca": 2, "isolacao_condutores": 2, "isolacao_entre_colunas": 2,
    "consolidacao_condutores": 4, "protecao_forma_sem_adesivo": 4,
    "ferr_etiquetas": 3, "ferr_cura_condutores": 4, "ferr_acab_condutores": 5,
    "ferr_conf_cura_cond": 6, "isolacao_principal": 7,
    "isolacao_antiaderente": 10, "ferr_fixacoes_cura_iso": 10,
    "ferr_conf_cura_iso": 11, "ferr_acab_iso_lixa": 12,
    "verniz_condutivo": 14, "fita_condutiva": 14, "verniz_semicondutivo": 14,
    "fita_semicondutiva": 14, "cadarco_fibra_vidro": 14, "fita_acabamento": 14,
    "resina_acabamento": 14, "tinta_acabamento": 14,
    "material_solda": 16, "lamina_solda": 16,
}

# Mantem IDs legados carregaveis, mas remove fita_acabamento da selecao de novos orcamentos.
ALIASES_ITENS = {"fita_acabamento": "cadarco_fibra_vidro"}
for setor in SETORES_CATALOGO:
    if setor["id"] == "ferramentas_fabricacao":
        setor["grupo_processo"] = "ferramentas"
    elif setor["id"] in {"condutor", "isolacao", "condutivo_semicondutivo", "acabamento_processo", "quimicos", "solda_acessorios"}:
        setor["grupo_processo"] = "fabricacao"

for item in ITENS_CATALOGO:
    item_id = item["id"]
    etapa = ETAPAS_POR_ITEM.get(item_id)
    if item_id == "fita_acabamento":
        item["oculto"] = True
    if item.get("setor") == "ferramentas_fabricacao":
        grupo = "ferramentas"
    elif etapa is not None:
        grupo = "fabricacao"
    else:
        grupo = "bobinagem"
    item["grupo_processo"] = grupo
    item["etapa_fabricacao"] = etapa
    item["etapa_nome"] = ETAPAS_FABRICACAO.get(etapa) if etapa else None

SETORES_POR_ID: dict[str, dict] = {s["id"]: s for s in SETORES_CATALOGO}
ITENS_POR_ID: dict[str, dict] = {i["id"]: i for i in ITENS_CATALOGO}
ITEM_POR_CAMPO_MATERIAL: dict[str, str] = {
    i["campo_material"]: i["id"] for i in ITENS_CATALOGO if i.get("campo_material")
}


PRESETS_ESCOPO: list[dict] = [
    {
        "id": "roebel_completa",
        "nome": "Barra Roebel Completa",
        "descricao": "Condutores fundo/topo, isolação principal, semicondutiva, acabamento, químicos e solda.",
        "tipo_bobina": "barra_roebel",
        "setores": [
            "condutor",
            "isolacao",
            "condutivo_semicondutivo",
            "acabamento_processo",
            "quimicos",
            "solda_acessorios",
        ],
        "itens": [
            "condutor_fundo",
            "condutor_topo",
            "isolacao_principal",
            "isolacao_condutores",
            "isolacao_entre_colunas",
            "verniz_condutivo",
            "fita_semicondutiva",
            "massa_condutiva",
            "cadarco_fibra_vidro",
            "isolacao_antiaderente",
            "protecao_forma_sem_adesivo",
            "tinta_acabamento",
            "lamina_solda",
            "termorretratil",
            "consolidacao_condutores",
            "resina_impregnacao",
            "resina_acabamento",
            "material_solda",
        ],
    },
    {
        "id": "multiespira_completa",
        "nome": "Bobina Multiespira Completa",
        "descricao": "Condutor multiespira, isolação de espiras e principal, proteção corona, acabamento e químicos.",
        "tipo_bobina": "multiespiras",
        "setores": [
            "condutor",
            "isolacao",
            "condutivo_semicondutivo",
            "acabamento_processo",
            "quimicos",
        ],
        "itens": [
            "condutor_multiespira",
            "isolacao_panqueca",
            "isolacao_condutores",
            "isolacao_principal",
            "fita_condutiva",
            "verniz_condutivo",
            "fita_semicondutiva",
            "cadarco_fibra_vidro",
            "resina_impregnacao",
            "resina_acabamento",
            "protecao_forma_sem_adesivo",
            "tinta_acabamento",
            "ferr_etiquetas",
            "ferr_cura_condutores",
            "ferr_acab_condutores",
            "ferr_conf_cura_cond",
            "ferr_fixacoes_cura_iso",
            "ferr_conf_cura_iso",
            "ferr_acab_iso_lixa",
        ],
    },
    {
        "id": "somente_condutor",
        "nome": "Somente Condutor (Cobre)",
        "descricao": "Apenas dimensionamento e orçamento de condutores/cobre.",
        "tipo_bobina": "ambos",
        "setores": ["condutor"],
        "itens": ["condutor_fundo", "condutor_topo", "condutor_multiespira"],
    },
    {
        "id": "reisolacao",
        "nome": "Reisolação / Acabamento",
        "descricao": "Isolação principal, semicondutiva e acabamento sem fornecimento de cobre novo.",
        "tipo_bobina": "ambos",
        "setores": ["isolacao", "condutivo_semicondutivo", "acabamento_processo"],
        "itens": [
            "isolacao_principal",
            "fita_semicondutiva",
            "verniz_condutivo",
            "cadarco_fibra_vidro",
        ],
    },
]


for preset in PRESETS_ESCOPO:
    if preset["id"] == "roebel_completa":
        preset["itens"] = list(dict.fromkeys(preset["itens"] + [
            "fita_crepe", "escova_rotativa",
            "ferr_etiquetas", "ferr_cura_condutores", "ferr_acab_condutores",
            "ferr_conf_cura_cond", "ferr_fixacoes_cura_iso", "ferr_conf_cura_iso",
            "ferr_acab_iso_lixa", "lamina_solda", "tinta_acabamento",
            "protecao_forma_sem_adesivo",
        ]))
        preset["setores"] = list(dict.fromkeys(preset["setores"] + ["ferramentas_fabricacao"]))
    elif preset["id"] == "multiespira_completa":
        preset["itens"] = list(dict.fromkeys(preset["itens"] + [
            "fita_crepe",
            "protecao_forma_sem_adesivo", "tinta_acabamento", "ferr_etiquetas",
            "ferr_cura_condutores", "ferr_acab_condutores", "ferr_conf_cura_cond",
            "ferr_fixacoes_cura_iso", "ferr_conf_cura_iso", "ferr_acab_iso_lixa",
        ]))
        preset["setores"] = list(dict.fromkeys(preset["setores"] + ["ferramentas_fabricacao"]))

PRESETS_ESCOPO.extend([
    {
        "id": "fabricacao_completa", "nome": "Fabrica\u00e7\u00e3o Completa",
        "descricao": "Etapas de fabrica\u00e7\u00e3o e suas ferramentas, mantendo os materiais de bobinagem fora do escopo.",
        "tipo_bobina": "ambos", "setores": list(dict.fromkeys([i["setor"] for i in ITENS_CATALOGO if i["grupo_processo"] in ("fabricacao", "ferramentas")])),
        "itens": [i["id"] for i in ITENS_CATALOGO if i["grupo_processo"] in ("fabricacao", "ferramentas") and not i.get("oculto")],
    },
    {
        "id": "bobinagem_completa", "nome": "Bobinagem Completa",
        "descricao": "Materiais remanescentes da bobinagem, sem alterar as etapas de fabricação.",
        "tipo_bobina": "ambos", "setores": list(dict.fromkeys([i["setor"] for i in ITENS_CATALOGO if i["grupo_processo"] == "bobinagem"])),
        "itens": [i["id"] for i in ITENS_CATALOGO if i["grupo_processo"] == "bobinagem" and not i.get("oculto")],
    },
    {
        "id": "fabricacao_bobinagem_completa", "nome": "Fabrica\u00e7\u00e3o + Bobinagem Completa",
        "descricao": "Todas as etapas de fabrica\u00e7\u00e3o, ferramentas e materiais remanescentes de bobinagem.",
        "tipo_bobina": "ambos", "setores": list(dict.fromkeys([i["setor"] for i in ITENS_CATALOGO if not i.get("oculto")])),
        "itens": [i["id"] for i in ITENS_CATALOGO if not i.get("oculto")],
    },
])


def itens_validos_para_tipo(tipo_bobina: str | None) -> list[dict]:
    itens_visiveis = [i for i in ITENS_CATALOGO if not i.get("oculto")]
    if not tipo_bobina:
        return itens_visiveis
    return [i for i in itens_visiveis if tipo_bobina in i["tipos_bobina"]]


def inferir_escopo_legado(orcamento) -> tuple[list[str], list[str]]:
    """
    Para orçamentos salvos antes do escopo modular (`escopo_itens` vazio),
    infere os itens e setores ativos a partir dos campos preenchidos.
    """
    roebel = getattr(orcamento, "dados_roebel", None)
    mat = getattr(orcamento, "materiais_roebel", None)
    tipo_bobina = getattr(orcamento, "tipo_bobina", "barra_roebel") or "barra_roebel"

    itens: list[str] = []
    if roebel:
        if tipo_bobina == "multiespiras":
            if roebel.fundo_condutor_id or roebel.croqui_k or roebel.numero_espiras:
                itens.append("condutor_multiespira")
        else:
            if roebel.fundo_condutor_id or roebel.fundo_l or roebel.fundo_num_condutores:
                itens.append("condutor_fundo")
            if roebel.topo_condutor_id or roebel.topo_l or roebel.topo_num_condutores:
                itens.append("condutor_topo")

    if mat:
        for campo, item_id in ITEM_POR_CAMPO_MATERIAL.items():
            if getattr(mat, f"{campo}_id", None):
                item_def = ITENS_POR_ID.get(item_id)
                if item_def and tipo_bobina in item_def["tipos_bobina"]:
                    itens.append(item_id)

    # Se nada foi preenchido ainda (rascunho antigo), retorna vazio (tratado como escopo amplo ou novo)
    setores_ativos = []
    for s in SETORES_CATALOGO:
        if any(ITENS_POR_ID[i]["setor"] == s["id"] for i in itens if i in ITENS_POR_ID):
            setores_ativos.append(s["id"])
    return setores_ativos, itens


def resolver_escopo_orcamento(orcamento) -> dict:
    """
    Retorna o escopo efetivo (setores, itens, modo_modular) do orçamento.
    Se `escopo_itens` foi explicitamente definido no orçamento, usa exatamente ele.
    Caso contrário, faz fallback retrocompatível para orçamentos legados.
    """
    escopo_itens_raw = getattr(orcamento, "escopo_itens", None) or []
    escopo_setores_raw = getattr(orcamento, "escopo_setores", None) or []
    tipo_bobina = getattr(orcamento, "tipo_bobina", "barra_roebel") or "barra_roebel"

    if escopo_itens_raw:
        itens_validos_ids = {i["id"] for i in itens_validos_para_tipo(tipo_bobina)}
        itens_normalizados = [ALIASES_ITENS.get(i, i) for i in escopo_itens_raw]
        itens = list(dict.fromkeys(i for i in itens_normalizados if i in itens_validos_ids))
        setores_dos_itens = {ITENS_POR_ID[i]["setor"] for i in itens if i in ITENS_POR_ID}
        setores = [
            s["id"]
            for s in SETORES_CATALOGO
            if s["id"] in setores_dos_itens or s["id"] in escopo_setores_raw
        ]
        return {
            "modular": True,
            "setores": setores,
            "itens": itens,
            "itens_set": set(itens),
        }

    setores_leg, itens_leg = inferir_escopo_legado(orcamento)
    itens_leg = list(dict.fromkeys(ALIASES_ITENS.get(i, i) for i in itens_leg))
    return {
        "modular": False,
        "setores": setores_leg,
        "itens": itens_leg,
        "itens_set": set(itens_leg),
    }


def serializar_catalogo_escopo() -> dict:
    return {
        "setores": SETORES_CATALOGO,
        "itens": ITENS_CATALOGO,
        "presets": PRESETS_ESCOPO,
    }
