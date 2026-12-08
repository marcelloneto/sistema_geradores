# Migração de dados: converte prazos de processos e etapas terceirizadas para dias úteis

import math

from django.db import migrations


def _converter_minutos_para_dias(minutos):
    if not minutos or minutos <= 480:
        return 1
    return max(1, math.ceil(minutos / 480))


def migrar_prazos_terceiros(apps, schema_editor):
    ProcessoFabricacao = apps.get_model("organizador", "ProcessoFabricacao")
    EtapaModeloRota = apps.get_model("organizador", "EtapaModeloRota")
    EtapaRotaItem = apps.get_model("organizador", "EtapaRotaItem")

    # 1) Catálogo inicial terceirizado: 5 dias úteis padrão para Alívio de Tensões e Tratamento Superficial
    ProcessoFabricacao.objects.filter(
        codigo__in=("alivio_tensoes", "tratamento_superficial")
    ).update(
        tempo_padrao_min=None,
        prazo_padrao_dias=5,
        base_tempo_padrao="lote",
    )

    for proc in ProcessoFabricacao.objects.filter(execucao_padrao="terceiros", prazo_padrao_dias__isnull=True):
        proc.prazo_padrao_dias = _converter_minutos_para_dias(proc.tempo_padrao_min)
        proc.tempo_padrao_min = None
        proc.base_tempo_padrao = "lote"
        proc.save(update_fields=["prazo_padrao_dias", "tempo_padrao_min", "base_tempo_padrao"])

    # 2) Etapas de modelos reutilizáveis marcadas como terceiros
    for etapa in EtapaModeloRota.objects.filter(tipo_execucao="terceiros", prazo_estimado_dias__isnull=True):
        etapa.prazo_estimado_dias = _converter_minutos_para_dias(etapa.tempo_estimado_min)
        etapa.tempo_estimado_min = None
        etapa.base_tempo = "lote"
        etapa.save(update_fields=["prazo_estimado_dias", "tempo_estimado_min", "base_tempo"])

    # 3) Etapas de rotas de itens marcadas como terceiros
    for etapa in EtapaRotaItem.objects.filter(tipo_execucao="terceiros", prazo_estimado_dias__isnull=True):
        etapa.prazo_estimado_dias = _converter_minutos_para_dias(etapa.tempo_estimado_min)
        etapa.tempo_estimado_min = None
        etapa.base_tempo = "lote"
        etapa.save(update_fields=["prazo_estimado_dias", "tempo_estimado_min", "base_tempo"])


class Migration(migrations.Migration):

    dependencies = [
        ("organizador", "0027_prazo_dias_uteis_terceiros"),
    ]

    operations = [
        migrations.RunPython(migrar_prazos_terceiros, migrations.RunPython.noop),
    ]
