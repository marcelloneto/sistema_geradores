# Carga inicial de Setores Produtivos e Máquinas/Recursos do PCP

from django.db import migrations


SETORES_INICIAIS = [
    # (codigo, nome, cor_badge, ordem, processos_codigos)
    (
        "usinagem",
        "Usinagem",
        "blue",
        10,
        ["torneamento", "fresagem", "furacao", "retifica", "usinagem_pos_montagem"],
    ),
    (
        "caldeiraria_soldagem",
        "Caldeiraria e Soldagem",
        "orange",
        20,
        ["corte", "dobra_conformacao", "calandragem", "solda_mig_mag", "solda_tig", "solda_eletrodo", "solda_brasagem"],
    ),
    (
        "bobinagem_isolamento",
        "Bobinagem e Isolamento",
        "violet",
        30,
        ["bobinagem", "isolamento_eletrico"],
    ),
    (
        "impregnacao_estufa",
        "Impregnação e Estufa",
        "amber",
        40,
        ["impregnacao_verniz"],
    ),
    (
        "montagem_mecanica",
        "Montagem Mecânica",
        "emerald",
        50,
        ["montagem_mecanica"],
    ),
    (
        "balanceamento",
        "Balanceamento",
        "cyan",
        60,
        ["balanceamento_rotor"],
    ),
    (
        "pintura_acabamento",
        "Pintura e Acabamento",
        "rose",
        70,
        ["jateamento_preparacao", "pintura_acabamento"],
    ),
    (
        "inspecao_ensaios",
        "Inspeção e Ensaios",
        "indigo",
        80,
        ["inspecao_dimensional", "ensaios_nao_destrutivos", "testes_eletricos"],
    ),
    (
        "servicos_terceirizados",
        "Serviços Terceirizados",
        "slate",
        90,
        ["alivio_tensoes", "tratamento_superficial"],
    ),
]


RECURSOS_INICIAIS = [
    # (setor_codigo, codigo, nome, tipo_recurso, cap_diaria_min, simultanea, ordem, processos_codigos)
    # Usinagem
    ("usinagem", "torno_cnc_01", "Torno CNC 01", "maquina", 480, False, 10, ["torneamento", "usinagem_pos_montagem"]),
    ("usinagem", "torno_convencional_01", "Torno Convencional 01", "maquina", 480, False, 15, ["torneamento", "usinagem_pos_montagem"]),
    ("usinagem", "torno_vertical_01", "Torno Vertical", "maquina", 480, False, 20, ["torneamento", "usinagem_pos_montagem"]),
    ("usinagem", "centro_usinagem_fresadora", "Fresadora / Centro de Usinagem", "maquina", 480, False, 25, ["fresagem", "furacao", "usinagem_pos_montagem"]),
    ("usinagem", "furadeira_radial", "Furadeira Radial", "maquina", 480, False, 30, ["furacao"]),
    ("usinagem", "retifica_01", "Retífica", "maquina", 480, False, 35, ["retifica"]),
    # Caldeiraria e Soldagem
    ("caldeiraria_soldagem", "corte_plasma_laser", "Corte Plasma / Laser", "maquina", 480, False, 10, ["corte"]),
    ("caldeiraria_soldagem", "dobradeira_01", "Dobradeira", "maquina", 480, False, 15, ["dobra_conformacao"]),
    ("caldeiraria_soldagem", "calandra_01", "Calandra", "maquina", 480, False, 20, ["calandragem"]),
    ("caldeiraria_soldagem", "box_solda_mig_mag", "Box Solda MIG/MAG", "posto", 480, False, 25, ["solda_mig_mag", "solda_eletrodo"]),
    ("caldeiraria_soldagem", "box_solda_tig", "Box Solda TIG", "posto", 480, False, 30, ["solda_tig"]),
    ("caldeiraria_soldagem", "box_brasagem", "Box Brasagem", "posto", 480, False, 35, ["solda_brasagem"]),
    # Bobinagem e Isolamento
    ("bobinagem_isolamento", "bancada_bobinagem_01", "Bancada de Bobinagem 01", "bancada", 480, False, 10, ["bobinagem"]),
    ("bobinagem_isolamento", "bancada_isolamento_01", "Bancada de Isolamento 01", "bancada", 480, False, 15, ["isolamento_eletrico"]),
    ("bobinagem_isolamento", "formadora_bobinas", "Formadora de Bobinas", "maquina", 480, False, 20, ["bobinagem"]),
    # Impregnação e Estufa
    ("impregnacao_estufa", "tanque_vpi", "Tanque VPI", "equipamento_lote", 480, True, 10, ["impregnacao_verniz"]),
    ("impregnacao_estufa", "estufa_cura_01", "Estufa de Cura 01", "equipamento_lote", 480, True, 15, ["impregnacao_verniz"]),
    # Montagem Mecânica
    ("montagem_mecanica", "box_montagem_pesada_01", "Box Montagem Pesada 01", "posto", 480, False, 10, ["montagem_mecanica"]),
    ("montagem_mecanica", "box_montagem_02", "Box Montagem 02", "posto", 480, False, 15, ["montagem_mecanica"]),
    ("montagem_mecanica", "prensa_hidraulica", "Prensa Hidráulica", "maquina", 480, False, 20, ["montagem_mecanica"]),
    # Balanceamento
    ("balanceamento", "balanceadora_dinamica", "Balanceadora Dinâmica", "maquina", 480, False, 10, ["balanceamento_rotor"]),
    # Pintura e Acabamento
    ("pintura_acabamento", "cabine_jateamento", "Cabine de Jateamento", "cabine", 480, False, 10, ["jateamento_preparacao"]),
    ("pintura_acabamento", "cabine_pintura", "Cabine de Pintura", "cabine", 480, False, 15, ["pintura_acabamento"]),
    # Inspeção e Ensaios
    ("inspecao_ensaios", "metrologia", "Metrologia", "laboratorio", 480, False, 10, ["inspecao_dimensional", "ensaios_nao_destrutivos"]),
    ("inspecao_ensaios", "sala_ensaios_eletricos", "Sala de Ensaios Elétricos (Hipot/Surge)", "laboratorio", 480, False, 15, ["testes_eletricos"]),
    # Serviços Terceirizados
    ("servicos_terceirizados", "fornecedores_externos", "Fornecedores Externos", "terceiro", 480, True, 10, ["alivio_tensoes", "tratamento_superficial"]),
]


