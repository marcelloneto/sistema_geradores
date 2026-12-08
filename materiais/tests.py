from django.test import TestCase

from materiais.models import Fita, Isolacao
from materiais.services.finalidades_service import (
    filtrar_materiais_por_campo,
    material_compativel_com_campo,
    obter_finalidades_efetivas,
)


class FinalidadesServiceTests(TestCase):
    def test_finalidades_tem_precedencia_sobre_campo_legado(self):
        iso = Isolacao.objects.create(
            codigo_material="SRV-I1",
            nome="Mica com finalidades divergentes",
            finalidades=["ranhura"],
            aplicacao="principal",
        )
        # Mesmo forçando aplicacao='principal' no banco, finalidades=['ranhura'] prevalece
        Isolacao.objects.filter(pk=iso.pk).update(aplicacao="principal")
        iso.refresh_from_db()

        self.assertEqual(obter_finalidades_efetivas(iso), {"ranhura"})
        self.assertFalse(material_compativel_com_campo(iso, "isolacao_principal"))

        fita = Fita.objects.create(
            codigo_material="SRV-F1",
            nome="Fita com finalidades divergentes",
            finalidades=["acabamento"],
            finalidade="condutiva",
        )
        Fita.objects.filter(pk=fita.pk).update(finalidade="condutiva")
        fita.refresh_from_db()

        self.assertEqual(obter_finalidades_efetivas(fita), {"acabamento"})
        self.assertFalse(material_compativel_com_campo(fita, "fita_condutiva"))
        self.assertTrue(material_compativel_com_campo(fita, "fita_acabamento"))

    def test_campo_legado_usado_apenas_quando_finalidades_vazio(self):
        iso = Isolacao.objects.create(
            codigo_material="SRV-I2",
            nome="Mica Legada",
            finalidades=[],
            aplicacao="principal",
        )
        self.assertEqual(obter_finalidades_efetivas(iso), {"principal"})
        self.assertTrue(material_compativel_com_campo(iso, "isolacao_principal"))

        fita = Fita.objects.create(
            codigo_material="SRV-F2",
            nome="Fita Semicondutiva Legada",
            finalidades=[],
            finalidade="semicondutiva",
        )
        self.assertEqual(obter_finalidades_efetivas(fita), {"semicondutiva"})
        self.assertTrue(material_compativel_com_campo(fita, "fita_semicondutiva"))
        self.assertFalse(material_compativel_com_campo(fita, "fita_condutiva"))

    def test_categoria_substrato_nome_e_codigo_nao_tornam_material_compativel(self):
        fita_cat_cond = Fita.objects.create(
            codigo_material="COND-999",
            nome="Fita Condutiva Sem Classificacao",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            substrato=Fita.SubstratoFita.CARBONO_SEMI,
            finalidades=[],
            finalidade="",
        )
        self.assertFalse(material_compativel_com_campo(fita_cat_cond, "fita_condutiva"))
        self.assertFalse(material_compativel_com_campo(fita_cat_cond, "fita_semicondutiva"))

        fita_vidro = Fita.objects.create(
            codigo_material="CAD-999",
            nome="Cadarco Fibra de Vidro Sem Finalidade",
            categoria=Fita.Categoria.CADARCO,
            substrato=Fita.SubstratoFita.FIBRA_VIDRO,
            finalidades=[],
            finalidade="",
        )
        self.assertFalse(material_compativel_com_campo(fita_vidro, "cadarco_fibra_vidro"))

        fita_contratil = Fita.objects.create(
            codigo_material="SAC-999",
            nome="Fita Contratil Sacrificio Sem Finalidade",
            categoria=Fita.Categoria.FITA_CONTRATIL,
            finalidades=[],
            finalidade="",
        )
        self.assertFalse(material_compativel_com_campo(fita_contratil, "fita_sacrificio"))

    def test_multiplas_finalidades_aparecem_em_todas_listas_sem_duplicata(self):
        fita_dupla = Fita.objects.create(
            codigo_material="SRV-F3",
            nome="Fita Dupla Finalidade",
            finalidades=["condutiva", "semicondutiva", "condutiva"],
        )
        res_cond = filtrar_materiais_por_campo([fita_dupla, fita_dupla], "fita_condutiva")
        res_semi = filtrar_materiais_por_campo([fita_dupla], "fita_semicondutiva")
        self.assertEqual([m.id for m in res_cond], [fita_dupla.id])
        self.assertEqual([m.id for m in res_semi], [fita_dupla.id])
