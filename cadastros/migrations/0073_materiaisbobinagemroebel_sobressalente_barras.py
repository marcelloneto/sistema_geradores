from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cadastros", "0072_potencia_kw_e_lista_elementos")]

    operations = [
        migrations.AddField(
            model_name="materiaisbobinagemroebel",
            name="sobressalente_barras",
            field=models.PositiveIntegerField(
                blank=True, null=True, verbose_name="Nº de barras sobressalentes",
            ),
        ),
    ]
