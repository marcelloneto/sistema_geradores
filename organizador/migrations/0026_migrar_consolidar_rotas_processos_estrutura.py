# Migração de dados: normaliza e valida vínculos de rotas de processos às entidades
# estruturais do projeto (Conjunto/Componente, Subconjunto ou Item), sem criar
# rotas fictícias para itens sem rota e preservando integralmente etapas e metadados.

from django.db import migrations


PRIORIDADE_STATUS = {
    "dispensada": 0,
    "prevista": 1,
    "em_andamento": 2,
    "concluida": 3,
}


def consolidar_rotas_estrutura(apps, schema_editor):
    RotaProcessoItem = apps.get_model("organizador", "RotaProcessoItem")
    EtapaRotaItem = apps.get_model("organizador", "EtapaRotaItem")

    rotas = list(
        RotaProcessoItem.objects.select_related(
            "conjunto__os",
            "subconjunto__conjunto__os",
            "item__subconjunto__conjunto__os",
        ).order_by("id")
    )
    if not rotas:
        return

    # 1) Sincroniza ordem_servico_id com o projeto real da entidade estrutural vinculada
    for rota in rotas:
        os_real_id = None
        if rota.conjunto_id and rota.conjunto:
            os_real_id = rota.conjunto.os_id
        elif rota.subconjunto_id and rota.subconjunto:
            os_real_id = rota.subconjunto.conjunto.os_id
        elif rota.item_id and rota.item:
            os_real_id = rota.item.subconjunto.conjunto.os_id

        if os_real_id and rota.ordem_servico_id != os_real_id:
            rota.ordem_servico_id = os_real_id
            rota.save(update_fields=["ordem_servico_id"])

        # 2) Garante ordenação contígua (1..N) das etapas preservando integralmente todos os dados
        etapas = list(EtapaRotaItem.objects.filter(rota_id=rota.id).order_by("ordem", "id"))
        if etapas and [e.ordem for e in etapas] != list(range(1, len(etapas) + 1)):
            for idx, et in enumerate(etapas, start=1):
                et.ordem = 10000 + idx
            EtapaRotaItem.objects.bulk_update(etapas, ["ordem"])
            for idx, et in enumerate(etapas, start=1):
                et.ordem = idx
            EtapaRotaItem.objects.bulk_update(etapas, ["ordem"])


class Migration(migrations.Migration):

    dependencies = [
        ("organizador", "0025_rotaprocessoitem_suporte_conjunto_subconjunto_item"),
    ]

    operations = [
        migrations.RunPython(consolidar_rotas_estrutura, migrations.RunPython.noop),
    ]
