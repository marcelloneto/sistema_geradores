# Generated manually for migrating Material commercial fields to PrecoFornecedorMaterial

from django.db import migrations


def migrar_precos_comerciais(apps, schema_editor):
    Material = apps.get_model("materiais", "Material")
    PrecoFornecedorMaterial = apps.get_model("materiais", "PrecoFornecedorMaterial")

    registros = []
    for mat in Material.objects.all().iterator():
        ref = (mat.codigo_fornecedor or "").strip()
        tem_dado_comercial = (
            mat.fornecedor_id is not None
            or mat.preco is not None
            or bool(ref)
            or mat.data_atualizacao_preco is not None
        )
        if not tem_dado_comercial:
            continue

        registros.append(
            PrecoFornecedorMaterial(
                material_id=mat.id,
                fornecedor_id=mat.fornecedor_id,
                referencia_fornecedor=ref,
                preco_unitario=mat.preco,
                unidade_preco_id=mat.unidade_preco_id,
                data_cotacao=mat.data_atualizacao_preco,
                prioridade=mat.prioridade if mat.prioridade is not None else 1,
                preferencial=True,
                observacao="",
                ativo=True,
            )
        )

    if registros:
        PrecoFornecedorMaterial.objects.bulk_create(registros, batch_size=500)


def reverter_migracao_precos(apps, schema_editor):
    Material = apps.get_model("materiais", "Material")
    PrecoFornecedorMaterial = apps.get_model("materiais", "PrecoFornecedorMaterial")

    precos_por_material = {}
    for p in PrecoFornecedorMaterial.objects.filter(ativo=True).order_by(
        "-preferencial", "prioridade", "-data_cotacao", "id"
    ):
        if p.material_id not in precos_por_material:
            precos_por_material[p.material_id] = p

    for mat_id, p in precos_por_material.items():
        Material.objects.filter(pk=mat_id).update(
            fornecedor_id=p.fornecedor_id,
            codigo_fornecedor=p.referencia_fornecedor or "",
            preco=p.preco_unitario,
            unidade_preco_id=p.unidade_preco_id,
            data_atualizacao_preco=p.data_cotacao,
            prioridade=p.prioridade if p.prioridade is not None else 1,
        )
    PrecoFornecedorMaterial.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("materiais", "0020_precofornecedormaterial"),
    ]

    operations = [
        migrations.RunPython(
            migrar_precos_comerciais,
            reverter_migracao_precos,
        ),
    ]
