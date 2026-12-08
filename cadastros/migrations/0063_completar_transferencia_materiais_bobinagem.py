import logging
from decimal import Decimal

from django.db import migrations

logger = logging.getLogger(__name__)

CAMPOS_MATERIAIS_DIRETOS = (
    "condutor",
    "isolacao_panqueca",
    "consolidacao_condutores",
    "massa_enchimento",
    "isolacao_condutores",
    "isolacao_principal",
    "fita_sacrificio",
    "verniz_condutivo",
    "fita_condutiva",
    "verniz_semicondutivo",
    "fita_semicondutiva",
    "cadarco_fibra_vidro",
    "fita_acabamento",
    "calcos_radiais",
    "calcos_tangenciais",
    "conexoes",
    "barramentos_ligacao",
    "pavio_central",
    "cunhagem",
    "sensor",
    "aros_amarracao",
    "isolacao_antiaderente",
    "resina_impregnacao",
    "resina_acabamento",
    "massa_condutiva",
    "termorretratil",
    "material_solda",
)

CAMPO_EXCECAO_TOPO = "condutor_topo"

CAMPOS_PARAMETROS_DECIMAIS = (
    "sobreposicao_iso_principal",
    "sobreposicao_semicondutiva",
    "comprimento_semicondutiva_cabeceira_mm",
    "sobreposicao_fibra_vidro",
    "sobressalente_bobinas",
    "coeficiente_seguranca_bobinas",
)


def _to_decimal(val):
    if val is None or val == "":
        return None
    return Decimal(str(val))


def _eh_default(val, default):
    dec = _to_decimal(val)
    return dec is None or dec == default