def popular_setores_e_recursos(apps, schema_editor):
    SetorProdutivo = apps.get_model("pcp", "SetorProdutivo")
    RecursoProdutivo = apps.get_model("pcp", "RecursoProdutivo")
    ProcessoFabricacao = apps.get_model("organizador", "ProcessoFabricacao")

    processos_por_codigo = {
        p.codigo: p for p in ProcessoFabricacao.objects.all()
    }
    setores_por_codigo = {}

    for codigo, nome, cor_badge, ordem, proc_codigos in SETORES_INICIAIS:
        setor, _ = SetorProdutivo.objects.update_or_create(
            codigo=codigo,
            defaults={
                "nome": nome,
                "cor_badge": cor_badge,
                "ordem": ordem,
                "ativo": True,
            },
        )
        procs = [processos_por_codigo[c] for c in proc_codigos if c in processos_por_codigo]
        if procs:
            setor.processos_padrao.set(procs)
        setores_por_codigo[codigo] = setor

    for (
        setor_codigo,
        codigo,
        nome,
        tipo_recurso,
        cap_diaria_min,
        simultanea,
        ordem,
        proc_codigos,
    ) in RECURSOS_INICIAIS:
        setor = setores_por_codigo.get(setor_codigo)
        if not setor:
            continue
        recurso, _ = RecursoProdutivo.objects.update_or_create(
            codigo=codigo,
            defaults={
                "setor": setor,
                "nome": nome,
                "tipo_recurso": tipo_recurso,
                "capacidade_diaria_min": cap_diaria_min,
                "permite_execucao_simultanea": simultanea,
                "status_operacional": "disponivel",
                "ordem": ordem,
                "ativo": True,
            },
        )
        procs = [processos_por_codigo[c] for c in proc_codigos if c in processos_por_codigo]
        if procs:
            recurso.processos_habilitados.set(procs)


class Migration(migrations.Migration):

    dependencies = [
        ("pcp", "0001_initial"),
        ("organizador", "0024_popular_catalogo_processos_iniciais"),
    ]

    operations = [
        migrations.RunPython(popular_setores_e_recursos, migrations.RunPython.noop),
    ]
