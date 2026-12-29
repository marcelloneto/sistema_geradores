from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from materiais.models import ComponenteMistura, PrecoFornecedorMaterial, ResinaVerniz

from .custos import _montar_linha_fita_ou_manta, _montar_linhas_sistema_quimico
from .calculos.calculo_rapido_condutor import calcular_condutor_externo


class CustoMantaAntiaderenteTests(TestCase):
    @patch("orcamento.custos._obter_preco_e_unidade", return_value=(Decimal("125"), "rl"))
    def test_preco_por_rolo_usa_quantidades_discretas_do_calculo_armalon(self, _preco):
        material = SimpleNamespace(comprimento_rolo_m=Decimal("30"), nome="Armalon")
        linha = _montar_linha_fita_ou_manta(
            "Isolacao Antiaderente",
            material,
            Decimal("15"),
            Decimal("26"),
            rolos_calc_override=1,
            rolos_rec_override=2,
        )
        self.assertTrue(linha["qtd_calc_fmt"].startswith("1 rl"))
        self.assertTrue(linha["qtd_rec_fmt"].startswith("2 rl"))
        self.assertEqual(linha["subtotal_calc"], Decimal("125"))
        self.assertEqual(linha["subtotal_rec"], Decimal("250"))

    @patch("orcamento.custos._obter_preco_e_unidade", return_value=(Decimal("4"), "m"))
    def test_preco_por_metro_continua_usando_metros_equivalentes(self, _preco):
        material = SimpleNamespace(comprimento_rolo_m=Decimal("30"), nome="Armalon")
        linha = _montar_linha_fita_ou_manta(
            "Isolacao Antiaderente",
            material,
            Decimal("15"),
            Decimal("26"),
            rolos_calc_override=9,
            rolos_rec_override=9,
        )
        self.assertEqual(linha["subtotal_calc"], Decimal("60"))
        self.assertEqual(linha["subtotal_rec"], Decimal("104"))
        self.assertIn("26", linha["qtd_rec_fmt"])


class CalculoRapidoCondutorTests(TestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user(username="tester_condutor_api", password="123")
        self.client.force_login(usuario)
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
        self.assertEqual(resp.status_code, 200, resp.content)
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
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        setor_ids = [s["id"] for s in data["financeiro"]["setores_resumo"]]
        self.assertEqual(setor_ids, ["condutor", "isolacao"])

    def test_reisolacao_sem_condutor_e_acessorio_manual(self):
        self.iso.tipo_fita_isolante = "mica_seca"
        self.iso.save(update_fields=["tipo_fita_isolante"])
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tensao_nominal_v": "6600",
                "processo_impregnacao": "vpi",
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
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["pendencias"], [])
        setores_map = {s["id"]: s for s in data["financeiro"]["setores_resumo"]}
        self.assertIn("isolacao", setores_map)
        self.assertIn("solda_acessorios", setores_map)
        self.assertEqual(setores_map["solda_acessorios"]["subtotal_rec_fmt"], "R$ 900,00")

    def test_api_importa_materiais_e_ferramentas_da_maquina(self):
        from cadastros.models import DadosEstator, FerramentasFabricacao, FixacaoCuraIsolacao, Maquina, MateriaisBobinagemRoebel

        maquina = Maquina.objects.create(numero_serie="IMPORT-001", cliente=self.cliente)
        DadosEstator.objects.create(maquina=maquina, tipo_bobina="multiespiras")
        MateriaisBobinagemRoebel.objects.create(
            maquina=maquina, posicao="unica", isolacao_principal=self.iso,
            protecao_forma_sem_adesivo=self.iso, sobreposicao_iso_principal=Decimal("55.00"),
        )
        ferramentas = FerramentasFabricacao.objects.create(
            maquina=maquina, etiquetas_qtd_manual=8, cura_cond_formas_qtd=2,
        )
        FixacaoCuraIsolacao.objects.create(
            ferramentas=ferramentas, tipo="barra_roscada", tamanho="M12",
            comprimento_mm=Decimal("150.00"), quantidade=4,
        )

        response = self.client.post(
            reverse("orcamento:api_importar_maquina"),
            data=json.dumps({"maquina_id": maquina.id, "cliente_id": self.cliente.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data["materiais"]["isolacao_principal"], str(self.iso.id))
        self.assertEqual(data["materiais"]["protecao_forma_sem_adesivo"], str(self.iso.id))
        self.assertEqual(data["parametros"]["sobreposicao_iso_principal"], "55.00")
        self.assertEqual(data["ferramentas_fabricacao"]["cura_cond_formas_qtd"], 2)
        self.assertEqual(data["ferramentas_fabricacao"]["fixacoes_cura_isolacao"][0]["tamanho"], "M12")

    def test_bootstrap_novo_nao_carrega_materiais_e_expoe_url_api_materiais(self):
        resp = self.client.get(reverse("orcamento:novo"))
        self.assertEqual(resp.status_code, 200)
        initial_data = resp.context["initial_data"]
        self.assertEqual(initial_data["materiais"], {})
        self.assertEqual(initial_data["urls"]["materiais"], reverse("orcamento:api_materiais"))

    def test_api_materiais_retorna_apenas_listas_validas_solicitadas(self):
        url = reverse("orcamento:api_materiais")
        resp = self.client.get(url, {"listas": "condutores,mat_isolacao,invalida_xyz"})
        self.assertEqual(resp.status_code, 200)
        materiais = resp.json()["materiais"]
        self.assertEqual(set(materiais.keys()), {"condutores", "mat_isolacao"})
        self.assertEqual(len(materiais["condutores"]), 1)
        self.assertEqual(materiais["condutores"][0]["id"], self.condutor.id)
        self.assertEqual(len(materiais["mat_isolacao"]), 1)
        self.assertEqual(materiais["mat_isolacao"][0]["id"], self.iso.id)

    def test_api_materiais_sem_parametro_retorna_dicionario_vazio(self):
        resp = self.client.get(reverse("orcamento:api_materiais"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"materiais": {}})


    def test_roebel_colunas_transposicao_persistem_sem_custo_automatico(self):
        from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento
        from materiais.models import Isolacao

        iso_colunas = Isolacao.objects.create(
            codigo_material="ISO-COL-01",
            nome="Isola??o entre colunas",
            finalidades=["entre_colunas"],
            largura_mm=Decimal("25"),
            espessura_mm=Decimal("0.3"),
            comprimento_rolo_m=Decimal("50"),
        )
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "tipo_construcao_roebel": "simples",
            },
            "escopo_setores": ["isolacao"],
            "escopo_itens": ["isolacao_entre_colunas"],
            "geometria": {
                "fundo_tipo_construcao_roebel": "dupla",
                "fundo_num_condutores": "12",
                "fundo_comprimento_transposicao_mm": "40",
                "fundo_n_transposicao": "7",
            },
            "materiais": {"isolacao_entre_colunas": str(iso_colunas.id)},
            "parametros": {},
            "itens_manuais": {},
        }

        previa = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(previa.status_code, 200, previa.content)
        setores = previa.json()["financeiro"]["setores_resumo"]
        linhas_quantificadas = [
            item for setor in setores for item in setor["itens_quantificados"]
        ]
        linhas_complementares = [
            item for setor in setores for item in setor["itens_complementares"]
        ]
        self.assertFalse(
            any(item.get("item_id") == "isolacao_entre_colunas" for item in linhas_quantificadas)
        )
        linha_colunas = next(
            item for item in linhas_complementares
            if item.get("item_id") == "isolacao_entre_colunas"
        )
        self.assertEqual(linha_colunas["qtd_calc_fmt"], linha_colunas["qtd_rec_fmt"])
        self.assertFalse(any(ch.isdigit() for ch in linha_colunas["qtd_calc_fmt"]))
        self.assertFalse(linha_colunas["contabilizado"])

        resposta = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resposta.status_code, 201)
        orcamento = Orcamento.objects.get(pk=resposta.json()["id"])
        geometria = DadosGeometricosRoebel.objects.get(orcamento=orcamento)
        materiais = MateriaisOrcamentoRoebel.objects.get(orcamento=orcamento)
        self.assertEqual(geometria.fundo_tipo_construcao_roebel, "dupla")
        self.assertEqual(geometria.fundo_comprimento_transposicao_mm, Decimal("40"))
        self.assertEqual(geometria.fundo_n_transposicao, 7)
        self.assertEqual(materiais.isolacao_entre_colunas_id, iso_colunas.id)

        reaberto = self.client.get(reverse("orcamento:editar", args=[orcamento.id]))
        dados = reaberto.context["initial_data"]["orcamento"]
        self.assertEqual(dados["geometria"]["fundo_tipo_construcao_roebel"], "dupla")
        self.assertEqual(dados["geometria"]["fundo_n_transposicao"], "7")
        self.assertEqual(dados["materiais"]["isolacao_entre_colunas"], str(iso_colunas.id))

        # Contagem vazia recebe o default derivado da quantidade de condutores.
        payload_default = {
            **payload,
            "geometria": {**payload["geometria"], "fundo_n_transposicao": ""},
        }
        resposta_default = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_default,
            content_type="application/json",
        )
        self.assertEqual(resposta_default.status_code, 201)
        geometria_default = DadosGeometricosRoebel.objects.get(
            orcamento_id=resposta_default.json()["id"]
        )
        self.assertEqual(geometria_default.fundo_n_transposicao, 24)

    def test_orcamento_roebel_rejeita_cavalete(self):
        from .models import Orcamento

        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "4",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "cavalete",
            },
            "escopo_setores": [],
            "escopo_itens": [],
            "geometria": {},
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
        }
        quantidade_antes = Orcamento.objects.count()
        simular = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        criar = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(simular.status_code, 400)
        self.assertEqual(criar.status_code, 400)
        self.assertEqual(
            Orcamento.objects.count(),
            quantidade_antes,
        )


class FiltroFinalidadeIsolacaoTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente
        from materiais.models import Isolacao

        User = get_user_model()
        self.user = User.objects.create_user(username="tester_iso_fin", password="123")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Isolação Teste")

        # 1. Somente principal
        self.iso_principal = Isolacao.objects.create(
            codigo_material="ISO-T-01",
            nome="Mica Principal",
            finalidades=["principal"],
            aplicacao="principal",
        )
        # 2. Somente panqueca
        self.iso_panqueca = Isolacao.objects.create(
            codigo_material="ISO-T-02",
            nome="Isolação Panqueca",
            finalidades=["panqueca"],
            aplicacao="panqueca",
        )
        # 3. Somente entre_espiras (deve aparecer em panqueca e condutores)
        self.iso_entre_espiras = Isolacao.objects.create(
            codigo_material="ISO-T-03",
            nome="Isolação Entre Espiras",
            finalidades=["entre_espiras"],
            aplicacao="",
        )
        # 4. Somente condutores
        self.iso_condutores = Isolacao.objects.create(
            codigo_material="ISO-T-04",
            nome="Isolação Condutores",
            finalidades=["condutores"],
            aplicacao="condutores",
        )
        # 5. Somente desmolde
        self.iso_desmolde = Isolacao.objects.create(
            codigo_material="ISO-T-05",
            nome="Armalon Desmolde",
            finalidades=["desmolde"],
            aplicacao="desmolde",
        )
        # 6. Duas finalidades (principal + panqueca)
        self.iso_dupla = Isolacao.objects.create(
            codigo_material="ISO-T-06",
            nome="Mica Dupla",
            finalidades=["principal", "panqueca"],
            aplicacao="principal",
        )
        # 7. Finalidades fora dos 4 seletores
        self.iso_ranhura = Isolacao.objects.create(
            codigo_material="ISO-T-07",
            nome="Forração Ranhura",
            finalidades=["ranhura"],
            aplicacao="ranhura",
        )
        self.iso_entre_fases = Isolacao.objects.create(
            codigo_material="ISO-T-08",
            nome="Separador Entre Fases",
            finalidades=["entre_fases"],
            aplicacao="",
        )
        self.iso_cabeceira = Isolacao.objects.create(
            codigo_material="ISO-T-09",
            nome="Manta Cabeceira",
            finalidades=["cabeceira"],
            aplicacao="cabeceira",
        )
        self.iso_blindagem = Isolacao.objects.create(
            codigo_material="ISO-T-10",
            nome="Tecido Blindagem",
            finalidades=["blindagem"],
            aplicacao="blindagem",
        )
        self.iso_estrutural = Isolacao.objects.create(
            codigo_material="ISO-T-11",
            nome="Placa Estrutural",
            finalidades=["estrutural"],
            aplicacao="estrutural",
        )
        # 8. Inativo com finalidade principal
        self.iso_inativa = Isolacao.objects.create(
            codigo_material="ISO-T-12",
            nome="Mica Inativa",
            finalidades=["principal"],
            aplicacao="principal",
            ativo=False,
        )
        # 9a. Sem finalidades, com fallback legado aplicacao conhecido
        self.iso_fallback_valido = Isolacao.objects.create(
            codigo_material="ISO-T-13",
            nome="Mica Legada Principal",
            finalidades=[],
            aplicacao="principal",
        )
        # 9b. Sem finalidades e sem aplicacao conhecida
        # (usa update() para simular registro legado sem aplicacao, pois Isolacao.save() preenche default)
        self.iso_sem_classificacao = Isolacao.objects.create(
            codigo_material="ISO-T-14",
            nome="Isolação Sem Classificação",
            finalidades=[],
            aplicacao="",
        )
        Isolacao.objects.filter(pk=self.iso_sem_classificacao.pk).update(aplicacao="")
        self.iso_sem_classificacao.refresh_from_db()
        self.iso_aplicacao_desconhecida = Isolacao.objects.create(
            codigo_material="ISO-T-15",
            nome="Isolação Aplicação Desconhecida",
            finalidades=[],
            aplicacao="inexistente_xyz",
        )

    def _ids(self, payload_materiais: dict, chave: str) -> list[int]:
        return [item["id"] for item in payload_materiais[chave]]

    def test_listas_isolacao_ignoram_finalidade_mantendo_ativos_e_sem_adesivo(self):
        from materiais.models import Isolacao

        armalon_adesivo = Isolacao.objects.create(
            codigo_material="ISO-T-AD", nome="Armalon Adesivado", adesivado=True, ativo=True
        )
        armalon_sem_ad = Isolacao.objects.create(
            codigo_material="ISO-T-NAD", nome="Armalon Sem Adesivo", adesivado=False, ativo=True
        )
        url = reverse("orcamento:api_materiais")
        resp = self.client.get(
            url,
            {
                "listas": (
                    "mat_isolacao_principal,mat_isolacao_panqueca,"
                    "mat_isolacao_condutores,mat_iso_antiaderente,"
                    "mat_protecao_forma_sem_adesivo,mat_isolacao,chave_invalida_xyz"
                )
            },
        )
        self.assertEqual(resp.status_code, 200)
        mats = resp.json()["materiais"]
        self.assertEqual(
            set(mats.keys()),
            {
                "mat_isolacao_principal",
                "mat_isolacao_panqueca",
                "mat_isolacao_condutores",
                "mat_iso_antiaderente",
                "mat_protecao_forma_sem_adesivo",
                "mat_isolacao",
            },
        )

        ids_principal = self._ids(mats, "mat_isolacao_principal")
        ids_panqueca = self._ids(mats, "mat_isolacao_panqueca")
        ids_condutores = self._ids(mats, "mat_isolacao_condutores")
        ids_desmolde = self._ids(mats, "mat_iso_antiaderente")
        ids_sem_ad = self._ids(mats, "mat_protecao_forma_sem_adesivo")
        ids_generica = self._ids(mats, "mat_isolacao")

        # Sem duplicatas em nenhuma lista
        for lista in (ids_principal, ids_panqueca, ids_condutores, ids_desmolde, ids_sem_ad):
            self.assertEqual(len(lista), len(set(lista)))

        # Todas as isolações ativas (inclusive estrutural/sem classificação) entram sem filtro por finalidade
        esperados_ativos = {
            self.iso_principal.id,
            self.iso_panqueca.id,
            self.iso_entre_espiras.id,
            self.iso_condutores.id,
            self.iso_desmolde.id,
            self.iso_dupla.id,
            self.iso_ranhura.id,
            self.iso_entre_fases.id,
            self.iso_cabeceira.id,
            self.iso_blindagem.id,
            self.iso_estrutural.id,
            self.iso_fallback_valido.id,
            self.iso_sem_classificacao.id,
            self.iso_aplicacao_desconhecida.id,
            armalon_adesivo.id,
            armalon_sem_ad.id,
        }
        for lista in (ids_principal, ids_panqueca, ids_condutores, ids_desmolde, ids_generica):
            self.assertEqual(set(lista), esperados_ativos)
            self.assertNotIn(self.iso_inativa.id, lista)

        # Lista sem adesivo mantém restrição adesivado=False
        self.assertIn(armalon_sem_ad.id, ids_sem_ad)
        self.assertNotIn(armalon_adesivo.id, ids_sem_ad)
        self.assertNotIn(self.iso_inativa.id, ids_sem_ad)

    def test_validacao_tipo_ativo_e_sem_adesivo_em_simulacao_e_salvamento(self):
        from materiais.models import Fita, Isolacao
        from .models import Orcamento

        fita = Fita.objects.create(codigo_material="FITA-ERR-01", nome="Fita Errada", ativo=True)
        armalon_adesivo = Isolacao.objects.create(
            codigo_material="ISO-AD-ERR", nome="Armalon Adesivado", adesivado=True, ativo=True
        )

        payload_base = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "4",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["isolacao"],
            "escopo_itens": ["isolacao_principal"],
            "geometria": {},
            "materiais": {"isolacao_principal": str(self.iso_estrutural.id)},
            "parametros": {},
            "itens_manuais": {},
        }

        # Simulação e criação aceitam isolação independente de finalidade e permitem reutilizar mesmo ID em múltiplos campos
        payload_multi = {
            **payload_base,
            "materiais": {
                "isolacao_principal": str(self.iso_estrutural.id),
                "isolacao_condutores": str(self.iso_estrutural.id),
            },
        }
        resp_sim_ok = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_multi,
            content_type="application/json",
        )
        self.assertEqual(resp_sim_ok.status_code, 200)

        # Simulação e criação rejeitam tipo concreto errado, material inativo e adesivado em protecao_forma_sem_adesivo
        payload_invalido = {
            **payload_base,
            "materiais": {
                "isolacao_principal": str(fita.id),
                "isolacao_condutores": str(self.iso_inativa.id),
                "protecao_forma_sem_adesivo": str(armalon_adesivo.id),
            },
        }
        resp_sim_err = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_invalido,
            content_type="application/json",
        )
        self.assertEqual(resp_sim_err.status_code, 400)
        erros_sim = resp_sim_err.json().get("erros_campos", {})
        self.assertIn("isolacao_principal", erros_sim)
        self.assertIn("isolacao_condutores", erros_sim)
        self.assertIn("protecao_forma_sem_adesivo", erros_sim)

        qtd_antes = Orcamento.objects.count()
        resp_criar_err = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_invalido,
            content_type="application/json",
        )
        self.assertEqual(resp_criar_err.status_code, 400)
        self.assertEqual(Orcamento.objects.count(), qtd_antes)

        # Criação com isolação de finalidade distinta ou sem seleção funciona normalmente
        resp_criar_ok = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_multi,
            content_type="application/json",
        )
        self.assertEqual(resp_criar_ok.status_code, 201)

    def test_edicao_orcamento_aceita_finalidade_livre_e_preserva_inativo_atual(self):
        from materiais.models import Isolacao
        from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento

        # 1. Orçamento com isolação estrutural na principal: válido sem alerta legado
        orc_ok = Orcamento.objects.create(
            cliente=self.cliente,
            tipo_bobina="barra_roebel",
            escopo_setores=["isolacao"],
            escopo_itens=["isolacao_principal"],
        )
        DadosGeometricosRoebel.objects.create(orcamento=orc_ok)
        MateriaisOrcamentoRoebel.objects.create(
            orcamento=orc_ok,
            isolacao_principal=self.iso_estrutural,
        )
        resp_edit_ok = self.client.get(reverse("orcamento:editar", args=[orc_ok.id]))
        self.assertEqual(resp_edit_ok.status_code, 200)
        orc_data_ok = resp_edit_ok.context["initial_data"]["orcamento"]
        self.assertEqual(
            orc_data_ok["materiais"]["isolacao_principal"], str(self.iso_estrutural.id)
        )
        self.assertEqual(orc_data_ok["selecoes_legadas"], {})

        # 2. Orçamento salvo com isolação inativa: sinaliza "Inativo — seleção atual" e permite salvar mantendo o mesmo ID
        orc_inat = Orcamento.objects.create(
            cliente=self.cliente,
            tipo_bobina="barra_roebel",
            escopo_setores=["isolacao"],
            escopo_itens=["isolacao_principal"],
        )
        DadosGeometricosRoebel.objects.create(orcamento=orc_inat)
        MateriaisOrcamentoRoebel.objects.create(
            orcamento=orc_inat,
            isolacao_principal=self.iso_inativa,
        )
        outra_inativa = Isolacao.objects.create(
            codigo_material="ISO-T-INAT-2", nome="Outra Inativa", ativo=False
        )

        resp_edit_inat = self.client.get(reverse("orcamento:editar", args=[orc_inat.id]))
        self.assertEqual(resp_edit_inat.status_code, 200)
        orc_data_inat = resp_edit_inat.context["initial_data"]["orcamento"]
        self.assertIn("isolacao_principal", orc_data_inat["selecoes_legadas"])
        self.assertTrue(orc_data_inat["selecoes_legadas"]["isolacao_principal"]["inativo"])

        payload_base = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "1",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["isolacao"],
            "escopo_itens": ["isolacao_principal"],
            "geometria": {},
            "materiais": {"isolacao_principal": str(self.iso_inativa.id)},
            "parametros": {},
            "itens_manuais": {},
        }
        # Manter o mesmo registro inativo já salvo é permitido
        resp_mantem = self.client.post(
            reverse("orcamento:api_salvar", args=[orc_inat.id]),
            data=payload_base,
            content_type="application/json",
        )
        self.assertEqual(resp_mantem.status_code, 200)

        # Trocar para outro registro inativo é bloqueado
        resp_outro_inat = self.client.post(
            reverse("orcamento:api_salvar", args=[orc_inat.id]),
            data={**payload_base, "materiais": {"isolacao_principal": str(outra_inativa.id)}},
            content_type="application/json",
        )
        self.assertEqual(resp_outro_inat.status_code, 400)
        self.assertIn("isolacao_principal", resp_outro_inat.json().get("erros_campos", {}))

        # Substituir por isolação ativa funciona
        resp_salvo = self.client.post(
            reverse("orcamento:api_salvar", args=[orc_inat.id]),
            data={**payload_base, "materiais": {"isolacao_principal": str(self.iso_principal.id)}},
            content_type="application/json",
        )
        self.assertEqual(resp_salvo.status_code, 200)
        orc_inat.materiais_roebel.refresh_from_db()
        self.assertEqual(orc_inat.materiais_roebel.isolacao_principal_id, self.iso_principal.id)


class FiltroFinalidadeFitaTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente
        from materiais.models import Fita

        User = get_user_model()
        self.user = User.objects.create_user(username="tester_fita_fin", password="123")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Fitas Teste")

        self.fita_condutiva = Fita.objects.create(
            codigo_material="FITA-T-01",
            nome="Fita Condutiva",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            finalidades=["condutiva"],
        )
        self.fita_semicondutiva = Fita.objects.create(
            codigo_material="FITA-T-02",
            nome="Fita Semicondutiva",
            categoria=Fita.Categoria.FITA_CONDUTIVA,
            finalidades=["semicondutiva"],
        )
        self.fita_sacrificio = Fita.objects.create(
            codigo_material="FITA-T-03",
            nome="Fita Sacrificio",
            finalidades=["sacrificio"],
        )
        self.fita_acabamento = Fita.objects.create(
            codigo_material="FITA-T-04",
            nome="Fita Acabamento",
            finalidades=["acabamento"],
        )
        self.fita_cadarco = Fita.objects.create(
            codigo_material="FITA-T-05",
            nome="Cadarco Fibra Vidro",
            finalidades=["cadarco"],
        )
        # Sem finalidade mas com categoria/substrato enganosos (não pode aparecer)
        self.fita_sem_fin_enganosa = Fita.objects.create(
            codigo_material="FITA-T-06",
            nome="Fita Contratil Fibra Vidro Sem Finalidade",
            categoria=Fita.Categoria.FITA_CONTRATIL,
            substrato=Fita.SubstratoFita.FIBRA_VIDRO,
            finalidades=[],
            finalidade="",
        )

    def test_listas_de_fita_ignoram_finalidade_mas_isolam_tipo_concreto(self):
        from materiais.models import ResinaVerniz

        verniz = ResinaVerniz.objects.create(
            codigo_material="VERNIZ-T-01",
            nome="Verniz Condutivo",
            ativo=True,
        )
        url = reverse("orcamento:api_materiais")
        resp = self.client.get(
            url,
            {
                "listas": (
                    "mat_fita_condutiva,mat_fita_semicondutiva,"
                    "mat_fita_sacrificio,mat_fita_acabamento,mat_cadarco"
                )
            },
        )
        self.assertEqual(resp.status_code, 200)
        mats = resp.json()["materiais"]
        esperadas_fitas = {
            self.fita_condutiva.id,
            self.fita_semicondutiva.id,
            self.fita_sacrificio.id,
            self.fita_acabamento.id,
            self.fita_cadarco.id,
            self.fita_sem_fin_enganosa.id,
        }
        for chave in (
            "mat_fita_condutiva",
            "mat_fita_semicondutiva",
            "mat_fita_sacrificio",
            "mat_fita_acabamento",
            "mat_cadarco",
        ):
            ids = [m["id"] for m in mats[chave]]
            self.assertEqual(set(ids), esperadas_fitas)
            self.assertNotIn(verniz.id, ids)

    def test_orcamento_aceita_qualquer_fita_ativa_e_rejeita_verniz_em_campo_fita(self):
        from materiais.models import ResinaVerniz

        verniz = ResinaVerniz.objects.create(
            codigo_material="VERNIZ-T-02",
            nome="Verniz Isolante",
            ativo=True,
        )
        payload_ok = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "4",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["condutivo_semicondutivo"],
            "escopo_itens": ["fita_condutiva"],
            "geometria": {},
            "materiais": {"fita_condutiva": str(self.fita_semicondutiva.id)},
            "parametros": {},
            "itens_manuais": {},
        }
        resp_sim_ok = self.client.post(
            reverse("orcamento:api_simular"), data=payload_ok, content_type="application/json"
        )
        self.assertEqual(resp_sim_ok.status_code, 200)

        payload_verniz = {
            **payload_ok,
            "materiais": {"fita_condutiva": str(verniz.id)},
        }
        resp_sim_err = self.client.post(
            reverse("orcamento:api_simular"), data=payload_verniz, content_type="application/json"
        )
        self.assertEqual(resp_sim_err.status_code, 400)
        self.assertIn("fita_condutiva", resp_sim_err.json().get("erros_campos", {}))

        resp_criar_err = self.client.post(
            reverse("orcamento:api_criar"), data=payload_verniz, content_type="application/json"
        )
        self.assertEqual(resp_criar_err.status_code, 400)
        self.assertIn("fita_condutiva", resp_criar_err.json().get("erros_campos", {}))

