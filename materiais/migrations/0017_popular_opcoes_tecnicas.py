# Generated manually — Carga inicial de OpcaoTecnicaMaterial

from django.db import migrations


def popular_opcoes_tecnicas(apps, schema_editor):
    OpcaoTecnicaMaterial = apps.get_model("materiais", "OpcaoTecnicaMaterial")

    grupos = {
        "categoria_isolacao_condutor": [
            ("nu", "Nu (Sem isolação)"),
            ("esmaltado", "Esmaltado"),
            ("esmaltado_vidro", "Esmalte + Fibra de Vidro"),
            ("fibra_vidro", "Fibra de Vidro (Daglas / Poliglas / Coralglas)"),
            ("poliimida", "Filme Poliimida (Kapton)"),
            ("poliimida_aramida", "Poliimida + Aramida (Kapton + Nomex)"),
            ("mica", "Fita de Mica"),
            ("aramida", "Papel Aramida (Nomex)"),
        ],
        "substrato_isolacao": [
            ("vidro", "Mica / Filme de Vidro"),
            ("poliester", "Mica / Filme de Poliéster"),
            ("aramida", "Papel Aramida (Nomex)"),
            ("prepreg_nomex", "Nomex Impregnado (Prepreg)"),
            ("poliimida", "Filme Poliimida (Kapton)"),
            ("ptfe", "PTFE Puro (Teflon)"),
            ("armalon", "Armalon (Fibra de Vidro c/ PTFE)"),
            ("dmd_nmn", "Laminado Composto (DMD / NMN)"),
            ("fibra_vidro_epoxi", "Fibra de Vidro + Epóxi/Poliéster (TVE / HGW / Matex)"),
            ("carbono_condutivo", "Falso Tecido Condutivo / Carbono"),
            ("outro", "Outro"),
        ],
        "finalidade_isolacao": [
            ("principal", "Isolação Principal (Contra Massa / Alta Tensão)"),
            ("entre_espiras", "Isolação Entre Espiras / Condutores"),
            ("panqueca", "Isolação de Panqueca / Entre Colunas"),
            ("ranhura", "Forração / Fundo / Separador de Ranhura"),
            ("entre_fases", "Separador Entre Fases"),
            ("cabeceira", "Isolação / Conformação de Cabeceira"),
            ("blindagem", "Blindagem / Camada Condutiva ou Semicondutiva"),
            ("desmolde", "Separação / Antiaderente (PTFE / Armalon)"),
            ("estrutural", "Chapa Estrutural (Calços / Cunhas / Separadores)"),
        ],
        "substrato_fita": [
            ("fibra_vidro", "Fibra de Vidro"),
            ("poliester", "Poliéster (Mylar / Dacron)"),
            ("poliester_vidro", "Poliéster-Vidro (Termorretrátil)"),
            ("mica", "Mica"),
            ("poliimida", "Poliimida (Kapton)"),
            ("aramida", "Papel Aramida (Nomex)"),
            ("ptfe", "PTFE / Fluorpolímero (Crossflon / Teflon)"),
            ("armalon", "Armalon (Fibra de Vidro c/ PTFE)"),
            ("autofusao", "Borracha Autofusão (EPR)"),
            ("algodao", "Algodão"),
            ("carbono_semi", "Tela / Não-tecido Semicondutivo"),
            ("metalica", "Metálica (Cobre / Alumínio)"),
            ("outro", "Outro"),
        ],
        "finalidade_fita": [
            ("isolante", "Isolante Elétrica"),
            ("condutiva", "Condutiva (Proteção Corona — Ranhura)"),
            ("semicondutiva", "Semicondutiva (Gradiente / Cabeceira)"),
            ("acabamento", "Acabamento / Proteção Mecânica"),
            ("amarracao", "Amarração / Consolidação"),
            ("vedacao", "Vedação / Autofusão"),
            ("antiaderente", "Antiaderente / Desmolde"),
        ],
        "base_quimica_resina": [
            ("epoxi", "Epóxi"),
            ("poliester", "Poliéster"),
            ("poliesterimida", "Poliesterimida"),
            ("silicone", "Silicone"),
            ("poliuretano", "Poliuretano"),
            ("fenolica", "Fenólica / Alquídica"),
            ("acrilica", "Acrílica / Sintética"),
            ("solvente_agua", "Solvente / Diluente / Limpeza"),
            ("outro", "Outra"),
        ],
        "finalidade_resina": [
            ("impregnacao", "Impregnação (VPI / Gotejamento / Imersão)"),
            ("acabamento", "Acabamento / Proteção Superficial"),
            ("condutiva", "Condutiva / Anticorona (Ranhura)"),
            ("semicondutiva", "Semicondutiva (Gradiente / Cabeceira)"),
            ("enchimento", "Enchimento / Nivelamento / Moldagem"),
            ("colagem", "Adesivo / Colagem Estrutural"),
            ("protecao_anticorrosiva", "Proteção Anticorrosiva / Primer"),
            ("limpeza_diluicao", "Diluição / Limpeza / Desengraxe"),
            ("vedacao", "Vedação / Selante"),
        ],
        "tipo_fixador": [
            ("parafuso_allen", "Parafuso Allen (Cab. Cilíndrica)"),
            ("parafuso_allen_conico", "Parafuso Allen (Cab. Cônica)"),
            ("parafuso_sextavado", "Parafuso Sextavado"),
            ("prisioneiro", "Prisioneiro / Barra Roscada"),
            ("porca", "Porca"),
            ("arruela_lisa", "Arruela Lisa"),
            ("arruela_pressao", "Arruela de Pressão"),
            ("pino_chaveta", "Pino / Contrapino / Chaveta"),
            ("outro", "Outro Fixador"),
        ],
        "subtipo_transmissao": [
            ("rolamento", "Rolamento"),
            ("mancal", "Mancal / Caixa de Mancal"),
            ("bucha_guia", "Bucha / Guia Linear"),
            ("retentor_vedacao", "Retentor / Vedação / O-ring"),
            ("engrenagem", "Engrenagem"),
            ("polia", "Polia"),
            ("correia_corrente", "Correia / Corrente"),
            ("acoplamento", "Acoplamento"),
            ("eixo_comercial", "Eixo / Componente de Transmissão"),
            ("outro", "Outro Elemento"),
        ],
    }

    for grupo, itens in grupos.items():
        for idx, (cod, nome) in enumerate(itens, start=1):
            OpcaoTecnicaMaterial.objects.update_or_create(
                grupo=grupo,
                codigo=cod,
                defaults={"nome": nome, "ordem": idx * 10, "ativo": True},
            )


class Migration(migrations.Migration):

    dependencies = [
        ("materiais", "0016_alter_barrachata_liga_metalica_and_more"),
    ]

    operations = [
        migrations.RunPython(popular_opcoes_tecnicas, migrations.RunPython.noop),
    ]
