import importlib
from decimal import Decimal

from django.apps import apps
from django.db import connection
from django.test import TestCase

from cadastros.models import DadosEstator, Maquina, MateriaisBobinagemRoebel
from cadastros.services.bobinagem_sync import (
    CAMPOS_MATERIAIS_DIRETOS,
    CAMPOS_PARAMETROS_DECIMAIS,
    sincronizar_materiais_por_tipo_bobina,
)
from materiais.models import (
    Condutor,
    Fita,
    Isolacao,
    Material,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)

migration_0063 = importlib.import_module(
    "cadastros.migrations.0063_completar_transferencia_materiais_bobinagem"
)


class SincronizacaoMateriaisBobinagemTests(TestCase):
    def setUp(self):
        self.cond1 = Condutor.objects.create(
            nome="Condutor 1", codigo_material="COND-T1", tipo_material="condutor", ativo=True
        )
        self.cond2 = Condutor.objects.create(
            nome="Condutor 2", codigo_material="COND-T2", tipo_material="condutor", ativo=True
        )
        self.iso1 = Isolacao.objects.create(
            nome="Isolacao 1", codigo_material="ISO-T1", tipo_material="isolacao", ativo=True
        )
        self.iso2 = Isolacao.objects.create(
            nome="Isolacao 2", codigo_material="ISO-T2", tipo_material="isolacao", ativo=True
        )
        self.fita1 = Fita.objects.create(
            nome="Fita 1", codigo_material="FITA-T1", tipo_material="fita", ativo=True
        )
        self.res1 = ResinaVerniz.objects.create(
            nome="Resina 1", codigo_material="RES-T1", tipo_material="resina_verniz", ativo=True
        )
        self.mat1 = Material.objects.create(
            nome="Material Generico 1", codigo_material="MAT-T1", tipo_material="outro", ativo=True
        )
        self.sensor1 = SensorTemperatura.objects.create(
            nome="Sensor 1", codigo_material="SENS-T1", tipo_material="sensor", ativo=True
        )
        self.termo1 = Termorretratil.objects.create(
            nome="Termo 1",
            codigo_material="TERMO-T1",
            tipo_material="termorretratil",
            diametro_fornecido_mm=Decimal("10.00"),
            ativo=True,
        )
        self.solda1 = MaterialSolda.objects.create(
            nome="Solda 1", codigo_material="SOLDA-T1", tipo_material="solda", ativo=True
        )

    def _criar_maquina(self, serie: str) -> Maquina:
        return Maquina.objects.create(numero_serie=serie)

    def _todos_fks_preenchidos(self) -> dict:
        return {
            "condutor": self.cond1,
            "isolacao_panqueca": self.iso1,
            "consolidacao_condutores": self.res1,
            "massa_enchimento": self.res1,
            "isolacao_condutores": self.iso1,
            "isolacao_entre_colunas": self.iso1,
            "isolacao_principal": self.iso1,
            "fita_sacrificio": self.fita1,
            "verniz_condutivo": self.res1,
            "fita_condutiva": self.fita1,
            "verniz_semicondutivo": self.res1,
            "fita_semicondutiva": self.fita1,
            "cadarco_fibra_vidro": self.fita1,
            "fita_acabamento": self.fita1,
            "calcos_radiais": self.mat1,
            "calcos_tangenciais": self.mat1,
            "conexoes": self.mat1,
            "barramentos_ligacao": self.mat1,
            "pavio_central": self.mat1,
            "cunhagem": self.mat1,
            "sensor": self.sensor1,
            "aros_amarracao": self.mat1,
            "isolacao_antiaderente": self.iso1,
            "protecao_forma_sem_adesivo": self.iso1,
            "tinta_acabamento": self.res1,
            "lamina_solda": self.solda1,
            "resina_impregnacao": self.res1,
            "resina_acabamento": self.res1,
            "massa_condutiva": self.res1,
            "termorretratil": self.termo1,
            "material_solda": self.solda1,
        }

    def _todos_parametros_personalizados(self) -> dict:
        return {
            "sobreposicao_iso_principal": Decimal("60.00"),
            "sobreposicao_iso_panqueca": Decimal("45.00"),
            "comprimento_transposicao_mm": Decimal("42.50"),
            "sobreposicao_semicondutiva": Decimal("40.00"),
            "comprimento_semicondutiva_cabeceira_mm": Decimal("250.00"),
            "sobreposicao_fibra_vidro": Decimal("35.00"),
            "sobressalente_bobinas": Decimal("2.00"),
            "coeficiente_seguranca_bobinas": Decimal("1.15"),
        }

    def test_mudar_multiespiras_para_roebel_todos_fks_parametros_e_condutor_topo(self):
        maq = self._criar_maquina("SYNC-ALL-M2R")
        est = DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")
        dados_fk = self._todos_fks_preenchidos()
        dados_param = self._todos_parametros_personalizados()

        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="unica",
            condutor_topo=self.cond2,
            **dados_fk,
            **dados_param,
        )

        est.tipo_bobina = "barra_roebel"
        est.save()

        unica = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="unica")
        topo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="topo")
        fundo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="fundo")

        # Todos os FKs diretos copiados para topo e fundo, e preservados em unica
        self.assertEqual(set(dados_fk.keys()), set(CAMPOS_MATERIAIS_DIRETOS))
        for campo in CAMPOS_MATERIAIS_DIRETOS:
            esperado_id = dados_fk[campo].id
            self.assertEqual(getattr(unica, f"{campo}_id"), esperado_id)
            self.assertEqual(getattr(topo, f"{campo}_id"), esperado_id)
            self.assertEqual(getattr(fundo, f"{campo}_id"), esperado_id)

        # Todos os parâmetros decimais copiados para topo e fundo
        self.assertEqual(set(dados_param.keys()), set(CAMPOS_PARAMETROS_DECIMAIS))
        for param, val in dados_param.items():
            self.assertEqual(getattr(topo, param), val)
            self.assertEqual(getattr(fundo, param), val)

        # Exceção condutor_topo: preservado em topo, NUNCA copiado para fundo nem convertido em condutor
        self.assertEqual(topo.condutor_topo_id, self.cond2.id)
        self.assertIsNone(fundo.condutor_topo_id)
        self.assertEqual(topo.condutor_id, self.cond1.id)
        self.assertEqual(fundo.condutor_id, self.cond1.id)

        # Idempotência: segunda execução não altera nem cria nada
        res2 = sincronizar_materiais_por_tipo_bobina(maq, "barra_roebel")
        self.assertEqual(res2["criados"], [])
        self.assertEqual(res2["atualizados"], [])

    def test_mudar_multiespiras_para_roebel_nao_sobrescreve_destinos_personalizados(self):
        maq = self._criar_maquina("SYNC-PRESERVE-DEST")
        est = DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="unica",
            condutor=self.cond1,
            isolacao_principal=self.iso1,
            sobreposicao_iso_principal=Decimal("65.00"),
            coeficiente_seguranca_bobinas=Decimal("1.20"),
        )
        # Topo já possui condutor e sobreposicao personalizados; fundo existe vazio/default
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="topo",
            condutor=self.cond2,
            sobreposicao_iso_principal=Decimal("70.00"),
        )
        MateriaisBobinagemRoebel.objects.create(maquina=maq, posicao="fundo")

        est.tipo_bobina = "barra_roebel"
        est.save()

        topo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="topo")
        fundo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="fundo")

        self.assertEqual(topo.condutor_id, self.cond2.id)
        self.assertEqual(topo.isolacao_principal_id, self.iso1.id)
        self.assertEqual(topo.sobreposicao_iso_principal, Decimal("70.00"))
        self.assertEqual(topo.coeficiente_seguranca_bobinas, Decimal("1.20"))

        self.assertEqual(fundo.condutor_id, self.cond1.id)
        self.assertEqual(fundo.sobreposicao_iso_principal, Decimal("65.00"))
        self.assertEqual(fundo.coeficiente_seguranca_bobinas, Decimal("1.20"))

    def test_mudar_roebel_para_multiespiras_trata_conflitos_fk_e_parametros(self):
        maq = self._criar_maquina("SYNC-R2M-CONFLICT")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="barra_roebel")
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="topo",
            condutor=self.cond1,
            condutor_topo=self.cond2,
            isolacao_principal=self.iso1,
            sobreposicao_iso_principal=Decimal("60.00"),
            sobressalente_bobinas=Decimal("2.00"),
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="fundo",
            condutor=self.cond2,  # conflito FK
            isolacao_principal=self.iso1,  # igual
            sobreposicao_iso_principal=Decimal("75.00"),  # conflito parâmetro
            sobressalente_bobinas=Decimal("2.00"),  # igual
        )

        res = sincronizar_materiais_por_tipo_bobina(maq, "multiespiras")
        unica = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="unica")

        # Sem conflito -> copiado; com conflito -> mantido vazio/default
        self.assertIsNone(unica.condutor_id)
        self.assertEqual(unica.isolacao_principal_id, self.iso1.id)
        self.assertEqual(unica.sobreposicao_iso_principal, Decimal("50"))  # default preservado
        self.assertEqual(unica.sobressalente_bobinas, Decimal("2.00"))
        # condutor_topo preservado separadamente, nunca convertido em condutor
        self.assertEqual(unica.condutor_topo_id, self.cond2.id)

        campos_conflito = {c["campo"] for c in res["conflitos"]}
        self.assertEqual(campos_conflito, {"condutor", "sobreposicao_iso_principal"})

        # Origens intactas
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="topo").condutor_id,
            self.cond1.id,
        )
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="fundo").condutor_id,
            self.cond2.id,
        )

    def test_migration_0063_recuperacao_completa_e_idempotencia(self):
        # 1) Roebel com topo tendo condutor_topo + parâmetro personalizado; fundo vazio
        maq_r = self._criar_maquina("MIG63-R")
        DadosEstator.objects.bulk_create(
            [DadosEstator(maquina=maq_r, tipo_bobina="barra_roebel")]
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_r,
            posicao="topo",
            condutor=self.cond1,
            condutor_topo=self.cond2,
            sobreposicao_fibra_vidro=Decimal("45.00"),
        )
        MateriaisBobinagemRoebel.objects.create(maquina=maq_r, posicao="fundo")

        # 2) Multiespiras com conflito em parâmetro e sem conflito em FK
        maq_m = self._criar_maquina("MIG63-M")
        DadosEstator.objects.bulk_create(
            [DadosEstator(maquina=maq_m, tipo_bobina="multiespiras")]
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_m,
            posicao="topo",
            isolacao_principal=self.iso1,
            coeficiente_seguranca_bobinas=Decimal("1.10"),
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_m,
            posicao="fundo",
            isolacao_principal=self.iso1,
            coeficiente_seguranca_bobinas=Decimal("1.25"),
        )

        from types import SimpleNamespace

        schema_editor = SimpleNamespace(connection=connection)
        migration_0063.completar_transferencia_materiais(apps, schema_editor)
        # Segunda execução (idempotência)
        migration_0063.completar_transferencia_materiais(apps, schema_editor)

        fundo_r = MateriaisBobinagemRoebel.objects.get(maquina=maq_r, posicao="fundo")
        self.assertEqual(fundo_r.condutor_id, self.cond1.id)
        self.assertIsNone(fundo_r.condutor_topo_id)  # nunca copiado para fundo
        self.assertEqual(fundo_r.sobreposicao_fibra_vidro, Decimal("45.00"))

        unica_m = MateriaisBobinagemRoebel.objects.get(maquina=maq_m, posicao="unica")
        self.assertEqual(unica_m.isolacao_principal_id, self.iso1.id)
        self.assertEqual(unica_m.coeficiente_seguranca_bobinas, Decimal("1"))  # conflito não sobrescrito