class VariacoesBobinaOrcamentoTests(TestCase):
    def test_validacao_e_reordenacao_persistem_variacoes_de_cavalete(self):
        from cadastros.models import Cliente
        from .editor_service import (
            _salvar_variacoes_orcamento,
            _validar_variacoes_orcamento,
        )
        from .models import (
            BobinaVariacaoOrcamento,
            DadosGeometricosRoebel,
            Orcamento,
        )

        cliente = Cliente.objects.create(nome="Cliente Variacoes")
        orcamento = Orcamento.objects.create(
            cliente=cliente, tipo_bobina="multiespiras", tipo_bobinado="cavalete"
        )
        geometria = DadosGeometricosRoebel.objects.create(
            orcamento=orcamento, possui_varios_tamanhos_bobina=True
        )
        primeira = BobinaVariacaoOrcamento.objects.create(
            dados_roebel=geometria, ordem=1, passo="1-8", quantidade=2,
            parte_reta_mm=1000, cabeceira_a_mm=300,
        )
        segunda = BobinaVariacaoOrcamento.objects.create(
            dados_roebel=geometria, ordem=2, passo="2-9", quantidade=1,
            parte_reta_mm=1100, cabeceira_a_mm=350,
        )
        dados = [
            {"id": segunda.pk, "passo": "2-9", "quantidade": "1", "parte_reta_mm": "1150", "cabeceira_a_mm": "360"},
            {"id": primeira.pk, "passo": "1-8", "quantidade": "2", "parte_reta_mm": "1000", "cabeceira_a_mm": "300"},
        ]
        preparados = _validar_variacoes_orcamento(dados, 3, "cavalete")
        _salvar_variacoes_orcamento(geometria, preparados)

        salvas = list(geometria.variacoes_bobinas.order_by("ordem", "id"))
        self.assertEqual([item.pk for item in salvas], [segunda.pk, primeira.pk])
        self.assertEqual(salvas[0].parte_reta_mm, Decimal("1150"))
        self.assertEqual(salvas[1].cabeceira_a_mm, Decimal("300"))

        dados[0]["quantidade"] = "2"
        with self.assertRaises(ValueError):
            _validar_variacoes_orcamento(dados, 3, "cavalete")


class OrcamentoIsolacaoTransposicaoTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente, UnidadeMedida
        from materiais.models import Condutor, Isolacao, PrecoFornecedorMaterial

        User = get_user_model()
        self.user = User.objects.create_user(username="tester_orc_transp", password="123")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Orçamento Transposição")
        self.un_rl, _ = UnidadeMedida.objects.get_or_create(simbolo="rl", defaults={"nome": "Rolo"})
        self.un_m, _ = UnidadeMedida.objects.get_or_create(simbolo="m", defaults={"nome": "Metro"})
        self.un_un, _ = UnidadeMedida.objects.get_or_create(simbolo="un", defaults={"nome": "Unidade"})

        self.condutor = Condutor.objects.create(
            codigo_material="ORC-TR-C1",
            nome="Cobre Orç TR",
            forma="retangular",
            largura_mm=Decimal("10"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("10.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        self.iso_rolo_300 = Isolacao.objects.create(
            codigo_material="ORC-TR-I1",
            nome="Nomex 914 30m R$300",
            finalidades=["condutores", "entre_espiras"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=Decimal("30"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.iso_rolo_300,
            preco_unitario=Decimal("300.00"),
            unidade_preco=self.un_rl,
        )
        self.iso_sem_rolo = Isolacao.objects.create(
            codigo_material="ORC-TR-I2",
            nome="Nomex 914 Sem Comp",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=None,
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.iso_sem_rolo,
            preco_unitario=Decimal("300.00"),
            unidade_preco=self.un_rl,
        )
        self.iso_metro = Isolacao.objects.create(
            codigo_material="ORC-TR-I3",
            nome="Nomex 914 Por Metro",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=Decimal("30"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.iso_metro,
            preco_unitario=Decimal("10.00"),
            unidade_preco=self.un_m,
        )

    def test_custo_proporcional_exato_por_rolo_e_pendencia_sem_comprimento_rolo(self):
        # Exemplo de referência: 576 barras, 40 transp, 40 mm, 914 mm, 30 m, preço R$ 300/rl, margem 0%
        # 16,768 m ÷ 30 m × R$ 300 = R$ 167,68 (NÃO 0,6 × 300 = R$ 180,00)
        payload = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "576",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "tipo_construcao_roebel": "simples",
            },
            "escopo_setores": ["condutor", "isolacao"],
            "escopo_itens": ["condutor_fundo", "condutor_topo", "isolacao_condutores"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "topo_condutor": str(self.condutor.id),
                "fundo_num_condutores": "20",
                "topo_num_condutores": "20",
                "fundo_comprimento_transposicao_mm": "40",
                "topo_comprimento_transposicao_mm": "40",
                "fundo_n_transposicao": "40",
                "topo_n_transposicao": "40",
                "fundo_l": "1000",
                "fundo_a": "200",
                "fundo_b": "200",
                "topo_l": "1000",
                "topo_a": "200",
                "topo_b": "200",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {"isolacao_condutores": str(self.iso_rolo_300.id)},
            "parametros": {},
            "itens_manuais": {},
        }

        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()

        card_tr = next(c for c in data["cards_tecnicos"] if c["item_id"] == "isolacao_condutores")
        self.assertEqual(card_tr["titulo"], "Isolação da transposição")
        self.assertEqual(card_tr["valor_principal"], "16,768 m")
        self.assertTrue(any("0,6 rolo" in d for d in card_tr["detalhes"]))

        linhas_q = [
            item
            for setor in data["financeiro"]["setores_resumo"]
            for item in setor["itens_quantificados"]
        ]
        linha_tr = next(i for i in linhas_q if i["item_id"] == "isolacao_condutores")
        self.assertEqual(linha_tr["subtotal_calc_fmt"], "R$ 167,68")
        self.assertEqual(linha_tr["subtotal_rec_fmt"], "R$ 167,68")
        self.assertEqual(linha_tr["qtd_calc_fmt"], "0,6 rl (16,768 m)")
        self.assertTrue(linha_tr["contabilizado"])

        # Sem comprimento do rolo: preserva metragem, sinaliza pendência e não contabiliza custo em rolos
        payload_sr = {**payload, "materiais": {"isolacao_condutores": str(self.iso_sem_rolo.id)}}
        resp_sr = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_sr,
            content_type="application/json",
        )
        self.assertEqual(resp_sr.status_code, 200)
        linhas_sr = [
            item
            for setor in resp_sr.json()["financeiro"]["setores_resumo"]
            for item in setor["itens_quantificados"]
        ]
        linha_sr = next(i for i in linhas_sr if i["item_id"] == "isolacao_condutores")
        self.assertEqual(linha_sr["qtd_calc_fmt"], "16,768 m")
        self.assertFalse(linha_sr["contabilizado"])
        self.assertIn("comprimento do rolo", linha_sr["detalhe"].lower())

        # Cotação por metro usa a metragem consolidada (16,768 m × R$ 10 = R$ 167,68)
        payload_m = {**payload, "materiais": {"isolacao_condutores": str(self.iso_metro.id)}}
        resp_m = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_m,
            content_type="application/json",
        )
        self.assertEqual(resp_m.status_code, 200)
        linhas_m = [
            item
            for setor in resp_m.json()["financeiro"]["setores_resumo"]
            for item in setor["itens_quantificados"]
        ]
        linha_m = next(i for i in linhas_m if i["item_id"] == "isolacao_condutores")
        self.assertEqual(linha_m["subtotal_calc_fmt"], "R$ 167,68")
        self.assertEqual(linha_m["qtd_calc_fmt"], "16,768 m")

    def test_orcamento_multiespiras_e_cavalete_omitem_transposicao(self):
        for tipo_bobinado in ("imbricado", "cavalete"):
            with self.subTest(tipo_bobinado=tipo_bobinado):
                payload = {
                    "dados_gerais": {
                        "cliente": str(self.cliente.id),
                        "tipo_planta": "usina",
                        "quantidade_barras": "10",
                        "sobressalente_bobinas": "0",
                        "coeficiente_seguranca_bobinas": "1.00",
                        "tipo_bobina": "multiespiras",
                        "tipo_bobinado": tipo_bobinado,
                    },
                    "escopo_setores": ["condutor", "isolacao"],
                    "escopo_itens": ["condutor_multiespira", "isolacao_condutores"],
                    "geometria": {
                        "fundo_condutor": str(self.condutor.id),
                        "numero_espiras": "3",
                        "condutores_por_espira": "2",
                        "croqui_k": "1000",
                        "croqui_j": "400",
                        "croqui_l": "400",
                        "ranhura_b": "25",
                        "ranhura_c": "80",
                    },
                    "materiais": {"isolacao_condutores": str(self.iso_rolo_300.id)},
                    "parametros": {},
                    "itens_manuais": {},
                }
                resp = self.client.post(
                    reverse("orcamento:api_simular"),
                    data=payload,
                    content_type="application/json",
                )
                self.assertEqual(resp.status_code, 200, resp.content)
                data = resp.json()
                card = next(c for c in data["cards_tecnicos"] if c["item_id"] == "isolacao_condutores")
                self.assertEqual(card["titulo"], "Isolação entre espiras")
                self.assertFalse(any("transposi" in c["titulo"].lower() for c in data["cards_tecnicos"]))
                linhas = [
                    item
                    for setor in data["financeiro"]["setores_resumo"]
                    for item in (setor["itens_quantificados"] + setor["itens_complementares"])
                ]
                self.assertFalse(any("transposi" in l["etapa"].lower() for l in linhas))
                self.assertTrue(any(l["etapa"] == "Isolação entre espiras" for l in linhas))

    def test_roebel_calcula_barra_roscada_1_e_porca_1_por_lote_sem_margem_e_com_override(self):
        # 120 barras Roebel com margem 10% -> 3 lotes de 50 -> 18 barras roscadas 1" e 288 porcas 1" (sem margem)
        payload = {
            "dados_gerais": {
                "titulo": "Orçamento Fixação Cura Roebel",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "120",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["condutor", "ferramentas_fabricacao"],
            "escopo_itens": ["condutor_fundo", "condutor_topo", "ferr_cura_condutores"],
            "geometria": {
                "barras_iguais": True,
                "fundo_condutor": str(self.condutor.id),
                "fundo_n_condutores": "20",
                "fundo_l": "1000",
                "fundo_a": "200",
                "fundo_b": "200",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        comp = [
            item
            for setor in data["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        ]
        por_nome = {item["nome"]: item for item in comp}
        self.assertEqual(por_nome['Barra roscada 1"']["qtd_calc_fmt"], "18 un.")
        self.assertEqual(por_nome['Barra roscada 1"']["qtd_rec_fmt"], "18 un.")
        self.assertEqual(por_nome['Porca 1"']["qtd_calc_fmt"], "288 un.")
        self.assertEqual(por_nome['Porca 1"']["qtd_rec_fmt"], "288 un.")

        cards = {c["titulo"]: c for c in data["cards_tecnicos"]}
        self.assertEqual(cards['Barra roscada 1" (cura dos condutores)']["valor_principal"], "18 un.")
        self.assertEqual(cards['Porca 1" (cura dos condutores)']["valor_principal"], "288 un.")

        # Ajuste manual substitui o valor automático
        payload_manual = {
            **payload,
            "ferramentas_fabricacao": {
                "cura_cond_barra_roscada_qtd": 25,
                "cura_cond_porca_qtd": 320,
            },
        }
        resp_m = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_manual,
            content_type="application/json",
        )
        self.assertEqual(resp_m.status_code, 200, resp_m.content)
        comp_m = [
            item
            for setor in resp_m.json()["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        ]
        por_nome_m = {item["nome"]: item for item in comp_m}
        self.assertEqual(por_nome_m['Barra roscada 1"']["qtd_rec_fmt"], "25 un.")
        self.assertEqual(por_nome_m['Porca 1"']["qtd_rec_fmt"], "320 un.")

        # Multiespiras não gera cálculo automático de Barra roscada 1" / Porca 1"
        payload_multi = {
            "dados_gerais": {
                "titulo": "Orçamento Multiespiras Sem Auto Fixação",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "120",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
                "tipo_bobina": "multiespiras",
                "tipo_bobinado": "imbricado",
            },
            "escopo_setores": ["condutor", "ferramentas_fabricacao"],
            "escopo_itens": ["condutor_multiespira", "ferr_cura_condutores"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "numero_espiras": "3",
                "condutores_por_espira": "2",
                "croqui_k": "1000",
                "croqui_j": "400",
                "croqui_l": "400",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_multi = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_multi,
            content_type="application/json",
        )
        self.assertEqual(resp_multi.status_code, 200, resp_multi.content)
        comp_multi = [
            item
            for setor in resp_multi.json()["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        ]
        self.assertFalse(any('Barra roscada 1"' in i["nome"] or 'Porca 1"' in i["nome"] for i in comp_multi))

    def test_orcamento_calcula_fita_crepe_e_escova_rotativa_por_tipo_e_escopo(self):
        # 1) Roebel: 12 barras (6 fundo x 20 cond. + 6 topo x 40 cond. = 360 cond.) -> 2 rolos fita crepe e 2 pares escova
        payload_roebel = {
            "dados_gerais": {
                "titulo": "Orçamento Insumos Etapa 1 Roebel",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "12",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["condutor", "ferramentas_fabricacao"],
            "escopo_itens": ["condutor_fundo", "condutor_topo", "fita_crepe", "escova_rotativa"],
            "geometria": {
                "barras_iguais": False,
                "fundo_condutor": str(self.condutor.id),
                "topo_condutor": str(self.condutor.id),
                "fundo_num_condutores": "20",
                "topo_num_condutores": "40",
                "fundo_l": "1000",
                "fundo_a": "200",
                "fundo_b": "200",
                "topo_l": "1000",
                "topo_a": "200",
                "topo_b": "200",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_r = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_roebel,
            content_type="application/json",
        )
        self.assertEqual(resp_r.status_code, 200, resp_r.content)
        data_r = resp_r.json()
        comp_r = {
            item["nome"]: item
            for setor in data_r["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        }
        self.assertEqual(comp_r["Fita crepe"]["qtd_calc_fmt"], "2 rolos")
        self.assertEqual(comp_r["Fita crepe"]["qtd_rec_fmt"], "2 rolos")
        self.assertEqual(comp_r["Fita crepe"]["etapa"], "Etapa 1 — ferramenta")
        self.assertEqual(comp_r["Escova rotativa"]["qtd_calc_fmt"], "4 un.")
        self.assertEqual(comp_r["Escova rotativa"]["qtd_rec_fmt"], "4 un.")
        self.assertEqual(comp_r["Escova rotativa"]["etapa"], "Etapa 1 — ferramenta")

        cards_r = {c["titulo"]: c for c in data_r["cards_tecnicos"]}
        self.assertEqual(cards_r["Fita crepe"]["valor_principal"], "2 rolos")
        self.assertEqual(cards_r["Fita crepe"]["setor_id"], "ferramentas_fabricacao")
        self.assertEqual(cards_r["Fita crepe"]["grupo_processo"], "ferramentas")
        self.assertEqual(cards_r["Fita crepe"]["etapa_fabricacao"], 1)
        self.assertEqual(cards_r["Escova rotativa"]["valor_principal"], "4 un.")
        self.assertEqual(cards_r["Escova rotativa"]["setor_id"], "ferramentas_fabricacao")
        self.assertEqual(cards_r["Escova rotativa"]["grupo_processo"], "ferramentas")
        self.assertEqual(cards_r["Escova rotativa"]["etapa_fabricacao"], 1)

        # 1b) Roebel sem contagem de condutores no topo -> Fita crepe calculada e Escova rotativa indisponível
        payload_sem_cond = {
            **payload_roebel,
            "geometria": {**payload_roebel["geometria"], "topo_num_condutores": ""},
        }
        resp_sc = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_sem_cond,
            content_type="application/json",
        )
        self.assertEqual(resp_sc.status_code, 200, resp_sc.content)
        comp_sc = {
            item["nome"]: item
            for setor in resp_sc.json()["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        }
        self.assertEqual(comp_sc["Fita crepe"]["qtd_calc_fmt"], "2 rolos")
        self.assertEqual(comp_sc["Escova rotativa"]["qtd_rec_fmt"], "Indisponível")
        self.assertIn("Barra de Topo", comp_sc["Escova rotativa"]["detalhe"])

        # 2) Multiespiras: 6 bobinas -> 2 rolos fita crepe e sem escova rotativa
        payload_multi = {
            "dados_gerais": {
                "titulo": "Orçamento Insumos Etapa 1 Multiespiras",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "6",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.10",
                "tipo_bobina": "multiespiras",
                "tipo_bobinado": "imbricado",
            },
            "escopo_setores": ["condutor", "ferramentas_fabricacao"],
            "escopo_itens": ["condutor_multiespira", "fita_crepe"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "numero_espiras": "3",
                "condutores_por_espira": "2",
                "croqui_k": "1000",
                "croqui_j": "400",
                "croqui_l": "400",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_m = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_multi,
            content_type="application/json",
        )
        self.assertEqual(resp_m.status_code, 200, resp_m.content)
        data_m = resp_m.json()
        comp_m = {
            item["nome"]: item
            for setor in data_m["financeiro"]["setores_resumo"]
            for item in setor["itens_complementares"]
        }
        self.assertEqual(comp_m["Fita crepe"]["qtd_calc_fmt"], "2 rolos")
        self.assertNotIn("Escova rotativa", comp_m)
        cards_m = {c["titulo"]: c for c in data_m["cards_tecnicos"]}
        self.assertEqual(cards_m["Fita crepe"]["valor_principal"], "2 rolos")
        self.assertNotIn("Escova rotativa", cards_m)


class OrcamentoPapelFilmeMassaKgTests(TestCase):
    """Garante exibição em kg e custeio automático por kg para Papel / Filme com metros_por_kg."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente, Fornecedor, UnidadeMedida
        from materiais.models import Condutor, Isolacao, PrecoFornecedorMaterial

        self.user = get_user_model().objects.create_user(username="orc_pf_kg", password="x")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Orc Papel Kg")
        self.fornecedor = Fornecedor.objects.create(nome="Fornecedor Papel Isolante")
        self.un_kg, _ = UnidadeMedida.objects.get_or_create(simbolo="kg", defaults={"nome": "Quilograma"})
        self.condutor = Condutor.objects.create(
            codigo_material="COND-OPK",
            nome="Condutor Orc Papel",
            forma="retangular",
            largura_mm=Decimal("2.0"),
            altura_mm=Decimal("6.0"),
            largura_isolacao_mm=Decimal("2.4"),
            altura_isolacao_mm=Decimal("6.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        self.papel_transp = Isolacao.objects.create(
            codigo_material="ISO-OPK-TR",
            nome="Nomex Transposição 10 m/kg",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["condutores"],
            espessura_mm=Decimal("0.30"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=None,
            metros_por_kg=Decimal("10"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.papel_transp,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("100.00"),
            unidade_preco=self.un_kg,
            preferencial=True,
            ativo=True,
        )
        self.papel_espiras = Isolacao.objects.create(
            codigo_material="ISO-OPK-ESP",
            nome="Filme Espiras 25 m/kg",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["entre_espiras"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=None,
            metros_por_kg=Decimal("25"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=self.papel_espiras,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("80.00"),
            unidade_preco=self.un_kg,
            preferencial=True,
            ativo=True,
        )

    def test_simulacao_roebel_e_multiespiras_exibem_kg_e_calculam_custo_em_kg(self):
        # 1) Roebel — Isolação da transposição
        payload_r = {
            "dados_gerais": {
                "titulo": "Orç Roebel Papel Kg",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "20",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["condutor", "isolacao"],
            "escopo_itens": ["condutor_fundo", "condutor_topo", "isolacao_condutores"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "topo_condutor": str(self.condutor.id),
                "fundo_num_condutores": "10",
                "topo_num_condutores": "10",
                "fundo_a": "400", "fundo_b": "400", "fundo_c": "100", "fundo_d": "100", "fundo_l": "1000",
                "topo_a": "400", "topo_b": "400", "topo_c": "100", "topo_d": "100", "topo_l": "1000",
                "fundo_comprimento_transposicao_mm": "40",
                "fundo_n_transposicao": "20",
                "topo_comprimento_transposicao_mm": "40",
                "topo_n_transposicao": "20",
                "ranhura_b": "20", "ranhura_c": "120",
            },
            "materiais": {"isolacao_condutores": str(self.papel_transp.id)},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_r = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_r,
            content_type="application/json",
        )
        self.assertEqual(resp_r.status_code, 200, resp_r.content)
        data_r = resp_r.json()
        card_tr = next(c for c in data_r["cards_tecnicos"] if c["titulo"] == "Isolação da transposição")
        self.assertTrue(card_tr["valor_principal"].endswith(" kg"))
        self.assertTrue(any("Base linear:" in d and "m/kg" in d for d in card_tr["detalhes"]))

        linha_tr = next(
            i
            for s in data_r["financeiro"]["setores_resumo"]
            for i in s["itens_quantificados"]
            if i["item_id"] == "isolacao_condutores"
        )
        self.assertTrue(linha_tr["qtd_calc_fmt"].endswith(" kg"))
        self.assertTrue(linha_tr["qtd_rec_fmt"].endswith(" kg"))
        self.assertTrue(linha_tr["contabilizado"])
        self.assertNotEqual(linha_tr["subtotal_rec_fmt"], "—")

        # 2) Multiespiras — Isolação entre espiras
        payload_m = {
            "dados_gerais": {
                "titulo": "Orç Multi Papel Kg",
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "10",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
                "tipo_bobina": "multiespiras",
                "tipo_bobinado": "imbricado",
            },
            "escopo_setores": ["condutor", "isolacao"],
            "escopo_itens": ["condutor_multiespira", "isolacao_condutores"],
            "geometria": {
                "fundo_condutor": str(self.condutor.id),
                "numero_espiras": "3",
                "condutores_por_espira": "2",
                "croqui_k": "1000",
                "croqui_j": "400",
                "croqui_l": "400",
                "ranhura_b": "25",
                "ranhura_c": "80",
            },
            "materiais": {"isolacao_condutores": str(self.papel_espiras.id)},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_m = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_m,
            content_type="application/json",
        )
        self.assertEqual(resp_m.status_code, 200, resp_m.content)
        data_m = resp_m.json()
        card_esp = next(c for c in data_m["cards_tecnicos"] if c["titulo"] == "Isolação entre espiras")
        # 10 bobinas × (3-1) interfaces × (2*1000 + 2*(400+400))/1000 = 10 × 2 × 3,6 = 72 m ÷ 25 m/kg = 2,88 kg
        self.assertEqual(card_esp["valor_principal"], "2,88 kg")
        linha_esp = next(
            i
            for s in data_m["financeiro"]["setores_resumo"]
            for i in s["itens_quantificados"]
            if i["item_id"] == "isolacao_condutores"
        )
        self.assertEqual(linha_esp["qtd_calc_fmt"], "2,88 kg")
        self.assertEqual(linha_esp["qtd_rec_fmt"], "2,88 kg")
        # 2,88 kg × R$ 80,00 = R$ 230,40
        self.assertEqual(linha_esp["subtotal_rec_fmt"], "R$ 230,40")


class OrcamentoRanhuraTipo2Tests(TestCase):
    """Verifica consumo do contorno Tipo 2 no orçamento vinculado e fluxo independente sem máquina."""

    def test_orcamento_vinculado_consome_mesmo_contorno_tipo_2_e_fluxo_sem_vinculo(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import (
            Cliente,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
        )
        from materiais.models import Condutor

        user = get_user_model().objects.create_user(username="orc_r2_user", password="x")
        self.client.force_login(user)

        cliente = Cliente.objects.create(nome="Cliente Orc R2")
        cond = Condutor.objects.create(
            codigo_material="ORC-R2-C1",
            nome="Condutor Orc R2",
            forma="retangular",
            largura_mm=Decimal("8"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("8.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        maq = Maquina.objects.create(numero_serie="ORC-MAQ-R2", cliente=cliente)
        DadosEstator.objects.create(maquina=maq, tipo_bobina="barra_roebel", tipo_bobinado="ondulado")
        geo = DadosGeometricosMaquina.objects.create(
            maquina=maq,
            tipo_ranhura="ranhura2",
            tipo_canal="duplo",
            ranhura_a=Decimal("70"),
            ranhura_b=Decimal("24"),
            ranhura_c=Decimal("60"),
            ranhura_d=Decimal("10"),
            ranhura_e=Decimal("8"),
            tipo_calco="trapezoidal",
            calco_a=Decimal("24"),
            calco_b=Decimal("8"),
            calco_c=Decimal("10"),
            calco_d=Decimal("500"),
        )

        payload_base = {
            "dados_gerais": {
                "titulo": "Orç Ranhura Tipo 2",
                "cliente": str(cliente.id),
                "maquina": str(maq.id),
                "tipo_planta": "usina",
                "quantidade_barras": "20",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["condutor"],
            "escopo_itens": ["condutor_fundo", "condutor_topo"],
            "geometria": {
                "fundo_condutor": str(cond.id),
                "topo_condutor": str(cond.id),
                "fundo_num_condutores": "10",
                "topo_num_condutores": "10",
                "fundo_a": "200", "fundo_b": "200", "fundo_c": "50", "fundo_d": "50", "fundo_l": "1000",
                "topo_a": "200", "topo_b": "200", "topo_c": "50", "topo_d": "50", "topo_l": "1000",
                "ranhura_b": "24", "ranhura_c": "60",
            },
            "materiais": {},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }

        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_base,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        ench = resp.json()["visualizacao"]["enchimento_ranhura"]
        self.assertTrue(ench["valido"])
        self.assertEqual(ench["tipo_ranhura"], "ranhura2")
        self.assertEqual(
            ench["contorno_ranhura"],
            [
                {"x": 8.0, "y": 0.0},
                {"x": 0.0, "y": 10.0},
                {"x": 0.0, "y": 70.0},
                {"x": 24.0, "y": 70.0},
                {"x": 24.0, "y": 10.0},
                {"x": 16.0, "y": 0.0},
            ],
        )

        # Tipo 2 sem E -> enchimento inválido com pendência, bobinagem avulsa preservada
        geo.ranhura_e = None
        geo.save(update_fields=["ranhura_e"])
        resp_inv = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_base,
            content_type="application/json",
        )
        self.assertEqual(resp_inv.status_code, 200)
        vis_inv = resp_inv.json()["visualizacao"]
        self.assertTrue(vis_inv["valido"])
        self.assertFalse(vis_inv["enchimento_ranhura"]["valido"])
        self.assertIn("Informe a largura da boca (E) para o Tipo 2", vis_inv["enchimento_ranhura"]["aviso"])

        geo.tipo_ranhura = "ranhura1"
        geo.ranhura_e = Decimal("25")
        geo.ranhura_f = Decimal("40")
        geo.save(update_fields=["tipo_ranhura", "ranhura_e", "ranhura_f"])
        resp_tipo_1 = self.client.post(
            reverse("orcamento:api_simular"), data=payload_base, content_type="application/json",
        )
        self.assertEqual(resp_tipo_1.status_code, 200, resp_tipo_1.content)
        ench_tipo_1 = resp_tipo_1.json()["visualizacao"]["enchimento_ranhura"]
        self.assertTrue(ench_tipo_1["valido"], ench_tipo_1)
        self.assertEqual(ench_tipo_1["largura_encaixe_mm"], 40)
        self.assertEqual(ench_tipo_1["contorno_ranhura"][1:3], [
            {"x": -8.0, "y": 10.0}, {"x": 0.0, "y": 10.0},
        ])

        # Sem máquina vinculada -> fluxo independente sem enchimento_ranhura
        payload_sem_maq = {
            **payload_base,
            "dados_gerais": {**payload_base["dados_gerais"], "maquina": ""},
        }
        resp_indep = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_sem_maq,
            content_type="application/json",
        )
        self.assertEqual(resp_indep.status_code, 200)
        self.assertTrue(resp_indep.json()["visualizacao"]["valido"])
        self.assertIsNone(resp_indep.json()["visualizacao"].get("enchimento_ranhura"))


class OrcamentoIsolacaoEntreColunasTests(TestCase):
    def test_orcamento_roebel_sem_condutor_calcula_metros_e_preserva_custo_manual(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import Cliente, Fornecedor, UnidadeMedida
        from materiais.models import Isolacao, PrecoFornecedorMaterial

        usuario = get_user_model().objects.create_user(username="tester_orc_iec")
        self.client.force_login(usuario)

        cliente = Cliente.objects.create(nome="Cliente IEC")
        fornecedor = Fornecedor.objects.create(nome="Fornecedor IEC")
        un_m, _ = UnidadeMedida.objects.get_or_create(simbolo="m", defaults={"nome": "Metro"})
        iso_col = Isolacao.objects.create(
            codigo_material="ORC-IEC-01",
            nome="Nomex Entre Colunas Orç",
            categoria="papel_filme",
            finalidades=["entre_colunas"],
            espessura_mm=Decimal("0.30"),
            largura_mm=Decimal("1000"),
            comprimento_rolo_m=Decimal("30"),
            metros_por_kg=Decimal("10"),
        )
        PrecoFornecedorMaterial.objects.create(
            material=iso_col,
            fornecedor=fornecedor,
            preco_unitario=Decimal("25.00"),
            unidade_preco=un_m,
            preferencial=True,
            ativo=True,
        )

        payload_sem_custo_manual = {
            "dados_gerais": {
                "titulo": "Orç Entre Colunas Sem Condutor",
                "cliente": str(cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "200",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
            },
            "escopo_setores": ["isolacao"],
            "escopo_itens": ["isolacao_entre_colunas"],
            "geometria": {
                "fundo_l": "1000", "fundo_a": "200", "fundo_b": "200", "fundo_c": "50", "fundo_d": "50",
                "feixe_largura_mm": "17",
                "feixe_altura_mm": "50",
                "ranhura_b": "24", "ranhura_c": "70",
            },
            "materiais": {"isolacao_entre_colunas": str(iso_col.id)},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }

        resp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_sem_custo_manual,
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        cards = {c["item_id"]: c for c in data["cards_tecnicos"]}
        self.assertIn("isolacao_entre_colunas", cards)
        card = cards["isolacao_entre_colunas"]
        self.assertEqual(card["valor_principal"], "12,48 m")
        self.assertEqual(card["etapa_fabricacao"], 2)
        self.assertTrue(any("11,44 m" in d for d in card["detalhes"]))
        # Sem quantidade manual, não gera custo automático inventado
        self.assertEqual(data["financeiro"]["total_calculado_fmt"], "—")

        # Com quantidade manual informada (ex.: 40 m), o custo comercial continua usando o valor manual!
        payload_com_manual = {
            **payload_sem_custo_manual,
            "itens_manuais": {"isolacao_entre_colunas": {"quantidade": "40", "observacao": "m manual"}},
        }
        resp_m = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_com_manual,
            content_type="application/json",
        )
        self.assertEqual(resp_m.status_code, 200, resp_m.content)
        data_m = resp_m.json()
        self.assertEqual(data_m["financeiro"]["total_calculado_fmt"], "R$ 1.000,00")
        cards_m = {c["item_id"]: c for c in data_m["cards_tecnicos"]}
        self.assertEqual(cards_m["isolacao_entre_colunas"]["valor_principal"], "12,48 m")

        # Em Multiespiras (e Cavalete), não emite card técnico de isolação entre colunas
        payload_mult = {
            **payload_sem_custo_manual,
            "dados_gerais": {
                **payload_sem_custo_manual["dados_gerais"],
                "tipo_bobina": "multiespiras",
                "tipo_bobinado": "cavalete",
                "quantidade_barras": "10",
            },
            "geometria": {
                "croqui_k": "1000", "croqui_j": "200", "croqui_l": "200",
                "feixe_largura_mm": "17", "feixe_altura_mm": "50",
            },
        }
        resp_mult = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_mult,
            content_type="application/json",
        )
        self.assertEqual(resp_mult.status_code, 200, resp_mult.content)
        self.assertFalse(any(c["item_id"] == "isolacao_entre_colunas" for c in resp_mult.json()["cards_tecnicos"]))


class ProcessoImpregnacaoOrcamentoTests(TestCase):
    """Valida tensão nominal, processo de impregnação, importação, simulação e custos em Orçamento."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import (
            Cliente,
            DadosEstator,
            Fornecedor,
            Maquina,
            MateriaisBobinagemRoebel,
            UnidadeMedida,
        )
        from materiais.models import (
            Condutor,
            Isolacao,
            PrecoFornecedorMaterial,
            ResinaVerniz,
            TipoFitaIsolante,
        )

        User = get_user_model()
        self.user = User.objects.create_user(username="orc_imp_user", password="123")
        self.client.force_login(self.user)

        self.un_m, _ = UnidadeMedida.objects.get_or_create(simbolo="m", defaults={"nome": "Metro"})
        self.un_kg, _ = UnidadeMedida.objects.get_or_create(simbolo="kg", defaults={"nome": "Quilo"})
        self.cliente = Cliente.objects.create(nome="Cliente Orc Imp")
        self.fornecedor = Fornecedor.objects.create(nome="Fornecedor Orc Imp")

        self.cond = Condutor.objects.create(
            codigo_material="ORC-IMP-COND",
            nome="Cobre Orc Imp",
            largura_mm=Decimal("5.00"),
            altura_mm=Decimal("2.00"),
            largura_isolacao_mm=Decimal("5.50"),
            altura_isolacao_mm=Decimal("2.50"),
            densidade_kg_m3=Decimal("8900"),
            ativo=True,
        )
        self.fita_prepreg = Isolacao.objects.create(
            codigo_material="ORC-IMP-PRE",
            nome="Prepreg 0,20 Orc",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("30"),
            ativo=True,
        )
        self.fita_mica_seca = Isolacao.objects.create(
            codigo_material="ORC-IMP-MS",
            nome="Mica Seca 0,20 Orc",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("30"),
            ativo=True,
        )
        self.resina_consol = ResinaVerniz.objects.create(
            codigo_material="ORC-IMP-CONS",
            nome="Resina Consolidação Orc",
            ativo=True,
        )
        self.resina_cy = ResinaVerniz.objects.create(
            codigo_material="ORC-IMP-CY",
            nome="Resina Impregnação CY Orc",
            ativo=True,
        )
        for mat_obj, preco_val, un_obj in (
            (self.cond, Decimal("100.00"), self.un_kg),
            (self.fita_prepreg, Decimal("10.00"), self.un_m),
            (self.fita_mica_seca, Decimal("10.00"), self.un_m),
            (self.resina_consol, Decimal("50.00"), self.un_kg),
            (self.resina_cy, Decimal("80.00"), self.un_kg),
        ):
            PrecoFornecedorMaterial.objects.create(
                material=mat_obj,
                fornecedor=self.fornecedor,
                preco_unitario=preco_val,
                unidade_preco=un_obj,
                preferencial=True,
                ativo=True,
            )

        self.maquina = Maquina.objects.create(
            numero_serie="ORC-IMP-MAQ-13800",
            cliente=self.cliente,
            tensao_v=Decimal("13800"),
        )
        DadosEstator.objects.create(
            maquina=self.maquina,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            processo_impregnacao="resin_rich",
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maquina,
            posicao="topo",
            condutor=self.cond,
            isolacao_principal=self.fita_prepreg,
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maquina,
            posicao="fundo",
            condutor=self.cond,
            isolacao_principal=self.fita_prepreg,
        )

    def _payload_base(self, **overrides_dg):
        dg = {
            "cliente": str(self.cliente.id),
            "tipo_planta": "usina",
            "quantidade_barras": "20",
            "sobressalente_bobinas": "0",
            "coeficiente_seguranca_bobinas": "1.10",
            "tipo_bobina": "barra_roebel",
            "tipo_bobinado": "ondulado",
            "tensao_nominal_v": "13800",
            "processo_impregnacao": "resin_rich",
            **overrides_dg,
        }
        return {
            "dados_gerais": dg,
            "escopo_setores": ["condutor", "isolacao", "quimicos"],
            "escopo_itens": [
                "condutor_fundo",
                "condutor_topo",
                "isolacao_principal",
                "consolidacao_condutores",
                "resina_impregnacao",
            ],
            "geometria": {
                "fundo_l": "1000", "fundo_a": "200", "fundo_b": "200", "fundo_c": "50", "fundo_d": "50",
                "fundo_num_condutores": "10", "fundo_condutor": str(self.cond.id),
                "topo_l": "1000", "topo_a": "200", "topo_b": "200", "topo_c": "50", "topo_d": "50",
                "topo_num_condutores": "10", "topo_condutor": str(self.cond.id),
                "ranhura_a": "80", "ranhura_b": "18.40", "ranhura_c": "70",
                "tipo_parametro_ranhura": "folga", "folga_ranhura": "0.80",
            },
            "materiais": {
                "isolacao_principal": str(self.fita_prepreg.id),
                "consolidacao_condutores": str(self.resina_consol.id),
                "resina_impregnacao": str(self.resina_cy.id),
            },
            "parametros": {"sobreposicao_iso_principal": "50.00"},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }

    def test_importacao_maquina_sugere_tensao_e_processo(self):
        resp = self.client.post(
            reverse("orcamento:api_importar_maquina"),
            data={"maquina_id": self.maquina.id, "cliente_id": self.cliente.id},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(Decimal(data["dados_gerais"]["tensao_nominal_v"]), Decimal("13800"))
        self.assertEqual(data["dados_gerais"]["processo_impregnacao"], "resin_rich")
        self.assertEqual(data["materiais"]["isolacao_principal"], str(self.fita_prepreg.id))

    def test_simulacao_e_salvamento_resin_rich_vs_vpi_e_escopo_sem_isolacao_principal(self):
        # 1. Simulação Resin Rich (13.800 V): 13 camadas, resina_impregnacao omitida do custo, consolidação mantida
        payload_rr = self._payload_base()
        resp_rr = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_rr,
            content_type="application/json",
        )
        self.assertEqual(resp_rr.status_code, 200, resp_rr.content)
        data_rr = resp_rr.json()
        cards_rr = {c["item_id"]: c for c in data_rr["cards_tecnicos"]}
        self.assertIn("isolacao_principal", cards_rr)
        self.assertTrue(any("13" in d and "3,38 mm" in d for d in cards_rr["isolacao_principal"]["detalhes"]))
        self.assertIn("consolidacao_condutores", cards_rr)
        self.assertNotIn("resina_impregnacao", cards_rr)

        itens_fin_rr = [
            linha["item_id"]
            for s in data_rr["financeiro"]["setores_resumo"]
            for linha in (s["itens_quantificados"] + s["itens_complementares"])
        ]
        self.assertIn("isolacao_principal", itens_fin_rr)
        self.assertIn("consolidacao_condutores", itens_fin_rr)
        self.assertNotIn("resina_impregnacao", itens_fin_rr)

        # 2. Simulação VPI (6.600 V) com Prepreg deve falhar com HTTP 400
        payload_incomp = self._payload_base(tensao_nominal_v="6600", processo_impregnacao="vpi")
        resp_incomp = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_incomp,
            content_type="application/json",
        )
        self.assertEqual(resp_incomp.status_code, 400)
        self.assertIn("isolacao_principal", resp_incomp.json().get("erros_campos", {}))

        # 3. Simulação VPI (6.600 V) com Mica Seca funciona e usa 9 camadas (menor consumo que Resin Rich)
        payload_vpi = self._payload_base(tensao_nominal_v="6600", processo_impregnacao="vpi")
        payload_vpi["materiais"]["isolacao_principal"] = str(self.fita_mica_seca.id)
        resp_vpi = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_vpi,
            content_type="application/json",
        )
        self.assertEqual(resp_vpi.status_code, 200, resp_vpi.content)
        data_vpi = resp_vpi.json()
        cards_vpi = {c["item_id"]: c for c in data_vpi["cards_tecnicos"]}
        self.assertTrue(any("9" in d and "3,60 mm" in d for d in cards_vpi["isolacao_principal"]["detalhes"]))
        self.assertEqual(cards_vpi["resina_impregnacao"]["valor_principal"], "Quantitativo pendente")

        # 4. Salvar e reabrir orçamento persiste tensao_nominal_v e processo_impregnacao
        from orcamento.models import Orcamento

        resp_save = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_rr,
            content_type="application/json",
        )
        self.assertEqual(resp_save.status_code, 201, resp_save.content)
        orc_id = resp_save.json()["id"]
        orc = Orcamento.objects.get(pk=orc_id)
        self.assertEqual(orc.tensao_nominal_v, Decimal("13800"))
        self.assertEqual(orc.processo_impregnacao, "resin_rich")

        # 5. Orçamento cujo escopo NÃO inclui isolacao_principal não exige tensão nem processo
        payload_fora_escopo = {
            "dados_gerais": {
                "cliente": str(self.cliente.id),
                "tipo_planta": "usina",
                "quantidade_barras": "10",
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "tensao_nominal_v": "",
                "processo_impregnacao": "",
            },
            "escopo_setores": ["quimicos"],
            "escopo_itens": ["consolidacao_condutores"],
            "geometria": {},
            "materiais": {"consolidacao_condutores": str(self.resina_consol.id)},
            "parametros": {},
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }
        resp_fora = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_fora_escopo,
            content_type="application/json",
        )
        self.assertEqual(resp_fora.status_code, 201, resp_fora.content)

    def test_estados_tecnicos_revestimento_mistura_duplicidade_e_subtotal_parcial(self):
        from cadastros.models import UnidadeMedida
        from materiais.models import ComponenteMistura, PrecoFornecedorMaterial, ResinaVerniz

        un_l, _ = UnidadeMedida.objects.get_or_create(simbolo="L", defaults={"nome": "Litro"})
        tinta_ac = ResinaVerniz.objects.create(
            codigo_material="ORC-TINTA-AC",
            nome="Tinta Anti-corona Orc",
            categoria_quimica=ResinaVerniz.CategoriaQuimica.TINTA,
            finalidades=[ResinaVerniz.Finalidade.CONDUTIVO],
            ativo=True,
        )
        PrecoFornecedorMaterial.objects.create(
            material=tinta_ac,
            fornecedor=self.fornecedor,
            preco_unitario=Decimal("200.00"),
            unidade_preco=un_l,
            preferencial=True,
            ativo=True,
        )

        # 1. POST adulterado enviando tinta anti-corona em resina_impregnacao é rejeitado (HTTP 400)
        payload_bad = self._payload_base(tensao_nominal_v="6600", processo_impregnacao="vpi")
        payload_bad["materiais"]["isolacao_principal"] = str(self.fita_mica_seca.id)
        payload_bad["materiais"]["resina_impregnacao"] = str(tinta_ac.id)
        resp_bad = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_bad,
            content_type="application/json",
        )
        self.assertEqual(resp_bad.status_code, 400)
        self.assertIn("resina_impregnacao", resp_bad.json().get("erros_campos", {}))

        # 2. Orçamento legado sem tensão/processo -> resina_cy provisória não fecha custo (subtotal_parcial=True),
        #    preservando custo dos itens não afetados (ex.: consolidação)
        payload_leg = self._payload_base(tensao_nominal_v="", processo_impregnacao="")
        resp_leg = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_leg,
            content_type="application/json",
        )
        self.assertEqual(resp_leg.status_code, 200, resp_leg.content)
        fin_leg = resp_leg.json()["financeiro"]
        self.assertTrue(fin_leg["subtotal_parcial"])
        self.assertGreaterEqual(fin_leg["qtd_pendentes_tecnicos"], 1)
        linhas_q = [i for s in fin_leg["setores_resumo"] for i in s["itens_quantificados"]]
        linhas_c = [i for s in fin_leg["setores_resumo"] for i in s["itens_complementares"]]
        self.assertTrue(any(i["item_id"] == "consolidacao_condutores" and i["contabilizado"] for i in linhas_q))
        self.assertTrue(any(i["item_id"] == "resina_impregnacao" and i["pendente_tecnico"] and not i["contabilizado"] for i in linhas_c))

        # 3. Mistura bicomponente válida em resina_consol: precifica SOMENTE componentes (nunca pacote + componentes)
        comp_a = ResinaVerniz.objects.create(
            codigo_material="ORC-CA", nome="Comp A",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA, ativo=True,
        )
        comp_b = ResinaVerniz.objects.create(
            codigo_material="ORC-CB", nome="Comp B",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA, ativo=True,
        )
        for c, pr in ((comp_a, Decimal("40.00")), (comp_b, Decimal("60.00"))):
            PrecoFornecedorMaterial.objects.create(
                material=c, fornecedor=self.fornecedor, preco_unitario=pr,
                unidade_preco=self.un_kg, preferencial=True, ativo=True,
            )
        ComponenteMistura.objects.create(sistema=self.resina_consol, componente=comp_a, papel="base_a", proporcao=Decimal("50"))
        ComponenteMistura.objects.create(sistema=self.resina_consol, componente=comp_b, papel="endurecedor_b", proporcao=Decimal("50"))

        payload_mix = self._payload_base()
        payload_mix["escopo_setores"] = ["quimicos", "condutivo_semicondutivo"]
        payload_mix["escopo_itens"] = ["consolidacao_condutores", "verniz_condutivo"]
        payload_mix["materiais"]["verniz_condutivo"] = str(tinta_ac.id)
        resp_mix = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_mix,
            content_type="application/json",
        )
        self.assertEqual(resp_mix.status_code, 200, resp_mix.content)
        fin_mix = resp_mix.json()["financeiro"]
        linhas_q_mix = [i for s in fin_mix["setores_resumo"] for i in s["itens_quantificados"]]
        linhas_c_mix = [i for s in fin_mix["setores_resumo"] for i in s["itens_complementares"]]
        # Apenas 2 linhas de componentes para consolidacao_condutores (sem 3ª linha de pacote completo)
        cons_lines = [i for i in linhas_q_mix if i["item_id"] == "consolidacao_condutores"]
        self.assertEqual(len(cons_lines), 2)
        # Revestimento anti-corona em L sem densidade fica pendente técnico -> subtotal_parcial=True
        self.assertTrue(fin_mix["subtotal_parcial"])
        self.assertTrue(any(i["item_id"] == "verniz_condutivo" and i["pendente_tecnico"] for i in linhas_c_mix))

        # 4. VPI com quantidade manual explícita para resina_impregnacao fecha o custo normalmente
        payload_vpi_man = self._payload_base(tensao_nominal_v="6600", processo_impregnacao="vpi")
        payload_vpi_man["materiais"]["isolacao_principal"] = str(self.fita_mica_seca.id)
        payload_vpi_man["itens_manuais"] = {"resina_impregnacao": {"quantidade": "10", "observacao": "kg manual"}}
        resp_vm = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_vpi_man,
            content_type="application/json",
        )
        self.assertEqual(resp_vm.status_code, 200, resp_vm.content)
        linhas_q_vm = [i for s in resp_vm.json()["financeiro"]["setores_resumo"] for i in s["itens_quantificados"]]
        self.assertTrue(any(i["item_id"] == "resina_impregnacao" and i["contabilizado"] for i in linhas_q_vm))
