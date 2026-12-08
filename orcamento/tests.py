from decimal import Decimal

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from materiais.models import ComponenteMistura, PrecoFornecedorMaterial, ResinaVerniz

from .custos import _montar_linhas_sistema_quimico
from .calculos.calculo_rapido_condutor import calcular_condutor_externo


class CalculoRapidoCondutorTests(SimpleTestCase):
    def setUp(self):
        self.payload = {
            "densidade_g_cm3": 8.9,
            "instancias": [
                {
                    "identificacao": "Grupo A",
                    "quantidade_bobinas": 2,
                    "comprimento_condutor_m": 3,
                    "largura_mm": 10,
                    "espessura_mm": 2,
                    "condutores_por_bobina": 4,
                },
                {
                    "identificacao": "Grupo B",
                    "quantidade_bobinas": 1,
                    "comprimento_condutor_m": 5,
                    "largura_mm": 8,
                    "espessura_mm": 1.5,
                    "condutores_por_bobina": 2,
                },
            ],
        }

    def test_calcula_instancias_e_totais_consolidados(self):
        resultado = calcular_condutor_externo(
            self.payload["instancias"], self.payload["densidade_g_cm3"]
        )
        self.assertEqual(resultado["instancias"][0]["area_secao_mm2"], 20.0)
        self.assertEqual(resultado["instancias"][0]["comprimento_total_m"], 24.0)
        self.assertEqual(resultado["instancias"][0]["volume_total_cm3"], 480.0)
        self.assertEqual(resultado["instancias"][0]["massa_total_kg"], 4.272)
        self.assertEqual(resultado["totais"]["quantidade_bobinas"], 3)
        self.assertEqual(resultado["totais"]["comprimento_total_m"], 34.0)
        self.assertEqual(resultado["totais"]["volume_total_cm3"], 600.0)

    def test_api_post_calcula_e_json_invalido_retorna_400(self):
        url = reverse("orcamento:calculo_rapido_condutor")
        resposta = self.client.post(url, data=self.payload, content_type="application/json")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["totais"]["massa_total_kg"], 5.34)

        resposta_invalida = self.client.post(url, data="{", content_type="application/json")
        self.assertEqual(resposta_invalida.status_code, 400)

    def test_rejeita_medidas_nao_finitas_e_grupo_sem_campos(self):
        instancias = [dict(self.payload["instancias"][0], largura_mm="NaN")]
        with self.assertRaises(ValueError):
            calcular_condutor_externo(instancias, self.payload["densidade_g_cm3"])
        with self.assertRaises(ValueError):
            calcular_condutor_externo([{}], self.payload["densidade_g_cm3"])


class LinhasSistemaQuimicoTests(TestCase):
    def test_monta_linhas_com_componentes_e_cotacoes(self):
        sistema = ResinaVerniz.objects.create(
            nome="Sistema de teste",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
        )
        componente = ResinaVerniz.objects.create(
            nome="Componente de teste",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
        )
        ComponenteMistura.objects.create(
            sistema=sistema,
            componente=componente,
            proporcao=Decimal("1"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=componente,
            preco_unitario=Decimal("10.00"),
        )

        linhas = _montar_linhas_sistema_quimico(
            "Verniz Condutivo",
            sistema,
            Decimal("2"),
            Decimal("2"),
        )

        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]["nome"], "Componente de teste")
        self.assertEqual(linhas[0]["subtotal_rec"], Decimal("20.00"))


class OrcamentoModularTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente, UnidadeMedida
        from materiais.models import Condutor, Isolacao, SensorTemperatura

        User = get_user_model()
        self.user = User.objects.create_user(username="tester_orc", password="123")
        self.client.force_login(self.user)

        self.cliente = Cliente.objects.create(nome="Cliente Modular Teste")
        self.un_kg, _ = UnidadeMedida.objects.get_or_create(simbolo="kg", defaults={"nome": "Quilograma"})
        self.un_m, _ = UnidadeMedida.objects.get_or_create(simbolo="m", defaults={"nome": "Metro"})
        self.un_un, _ = UnidadeMedida.objects.get_or_create(simbolo="un", defaults={"nome": "Unidade"})

        self.condutor = Condutor.objects.create(
            nome="Cobre 10x2",
            forma="retangular",
            largura_mm=Decimal("10.00"),
            altura_mm=Decimal("2.00"),
            largura_isolacao_mm=Decimal("10.40"),
            altura_isolacao_mm=Decimal("2.40"),
            densidade_kg_m3=Decimal("8960"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.condutor,
            preco_unitario=Decimal("100.00"),
            unidade_preco=self.un_kg,
        )

        self.iso = Isolacao.objects.create(
            nome="Fita Mica 25mm",
            largura_mm=Decimal("25.00"),
            espessura_mm=Decimal("0.18"),
            comprimento_rolo_m=Decimal("50.00"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.iso,
            preco_unitario=Decimal("12.00"),
            unidade_preco=self.un_m,
        )

        self.sensor = SensorTemperatura.objects.create(nome="PT-100 Estator")
        PrecoFornecedorMaterial.objects.create(
            material=self.sensor,
            preco_unitario=Decimal("150.00"),
            unidade_preco=self.un_un,
        )

    def test_roebel_somente_condutor_filtra_escopo_e_pendencias(self):
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.10",
            },
            "escopo_setores": ["condutor"],
            "escopo_itens": ["condutor_fundo"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "fundo_num_condutores": "12",
                "fundo_l": "1000",
                "fundo_a": "300",
                "fundo_b": "300",
                "fundo_c": "50",
                "fundo_d": "50",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
        }

        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["pendencias"], [])
        self.assertEqual(len(data["financeiro"]["setores_resumo"]), 1)
        self.assertEqual(data["financeiro"]["setores_resumo"][0]["id"], "condutor")

        resp_criar = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp_criar.status_code, 201)
        orc_id = resp_criar.json()["id"]

        resp_edit_page = self.client.get(reverse("orcamento:editar", args=[orc_id]))
        self.assertEqual(resp_edit_page.status_code, 200)

    def test_multiespira_com_condutor_e_isolacao(self):
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "industria",
                "unidade_fabril": "Planta Teste",
                "quantidade_barras": "24",
                "tipo_bobina": "multiespiras",
                "tipo_bobinado": "imbricado",
                "sobressalente_bobinas": "2",
                "coeficiente_seguranca_bobinas": "1.05",
            },
            "escopo_setores": ["condutor", "isolacao"],
            "escopo_itens": ["condutor_multiespira", "isolacao_principal"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "numero_espiras": "4",
                "condutores_por_espira": "2",
                "croqui_j": "250",
                "croqui_k": "800",
                "croqui_l": "250",
                "croqui_ponta": "100",
                "ranhura_b": "16",
                "ranhura_c": "60",
                "tipo_parametro_ranhura": "folga",
                "folga_ranhura": "0.5",
            },
            "materiais": {"isolacao_principal": str(self.iso.id)},
            "parametros": {"sobreposicao_iso_principal": "50"},
            "itens_manuais": {},
        }
        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        setor_ids = [s["id"] for s in data["financeiro"]["setores_resumo"]]
        self.assertEqual(setor_ids, ["condutor", "isolacao"])

    def test_reisolacao_sem_condutor_e_acessorio_manual(self):
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
            },
            "escopo_setores": ["isolacao", "solda_acessorios"],
            "escopo_itens": ["isolacao_principal", "sensor"],
            "geometria": {
                "fundo_l": "1000",
                "fundo_a": "300",
                "fundo_b": "300",
                "feixe_largura_mm": "20",
                "feixe_altura_mm": "40",
                "tipo_parametro_ranhura": "isolacao",
                "espessura_isolacao": "3",
            },
            "materiais": {
                "isolacao_principal": str(self.iso.id),
                "sensor": str(self.sensor.id),
            },
            "parametros": {"sobreposicao_iso_principal": "50"},
            "itens_manuais": {
                "sensor": {"quantidade": "6", "observacao": "6 RTDs estator"},
            },
        }
        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["pendencias"], [])
        setores_map = {s["id"]: s for s in data["financeiro"]["setores_resumo"]}
        self.assertIn("isolacao", setores_map)
        self.assertIn("solda_acessorios", setores_map)
        self.assertEqual(setores_map["solda_acessorios"]["subtotal_rec_fmt"], "R$ 900,00")