class FiltroFinalidadeAdminResourceTests(TestCase):
    def setUp(self):
        self.iso_principal = Isolacao.objects.create(
            codigo_material="ADM-I1", nome="Mica Principal", finalidades=["principal"], ativo=True
        )
        self.iso_principal_inativa = Isolacao.objects.create(
            codigo_material="ADM-I2", nome="Mica Inativa", finalidades=["principal"], ativo=False
        )
        self.iso_estrutural = Isolacao.objects.create(
            codigo_material="ADM-I3", nome="Placa Estrutural", finalidades=["estrutural"], ativo=True
        )
        self.fita_condutiva = Fita.objects.create(
            codigo_material="ADM-F1", nome="Fita Condutiva", finalidades=["condutiva"], ativo=True
        )
        self.fita_semicondutiva = Fita.objects.create(
            codigo_material="ADM-F2", nome="Fita Semicondutiva", finalidades=["semicondutiva"], ativo=True
        )
        self.maq = Maquina.objects.create(numero_serie="ADM-FIN-01")

    def test_admin_formfield_filtra_por_tipo_preserva_inativo_e_usa_autocomplete(self):
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        from cadastros.admin import MateriaisBobinagemRoebelAdmin

        armalon_adesivo = Isolacao.objects.create(
            codigo_material="ADM-AD", nome="Armalon Adesivado", adesivado=True, ativo=True
        )
        armalon_sem_ad = Isolacao.objects.create(
            codigo_material="ADM-NAD", nome="Armalon Sem Adesivo", adesivado=False, ativo=True
        )

        rf = RequestFactory()
        request = rf.get("/admin/cadastros/materiaisbobinagemroebel/")
        admin_obj = MateriaisBobinagemRoebelAdmin(MateriaisBobinagemRoebel, AdminSite())

        self.assertIn("isolacao_principal", admin_obj.autocomplete_fields)
        self.assertIn("fita_condutiva", admin_obj.autocomplete_fields)

        # Novo registro: apenas ativos do tipo concreto, sem trava por finalidade
        form_novo = admin_obj.get_form(request, obj=None)()
        self.assertEqual(
            set(form_novo.fields["isolacao_principal"].queryset.values_list("id", flat=True)),
            {self.iso_principal.id, self.iso_estrutural.id, armalon_adesivo.id, armalon_sem_ad.id},
        )
        self.assertEqual(
            set(form_novo.fields["fita_condutiva"].queryset.values_list("id", flat=True)),
            {self.fita_condutiva.id, self.fita_semicondutiva.id},
        )
        # protecao_forma_sem_adesivo mantém restrição adesivado=False
        ids_sem_ad = set(
            form_novo.fields["protecao_forma_sem_adesivo"].queryset.values_list("id", flat=True)
        )
        self.assertIn(armalon_sem_ad.id, ids_sem_ad)
        self.assertNotIn(armalon_adesivo.id, ids_sem_ad)

        # Registro existente com inativo preserva opção atual
        reg_inativo = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq, posicao="topo", isolacao_principal=self.iso_principal_inativa
        )
        form_inativo = admin_obj.get_form(request, obj=reg_inativo)()
        self.assertIn(
            self.iso_principal_inativa.id,
            set(form_inativo.fields["isolacao_principal"].queryset.values_list("id", flat=True)),
        )

    def test_resource_importacao_aceita_qualquer_finalidade_e_rejeita_inativo_ou_adesivado(self):
        from django.core.exceptions import ValidationError
        from cadastros.admin import MateriaisBobinagemRoebelResource

        armalon_adesivo = Isolacao.objects.create(
            codigo_material="ADM-RES-AD", nome="Armalon Adesivado", adesivado=True, ativo=True
        )
        resource = MateriaisBobinagemRoebelResource()

        # Finalidade distinta é aceita livremente
        inst_valida = MateriaisBobinagemRoebel(
            maquina=self.maq,
            isolacao_principal=self.iso_estrutural,
            fita_condutiva=self.fita_semicondutiva,
        )
        resource.before_save_instance(inst_valida)

        # Inativo novo e adesivado em protecao_forma_sem_adesivo continuam rejeitados
        inst_invalida = MateriaisBobinagemRoebel(
            maquina=self.maq,
            isolacao_principal=self.iso_principal_inativa,
            protecao_forma_sem_adesivo=armalon_adesivo,
        )
        with self.assertRaises(ValidationError) as ctx:
            resource.before_save_instance(inst_invalida)
        self.assertIn("isolacao_principal", ctx.exception.message_dict)
        self.assertIn("protecao_forma_sem_adesivo", ctx.exception.message_dict)


