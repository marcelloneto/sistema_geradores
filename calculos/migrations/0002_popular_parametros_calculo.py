# Generated manually — Carga inicial de ParametroCalculo

from decimal import Decimal
from django.db import migrations


def popular_parametros_calculo(apps, schema_editor):
    ParametroCalculo = apps.get_model("calculos", "ParametroCalculo")

    parametros = [
        ("densidade_cobre_padrao_kg_m3", "condutor", "Densidade padrão do cobre eletrolítico", Decimal("8960.0000"), "kg/m³", "Usada quando o condutor não possui densidade cadastrada."),
        ("coeficiente_seguranca_padrao", "geral", "Coeficiente de segurança padrão", Decimal("1.0000"), "fator", "Multiplicador padrão de margem quando não informado no projeto."),
        ("folga_ranhura_padrao_mm", "geral", "Folga padrão na ranhura", Decimal("0.0000"), "mm", "Folga lateral padrão considerada quando não definida na geometria."),
        ("sobreposicao_iso_principal_pct", "isolacao", "Sobreposição padrão — Isolação Principal", Decimal("50.0000"), "%", "Sobreposição percentual de enfitamento da isolação principal."),
        ("sobreposicao_fita_condutiva_pct", "isolacao", "Sobreposição padrão — Fita Condutiva", Decimal("50.0000"), "%", "Sobreposição percentual da fita condutiva anticorona."),
        ("sobreposicao_semicondutiva_roebel_pct", "roebel", "Sobreposição padrão — Semicondutiva (Roebel)", Decimal("50.0000"), "%", "Sobreposição percentual da fita semicondutiva em barras Roebel."),
        ("sobreposicao_semicondutiva_multiespira_pct", "multiespira", "Sobreposição padrão — Semicondutiva (Multiespira)", Decimal("30.0000"), "%", "Sobreposição percentual da fita semicondutiva em bobinas multiespira."),
        ("sobreposicao_fibra_vidro_pct", "isolacao", "Sobreposição padrão — Fita/Cadarço Fibra de Vidro", Decimal("30.0000"), "%", "Sobreposição percentual de acabamento em fibra de vidro."),
        ("comprimento_semicondutiva_cabeceira_mm", "isolacao", "Comprimento padrão semicondutiva na cabeceira", Decimal("200.0000"), "mm", "Comprimento aplicado por saída de ranhura na cabeceira."),
    ]
    for chave, grupo, nome, valor, unidade, desc in parametros:
        ParametroCalculo.objects.update_or_create(
            chave=chave,
            defaults={
                "grupo": grupo,
                "nome": nome,
                "valor": valor,
                "unidade": unidade,
                "descricao": desc,
                "ativo": True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ("calculos", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(popular_parametros_calculo, migrations.RunPython.noop),
    ]
