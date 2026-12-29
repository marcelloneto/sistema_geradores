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


class CompletarParametrosMaterialApiTests(TestCase):
    """Testes de contrato, acesso, validação parcial e concorrência da API rápida de materiais."""

    def setUp(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.urls import reverse
        from cadastros.models import Fornecedor
        from materiais.models import (
            Condutor,
            Fita,
            Isolacao,
            PrecoFornecedorMaterial,
            ResinaVerniz,
            Termorretratil,
        )

        self.Decimal = Decimal
        self.reverse = reverse
        User = get_user_model()
        self.marcelo_super = User.objects.create_superuser(
            username="marcelo.neto",
            email="marcelo@example.com",
            password="123",
        )
        self.outro_super = User.objects.create_superuser(
            username="outro.admin",
            email="outro@example.com",
            password="123",
        )
        self.usuario_com_perm = User.objects.create_user(
            username="editor.materiais",
            password="123",
        )
        perms = Permission.objects.filter(
            codename__in=["change_material", "change_isolacao", "change_fita", "change_condutor"]
        )
        self.usuario_com_perm.user_permissions.add(*perms)
        self.usuario_leitura = User.objects.create_user(
            username="consulta.calc",
            password="123",
        )

        self.fornecedor = Fornecedor.objects.create(nome="Fornecedor Teste API")
        self.isolacao = Isolacao.objects.create(
            codigo_material="ISO-API-01",
            nome="Isolação Incompleta",
            categoria=Isolacao.Categoria.FITA_MICA,
            finalidades=["principal"],
            espessura_mm=Decimal("0.180"),
            largura_mm=None,
            comprimento_rolo_m=None,
            descricao="Descrição original preservada",
            ativo=False,
        )
        self.cotacao = PrecoFornecedorMaterial.objects.create(
            material=self.isolacao,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("125.50"),
            referencia_fornecedor="REF-API-01",
        )
        self.fita = Fita.objects.create(
            codigo_material="FITA-API-01",
            nome="Fita Incompleta",
            finalidades=["condutiva"],
            espessura_mm=None,
            largura_mm=None,
            comprimento_rolo_m=None,
        )
        self.termo = Termorretratil.objects.create(
            codigo_material="TERMO-API-01",
            nome="Termo Incompleto",
            diametro_fornecido_mm=Decimal("12.00"),
            comprimento_rolo_m=None,
        )
        self.cond_ret = Condutor.objects.create(
            codigo_material="COND-RET-01",
            nome="Condutor Retangular",
            forma=Condutor.Forma.RETANGULAR,
            largura_mm=None,
            altura_mm=None,
            largura_isolacao_mm=None,
            altura_isolacao_mm=None,
        )
        self.cond_quad = Condutor.objects.create(
            codigo_material="COND-QUAD-01",
            nome="Condutor Quadrado",
            forma=Condutor.Forma.QUADRADO,
            lado_mm=None,
            lado_isolacao_mm=None,
        )
        self.cond_red = Condutor.objects.create(
            codigo_material="COND-RED-01",
            nome="Condutor Redondo",
            forma=Condutor.Forma.REDONDO,
            diametro_mm=None,
            diametro_isolacao_mm=None,
        )
        self.resina = ResinaVerniz.objects.create(
            codigo_material="RES-API-01",
            nome="Resina Não Suportada",
        )

    def _url(self, pk: int) -> str:
        return self.reverse("materiais:api_completar_parametros", kwargs={"pk": pk})

    def test_acesso_exclusivo_marcelo_neto_superuser_e_metodos_http(self):
        from django.contrib.auth import get_user_model
        from materiais.services.parametros_tecnicos_service import (
            usuario_pode_completar_parametros,
        )

        url = self._url(self.isolacao.pk)

        # Anônimo -> 401
        resp_anon = self.client.get(url, {"campos": ["largura_mm"]})
        self.assertEqual(resp_anon.status_code, 401)
        resp_anon_post = self.client.post(
            url,
            data={"valores": {"largura_mm": "25"}, "valores_esperados": {"largura_mm": None}},
            content_type="application/json",
        )
        self.assertEqual(resp_anon_post.status_code, 401)

        # Outros usuários autenticados -> 403 em GET e POST
        for usuario in (self.outro_super, self.usuario_com_perm, self.usuario_leitura):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                r_get = self.client.get(url, {"campos": ["largura_mm"]})
                self.assertEqual(r_get.status_code, 403)
                r_post = self.client.post(
                    url,
                    data={
                        "valores": {"largura_mm": "25"},
                        "valores_esperados": {"largura_mm": None},
                    },
                    content_type="application/json",
                )
                self.assertEqual(r_post.status_code, 403)

        # marcelo.neto sem is_superuser -> 403
        self.marcelo_super.is_superuser = False
        self.marcelo_super.save(update_fields=["is_superuser"])
        self.client.force_login(self.marcelo_super)
        self.assertEqual(self.client.get(url, {"campos": ["largura_mm"]}).status_code, 403)
        self.assertEqual(
            self.client.post(
                url,
                data={"valores": {"largura_mm": "25"}, "valores_esperados": {"largura_mm": None}},
                content_type="application/json",
            ).status_code,
            403,
        )

        # marcelo.neto inativo com is_superuser=True -> bloqueado pela política
        User = get_user_model()
        inativo = User(username="marcelo.neto", is_superuser=True, is_active=False)
        self.assertFalse(usuario_pode_completar_parametros(inativo))

        # Restaura superuser -> 200 em GET, 405 em PUT/DELETE, 404 em material inexistente
        self.marcelo_super.is_superuser = True
        self.marcelo_super.save(update_fields=["is_superuser"])
        self.client.force_login(self.marcelo_super)

        r_ok = self.client.get(url, {"campos": ["largura_mm", "comprimento_rolo_m"]})
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(self.client.put(url).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.get(self._url(999999), {"campos": ["largura_mm"]}).status_code, 404)

    def test_csrf_obrigatorio_no_post(self):
        from django.test import Client

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.marcelo_super)
        url = self._url(self.isolacao.pk)
        payload = {
            "valores": {"largura_mm": "914,0"},
            "valores_esperados": {"largura_mm": None},
        }

        # Sem token CSRF -> 403
        r_sem_csrf = csrf_client.post(url, data=payload, content_type="application/json")
        self.assertEqual(r_sem_csrf.status_code, 403)
        self.isolacao.refresh_from_db()
        self.assertIsNone(self.isolacao.largura_mm)

        # Obtém cookie CSRF na página de Cálculos e envia no cabeçalho X-CSRFToken -> 200
        r_home = csrf_client.get(self.reverse("calculos:home"))
        self.assertEqual(r_home.status_code, 200)
        token = csrf_client.cookies["csrftoken"].value
        r_com_csrf = csrf_client.post(
            url,
            data=payload,
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(r_com_csrf.status_code, 200)
        self.isolacao.refresh_from_db()
        self.assertEqual(self.isolacao.largura_mm, self.Decimal("914.00"))

    def test_condutor_tres_formas_rejeita_campos_incompativeis_e_comerciais(self):
        self.client.force_login(self.marcelo_super)

        # Retangular: aceita largura/altura, rejeita lado/diametro/densidade/ativo
        r_ret = self.client.get(
            self._url(self.cond_ret.pk),
            {"campos": ["largura_mm", "altura_mm", "largura_isolacao_mm", "altura_isolacao_mm"]},
        )
        self.assertEqual(r_ret.status_code, 200)
        self.assertEqual(len(r_ret.json()["campos"]), 4)
        for campo_invalido in ("lado_mm", "diametro_mm", "densidade_kg_m3", "ativo", "nome"):
            r_inv = self.client.post(
                self._url(self.cond_ret.pk),
                data={
                    "valores": {campo_invalido: "10"},
                    "valores_esperados": {campo_invalido: None},
                },
                content_type="application/json",
            )
            self.assertEqual(r_inv.status_code, 400)

        # Quadrado: aceita lado_mm e lado_isolacao_mm, rejeita largura_mm
        r_quad = self.client.post(
            self._url(self.cond_quad.pk),
            data={
                "valores": {"lado_mm": "4,250", "lado_isolacao_mm": "4.650"},
                "valores_esperados": {"lado_mm": None, "lado_isolacao_mm": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_quad.status_code, 200)
        self.cond_quad.refresh_from_db()
        self.assertEqual(self.cond_quad.lado_mm, self.Decimal("4.250"))
        self.assertEqual(self.cond_quad.lado_isolacao_mm, self.Decimal("4.650"))
        self.assertEqual(
            self.client.get(self._url(self.cond_quad.pk), {"campos": ["largura_mm"]}).status_code,
            400,
        )

        # Redondo: aceita diametro_mm e diametro_isolacao_mm, rejeita lado_mm
        r_red = self.client.post(
            self._url(self.cond_red.pk),
            data={
                "valores": {"diametro_mm": "2,5", "diametro_isolacao_mm": "2,8"},
                "valores_esperados": {"diametro_mm": None, "diametro_isolacao_mm": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_red.status_code, 200)
        self.cond_red.refresh_from_db()
        self.assertEqual(self.cond_red.diametro_mm, self.Decimal("2.500"))
        self.assertEqual(self.cond_red.diametro_isolacao_mm, self.Decimal("2.800"))
        self.assertEqual(
            self.client.get(self._url(self.cond_red.pk), {"campos": ["lado_mm"]}).status_code,
            400,
        )

    def test_atualizacao_parcial_preserva_demais_campos_inativo_e_cotacoes(self):
        self.client.force_login(self.marcelo_super)

        # Isolação inativa pode ser completada e mantém ativo=False, finalidades, descrição e cotação
        r_iso = self.client.post(
            self._url(self.isolacao.pk),
            data={
                "valores": {"largura_mm": "914,5", "comprimento_rolo_m": "30"},
                "valores_esperados": {"largura_mm": None, "comprimento_rolo_m": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_iso.status_code, 200)
        self.assertTrue(r_iso.json()["salvo"])
        self.isolacao.refresh_from_db()
        self.cotacao.refresh_from_db()
        self.assertEqual(self.isolacao.largura_mm, self.Decimal("914.50"))
        self.assertEqual(self.isolacao.comprimento_rolo_m, self.Decimal("30.00"))
        self.assertEqual(self.isolacao.espessura_mm, self.Decimal("0.180"))
        self.assertFalse(self.isolacao.ativo)
        self.assertEqual(self.isolacao.finalidades, ["principal"])
        self.assertEqual(self.isolacao.descricao, "Descrição original preservada")
        self.assertEqual(self.cotacao.preco_unitario, self.Decimal("125.50"))

        # Fita e Termorretrátil
        r_fita = self.client.post(
            self._url(self.fita.pk),
            data={
                "valores": {"largura_mm": "25,4", "espessura_mm": "0,155", "comprimento_rolo_m": "50"},
                "valores_esperados": {"largura_mm": None, "espessura_mm": None, "comprimento_rolo_m": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_fita.status_code, 200)
        self.fita.refresh_from_db()
        self.assertEqual(self.fita.largura_mm, self.Decimal("25.40"))
        self.assertEqual(self.fita.espessura_mm, self.Decimal("0.155"))
        self.assertEqual(self.fita.comprimento_rolo_m, self.Decimal("50.00"))

        r_termo = self.client.post(
            self._url(self.termo.pk),
            data={
                "valores": {"comprimento_rolo_m": "25,5"},
                "valores_esperados": {"comprimento_rolo_m": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_termo.status_code, 200)
        self.termo.refresh_from_db()
        self.assertEqual(self.termo.comprimento_rolo_m, self.Decimal("25.50"))

        # Material não suportado -> 400
        self.assertEqual(
            self.client.get(self._url(self.resina.pk), {"campos": ["largura_mm"]}).status_code,
            400,
        )

    def test_validacao_estrita_e_conflito_otimista_409_nao_gravam_nada(self):
        self.client.force_login(self.marcelo_super)
        url = self._url(self.fita.pk)

        for valor_invalido in ("", "0", "-5", "abc", "1.000,50", "12,345", True, None):
            with self.subTest(valor_invalido=valor_invalido):
                resp = self.client.post(
                    url,
                    data={
                        "valores": {"largura_mm": valor_invalido, "comprimento_rolo_m": "30"},
                        "valores_esperados": {"largura_mm": None, "comprimento_rolo_m": None},
                    },
                    content_type="application/json",
                )
                self.assertEqual(resp.status_code, 400)
                self.assertIn("largura_mm", resp.json().get("erros_campos", {}))
                self.fita.refresh_from_db()
                self.assertIsNone(self.fita.largura_mm)
                self.assertIsNone(self.fita.comprimento_rolo_m)

        # Chaves divergentes entre valores e valores_esperados -> 400
        r_div = self.client.post(
            url,
            data={"valores": {"largura_mm": "25"}, "valores_esperados": {"comprimento_rolo_m": None}},
            content_type="application/json",
        )
        self.assertEqual(r_div.status_code, 400)

        # Concorrência: outra gravação preenche largura_mm após o GET -> POST retorna 409 sem gravar nada
        r_get = self.client.get(url, {"campos": ["largura_mm", "comprimento_rolo_m"]})
        self.assertEqual(r_get.status_code, 200)
        self.fita.largura_mm = self.Decimal("20.00")
        self.fita.save(update_fields=["largura_mm"])

        r_conf_post = self.client.post(
            url,
            data={
                "valores": {"largura_mm": "25", "comprimento_rolo_m": "50"},
                "valores_esperados": {"largura_mm": None, "comprimento_rolo_m": None},
            },
            content_type="application/json",
        )
        self.assertEqual(r_conf_post.status_code, 409)
        self.assertEqual(r_conf_post.json()["valores_atuais"]["largura_mm"], "20.00")
        self.fita.refresh_from_db()
        self.assertEqual(self.fita.largura_mm, self.Decimal("20.00"))
        self.assertIsNone(self.fita.comprimento_rolo_m)

        # GET posterior no campo já positivo -> 409 com valores_atuais
        r_conf_get = self.client.get(url, {"campos": ["largura_mm"]})
        self.assertEqual(r_conf_get.status_code, 409)
        self.assertEqual(r_conf_get.json()["valores_atuais"]["largura_mm"], "20.00")

        # Mesmo enviando valores_esperados="20.00", valor positivo não pode ser sobrescrito pelo atalho
        r_pos_block = self.client.post(
            url,
            data={
                "valores": {"largura_mm": "30"},
                "valores_esperados": {"largura_mm": "20.00"},
            },
            content_type="application/json",
        )
        self.assertEqual(r_pos_block.status_code, 409)
        self.fita.refresh_from_db()
        self.assertEqual(self.fita.largura_mm, self.Decimal("20.00"))


class SelecaoMaterialServiceApiTests(TestCase):
    def setUp(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from django.urls import reverse
        from materiais.models import (
            FamiliaMaterial,
            Fita,
            Isolacao,
            ResinaVerniz,
        )

        self.Decimal = Decimal
        self.url = reverse("materiais:api_selecao")
        User = get_user_model()
        self.user = User.objects.create_user(username="sel_mat_user", password="123")

        self.familia_mica = FamiliaMaterial.objects.create(
            nome="Fita de Mica 1230G",
            identificador="MICA-1230G",
            fabricante="Von Roll",
        )
        self.iso_1230g = Isolacao.objects.create(
            codigo_material="SEL-409",
            nome="FITA DE MICA 1230G 0,12MM X 25MM X 50M",
            categoria=Isolacao.Categoria.FITA_MICA,
            espessura_mm=Decimal("0.120"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("50.00"),
            familia=self.familia_mica,
            ativo=True,
        )
        self.iso_1230g_larga = Isolacao.objects.create(
            codigo_material="SEL-409B",
            nome="FITA DE MICA 1230G 0,18MM X 30MM X 50M",
            categoria=Isolacao.Categoria.FITA_MICA,
            espessura_mm=Decimal("0.180"),
            largura_mm=Decimal("30.00"),
            comprimento_rolo_m=Decimal("50.00"),
            familia=self.familia_mica,
            ativo=True,
        )
        self.iso_1230m = Isolacao.objects.create(
            codigo_material="SEL-410",
            nome="FITA DE MICA 1230M 0,12MM X 25MM X 50M",
            categoria=Isolacao.Categoria.FITA_MICA,
            espessura_mm=Decimal("0.120"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("50.00"),
            ativo=True,
        )
        self.iso_nomex = Isolacao.objects.create(
            codigo_material="SEL-1096",
            nome="NOMEX 410 - 0,30 MM X 914 MM",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            espessura_mm=Decimal("0.300"),
            largura_mm=Decimal("914.00"),
            adesivado=False,
            ativo=True,
        )
        self.iso_adesivada = Isolacao.objects.create(
            codigo_material="SEL-ARM-AD",
            nome="TEFLON 0,13 MM X 1000 MM COM ADESIVO",
            categoria=Isolacao.Categoria.TECIDO_MANTA,
            espessura_mm=Decimal("0.130"),
            largura_mm=Decimal("1000.00"),
            adesivado=True,
            ativo=True,
        )
        self.iso_inativa = Isolacao.objects.create(
            codigo_material="SEL-INAT",
            nome="FITA DE MICA 1230G INATIVA",
            categoria=Isolacao.Categoria.FITA_MICA,
            espessura_mm=Decimal("0.120"),
            largura_mm=Decimal("25.00"),
            ativo=False,
        )
        self.fita_cond = Fita.objects.create(
            codigo_material="SEL-FITA-1",
            nome="Fita Condutiva 25mm",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            largura_mm=Decimal("25.00"),
            espessura_mm=Decimal("0.150"),
            ativo=True,
        )
        self.verniz_cond = ResinaVerniz.objects.create(
            codigo_material="SEL-VERN-1",
            nome="Verniz Condutivo",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.VERNIZ,
            ativo=True,
        )

    def test_anonimo_retorna_401_e_filtros_invalidos_retornam_400(self):
        self.assertEqual(self.client.get(self.url, {"contexto": "isolacao"}).status_code, 401)
        self.client.force_login(self.user)

        r_ctx = self.client.get(self.url, {"contexto": "contexto_invalido"})
        self.assertEqual(r_ctx.status_code, 400)
        self.assertIn("contexto", r_ctx.json()["erros_campos"])

        r_med = self.client.get(
            self.url,
            {"contexto": "isolacao", "espessura_mm": "abc", "largura_mm": "25", "largura_mm_op": "eq"},
        )
        self.assertEqual(r_med.status_code, 400)
        erros = r_med.json()["erros_campos"]
        self.assertIn("espessura_mm", erros)
        self.assertIn("largura_mm", erros)

    def test_busca_normalizada_distingue_codigos_e_filtra_por_categoria_e_tipo_concreto(self):
        self.client.force_login(self.user)

        # Termos parciais em qualquer ordem, vírgula/ponto e x/× equivalentes; 1230G != 1230M
        r1 = self.client.get(
            self.url,
            {"contexto": "isolacao", "q": "25mm × 0.12 mica 1230g"},
        )
        self.assertEqual(r1.status_code, 200)
        ids_r1 = [item["id"] for item in r1.json()["itens"]]
        self.assertEqual(ids_r1, [self.iso_1230g.id])
        self.assertNotIn(self.iso_1230m.id, ids_r1)
        self.assertNotIn(self.iso_inativa.id, ids_r1)

        # Filtro por categoria física (primeiro filtro do modal)
        r_cat = self.client.get(
            self.url,
            {"contexto": "isolacao", "categoria": "isolacao:papel_filme"},
        )
        self.assertEqual(r_cat.status_code, 200)
        self.assertEqual([i["id"] for i in r_cat.json()["itens"]], [self.iso_nomex.id])

        # Contexto fita NUNCA retorna ResinaVerniz/verniz
        r_fita = self.client.get(self.url, {"contexto": "fita", "q": "condutivo"})
        self.assertEqual(r_fita.status_code, 200)
        ids_fita = [i["id"] for i in r_fita.json()["itens"]]
        self.assertNotIn(self.verniz_cond.id, ids_fita)

        # Contexto isolacao_sem_adesivo exclui adesivado=True
        r_sem_ad = self.client.get(self.url, {"contexto": "isolacao_sem_adesivo"})
        self.assertEqual(r_sem_ad.status_code, 200)
        ids_sem_ad = {i["id"] for i in r_sem_ad.json()["itens"]}
        self.assertIn(self.iso_nomex.id, ids_sem_ad)
        self.assertNotIn(self.iso_adesivada.id, ids_sem_ad)

    def test_filtros_medida_igual_min_max_sugestoes_vs_outras_opcoes_e_paginacao(self):
        self.client.force_login(self.user)

        # Igual (default): 0,120 == 0,12 com precisão Decimal exata; modo padrão retorna apenas sugestões
        r_eq = self.client.get(
            self.url,
            {
                "contexto": "isolacao",
                "espessura_mm": "0,12",
                "espessura_mm_op": "igual",
                "largura_mm": "25",
                "largura_mm_op": "igual",
            },
        )
        self.assertEqual(r_eq.status_code, 200)
        d_eq = r_eq.json()
        self.assertEqual(d_eq["modo"], "sugestoes")
        self.assertEqual({i["id"] for i in d_eq["itens"]}, {self.iso_1230g.id, self.iso_1230m.id})
        self.assertGreater(d_eq["total_outras_opcoes"], 0)

        # Com modo=outras, outras opções chegam separadas com motivo da divergência e page_size respeita teto 50
        r_outras = self.client.get(
            self.url,
            {
                "contexto": "isolacao",
                "espessura_mm": "0,12",
                "largura_mm": "25",
                "modo": "outras",
                "page_size": "999",
            },
        )
        self.assertEqual(r_outras.status_code, 200)
        d_outras = r_outras.json()
        self.assertEqual(d_outras["modo"], "outras")
        self.assertEqual(d_outras["page_size"], 50)
        self.assertTrue(len(d_outras["itens"]) > 0)
        item_larga = next(i for i in d_outras["itens"] if i["id"] == self.iso_1230g_larga.id)
        self.assertTrue(len(item_larga["divergencias"]) >= 1)

        # Min / Max
        r_min = self.client.get(
            self.url,
            {"contexto": "isolacao", "espessura_mm": "0,18", "espessura_mm_op": "min"},
        )
        self.assertEqual(r_min.status_code, 200)
        self.assertEqual(
            {i["id"] for i in r_min.json()["itens"]},
            {self.iso_1230g_larga.id, self.iso_nomex.id},
        )

        # Inativo atual preservado separadamente em valor_atual (sem entrar na lista de novas escolhas)
        r_atual = self.client.get(
            self.url,
            {"contexto": "isolacao", "atual_id": str(self.iso_inativa.id)},
        )
        self.assertEqual(r_atual.status_code, 200)
        d_atual = r_atual.json()
        self.assertNotIn(self.iso_inativa.id, [i["id"] for i in d_atual["itens"]])
        self.assertIsNotNone(d_atual["valor_atual"])
        self.assertEqual(d_atual["valor_atual"]["id"], self.iso_inativa.id)
        self.assertFalse(d_atual["valor_atual"]["ativo"])

    def test_familia_material_agrupamento_protect_e_componente_mistura_form(self):
        from django.db.models import ProtectedError
        from materiais.forms import ComponenteMisturaForm, IsolacaoForm
        from materiais.models import ComponenteMistura, ResinaVerniz

        self.client.force_login(self.user)

        # API expõe familias_disponiveis, tem_sem_modelo e filtra por familia_id e sem_modelo
        r_fam = self.client.get(
            self.url,
            {"contexto": "isolacao", "familia_id": str(self.familia_mica.id)},
        )
        self.assertEqual(r_fam.status_code, 200)
        d_fam = r_fam.json()
        self.assertEqual(
            {i["id"] for i in d_fam["itens"]},
            {self.iso_1230g.id, self.iso_1230g_larga.id},
        )
        self.assertTrue(any(f["id"] == self.familia_mica.id for f in d_fam["familias_disponiveis"]))
        self.assertTrue(d_fam["tem_sem_modelo"])

        r_sem = self.client.get(
            self.url,
            {"contexto": "isolacao", "familia_id": "sem_modelo"},
        )
        self.assertEqual(r_sem.status_code, 200)
        ids_sem = {i["id"] for i in r_sem.json()["itens"]}
        self.assertIn(self.iso_1230m.id, ids_sem)
        self.assertNotIn(self.iso_1230g.id, ids_sem)

        # PROTECT impede excluir FamiliaMaterial com materiais vinculados
        with self.assertRaises(ProtectedError):
            self.familia_mica.delete()

        # IsolacaoForm expõe campo opcional familia para vincular/desvincular explicitamente
        form_iso = IsolacaoForm(instance=self.iso_1230g)
        self.assertIn("familia", form_iso.fields)
        self.assertFalse(form_iso.fields["familia"].required)

        # ComponenteMisturaForm lista ativos e preserva componente inativo já vinculado
        comp_ativo = ResinaVerniz.objects.create(
            codigo_material="SEL-COMP-A", nome="Componente Ativo", ativo=True
        )
        comp_inativo = ResinaVerniz.objects.create(
            codigo_material="SEL-COMP-I", nome="Componente Inativo", ativo=False
        )
        form_comp_novo = ComponenteMisturaForm()
        ids_novo = set(form_comp_novo.fields["componente"].queryset.values_list("id", flat=True))
        self.assertIn(comp_ativo.id, ids_novo)
        self.assertNotIn(comp_inativo.id, ids_novo)
        self.assertEqual(
            form_comp_novo.fields["componente"].widget.attrs.get("data-seletor-material-select"),
            "resina_componente",
        )

        mistura = ResinaVerniz.objects.create(
            codigo_material="SEL-MIST-1",
            nome="Mistura Epoxi",
            sistema_componentes=ResinaVerniz.SistemaComponentes.BICOMPONENTE,
            ativo=True,
        )
        item_mistura = ComponenteMistura.objects.create(
            sistema=mistura, componente=comp_inativo, proporcao=self.Decimal("100.00")
        )
        form_comp_edit = ComponenteMisturaForm(instance=item_mistura)
        ids_edit = set(form_comp_edit.fields["componente"].queryset.values_list("id", flat=True))
        self.assertIn(comp_inativo.id, ids_edit)


class ClassificacaoFitasIsolantesTests(TestCase):
    """Testa classificação técnica de fitas isolantes, seleção e comando controlado."""

    def setUp(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from materiais.models import Fita, Isolacao, TipoFitaIsolante

        self.TipoFitaIsolante = TipoFitaIsolante
        User = get_user_model()
        self.user = User.objects.create_user(username="cls_fita_user", password="123")
        self.client.force_login(self.user)

        self.iso_prepreg = Isolacao.objects.create(
            codigo_material="CLS-PRE-01",
            nome="Fita Prepreg Teste",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("30"),
            ativo=True,
        )
        self.iso_mica_seca = Isolacao.objects.create(
            codigo_material="CLS-MS-01",
            nome="Fita Mica Seca Teste",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("50"),
            ativo=True,
        )
        self.iso_nao_class = Isolacao.objects.create(
            codigo_material="CLS-NC-01",
            nome="Fita Sem Classificação",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante="",
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("25"),
            ativo=True,
        )
        self.fita_prepreg = Fita.objects.create(
            codigo_material="CLS-FITA-01",
            nome="Fita Modelo Concreto Prepreg",
            categoria=Fita.Categoria.FITA_MICA,
            finalidades=[Fita.Finalidade.PREPREG],
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            ativo=True,
        )
        self.fita_sem_class = Fita.objects.create(
            codigo_material="CLS-FITA-02",
            nome="Fita Modelo Concreto Sem Classificação",
            categoria=Fita.Categoria.FITA_MICA,
            finalidades=[Fita.Finalidade.PREPREG],
            tipo_fita_isolante="",
            ativo=True,
        )

    def test_campo_em_isolacao_e_fita_forms_e_resumo_exibicao(self):
        from materiais.forms import FitaForm, IsolacaoForm
        from materiais.services.resumo_service import (
            gerar_resumo_tecnico,
            obter_campos_tecnicos_exibicao,
        )

        # Formulários expõem tipo_fita_isolante opcional em Isolacao e Fita
        form_iso = IsolacaoForm(instance=self.iso_nao_class)
        form_fita = FitaForm(instance=self.fita_sem_class)
        self.assertIn("tipo_fita_isolante", form_iso.fields)
        self.assertFalse(form_iso.fields["tipo_fita_isolante"].required)
        self.assertIn("tipo_fita_isolante", form_fita.fields)
        self.assertFalse(form_fita.fields["tipo_fita_isolante"].required)

        # Resumo técnico e exibição distinguem Prepreg, Fita de mica seca e Não classificada
        self.assertIn("Prepreg", gerar_resumo_tecnico(self.iso_prepreg))
        self.assertIn("Fita de mica seca", gerar_resumo_tecnico(self.iso_mica_seca))
        self.assertIn("Não classificada", gerar_resumo_tecnico(self.iso_nao_class))
        self.assertIn("Prepreg", gerar_resumo_tecnico(self.fita_prepreg))

        campos_nc = {c["label"]: c["valor"] for c in obter_campos_tecnicos_exibicao(self.iso_nao_class)}
        self.assertEqual(campos_nc.get("Tipo de fita isolante"), "Não classificada")

    def test_api_selecao_e_validacao_filtram_por_tipo_fita_isolante(self):
        from django.urls import reverse
        from materiais.services.selecao_service import validar_material_para_contexto

        url = reverse("materiais:api_selecao")
        r_pre = self.client.get(url, {"contexto": "isolacao", "tipo_fita_isolante": "prepreg"})
        self.assertEqual(r_pre.status_code, 200)
        ids_pre = {item["id"] for item in r_pre.json()["itens"]}
        self.assertIn(self.iso_prepreg.id, ids_pre)
        self.assertNotIn(self.iso_mica_seca.id, ids_pre)
        self.assertNotIn(self.iso_nao_class.id, ids_pre)

        r_ms = self.client.get(url, {"contexto": "isolacao", "tipo_fita_isolante": "mica_seca"})
        self.assertEqual(r_ms.status_code, 200)
        ids_ms = {item["id"] for item in r_ms.json()["itens"]}
        self.assertIn(self.iso_mica_seca.id, ids_ms)
        self.assertNotIn(self.iso_prepreg.id, ids_ms)
        self.assertNotIn(self.iso_nao_class.id, ids_ms)

        r_fita = self.client.get(url, {"contexto": "fita", "tipo_fita_isolante": "prepreg"})
        self.assertEqual(r_fita.status_code, 200)
        ids_fita = {item["id"] for item in r_fita.json()["itens"]}
        self.assertIn(self.fita_prepreg.id, ids_fita)
        self.assertNotIn(self.fita_sem_class.id, ids_fita)

        # Validação rejeita incompatível e não classificada quando filtro é exigido
        _, erro_ok = validar_material_para_contexto(
            self.iso_prepreg.id, "isolacao", tipo_fita_isolante="prepreg"
        )
        self.assertIsNone(erro_ok)

        _, erro_incomp = validar_material_para_contexto(
            self.iso_mica_seca.id, "isolacao", tipo_fita_isolante="prepreg"
        )
        self.assertIsNotNone(erro_incomp)

        _, erro_nc = validar_material_para_contexto(
            self.iso_nao_class.id, "isolacao", tipo_fita_isolante="prepreg"
        )
        self.assertIsNotNone(erro_nc)

    def test_comando_classificar_fitas_isolantes_preview_aplicar_e_idempotencia(self):
        from io import StringIO
        from django.core.management import call_command
        from materiais.models import Isolacao, TipoFitaIsolante

        # Cria 4 confirmados (um com divergência de nome, um já classificado manualmente) + 1 pendente
        rec_412 = Isolacao.objects.create(codigo_material="412", nome="DMI 1265 G", ativo=True)
        rec_iso_kr = Isolacao.objects.create(
            codigo_material="ISO-KR-004", nome="DMI 1265 M", ativo=True
        )
        rec_2816_div = Isolacao.objects.create(
            codigo_material="2816", nome="Nome Divergente", ativo=True
        )
        rec_vr_manual = Isolacao.objects.create(
            codigo_material="ISO-VR-003",
            nome="Sisatherm 253.03-16",
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
            ativo=True,
        )
        rec_pendente = Isolacao.objects.create(
            codigo_material="409", nome="FITA DE MICA 1230G", ativo=True
        )

        # 1. Modo padrão = somente leitura (preview) -> 0 gravações
        out_prev = StringIO()
        call_command("classificar_fitas_isolantes", stdout=out_prev)
        rec_412.refresh_from_db()
        rec_iso_kr.refresh_from_db()
        self.assertEqual(rec_412.tipo_fita_isolante, "")
        self.assertEqual(rec_iso_kr.tipo_fita_isolante, "")
        texto_prev = out_prev.getvalue()
        self.assertIn("PRÉVIA SOMENTE LEITURA", texto_prev)
        self.assertIn("412", texto_prev)
        self.assertIn("409", texto_prev)

        # 2. Modo --aplicar -> grava apenas os aptos (412 e ISO-KR-004), preserva manual e divergente e pendente
        out_apply = StringIO()
        call_command("classificar_fitas_isolantes", "--aplicar", stdout=out_apply)
        rec_412.refresh_from_db()
        rec_iso_kr.refresh_from_db()
        rec_2816_div.refresh_from_db()
        rec_vr_manual.refresh_from_db()
        rec_pendente.refresh_from_db()

        self.assertEqual(rec_412.tipo_fita_isolante, TipoFitaIsolante.PREPREG)
        self.assertEqual(rec_iso_kr.tipo_fita_isolante, TipoFitaIsolante.PREPREG)
        self.assertEqual(rec_2816_div.tipo_fita_isolante, "")
        self.assertEqual(rec_vr_manual.tipo_fita_isolante, TipoFitaIsolante.MICA_SECA)
        self.assertEqual(rec_pendente.tipo_fita_isolante, "")
        self.assertIn("resultado=classificado", out_apply.getvalue())

        # 3. Segunda execução com --aplicar -> idempotente (0 gravações)
        out_idemp = StringIO()
        call_command("classificar_fitas_isolantes", "--aplicar", stdout=out_idemp)
        self.assertIn("Total gravado nesta execução: 0 registro(s).", out_idemp.getvalue())


class AptidaoTecnicaMaterialTests(TestCase):
    """Testa aptidão técnica, escopo estrito de tipo_fita_isolante, misturas e comando de revisão."""

    def setUp(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from cadastros.models import Fornecedor, UnidadeMedida
        from materiais.models import (
            AptidaoTecnicaMaterial,
            Fita,
            Isolacao,
            PrecoFornecedorMaterial,
            ResinaVerniz,
            TipoFitaIsolante,
        )

        self.Decimal = Decimal
        self.Aptidao = AptidaoTecnicaMaterial
        self.TipoFitaIsolante = TipoFitaIsolante
        User = get_user_model()
        self.user = User.objects.create_user(username="apt_user", password="123")
        self.client.force_login(self.user)

        self.fornecedor = Fornecedor.objects.create(nome="Forn Apt")
        self.un_kg, _ = UnidadeMedida.objects.get_or_create(simbolo="kg", defaults={"nome": "Quilo"})
        self.un_l, _ = UnidadeMedida.objects.get_or_create(simbolo="L", defaults={"nome": "Litro"})

        self.iso_prepreg = Isolacao.objects.create(
            codigo_material="APT-PRE-01",
            nome="Mica Prepreg 0,20",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            ativo=True,
        )
        self.iso_mica_seca = Isolacao.objects.create(
            codigo_material="APT-MS-01",
            nome="Mica Seca 0,18",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            ativo=True,
        )
        self.fita_condutiva = Fita.objects.create(
            codigo_material="APT-FC-01",
            nome="Fita Condutiva Teste",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            ativo=True,
        )
        self.fita_semi = Fita.objects.create(
            codigo_material="APT-FS-01",
            nome="Fita Semicondutiva Teste",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            finalidades=[Fita.Finalidade.SEMICONDUTIVA],
            ativo=True,
        )
        self.resina_vpi = ResinaVerniz.objects.create(
            codigo_material="APT-RES-VPI",
            nome="Resina VPI Teste",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
            sistema_componentes=ResinaVerniz.SistemaComponentes.MONOCOMPONENTE,
            ativo=True,
        )
        self.resina_manual = ResinaVerniz.objects.create(
            codigo_material="APT-RES-MAN",
            nome="Resina Manual Teste",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
            sistema_componentes=ResinaVerniz.SistemaComponentes.BICOMPONENTE,
            ativo=True,
        )
        self.tinta_anticorona = ResinaVerniz.objects.create(
            codigo_material="APT-TINTA-AC",
            nome="Tinta Condutiva 8003",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.TINTA,
            finalidades=[ResinaVerniz.Finalidade.CONDUTIVO],
            ativo=True,
        )
        self.verniz_anticorona = ResinaVerniz.objects.create(
            codigo_material="APT-VERN-AC",
            nome="Verniz Condutivo 8004",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.VERNIZ,
            finalidades=[ResinaVerniz.Finalidade.CONDUTIVO],
            ativo=True,
        )
        self.parte_sistema = ResinaVerniz.objects.create(
            codigo_material="APT-PARTE-01",
            nome="Endurecedor Parte Sistema",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.ENDURECEDOR_CATALISADOR,
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
            ativo=True,
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.tinta_anticorona,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("120.00"),
            unidade_preco=self.un_kg,
            preferencial=True,
            ativo=True,
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.verniz_anticorona,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("150.00"),
            unidade_preco=self.un_l,
            preferencial=True,
            ativo=True,
        )

    def test_escopo_estrito_tipo_fita_isolante_rejeita_fora_isolacao_principal_e_ignora_legado(self):
        from django.core.exceptions import ValidationError
        from materiais.models import Fita, Isolacao, TipoFitaIsolante, rotulo_tipo_fita_isolante
        from materiais.services.selecao_service import (
            consultar_materiais_selecao,
            validar_material_para_contexto,
        )

        # Fita condutiva, semicondutiva, acabamento, amarração, sacrifício, antiaderente e autofusão rejeitam tipo_fita_isolante
        for cat in (
            Fita.Categoria.FITA_CONDUTIVA,
            Fita.Categoria.FITA_CONTRATIL,
            Fita.Categoria.FITA_TEFLON,
            Fita.Categoria.CADARCO,
            Fita.Categoria.FITA_ISOLANTE,
        ):
            f = Fita(nome=f"Teste {cat}", categoria=cat, tipo_fita_isolante=TipoFitaIsolante.PREPREG)
            with self.assertRaises(ValidationError):
                f.clean()

        iso_anti = Isolacao(
            nome="Armalon",
            categoria=Isolacao.Categoria.PELICULA_ANTIADERENTE,
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
        )
        with self.assertRaises(ValidationError):
            iso_anti.clean()

        f_auto = Fita(
            nome="Fita Autofusão",
            categoria=Fita.Categoria.FITA_MICA,
            substrato=Fita.SubstratoFita.AUTOFUSAO,
            finalidades=[Fita.Finalidade.PREPREG],
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
        )
        with self.assertRaises(ValidationError):
            f_auto.clean()

        # Simula valor legado salvo diretamente no banco em fita semicondutiva
        Fita.objects.filter(pk=self.fita_semi.pk).update(tipo_fita_isolante=TipoFitaIsolante.PREPREG)
        self.fita_semi.refresh_from_db()
        self.assertEqual(rotulo_tipo_fita_isolante(self.fita_semi), "Não aplicável")

        # Em seleção fora de isolação principal, tipo_fita_isolante é ignorado
        resp_semi = consultar_materiais_selecao(
            contexto="fita",
            aplicacao="controle_campo_semicondutivo",
            tipo_fita_isolante="prepreg",
        )
        ids_semi = {it["id"] for it in resp_semi["itens"]}
        self.assertIn(self.fita_semi.id, ids_semi)
        self.assertIn(self.fita_condutiva.id, ids_semi)
        item_semi = next(it for it in resp_semi["itens"] if it["id"] == self.fita_semi.id)
        self.assertEqual(item_semi["tipo_fita_isolante"], "")

        # Em validação de isolação principal (prepreg), valor legado na fita semicondutiva NÃO conta como prepreg!
        _, erro_leg = validar_material_para_contexto(
            self.fita_semi.id,
            "fita",
            tipo_fita_isolante="prepreg",
            aplicacao="isolacao_reta",
        )
        self.assertIsNotNone(erro_leg)

    def test_aptidao_vpi_vs_manual_separada_anticorona_e_rollback_filtro_estrito(self):
        from django.core.exceptions import ValidationError
        from django.test import override_settings
        from materiais.services.aptidoes_tecnicas import verificar_parametros_consumo_revestimento
        from materiais.services.selecao_service import (
            consultar_materiais_selecao,
            validar_material_para_contexto,
        )

        # Resin Rich + impregnacao_principal APTO é bloqueado no clean()
        apt_rr = self.Aptidao(
            material=self.resina_vpi,
            aplicacao=self.Aptidao.Aplicacao.IMPREGNACAO_PRINCIPAL,
            processo=self.Aptidao.ProcessoAplicacao.RESIN_RICH,
            decisao=self.Aptidao.Decisao.APTO,
        )
        with self.assertRaises(ValidationError):
            apt_rr.clean()

        # Aprova VPI apenas para resina_vpi; aprova geral (não deve liberar VPI/manual!) para resina_manual
        self.Aptidao.objects.create(
            material=self.resina_vpi,
            aplicacao=self.Aptidao.Aplicacao.IMPREGNACAO_PRINCIPAL,
            processo=self.Aptidao.ProcessoAplicacao.VPI,
            decisao=self.Aptidao.Decisao.APTO,
            evidencia="BT VPI",
        )
        self.Aptidao.objects.create(
            material=self.resina_manual,
            aplicacao=self.Aptidao.Aplicacao.IMPREGNACAO_PRINCIPAL,
            processo=self.Aptidao.ProcessoAplicacao.GERAL,
            decisao=self.Aptidao.Decisao.APTO,
        )
        self.Aptidao.objects.create(
            material=self.tinta_anticorona,
            aplicacao=self.Aptidao.Aplicacao.ANTICORONA_CONDUTIVA,
            processo=self.Aptidao.ProcessoAplicacao.GERAL,
            decisao=self.Aptidao.Decisao.APTO,
        )

        # Padrão: filtro estrito DESLIGADO (modo transição), mas exclui tintas/anti-corona/parte_sistema de impregnacao_principal
        resp_trans = consultar_materiais_selecao(
            contexto="resina_verniz",
            aplicacao="impregnacao_principal",
            processo="vpi",
        )
        self.assertFalse(resp_trans["politica_contexto"]["filtro_estrito_ativo"])
        ids_trans = {it["id"] for it in resp_trans["itens"]}
        self.assertIn(self.resina_vpi.id, ids_trans)
        self.assertIn(self.resina_manual.id, ids_trans)
        self.assertNotIn(self.tinta_anticorona.id, ids_trans)
        self.assertNotIn(self.verniz_anticorona.id, ids_trans)
        self.assertNotIn(self.parte_sistema.id, ids_trans)

        # Ativando filtro estrito em impregnacao_principal e anticorona:
        with override_settings(
            MATERIAIS_FILTRO_APTIDAO_ATIVO={
                "impregnacao_principal": True,
                "anticorona_condutiva": True,
                "controle_campo_semicondutivo": True,
            }
        ):
            # VPI lista somente resina_vpi
            resp_vpi = consultar_materiais_selecao(
                contexto="resina_verniz",
                aplicacao="impregnacao_principal",
                processo="vpi",
            )
            self.assertEqual([it["id"] for it in resp_vpi["itens"]], [self.resina_vpi.id])

            # Manual NÃO herda VPI nem GERAL -> lista vazia com motivo explícito!
            resp_man = consultar_materiais_selecao(
                contexto="resina_verniz",
                aplicacao="impregnacao_principal",
                processo="manual",
            )
            self.assertEqual(resp_man["itens"], [])
            self.assertTrue(resp_man["politica_contexto"]["sem_candidatos_aprovados"])
            self.assertIn("Nenhum material aprovado", resp_man["politica_contexto"]["motivo_contexto"])

            # Aprovação em anticorona_condutiva aceita Tinta e NÃO libera controle_campo_semicondutivo nem impregnacao_principal
            resp_ac = consultar_materiais_selecao(
                contexto="resina_verniz",
                aplicacao="anticorona_condutiva",
            )
            self.assertEqual([it["id"] for it in resp_ac["itens"]], [self.tinta_anticorona.id])
            resp_semi = consultar_materiais_selecao(
                contexto="resina_verniz",
                aplicacao="controle_campo_semicondutivo",
            )
            self.assertEqual(resp_semi["itens"], [])
            _, err_man = validar_material_para_contexto(
                self.resina_vpi.id, "resina_verniz", aplicacao="impregnacao_principal", processo="manual"
            )
            self.assertIsNotNone(err_man)

        # Rollback (saindo do override_settings): modo transição restaurado, aptidões preservadas no banco
        self.assertEqual(self.Aptidao.objects.count(), 3)
        resp_pos = consultar_materiais_selecao(
            contexto="resina_verniz",
            aplicacao="impregnacao_principal",
            processo="manual",
        )
        self.assertFalse(resp_pos["politica_contexto"]["filtro_estrito_ativo"])
        self.assertIn(self.resina_manual.id, {it["id"] for it in resp_pos["itens"]})

        # Parâmetros de consumo/conversão de revestimento anti-corona
        self.assertTrue(verificar_parametros_consumo_revestimento(self.tinta_anticorona)["valido_para_compra"])
        chk_l_sem_dens = verificar_parametros_consumo_revestimento(self.verniz_anticorona)
        self.assertFalse(chk_l_sem_dens["valido_para_compra"])
        self.assertIn("densidade", chk_l_sem_dens["motivo"].lower())

    def test_integridade_misturas_autorreferencia_ciclo_e_volume_com_e_sem_densidade(self):
        from decimal import Decimal
        from django.core.exceptions import ValidationError
        from calculos.calculos.quimicos import explodir_componentes_quimico_detalhado
        from materiais.models import ComponenteMistura, ResinaVerniz

        sis = ResinaVerniz.objects.create(
            codigo_material="MIST-SIS",
            nome="Sistema Mistura Teste",
            sistema_componentes=ResinaVerniz.SistemaComponentes.BICOMPONENTE,
            ativo=True,
        )
        comp_a = ResinaVerniz.objects.create(
            codigo_material="MIST-A",
            nome="Base A",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
            densidade_kg_m3=Decimal("1200"),
            ativo=True,
        )
        comp_b = ResinaVerniz.objects.create(
            codigo_material="MIST-B",
            nome="Endurecedor B",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
            densidade_kg_m3=None,
            ativo=True,
        )

        # 1. Autorreferência bloqueada no clean()
        auto_link = ComponenteMistura(sistema=sis, componente=sis, proporcao=Decimal("100"))
        with self.assertRaises(ValidationError):
            auto_link.clean()

        # 2. Autorreferência legada no banco bloqueia explosão sem gerar componentes fictícios
        ComponenteMistura.objects.bulk_create([
            ComponenteMistura(sistema=sis, componente=sis, proporcao=Decimal("100"), tipo_proporcao="peso")
        ])
        det_auto = explodir_componentes_quimico_detalhado(sis, Decimal("10"), Decimal("11"))
        self.assertTrue(det_auto["componentes_pendentes"])
        self.assertTrue(det_auto["erro_integridade"])
        self.assertEqual(det_auto["componentes"], [])
        ComponenteMistura.objects.filter(sistema=sis).delete()

        # 3. Ciclo indireto A -> B -> A bloqueado no clean()
        ComponenteMistura.objects.create(sistema=sis, componente=comp_a, proporcao=Decimal("100"))
        ciclo = ComponenteMistura(sistema=comp_a, componente=sis, proporcao=Decimal("100"))
        with self.assertRaises(ValidationError):
            ciclo.clean()
        ComponenteMistura.objects.filter(sistema=sis).delete()

        # 4. Proporção em volume SEM densidade em um componente -> componentes_pendentes=True, componentes=[]
        ComponenteMistura.objects.create(
            sistema=sis, componente=comp_a, papel="base_a", proporcao=Decimal("2"), tipo_proporcao="volume"
        )
        ComponenteMistura.objects.create(
            sistema=sis, componente=comp_b, papel="endurecedor_b", proporcao=Decimal("1"), tipo_proporcao="volume"
        )
        det_vol_pend = explodir_componentes_quimico_detalhado(sis, Decimal("10"), Decimal("11"))
        self.assertTrue(det_vol_pend["componentes_pendentes"])
        self.assertTrue(det_vol_pend["pendente_densidade"])
        self.assertEqual(det_vol_pend["componentes"], [])

        # 5. Proporção em volume COM densidade confirmada em ambos -> converte volume -> massa corretamente!
        # Vol 2:1 com densidades 1200 e 600 -> massa relativa 2400 : 600 = 80% : 20%
        comp_b.densidade_kg_m3 = Decimal("600")
        comp_b.save(update_fields=["densidade_kg_m3"])
        det_vol_ok = explodir_componentes_quimico_detalhado(sis, Decimal("10"), Decimal("11"))
        self.assertFalse(det_vol_ok["componentes_pendentes"])
        self.assertEqual(len(det_vol_ok["componentes"]), 2)
        self.assertEqual(det_vol_ok["componentes"][0]["kg_total"], Decimal("8"))
        self.assertEqual(det_vol_ok["componentes"][1]["kg_total"], Decimal("2"))

    def test_comando_revisar_catalogo_cabecalho_preview_concorrencia_aplicar_e_idempotencia(self):
        from decimal import Decimal
        from io import StringIO
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from openpyxl import Workbook
        from materiais.models import ComponenteMistura, Fita, Isolacao, ResinaVerniz, TipoFitaIsolante
        from materiais.services.revisao_catalogo_service import (
            ABA_FITAS,
            ABA_MISTURAS,
            ABA_RESINAS,
            COLUNAS_OBRIGATORIAS_FITAS,
            COLUNAS_OBRIGATORIAS_MISTURAS,
            COLUNAS_OBRIGATORIAS_RESINAS,
        )

        # Prepara registros de banco
        iso_ok = Isolacao.objects.create(
            codigo_material="REV-OK-1",
            nome="DMI 1265 G",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante="",
            espessura_mm=None,
            largura_mm=Decimal("25"),
            ativo=True,
        )
        iso_div = Isolacao.objects.create(
            codigo_material="REV-DIV-1",
            nome="Mica Divergente",
            categoria=Isolacao.Categoria.FITA_MICA,
            espessura_mm=Decimal("0.15"),
            ativo=True,
        )
        iso_conc = Isolacao.objects.create(
            codigo_material="REV-CONC-1",
            nome="Mica Editada Concorrente",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            ativo=True,
        )
        iso_lacuna = Isolacao.objects.create(
            codigo_material="REV-LAC-1",
            nome="Micanite Placa",
            categoria=Isolacao.Categoria.PLACA_LAMINADO,
            ativo=True,
        )
        res_vpi_ok = ResinaVerniz.objects.create(
            codigo_material="REV-VPI-1",
            nome="Resina VPI Planilha",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
            ativo=True,
        )
        ComponenteMistura.objects.bulk_create([
            ComponenteMistura(sistema=res_vpi_ok, componente=res_vpi_ok, proporcao=Decimal("100"))
        ])

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1) Planilha com cabeçalho irregular falha sem tocar o banco
            arq_ruim = Path(tmpdir) / "ruim.xlsx"
            wb_ruim = Workbook()
            ws_r = wb_ruim.active
            ws_r.title = ABA_FITAS
            ws_r.append(["Coluna Errada"])
            wb_ruim.save(arq_ruim)
            with self.assertRaises(CommandError):
                call_command("revisar_catalogo_materiais", "--arquivo", str(arq_ruim))

            # 2) Planilha válida com múltiplos cenários
            arq_ok = Path(tmpdir) / "revisao.xlsx"
            wb = Workbook()
            ws_f = wb.active
            ws_f.title = ABA_FITAS
            for _ in range(3):
                ws_f.append([])
            ws_f.append(list(COLUNAS_OBRIGATORIAS_FITAS))

            def _row_fita(**vals):
                return [vals.get(col, "") for col in COLUNAS_OBRIGATORIAS_FITAS]

            ws_f.append(_row_fita(
                **{
                    "ID": iso_ok.id, "Código": "REV-OK-1", "Material": "DMI 1265 G",
                    "Modelo no sistema": "Isolacao", "Situação": "Ativo",
                    "Categoria cadastrada": "Fita de Mica", "Categoria sugerida": "Fita de Mica",
                    "Família sugerida": "DMI 1265", "Fabricante sugerido": "Von Roll",
                    "Classe da fita cadastrada": "Não classificada", "Classe da fita revisada": "Prepreg",
                    "Espessura cadastrada (mm)": "", "Espessura ficha (mm)": "0.18",
                    "Finalidades / Aplicações confirmadas": "Isolação principal",
                    "Status revisão": "Confirmado", "Referência da ficha / revisão": "BT DMI 1265",
                }
            ))
            ws_f.append(_row_fita(
                **{
                    "ID": iso_div.id, "Código": "REV-DIV-1", "Material": "Mica Divergente",
                    "Modelo no sistema": "Isolacao", "Situação": "Ativo",
                    "Espessura cadastrada (mm)": "0.15", "Espessura ficha (mm)": "0.20",
                    "Status revisão": "Confirmado",
                }
            ))
            ws_f.append(_row_fita(
                **{
                    "ID": iso_conc.id, "Código": "REV-CONC-1", "Material": "Mica Editada Concorrente",
                    "Modelo no sistema": "Isolacao", "Situação": "Ativo",
                    "Categoria cadastrada": "Placa / Laminado Rígido (TVE G11, HGW, Matex, Delpormat)", "Categoria sugerida": "Fita de Mica",
                }
            ))
            ws_f.append(_row_fita(
                **{
                    "ID": iso_lacuna.id, "Código": "REV-LAC-1", "Material": "Micanite Placa",
                    "Modelo no sistema": "Isolacao", "Situação": "Ativo",
                    "Categoria cadastrada": "Outro Isolante", "Categoria sugerida": "Placa / Folha de Mica (Micanite)",
                }
            ))
            ws_f.append(_row_fita(
                **{
                    "ID": 999999, "Código": "INEX", "Material": "Inexistente",
                    "Modelo no sistema": "Isolacao",
                }
            ))

            ws_res = wb.create_sheet(ABA_RESINAS)
            for _ in range(3):
                ws_res.append([])
            ws_res.append(list(COLUNAS_OBRIGATORIAS_RESINAS))
            ws_res.append([
                {
                    "ID": res_vpi_ok.id, "Código": "REV-VPI-1", "Material": "Resina VPI Planilha",
                    "Situação": "Ativo", "Categoria cadastrada": "Resina Epóxi / Poliéster",
                    "Categoria revisada": "Resina Epóxi / Poliéster",
                    "Apto para VPI": "Sim", "Apto para impregnação manual": "Não",
                    "Status revisão": "Confirmado", "Referência da ficha / revisão": "BT VPI",
                }.get(col, "")
                for col in COLUNAS_OBRIGATORIAS_RESINAS
            ])

            ws_m = wb.create_sheet(ABA_MISTURAS)
            for _ in range(3):
                ws_m.append([])
            ws_m.append(list(COLUNAS_OBRIGATORIAS_MISTURAS))
            ws_m.append([
                {
                    "Código sistema": "REV-VPI-1", "Sistema / produto": "Resina VPI Planilha",
                    "ID sistema": res_vpi_ok.id, "Código componente": "REV-VPI-1",
                    "Componente": "Resina VPI Planilha", "ID componente": res_vpi_ok.id,
                    "Proporção / instrução revisada": "Remover autorreferência",
                }.get(col, "")
                for col in COLUNAS_OBRIGATORIAS_MISTURAS
            ])
            wb.save(arq_ok)

            # Prévia padrão (0 gravações)
            out_prev = StringIO()
            call_command("revisar_catalogo_materiais", "--arquivo", str(arq_ok), stdout=out_prev)
            txt_prev = out_prev.getvalue()
            self.assertIn("PRÉVIA SOMENTE LEITURA (0 escritas)", txt_prev)
            self.assertIn("Lacunas de taxonomia (sem coerção): 1", txt_prev)
            self.assertIn("Edições concorrentes detectadas: 1", txt_prev)
            self.assertIn("Divergências banco × ficha", txt_prev)
            self.assertIn("Erros de vínculo (ID/modelo): 1", txt_prev)
            iso_ok.refresh_from_db()
            self.assertEqual(iso_ok.tipo_fita_isolante, "")
            self.assertIsNone(iso_ok.espessura_mm)

            # Aplicar sem --aprovados-ids: grava iso_ok (família, espessura, prepreg, aptidão) e res_vpi_ok (aptidão),
            # mas NÃO sobrescreve divergência iso_div, NÃO coage iso_lacuna, NÃO sobrescreve iso_conc e NÃO remove autorref
            out_app = StringIO()
            call_command("revisar_catalogo_materiais", "--arquivo", str(arq_ok), "--aplicar", stdout=out_app)
            iso_ok.refresh_from_db()
            iso_div.refresh_from_db()
            iso_conc.refresh_from_db()
            iso_lacuna.refresh_from_db()
            self.assertEqual(iso_ok.tipo_fita_isolante, TipoFitaIsolante.PREPREG)
            self.assertEqual(iso_ok.espessura_mm, Decimal("0.18"))
            self.assertIsNotNone(iso_ok.familia_id)
            self.assertEqual(iso_div.espessura_mm, Decimal("0.15"))
            self.assertEqual(iso_conc.categoria, Isolacao.Categoria.PAPEL_FILME)
            self.assertEqual(iso_lacuna.categoria, Isolacao.Categoria.PLACA_LAMINADO)
            self.assertTrue(ComponenteMistura.objects.filter(sistema=res_vpi_ok, componente=res_vpi_ok).exists())
            self.assertTrue(
                self.Aptidao.objects.filter(
                    material=res_vpi_ok,
                    aplicacao=self.Aptidao.Aplicacao.IMPREGNACAO_PRINCIPAL,
                    processo=self.Aptidao.ProcessoAplicacao.VPI,
                    decisao=self.Aptidao.Decisao.APTO,
                ).exists()
            )

            # Reexecução idempotente: 0 alterações aplicadas
            out_idemp = StringIO()
            call_command("revisar_catalogo_materiais", "--arquivo", str(arq_ok), "--aplicar", stdout=out_idemp)
            self.assertIn("Alterações aplicadas: 0", out_idemp.getvalue())

            # Aprovação explícita por --aprovados-ids libera divergência de ficha e remoção de autorreferência
            out_aprov = StringIO()
            call_command(
                "revisar_catalogo_materiais",
                "--arquivo", str(arq_ok),
                "--aplicar",
                "--aprovados-ids", f"{iso_div.id},{res_vpi_ok.id}",
                stdout=out_aprov,
            )
            iso_div.refresh_from_db()
            self.assertEqual(iso_div.espessura_mm, Decimal("0.20"))
            self.assertFalse(ComponenteMistura.objects.filter(sistema=res_vpi_ok, componente=res_vpi_ok).exists())


class InstanciaEspecificaPerformanceTests(TestCase):
    """Garante que `Material.instancia_especifica` não dispare queries N+1 em subclasses concretas."""

    def setUp(self):
        from materiais.models import Condutor, Fita, Isolacao, Material, ResinaVerniz

        self._Material = Material
        self._Isolacao = Isolacao
        self._Fita = Fita
        self._ResinaVerniz = ResinaVerniz
        self._Condutor = Condutor

        self.iso = Isolacao.objects.create(
            codigo_material="PERF-ISO-1",
            nome="Isolação Perf",
            categoria=Isolacao.Categoria.FITA_MICA,
        )
        self.fita = Fita.objects.create(
            codigo_material="PERF-FITA-1",
            nome="Fita Perf",
        )
        self.resina = ResinaVerniz.objects.create(
            codigo_material="PERF-RES-1",
            nome="Resina Perf",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
        )
        self.condutor = Condutor.objects.create(
            codigo_material="PERF-COND-1",
            nome="Condutor Perf",
            forma=Condutor.Forma.RETANGULAR,
        )

    def test_subclasses_concretas_retornam_self_sem_queries_extras(self):
        iso = self._Isolacao.objects.get(pk=self.iso.pk)
        fita = self._Fita.objects.get(pk=self.fita.pk)
        resina = self._ResinaVerniz.objects.get(pk=self.resina.pk)
        condutor = self._Condutor.objects.get(pk=self.condutor.pk)

        with self.assertNumQueries(0):
            self.assertIs(iso.instancia_especifica, iso)
            self.assertIs(fita.instancia_especifica, fita)
            self.assertIs(resina.instancia_especifica, resina)
            self.assertIs(condutor.instancia_especifica, condutor)

    def test_material_base_continua_resolvendo_subclasse_concreta(self):
        from materiais.services.catalogo_service import RELACOES_SELECT_RELATED

        mat_sem_select = self._Material.objects.get(pk=self.iso.pk)
        self.assertIsInstance(mat_sem_select.instancia_especifica, self._Isolacao)
        self.assertEqual(mat_sem_select.instancia_especifica.pk, self.iso.pk)

        mat_com_select = self._Material.objects.select_related(*RELACOES_SELECT_RELATED).get(pk=self.resina.pk)
        with self.assertNumQueries(0):
            inst = mat_com_select.instancia_especifica
        self.assertIsInstance(inst, self._ResinaVerniz)
        self.assertEqual(inst.pk, self.resina.pk)