def completar_transferencia_materiais(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    DadosEstator = apps.get_model("cadastros", "DadosEstator")
    MateriaisBobinagemRoebel = apps.get_model("cadastros", "MateriaisBobinagemRoebel")

    defaults_param = {}
    for nome in CAMPOS_PARAMETROS_DECIMAIS:
        field = MateriaisBobinagemRoebel._meta.get_field(nome)
        defaults_param[nome] = _to_decimal(field.default) or Decimal("0")

    conflitos = []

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
            # 1) Recuperar de 'unica' para 'topo' e 'fundo' (27 FKs + 6 parâmetros; condutor_topo só para topo)
            if unica is not None:
                fks_u = {
                    f"{nome}_id": getattr(unica, f"{nome}_id")
                    for nome in CAMPOS_MATERIAIS_DIRETOS
                    if getattr(unica, f"{nome}_id") is not None
                }
                params_u = {
                    nome: _to_decimal(getattr(unica, nome))
                    for nome in CAMPOS_PARAMETROS_DECIMAIS
                    if not _eh_default(getattr(unica, nome), defaults_param[nome])
                }
                ct_u = getattr(unica, f"{CAMPO_EXCECAO_TOPO}_id")

                for pos_dest in ("topo", "fundo"):
                    candidatos = {**fks_u, **params_u}
                    if pos_dest == "topo" and ct_u is not None:
                        candidatos[f"{CAMPO_EXCECAO_TOPO}_id"] = ct_u
                    if not candidatos:
                        continue

                    dest = regs.get(pos_dest)
                    if dest is None:
                        dest = MateriaisBobinagemRoebel.objects.using(db_alias).create(
                            maquina_id=maquina_id,
                            posicao=pos_dest,
                            **candidatos,
                        )
                        regs[pos_dest] = dest
                    else:
                        alterados = []
                        for attname, valor in candidatos.items():
                            if attname in defaults_param:
                                val_atual = getattr(dest, attname)
                                if _eh_default(val_atual, defaults_param[attname]) and _to_decimal(val_atual) != valor:
                                    setattr(dest, attname, valor)
                                    alterados.append(attname)
                            else:
                                if getattr(dest, attname) is None:
                                    setattr(dest, attname, valor)
                                    alterados.append(attname)
                        if alterados:
                            dest.save(using=db_alias, update_fields=alterados)

            topo = regs.get("topo")
            fundo = regs.get("fundo")

            # 2) Espelhamento cruzado entre topo e fundo (somente 27 FKs diretos e 6 parâmetros — nunca condutor_topo!)
            if topo is not None:
                para_fundo = {}
                for nome in CAMPOS_MATERIAIS_DIRETOS:
                    att = f"{nome}_id"
                    vt = getattr(topo, att)
                    if vt is not None and (fundo is None or getattr(fundo, att) is None):
                        para_fundo[att] = vt
                for nome in CAMPOS_PARAMETROS_DECIMAIS:
                    vt = _to_decimal(getattr(topo, nome))
                    if not _eh_default(vt, defaults_param[nome]):
                        if fundo is None or (
                            _eh_default(getattr(fundo, nome), defaults_param[nome])
                            and _to_decimal(getattr(fundo, nome)) != vt
                        ):
                            para_fundo[nome] = vt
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
                para_topo = {}
                for nome in CAMPOS_MATERIAIS_DIRETOS:
                    att = f"{nome}_id"
                    vf = getattr(fundo, att)
                    if vf is not None and (topo is None or getattr(topo, att) is None):
                        para_topo[att] = vf
                for nome in CAMPOS_PARAMETROS_DECIMAIS:
                    vf = _to_decimal(getattr(fundo, nome))
                    if not _eh_default(vf, defaults_param[nome]):
                        if topo is None or (
                            _eh_default(getattr(topo, nome), defaults_param[nome])
                            and _to_decimal(getattr(topo, nome)) != vf
                        ):
                            para_topo[nome] = vf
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

            for nome in CAMPOS_MATERIAIS_DIRETOS:
                att = f"{nome}_id"
                if unica is not None and getattr(unica, att) is not None:
                    continue
                vt = getattr(topo, att) if topo is not None else None
                vf = getattr(fundo, att) if fundo is not None else None
                if vt is not None and vf is not None:
                    if vt == vf:
                        novos_unica[att] = vt
                    else:
                        conflitos.append(
                            {"maquina_id": maquina_id, "campo": nome, "topo": vt, "fundo": vf}
                        )
                elif vt is not None:
                    novos_unica[att] = vt
                elif vf is not None:
                    novos_unica[att] = vf

            if topo is not None:
                att_ct = f"{CAMPO_EXCECAO_TOPO}_id"
                val_ct = getattr(topo, att_ct)
                if val_ct is not None and (unica is None or getattr(unica, att_ct) is None):
                    novos_unica[att_ct] = val_ct

            for nome in CAMPOS_PARAMETROS_DECIMAIS:
                default_val = defaults_param[nome]
                if unica is not None and not _eh_default(getattr(unica, nome), default_val):
                    continue
                vt = _to_decimal(getattr(topo, nome)) if topo is not None else None
                vf = _to_decimal(getattr(fundo, nome)) if fundo is not None else None
                t_pers = vt is not None and not _eh_default(vt, default_val)
                f_pers = vf is not None and not _eh_default(vf, default_val)
                if t_pers and f_pers:
                    if vt == vf:
                        novos_unica[nome] = vt
                    else:
                        conflitos.append(
                            {
                                "maquina_id": maquina_id,
                                "campo": nome,
                                "topo": str(vt),
                                "fundo": str(vf),
                            }
                        )
                elif t_pers:
                    novos_unica[nome] = vt
                elif f_pers:
                    novos_unica[nome] = vf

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

    if conflitos:
        logger.warning(
            "Migration 0063 encontrou %d conflito(s) entre topo e fundo em máquinas multiespiras (não sobrescritos): %s",
            len(conflitos),
            conflitos,
        )


def reverter_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("cadastros", "0062_migrar_materiais_bobinagem_posicao"),
    ]

    operations = [
        migrations.RunPython(completar_transferencia_materiais, reverter_noop),
    ]
