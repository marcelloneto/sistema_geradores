from django.db import migrations, models


def completar_opcoes_finalidades(apps, schema_editor):
    OpcaoTecnicaMaterial = apps.get_model("materiais", "OpcaoTecnicaMaterial")

    # Adiciona finalidades canônicas ausentes sem sobrescrever customizações do usuário
    novas_por_grupo = {
        "finalidade_isolacao": [
            ("condutores", "Isolação da Transposição (Roebel)", 25),
            ("entre_colunas", "Isolação Entre Colunas (Roebel)", 35),
        ],
        "finalidade_fita": [
            ("prepreg", "Isolação Principal (Prepreg)", 12),
            ("vpi", "Isolação Principal (VPI / Rica em Resina)", 14),
            ("cabeceira", "Isolação / Bandagem de Cabeceira", 16),
            ("espiras", "Isolação Entre Espiras / Condutores", 18),
            ("sacrificio", "Sacrifício / Contração / Moldagem", 35),
            ("cadarco", "Amarração Estrutural / Cadarço (Cabeceira / Anéis)", 55),
        ],
        "finalidade_resina": [
            ("consolidacao", "Consolidação de Condutores / Barras", 15),
            ("catalise", "Catálise / Cura (Endurecedor)", 65),
        ],
    }

    for grupo, itens in novas_por_grupo.items():
        for codigo, nome, ordem in itens:
            OpcaoTecnicaMaterial.objects.get_or_create(
                grupo=grupo,
                codigo=codigo,
                defaults={"nome": nome, "ordem": ordem, "ativo": True},
            )

    # Atualiza rótulos originais ambíguos apenas se ainda estiverem com o texto padrão da migração 0017
    ajustes_rotulo = [
        (
            "finalidade_isolacao",
            "entre_espiras",
            "Isolação Entre Espiras / Condutores",
            "Isolação Entre Espiras (Multiespiras)",
        ),
        (
            "finalidade_isolacao",
            "panqueca",
            "Isolação de Panqueca / Entre Colunas",
            "Isolação da Panqueca (Multiespiras)",
        ),
    ]
    for grupo, codigo, rotulo_antigo, rotulo_novo in ajustes_rotulo:
        OpcaoTecnicaMaterial.objects.filter(
            grupo=grupo,
            codigo=codigo,
            nome=rotulo_antigo,
        ).update(nome=rotulo_novo)


class Migration(migrations.Migration):

    dependencies = [
        ("materiais", "0024_termorretratil_comprimento_rolo_m"),
    ]

    operations = [
        migrations.AlterField(
            model_name="isolacao",
            name="aplicacao",
            field=models.CharField(
                blank=True,
                choices=[
                    ("principal", "Isolação Principal (Contra Massa / Alta Tensão)"),
                    ("panqueca", "Isolação da Panqueca (Multiespiras)"),
                    ("entre_espiras", "Isolação Entre Espiras (Multiespiras)"),
                    ("condutores", "Isolação da Transposição (Roebel)"),
                    ("entre_colunas", "Isolação Entre Colunas (Roebel)"),
                    ("ranhura", "Forração / Fundo / Separador de Ranhura"),
                    ("entre_fases", "Separador Entre Fases"),
                    ("cabeceira", "Isolação / Conformação de Cabeceira"),
                    ("blindagem", "Blindagem / Camada Condutiva ou Semicondutiva"),
                    ("desmolde", "Separação / Antiaderente (PTFE / Armalon)"),
                    ("estrutural", "Chapa Estrutural (Calços / Cunhas / Separadores)"),
                ],
                db_index=True,
                default="principal",
                max_length=25,
                verbose_name="Aplicação principal",
            ),
        ),
        migrations.RunPython(completar_opcoes_finalidades, migrations.RunPython.noop),
    ]
