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

    def test_opcoes_finalidades_isolacao_e_fita_incluem_transposicao_colunas_e_cadarco(self):
        from materiais.forms import FitaForm, IsolacaoForm
        from materiais.models import OpcaoTecnicaMaterial
        from materiais.services.config_service import invalidar_cache_configuracoes
        from materiais.services.finalidades_service import (
            FINALIDADES_FITA_CONHECIDAS,
            FINALIDADES_ISOLACAO_CONHECIDAS,
        )

        # 1) Com a migração aplicada, todas as finalidades conhecidas aparecem nos forms
        iso_choices = dict(IsolacaoForm().fields["finalidades"].widget.choices)
        self.assertTrue(FINALIDADES_ISOLACAO_CONHECIDAS <= set(iso_choices.keys()))
        self.assertIn("Transposição", iso_choices["condutores"])
        self.assertIn("Colunas", iso_choices["entre_colunas"])

        fita_choices = dict(FitaForm().fields["finalidades"].widget.choices)
        self.assertTrue(FINALIDADES_FITA_CONHECIDAS <= set(fita_choices.keys()))

        # 2) Mesmo se uma opção canônica ainda não existir na tabela OpcaoTecnicaMaterial, ela continua disponível
        OpcaoTecnicaMaterial.objects.filter(grupo="finalidade_isolacao", codigo="condutores").delete()
        invalidar_cache_configuracoes()
        iso_choices_sem_db = dict(Isolacao.obter_opcoes_finalidades())
        self.assertIn("condutores", iso_choices_sem_db)

        # 3) Se o admin desativar explicitamente uma opção cadastrada, ela permanece oculta
        OpcaoTecnicaMaterial.objects.create(
            grupo="finalidade_isolacao",
            codigo="condutores",
            nome="Isolação da Transposição (Roebel)",
            ordem=25,
            ativo=False,
        )
        invalidar_cache_configuracoes()
        iso_choices_desativada = dict(Isolacao.obter_opcoes_finalidades())
        self.assertNotIn("condutores", iso_choices_desativada)

        # Reativa e valida full_clean com finalidade "condutores" e "entre_espiras"
        OpcaoTecnicaMaterial.objects.filter(grupo="finalidade_isolacao", codigo="condutores").update(ativo=True)
        invalidar_cache_configuracoes()
        iso = Isolacao(
            codigo_material="SRV-TR-01",
            nome="Nomex Transposição",
            tipo_material=Isolacao.TIPO_FIXO,
            finalidades=["condutores", "entre_espiras"],
        )
        iso.full_clean()
        self.assertEqual(iso.aplicacao, "condutores")
        self.assertTrue(material_compativel_com_campo(iso, "isolacao_condutores"))

    def test_filtro_isolacao_condutores_diferencia_roebel_e_multiespiras_por_posicao(self):
        iso_transp = Isolacao(
            codigo_material="SRV-POS-TR", nome="Nomex Transposição", finalidades=["condutores"]
        )
        iso_espiras = Isolacao(
            codigo_material="SRV-POS-ESP", nome="Fita Espiras", finalidades=["entre_espiras"]
        )

        # Sem posição (genérico): aceita ambos
        self.assertTrue(material_compativel_com_campo(iso_transp, "isolacao_condutores"))
        self.assertTrue(material_compativel_com_campo(iso_espiras, "isolacao_condutores"))

        # Roebel (topo/fundo): aceita somente "condutores"
        self.assertTrue(material_compativel_com_campo(iso_transp, "isolacao_condutores", posicao="topo"))
        self.assertFalse(material_compativel_com_campo(iso_espiras, "isolacao_condutores", posicao="topo"))
        self.assertFalse(material_compativel_com_campo(iso_espiras, "isolacao_condutores", posicao="fundo"))

        # Multiespiras (unica): aceita somente "entre_espiras"
        self.assertTrue(material_compativel_com_campo(iso_espiras, "isolacao_condutores", posicao="unica"))
        self.assertFalse(material_compativel_com_campo(iso_transp, "isolacao_condutores", posicao="unica"))


class IsolacaoMetrosPorKgTests(TestCase):
    """Valida regras de `metros_por_kg` exclusivo para categoria `papel_filme`."""

    def test_papel_filme_aceita_metros_por_kg_e_exibe_no_resumo(self):
        from decimal import Decimal
        from django.core.exceptions import ValidationError
        from materiais.services.resumo_service import (
            gerar_resumo_tecnico,
            obter_campos_tecnicos_exibicao,
        )

        papel = Isolacao.objects.create(
            codigo_material="ISO-MKG-1",
            nome="Nomex Papel 12,5 m/kg",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["condutores"],
            metros_por_kg=Decimal("12.5000"),
        )
        papel.full_clean()
        self.assertEqual(papel.metros_por_kg, Decimal("12.5000"))
        resumo = gerar_resumo_tecnico(papel)
        self.assertIn("12,5 m/kg", resumo)
        campos = {c["label"]: c["valor"] for c in obter_campos_tecnicos_exibicao(papel)}
        self.assertIn("Metros por kg (m/kg)", campos)

        # Valor <= 0 deve falhar validação em papel_filme
        papel.metros_por_kg = Decimal("0")
        with self.assertRaises(ValidationError):
            papel.full_clean()

    def test_outras_categorias_limpam_e_ocultam_metros_por_kg(self):
        from decimal import Decimal
        from materiais.services.resumo_service import (
            gerar_resumo_tecnico,
            obter_campos_tecnicos_exibicao,
        )

        fita_mica = Isolacao.objects.create(
            codigo_material="ISO-MKG-2",
            nome="Fita Mica Sem MetrosKg",
            categoria=Isolacao.Categoria.FITA_MICA,
            finalidades=["principal"],
            metros_por_kg=Decimal("15"),
        )
        fita_mica.refresh_from_db()
        self.assertIsNone(fita_mica.metros_por_kg)
        self.assertNotIn("m/kg", gerar_resumo_tecnico(fita_mica))
        campos = {c["label"] for c in obter_campos_tecnicos_exibicao(fita_mica)}
        self.assertNotIn("Metros por kg (m/kg)", campos)
