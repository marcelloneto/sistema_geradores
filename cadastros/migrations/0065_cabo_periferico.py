from decimal import Decimal, InvalidOperation
from django.db import migrations, models
import django.db.models.deletion


def migrar_comprimentos_legados(apps, schema_editor):
    DadosPerifericos = apps.get_model("cadastros", "DadosPerifericos")
    CaboPeriferico = apps.get_model("cadastros", "CaboPeriferico")
    db = schema_editor.connection.alias

    for dados in DadosPerifericos.objects.using(db).all().iterator():
        for tipo, campo, descricao in (
            ("barra_terminal", "comprimento_cabo_interno", "Cabo barra \u00e0 terminal"),
            ("fora_carcaca", "comprimento_cabo_externo", "Cabo fora da carca\u00e7a"),
        ):
            legado = (getattr(dados, campo) or "").strip()
            if not legado:
                continue
            try:
                comprimento = Decimal(legado.replace(",", "."))
                descricao_final = descricao
            except InvalidOperation:
                comprimento = None
                descricao_final = f"{descricao} (dado anterior: {legado})"[:150]
            CaboPeriferico.objects.using(db).create(
                dados_perifericos_id=dados.pk,
                tipo=tipo,
                numero=1,
                descricao=descricao_final,
                comprimento=comprimento,
                quantidade=1,
            )


class Migration(migrations.Migration):
    dependencies = [("cadastros", "0064_materiaisbobinagemroebel_protecao_condutiva_tipo_and_more")]

    operations = [
        migrations.CreateModel(
            name="CaboPeriferico",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("tipo", models.CharField(choices=[("barra_terminal", "Barra \u00e0 terminal"), ("fora_carcaca", "Cabo fora da carca\u00e7a")], max_length=20)),
                ("numero", models.PositiveIntegerField()),
                ("descricao", models.CharField(blank=True, max_length=150)),
                ("comprimento", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                ("quantidade", models.PositiveIntegerField(default=1)),
                ("dados_perifericos", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cabos", to="cadastros.dadosperifericos")),
            ],
            options={"ordering": ("tipo", "numero")},
        ),
        migrations.RunPython(migrar_comprimentos_legados, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="caboperiferico",
            constraint=models.UniqueConstraint(fields=("dados_perifericos", "tipo", "numero"), name="uniq_cabo_periferico_numero_tipo"),
        ),
        migrations.RemoveField(model_name="dadosperifericos", name="comprimento_cabo_interno"),
        migrations.RemoveField(model_name="dadosperifericos", name="comprimento_cabo_externo"),
    ]
