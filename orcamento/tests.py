from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from materiais.models import ComponenteMistura, PrecoFornecedorMaterial, ResinaVerniz

from .custos import _montar_linhas_sistema_quimico
from .calculos.calculo_rapido_condutor import calcular_condutor_externo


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
        self.assertEqual(previa.status_code, 200)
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

    def test_filtragem_por_finalidade_listas_especificas_e_compatibilidade(self):
        url = reverse("orcamento:api_materiais")
        resp = self.client.get(
            url,
            {
                "listas": (
                    "mat_isolacao_principal,mat_isolacao_panqueca,"
                    "mat_isolacao_condutores,mat_iso_antiaderente,"
                    "mat_isolacao,chave_invalida_xyz"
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
                "mat_isolacao",
            },
        )

        ids_principal = self._ids(mats, "mat_isolacao_principal")
        ids_panqueca = self._ids(mats, "mat_isolacao_panqueca")
        ids_condutores = self._ids(mats, "mat_isolacao_condutores")
        ids_desmolde = self._ids(mats, "mat_iso_antiaderente")
        ids_generica = self._ids(mats, "mat_isolacao")

        # Sem duplicatas em nenhuma lista
        for lista in (ids_principal, ids_panqueca, ids_condutores, ids_desmolde):
            self.assertEqual(len(lista), len(set(lista)))

        # Mapeamento exato das 4 listas específicas
        self.assertEqual(
            set(ids_principal),
            {self.iso_principal.id, self.iso_dupla.id, self.iso_fallback_valido.id},
        )
        self.assertEqual(
            set(ids_panqueca),
            {self.iso_panqueca.id, self.iso_dupla.id},
        )
        self.assertEqual(
            set(ids_condutores),
            {self.iso_condutores.id, self.iso_entre_espiras.id},
        )
        self.assertEqual(set(ids_desmolde), {self.iso_desmolde.id})

        # Finalidades fora do mapeamento, inativos e sem classificação não aparecem
        excluidos = {
            self.iso_ranhura.id,
            self.iso_entre_fases.id,
            self.iso_cabeceira.id,
            self.iso_blindagem.id,
            self.iso_estrutural.id,
            self.iso_inativa.id,
            self.iso_sem_classificacao.id,
            self.iso_aplicacao_desconhecida.id,
        }
        for lista in (ids_principal, ids_panqueca, ids_condutores, ids_desmolde):
            self.assertTrue(excluidos.isdisjoint(lista))

        # Chave genérica mat_isolacao mantém compatibilidade (todos ativos, sem inativos)
        self.assertNotIn(self.iso_inativa.id, ids_generica)
        self.assertIn(self.iso_estrutural.id, ids_generica)
        self.assertIn(self.iso_sem_classificacao.id, ids_generica)

    def test_validacao_finalidade_em_simulacao_e_salvamento(self):
        from .models import Orcamento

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

        # Simulação rejeita material incompatível
        resp_sim = self.client.post(
            reverse("orcamento:api_simular"),
            data=payload_base,
            content_type="application/json",
        )
        self.assertEqual(resp_sim.status_code, 400)
        self.assertIn("isolacao_principal", resp_sim.json().get("erros_campos", {}))

        # Criação rejeita material incompatível e não grava parcialmente
        qtd_antes = Orcamento.objects.count()
        resp_criar = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_base,
            content_type="application/json",
        )
        self.assertEqual(resp_criar.status_code, 400)
        self.assertIn("isolacao_principal", resp_criar.json().get("erros_campos", {}))
        self.assertEqual(Orcamento.objects.count(), qtd_antes)

        # Sem seleção de material não gera erro de finalidade
        payload_vazio = {**payload_base, "materiais": {}}
        resp_vazio = self.client.post(
            reverse("orcamento:api_criar"),
            data=payload_vazio,
            content_type="application/json",
        )
        self.assertEqual(resp_vazio.status_code, 201)

    def test_edicao_orcamento_selecao_compativel_e_legada_incompativel(self):
        from .models import DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento

        # 1. Orçamento com seleção compatível
        orc_ok = Orcamento.objects.create(
            cliente=self.cliente,
            tipo_bobina="barra_roebel",
            escopo_setores=["isolacao"],
            escopo_itens=["isolacao_principal"],
        )
        DadosGeometricosRoebel.objects.create(orcamento=orc_ok)
        MateriaisOrcamentoRoebel.objects.create(
            orcamento=orc_ok,
            isolacao_principal=self.iso_principal,
        )
        resp_edit_ok = self.client.get(reverse("orcamento:editar", args=[orc_ok.id]))
        self.assertEqual(resp_edit_ok.status_code, 200)
        orc_data_ok = resp_edit_ok.context["initial_data"]["orcamento"]
        self.assertEqual(orc_data_ok["materiais"]["isolacao_principal"], str(self.iso_principal.id))
        self.assertEqual(orc_data_ok["selecoes_legadas"], {})

        # 2. Orçamento legado salvo com isolação incompatível
        orc_leg = Orcamento.objects.create(
            cliente=self.cliente,
            tipo_bobina="barra_roebel",
            escopo_setores=["isolacao"],
            escopo_itens=["isolacao_principal"],
        )
        DadosGeometricosRoebel.objects.create(orcamento=orc_leg)
        MateriaisOrcamentoRoebel.objects.create(
            orcamento=orc_leg,
            isolacao_principal=self.iso_estrutural,
        )

        resp_edit_leg = self.client.get(reverse("orcamento:editar", args=[orc_leg.id]))
        self.assertEqual(resp_edit_leg.status_code, 200)
        orc_data_leg = resp_edit_leg.context["initial_data"]["orcamento"]
        self.assertEqual(
            orc_data_leg["materiais"]["isolacao_principal"], str(self.iso_estrutural.id)
        )
        self.assertIn("isolacao_principal", orc_data_leg["selecoes_legadas"])
        self.assertEqual(
            orc_data_leg["selecoes_legadas"]["isolacao_principal"]["id"],
            self.iso_estrutural.id,
        )

        # Tentar salvar mantendo seleção legada incompatível é bloqueado
        payload_leg = {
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
            "materiais": {"isolacao_principal": str(self.iso_estrutural.id)},
            "parametros": {},
            "itens_manuais": {},
        }
        resp_bloqueado = self.client.post(
            reverse("orcamento:api_salvar", args=[orc_leg.id]),
            data=payload_leg,
            content_type="application/json",
        )
        self.assertEqual(resp_bloqueado.status_code, 400)
        self.assertIn("isolacao_principal", resp_bloqueado.json().get("erros_campos", {}))

        # Ao substituir por material válido, o salvamento passa
        payload_corrigido = {
            **payload_leg,
            "materiais": {"isolacao_principal": str(self.iso_principal.id)},
        }
        resp_salvo = self.client.post(
            reverse("orcamento:api_salvar", args=[orc_leg.id]),
            data=payload_corrigido,
            content_type="application/json",
        )
        self.assertEqual(resp_salvo.status_code, 200)
        orc_leg.materiais_roebel.refresh_from_db()
        self.assertEqual(orc_leg.materiais_roebel.isolacao_principal_id, self.iso_principal.id)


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

    def test_listas_especificas_de_fita_separam_finalidades_sem_fallback_categoria(self):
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
        self.assertEqual([m["id"] for m in mats["mat_fita_condutiva"]], [self.fita_condutiva.id])
        self.assertEqual([m["id"] for m in mats["mat_fita_semicondutiva"]], [self.fita_semicondutiva.id])
        self.assertEqual([m["id"] for m in mats["mat_fita_sacrificio"]], [self.fita_sacrificio.id])
        self.assertEqual([m["id"] for m in mats["mat_fita_acabamento"]], [self.fita_acabamento.id])
        self.assertEqual([m["id"] for m in mats["mat_cadarco"]], [self.fita_cadarco.id])

    def test_orcamento_rejeita_fita_incompativel_em_simulacao_e_salvamento(self):
        payload = {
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
        resp_sim = self.client.post(
            reverse("orcamento:api_simular"), data=payload, content_type="application/json"
        )
        self.assertEqual(resp_sim.status_code, 400)
        self.assertIn("fita_condutiva", resp_sim.json().get("erros_campos", {}))

        resp_criar = self.client.post(
            reverse("orcamento:api_criar"), data=payload, content_type="application/json"
        )
        self.assertEqual(resp_criar.status_code, 400)
        self.assertIn("fita_condutiva", resp_criar.json().get("erros_campos", {}))