class ProcessoImpregnacaoTests(TestCase):
    """Valida a política única de tensão -> processo de impregnação -> fita exigida."""

    def test_limites_exatos_de_tensao(self):
        from decimal import Decimal
        from cadastros.services.processo_impregnacao import (
            ProcessoImpregnacao,
            resolver_politica_impregnacao,
            validar_processo_para_tensao,
        )

        # 6.599 V -> abaixo de 6.600 V: VPI ou Impregnação manual (Resin Rich proibido)
        pol_6599 = resolver_politica_impregnacao(Decimal("6599"), processo_salvo="vpi")
        self.assertEqual(pol_6599["opcoes_permitidas"], ["vpi", "manual"])
        self.assertFalse(pol_6599["obrigatorio"])
        self.assertEqual(pol_6599["processo_efetivo"], "vpi")
        self.assertEqual(pol_6599["tipo_fita_exigido"], "mica_seca")
        self.assertIsNone(pol_6599["fator_compactacao"])
        self.assertEqual(pol_6599["compactacao_texto"], "Não aplicável")
        self.assertTrue(pol_6599["usa_resina_impregnacao"])

        _, err_rr_6599 = validar_processo_para_tensao(ProcessoImpregnacao.RESIN_RICH, Decimal("6599"))
        self.assertIsNotNone(err_rr_6599)

        # 6.600 V -> Resin Rich, VPI ou Impregnação manual
        pol_6600 = resolver_politica_impregnacao(Decimal("6600"), processo_salvo="resin_rich")
        self.assertEqual(pol_6600["opcoes_permitidas"], ["resin_rich", "vpi", "manual"])
        self.assertFalse(pol_6600["obrigatorio"])
        self.assertEqual(pol_6600["processo_efetivo"], "resin_rich")
        self.assertEqual(pol_6600["tipo_fita_exigido"], "prepreg")
        self.assertEqual(pol_6600["fator_compactacao"], Decimal("0.65"))
        self.assertEqual(pol_6600["compactacao_texto"], "65%")
        self.assertFalse(pol_6600["usa_resina_impregnacao"])

        pol_6600_manual = resolver_politica_impregnacao(Decimal("6600"), processo_salvo="manual")
        self.assertEqual(pol_6600_manual["tipo_fita_exigido"], "mica_seca")
        self.assertIsNone(pol_6600_manual["fator_compactacao"])

        # 6.601 V -> fora de faixa (sem arredondamento)
        pol_6601 = resolver_politica_impregnacao(Decimal("6601"), processo_salvo="resin_rich")
        self.assertEqual(pol_6601["faixa"], "fora_faixa")
        self.assertEqual(pol_6601["opcoes_permitidas"], [])
        self.assertEqual(pol_6601["processo_efetivo"], "")
        self.assertEqual(pol_6601["processo_salvo"], "resin_rich")

        # 13.800 V -> Resin Rich obrigatório e fixo
        pol_13800 = resolver_politica_impregnacao(Decimal("13800"), processo_salvo="")
        self.assertEqual(pol_13800["opcoes_permitidas"], ["resin_rich"])
        self.assertTrue(pol_13800["obrigatorio"])
        self.assertEqual(pol_13800["processo_efetivo"], "resin_rich")
        self.assertEqual(pol_13800["tipo_fita_exigido"], "prepreg")
        self.assertEqual(pol_13800["fator_compactacao"], Decimal("0.65"))

        proc_ok, err_ok = validar_processo_para_tensao("", Decimal("13800"), permitir_vazio=True)
        self.assertEqual(proc_ok, "resin_rich")
        self.assertIsNone(err_ok)

        _, err_vpi_13800 = validar_processo_para_tensao("vpi", Decimal("13800"))
        self.assertIsNotNone(err_vpi_13800)

        # 13.801 V -> fora de faixa (sem arredondamento)
        pol_13801 = resolver_politica_impregnacao(Decimal("13801"), processo_salvo="resin_rich")
        self.assertEqual(pol_13801["faixa"], "fora_faixa")
        self.assertEqual(pol_13801["opcoes_permitidas"], [])
        self.assertEqual(pol_13801["processo_efetivo"], "")

        # Tensão ausente / inválida
        pol_none = resolver_politica_impregnacao(None, processo_salvo="")
        self.assertEqual(pol_none["faixa"], "sem_tensao")
        self.assertEqual(pol_none["processo_efetivo"], "")

    def test_compatibilidade_fita_processo(self):
        from cadastros.services.processo_impregnacao import validar_compatibilidade_fita_processo
        from materiais.models import Isolacao, TipoFitaIsolante

        fita_pre = Isolacao.objects.create(
            codigo_material="IMP-PRE-1",
            nome="Prepreg 0,20",
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
        )
        fita_ms = Isolacao.objects.create(
            codigo_material="IMP-MS-1",
            nome="Mica Seca 0,20",
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
        )
        fita_nc = Isolacao.objects.create(
            codigo_material="IMP-NC-1",
            nome="Fita Sem Classificação",
            tipo_fita_isolante="",
        )

        self.assertTrue(validar_compatibilidade_fita_processo(fita_pre, "resin_rich")[0])
        self.assertFalse(validar_compatibilidade_fita_processo(fita_ms, "resin_rich")[0])
        self.assertFalse(validar_compatibilidade_fita_processo(fita_nc, "resin_rich")[0])

        self.assertTrue(validar_compatibilidade_fita_processo(fita_ms, "vpi")[0])
        self.assertTrue(validar_compatibilidade_fita_processo(fita_ms, "manual")[0])
        self.assertFalse(validar_compatibilidade_fita_processo(fita_pre, "vpi")[0])
        self.assertFalse(validar_compatibilidade_fita_processo(fita_nc, "manual")[0])

