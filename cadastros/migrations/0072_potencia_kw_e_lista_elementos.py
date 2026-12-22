from django.db import migrations, models
from django.db.migrations.exceptions import IrreversibleError

from cadastros.services.dados_nominais import validar_numero_elementos


def restaurar_elementos_vazios(apps, schema_editor):
    banco = schema_editor.connection.alias
    estator = apps.get_model("cadastros", "DadosEstator")
    maquina = apps.get_model("cadastros", "Maquina")
    registros = estator.objects.using(banco)
    if registros.filter(numero_elementos__regex=r"[,;]").exists() or maquina.objects.using(banco).filter(
        potencia_kw__isnull=False,
    ).exists():
        raise IrreversibleError("A reversão perderia potências em kW ou listas de números de elementos.")
    registros.filter(numero_elementos="").update(numero_elementos=None)
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


class Migration(migrations.Migration):
    dependencies = [
        ("cadastros", "0071_raio_cabeceira_cavalete"),
    ]

    operations = [
        migrations.AddField(
            model_name="maquina",
            name="potencia_kw",
            field=models.DecimalField("Potência (kW)", max_digits=12, decimal_places=2, null=True, blank=True),
        ),
        migrations.AlterField(
            model_name="dadosestator",
            name="numero_elementos",
            field=models.CharField("Nº de elementos", max_length=120, null=True, blank=True),
        ),
        migrations.RunPython(migrations.RunPython.noop, restaurar_elementos_vazios),
        migrations.AlterField(
            model_name="dadosestator",
            name="numero_elementos",
            field=models.CharField(
                "Nº de elementos", max_length=120, blank=True, default="", validators=[validar_numero_elementos],
            ),
        ),
    ]
