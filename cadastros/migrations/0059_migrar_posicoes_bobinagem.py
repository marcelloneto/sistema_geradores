from django.db import migrations


def migrar_bobinagem_e_geometria(apps, schema_editor):
    MateriaisBobinagemRoebel = apps.get_model("cadastros", "MateriaisBobinagemRoebel")
    DadosEstator = apps.get_model("cadastros", "DadosEstator")
    DadosGeometricosMaquina = apps.get_model("cadastros", "DadosGeometricosMaquina")

    campos_copia_bobinagem = [
        f.attname
        for f in MateriaisBobinagemRoebel._meta.concrete_fields
        if f.name not in ("id", "maquina", "posicao", "copiar_topo_campos")
    ]

    for reg in list(MateriaisBobinagemRoebel.objects.all()):
        estator = DadosEstator.objects.filter(maquina_id=reg.maquina_id).first()
        eh_multiespiras = bool(estator and estator.tipo_bobina == "multiespiras")
        if eh_multiespiras:
            if reg.posicao != "unica":
                reg.posicao = "unica"
                reg.save(update_fields=["posicao"])
        else:
            if reg.posicao != "topo":
                reg.posicao = "topo"
                reg.save(update_fields=["posicao"])
            if not MateriaisBobinagemRoebel.objects.filter(
                maquina_id=reg.maquina_id, posicao="fundo"
            ).exists():
                dados_espelho = {
                    att: getattr(reg, att) for att in campos_copia_bobinagem
                }
                MateriaisBobinagemRoebel.objects.create(
                    maquina_id=reg.maquina_id,
                    posicao="fundo",
                    copiar_topo_campos={},
                    **dados_espelho,
                )

    for geo in DadosGeometricosMaquina.objects.all():
        alterado = False
        pares = [
            ("bobina_e", "bobina_topo_e"),
            ("bobina_f", "bobina_topo_f"),
            ("bobina_g", "bobina_topo_g"),
            ("bobina_h", "bobina_topo_h"),
            ("sobreposicao_isolante", "sobreposicao_isolante_topo"),
            ("condutor_e", "condutor_topo_e"),
            ("condutor_f", "condutor_topo_f"),
            ("condutor_E_iso", "condutor_topo_E_iso"),
            ("condutor_F_iso", "condutor_topo_F_iso"),
        ]
        for orig, topo in pares:
            if getattr(geo, topo) is None and getattr(geo, orig) is not None:
                setattr(geo, topo, getattr(geo, orig))
                alterado = True
        if alterado:
            geo.save()


def reverter_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("cadastros", "0058_dadosgeometricosmaquina_bobina_topo_e_and_more"),
    ]

    operations = [
        migrations.RunPython(migrar_bobinagem_e_geometria, reverter_noop),
    ]
