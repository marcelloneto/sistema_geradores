# Generated manually — Carga inicial de FinalidadeAdendoConfig e ExtensaoTipoDocumentoConfig

from django.db import migrations


def popular_config_organizador(apps, schema_editor):
    FinalidadeAdendoConfig = apps.get_model("organizador", "FinalidadeAdendoConfig")
    ExtensaoTipoDocumentoConfig = apps.get_model("organizador", "ExtensaoTipoDocumentoConfig")

    finalidades = [
        ("corte", "Corte", "Corte", 10),
        ("cotacao", "Cotação", "Cotação", 20),
        ("usinagem", "Usinagem", "Usinagem", 30),
        ("caldeiraria", "Caldeiraria / Dobra", "Caldeiraria", 40),
        ("montagem", "Montagem", "Montagem", 50),
        ("inspecao", "Inspeção / Ensaio", "Inspeção", 60),
        ("modelo_3d", "Modelo 3D (STEP / IGES)", "Modelo 3D", 70),
        ("auxiliar", "Auxiliar", "Auxiliar", 80),
    ]
    for cod, nome, pasta, ordem in finalidades:
        FinalidadeAdendoConfig.objects.update_or_create(
            codigo=cod,
            defaults={"nome": nome, "nome_pasta": pasta, "ordem": ordem, "ativo": True},
        )

    extensoes = [
        ("RT", ".docx,.doc"),
        ("DT", ".slddrw,.sldprt,.sldasm,.idw,.dwg,.dxf"),
        ("CRO", ".xlsx,.xls,.xlsm,.mpp,.docx,.doc,.pptx,.ppt"),
        ("PRO", ".docx,.doc"),
        ("PO.PRO", ".docx,.doc"),
        ("IT.PRO", ".docx,.doc"),
        ("LM", ".xlsx,.xls,.xlsm,.mpp,.docx,.doc"),
        ("PIT", ".xlsx,.xls,.xlsm,.mpp,.docx,.doc"),
        ("DB", ".xlsx,.xls,.xlsm,.mpp,.docx,.doc"),
        ("MC", ".docx,.doc,.xlsx,.xls,.xlsm,.mpp"),
    ]
    for tipo, csv in extensoes:
        ExtensaoTipoDocumentoConfig.objects.update_or_create(
            tipo_documento=tipo,
            defaults={"extensoes_csv": csv, "ativo": True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ("organizador", "0017_extensaotipodocumentoconfig_finalidadeadendoconfig_and_more"),
    ]

    operations = [
        migrations.RunPython(popular_config_organizador, migrations.RunPython.noop),
    ]
