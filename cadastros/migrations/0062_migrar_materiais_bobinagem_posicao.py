import logging

from django.db import migrations

logger = logging.getLogger(__name__)


def recuperar_materiais_bobinagem(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    DadosEstator = apps.get_model("cadastros", "DadosEstator")
    MateriaisBobinagemRoebel = apps.get_model("cadastros", "MateriaisBobinagemRoebel")

    campos_materiais = [
        f
        for f in MateriaisBobinagemRoebel._meta.concrete_fields
        if f.is_relation and f.many_to_one and f.name != "maquina"
    ]

    conflitos_encontrados = []

    for estator in DadosEstator.objects.using(db_alias).all():
        maquina_id = estator.maquina_id
        tipo = estator.tipo_bobina

        regs = {
            r.posicao: r
            for r in MateriaisBobinagemRoebel.objects.using(db_alias).filter(
                maquina_id=maquina_id
            )
        }
        unica = regs.get("unica")
        topo = regs.get("topo")
        fundo = regs.get("fundo")

        if tipo == "barra_roebel":
            # 1) Recuperar de 'unica' para campos vazios de 'topo' e 'fundo'
            if unica is not None:
                preenchidos_unica = {
                    f.attname: getattr(unica, f.attname)
                    for f in campos_materiais
                    if getattr(unica, f.attname) is not None
                }
                if preenchidos_unica:
                    for pos_dest in ("topo", "fundo"):
                        dest = regs.get(pos_dest)
                        if dest is None:
                            dest = MateriaisBobinagemRoebel.objects.using(db_alias).create(
                                maquina_id=maquina_id,
                                posicao=pos_dest,
                                **preenchidos_unica,
                            )
                            regs[pos_dest] = dest
                        else:
                            alterados = []
                            for attname, valor in preenchidos_unica.items():
                                if getattr(dest, attname) is None:
                                    setattr(dest, attname, valor)
                                    alterados.append(attname)
                            if alterados:
                                dest.save(using=db_alias, update_fields=alterados)

            topo = regs.get("topo")
            fundo = regs.get("fundo")

            # 2) Espelhamento campo a campo entre topo e fundo (somente para campos vazios)
            if topo is not None:
                para_fundo = {
                    f.attname: getattr(topo, f.attname)
                    for f in campos_materiais
                    if getattr(topo, f.attname) is not None
                    and (fundo is None or getattr(fundo, f.attname) is None)
                }
                if para_fundo:
                    if fundo is None:
                        fundo = MateriaisBobinagemRoebel.objects.using(db_alias).create(
                            maquina_id=maquina_id,
                            posicao="fundo",
                            **para_fundo,
                        )
                        regs["fundo"] = fundo
                    else:
                        for attname, valor in para_fundo.items():
                            setattr(fundo, attname, valor)
                        fundo.save(using=db_alias, update_fields=list(para_fundo.keys()))

            if fundo is not None:
                para_topo = {
                    f.attname: getattr(fundo, f.attname)
                    for f in campos_materiais
                    if getattr(fundo, f.attname) is not None
                    and (topo is None or getattr(topo, f.attname) is None)
                }
                if para_topo:
                    if topo is None:
                        topo = MateriaisBobinagemRoebel.objects.using(db_alias).create(
                            maquina_id=maquina_id,
                            posicao="topo",
                            **para_topo,
                        )
                        regs["topo"] = topo
                    else:
                        for attname, valor in para_topo.items():
                            setattr(topo, attname, valor)
                        topo.save(using=db_alias, update_fields=list(para_topo.keys()))

        elif tipo == "multiespiras":
            if topo is None and fundo is None:
                continue

            novos_unica = {}
            for f in campos_materiais:
                if unica is not None and getattr(unica, f.attname) is not None:
                    continue

                val_topo = getattr(topo, f.attname) if topo is not None else None
                val_fundo = getattr(fundo, f.attname) if fundo is not None else None

                if val_topo is not None and val_fundo is not None:
                    if val_topo == val_fundo:
                        novos_unica[f.attname] = val_topo
                    else:
                        conflitos_encontrados.append(
                            {
                                "maquina_id": maquina_id,
                                "campo": f.name,
                                "topo_id": val_topo,
                                "fundo_id": val_fundo,
                            }
                        )
                elif val_topo is not None:
                    novos_unica[f.attname] = val_topo
                elif val_fundo is not None:
                    novos_unica[f.attname] = val_fundo

            if novos_unica:
                if unica is None:
                    MateriaisBobinagemRoebel.objects.using(db_alias).create(
                        maquina_id=maquina_id,
                        posicao="unica",
                        **novos_unica,
                    )
                else:
                    for attname, valor in novos_unica.items():
                        setattr(unica, attname, valor)
                    unica.save(using=db_alias, update_fields=list(novos_unica.keys()))

    if conflitos_encontrados:
        logger.warning(
            "Migration 0062 encontrou %d conflito(s) entre topo e fundo em máquinas multiespiras (não sobrescritos): %s",
            len(conflitos_encontrados),
            conflitos_encontrados,
        )


def reverter_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("cadastros", "0061_migrar_dados_legados_roebel"),
    ]

    operations = [
        migrations.RunPython(recuperar_materiais_bobinagem, reverter_noop),
    ]
