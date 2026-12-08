from django.db import migrations


def migrar_dados_legados_roebel(apps, schema_editor):
    DadosEstator = apps.get_model("cadastros", "DadosEstator")
    DadosConstrutivosBobina = apps.get_model("cadastros", "DadosConstrutivosBobina")

    for est in DadosEstator.objects.filter(tipo_bobina="barra_roebel"):
        alterado = False
        if est.numero_bobinas is not None:
            if est.numero_barras_fundo is None:
                est.numero_barras_fundo = est.numero_bobinas
                alterado = True
            if est.numero_barras_topo is None:
                est.numero_barras_topo = est.numero_bobinas
                alterado = True

        if est.numero_condutores_por_espira is not None:
            if est.condutores_barra_fundo is None:
                est.condutores_barra_fundo = est.numero_condutores_por_espira
                alterado = True
            if est.condutores_barra_topo is None:
                est.condutores_barra_topo = est.numero_condutores_por_espira
                alterado = True

        if est.numero_espiras_por_bobina != 1:
            est.numero_espiras_por_bobina = 1
            alterado = True

        if alterado:
            est.save()

        bob = DadosConstrutivosBobina.objects.filter(maquina_id=est.maquina_id).first()
        if bob:
            bob_alt = False
            mapeamento = [
                ("croqui_j", ("fundo_a", "topo_a")),
                ("croqui_k", ("fundo_l", "topo_l")),
                ("croqui_l", ("fundo_b", "topo_b")),
                ("croqui_ponta", ("fundo_c", "fundo_d", "topo_c", "topo_d")),
            ]
            for origem, destinos in mapeamento:
                val = getattr(bob, origem)
                if val is not None:
                    for dest in destinos:
                        if getattr(bob, dest) is None:
                            setattr(bob, dest, val)
                            bob_alt = True
            if bob_alt:
                bob.save()


def reverter_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("cadastros", "0060_dadosgeometricosmaquina_secao_bobina_iguais_and_more"),
    ]

    operations = [
        migrations.RunPython(migrar_dados_legados_roebel, reverter_noop),
    ]
