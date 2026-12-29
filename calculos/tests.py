from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from unittest.mock import patch
from django.urls import reverse

from cadastros.models import (
    Cliente,
    DadosEstator,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
)
from materiais.models import Isolacao


class BobinagemCalculoTests(SimpleTestCase):
    CONDUTOR = {
        "codigo": "TESTE-10X2",
        "nome": "Condutor retangular de teste",
        "forma": "retangular",
        "largura_mm": Decimal("10"),
        "altura_mm": Decimal("2"),
        "largura_isolacao_mm": Decimal("10.4"),
        "altura_isolacao_mm": Decimal("2.4"),
        "densidade_kg_m3": Decimal("8960"),
    }
    ISOLACAO_ESPIRAS = {
        "nome": "Fita entre espiras",
        "largura_mm": Decimal("10"),
        "espessura_mm": Decimal("0.2"),
        "comprimento_rolo_m": Decimal("50"),
    }
    ISOLACAO_PANQUECA = {
        "nome": "Fita de panqueca",
        "largura_mm": Decimal("25"),
        "espessura_mm": Decimal("0.2"),
        "comprimento_rolo_m": Decimal("2"),
    }

    def _multiespiras(self, espiras=3, iso_espiras=None, panqueca=None, sobreposicao="50", armalon=None, protecao=None, parametros=None, **materiais):
        from calculos.calculos.bobina_multiespira import BobinaMultiespira

        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            return BobinaMultiespira(
                dados_estator={
                    "numero_bobinas": 2,
                    "numero_condutores_por_espira": 2,
                    "numero_espiras_por_bobina": espiras,
                },
                dados_geometricos={"ranhura_b": "40", "ranhura_c": "60"},
                dados_croqui={"A": "20", "L": "100", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_espiras=iso_espiras,
                iso_panqueca=panqueca,
                armalon_adesivado=armalon,
                protecao_forma_sem_adesivo=protecao,
                parametros={"sobreposicao_iso_panqueca_pct": sobreposicao, **(parametros or {})},
                **materiais,
            )

    def _roebel(
        self,
        construcao="simples",
        n_condutores=12,
        n_transposicao=24,
        comprimento_transposicao_mm=Decimal("40"),
        iso_colunas=None,
        armalon=None,
        protecao=None,
        parametros=None,
        iso_condutores=None,
        **materiais,
    ):
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada

        mat_transp = (
            {
                "nome": "Fita de transposição",
                "espessura_mm": "0.15",
                "largura_mm": "914",
                "comprimento_rolo_m": "30",
            }
            if iso_condutores is None
            else iso_condutores
        )
        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            return BarraRoebelOndulada(
                dados_estator={"numero_barras": 2, "numero_condutores_barra": n_condutores},
                dados_geometricos={"ranhura_b": "25", "ranhura_c": "60"},
                dados_croqui={"L": "100", "A": "20", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_condutores=mat_transp,
                isolacao_entre_colunas=iso_colunas,
                armalon_adesivado=armalon,
                protecao_forma_sem_adesivo=protecao,
                tipo_construcao=construcao,
                comprimento_transposicao_mm=comprimento_transposicao_mm,
                n_transposicao=n_transposicao,
                parametros=parametros,
                **materiais,
            )

    def test_panqueca_usa_sobreposicao_perimetro_comprimento_e_rolos(self):
        calculo = self._multiespiras(
            iso_espiras=self.ISOLACAO_ESPIRAS,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        resultado = calculo.resultado_iso_panqueca
        voltas = calculo.comprimento_isolado_mm / Decimal("12.5")
        metros_por_bobina = voltas * calculo.perimetro_med_reta_mm / Decimal("1000")

        self.assertTrue(resultado["calculavel"])
        self.assertEqual(resultado["sobreposicao_pct"], Decimal("50"))
        self.assertEqual(resultado["camadas"], Decimal("1"))
        self.assertEqual(resultado["metros_barra"], metros_por_bobina)
        self.assertEqual(resultado["metros_total"], metros_por_bobina * 2)
        self.assertEqual(
            resultado["metros_total_margem"],
            metros_por_bobina * 2 * Decimal("1.1"),
        )
        self.assertEqual(resultado["rolos_total_margem"], 3)

    def test_panqueca_rejeita_sobreposicao_invalida_e_material_sem_largura(self):
        for percentual in ("-1", "100", "120", "NaN"):
            with self.subTest(percentual=percentual):
                calculo = self._multiespiras(
                    panqueca=self.ISOLACAO_PANQUECA,
                    sobreposicao=percentual,
                )
                self.assertFalse(calculo.resultado_iso_panqueca["calculavel"])
                self.assertTrue(calculo.resultado_iso_panqueca["motivo_indisponivel"])

        sem_largura = {"nome": "Material incompleto", "espessura_mm": "0.2"}
        calculo = self._multiespiras(panqueca=sem_largura)
        self.assertFalse(calculo.resultado_iso_panqueca["calculavel"])
        self.assertIn("Largura", calculo.resultado_iso_panqueca["motivo_indisponivel"])

    def test_espiras_calculam_interfaces_e_nao_usam_panqueca_como_fallback(self):
        uma_espira = self._multiespiras(
            espiras=1,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertEqual(uma_espira.resultado_iso_espiras["metros_total"], Decimal("0"))

        tres_espiras = self._multiespiras(
            espiras=3,
            iso_espiras=self.ISOLACAO_ESPIRAS,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertEqual(
            tres_espiras.resultado_iso_espiras["metros_total"],
            Decimal("2") * tres_espiras.comprimento_espira_media_mm * Decimal("2") / Decimal("1000"),
        )

        sem_material_entre_espiras = self._multiespiras(
            espiras=3,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertFalse(sem_material_entre_espiras.resultado_iso_espiras["calculavel"])
        self.assertTrue(sem_material_entre_espiras.resultado_iso_panqueca["calculavel"])

    def test_roebel_transposicao_defaults_quantitativo_e_alturas_simples_dupla(self):
        simples = self._roebel(comprimento_transposicao_mm=Decimal("40"), n_transposicao=24)
        dupla = self._roebel(construcao="dupla", comprimento_transposicao_mm=Decimal("40"), n_transposicao=24)

        self.assertEqual(simples.comprimento_transposicao_mm, Decimal("40"))
        self.assertEqual(simples.n_transposicao, 24)
        # 2 barras × 24 = 48 peças; piso(914/40)=22; teto(48/22)=3 tiras; 3×16/1000=0,048 m
        self.assertEqual(simples.resultado_iso_transposicao["pecas_por_tira"], 22)
        self.assertEqual(simples.resultado_iso_transposicao["tiras_necessarias"], 3)
        self.assertEqual(simples.resultado_iso_transposicao["metros_total"], Decimal("0.048"))
        self.assertEqual(dupla.resultado_iso_transposicao["metros_total"], Decimal("0.048"))
        self.assertEqual(
            simples.altura_feixe_reta_mm,
            simples.altura_feixe_reta_simples_mm,
        )
        self.assertEqual(
            dupla.altura_feixe_reta_mm - simples.altura_feixe_reta_mm,
            Decimal("2.4") + Decimal("2") * Decimal("0.15"),
        )
        self.assertEqual(dupla.altura_barra_isolada_reta_mm, dupla.altura_feixe_reta_mm + 2 * dupla.parede_isolacao_mm)
        self.assertEqual(dupla.perimetro_med_reta_mm, 2 * (dupla.altura_media_reta_mm + dupla.largura_media_mm))

        # Separação entre geometria e consumo: ausência de parâmetros de corte não invalida a geometria Roebel
        sem_consumo = self._roebel(
            comprimento_transposicao_mm=None,
            n_transposicao=None,
            iso_condutores={"nome": "Fita só espessura", "espessura_mm": "0.15"},
        )
        self.assertTrue(sem_consumo.geometria_valida)
        self.assertEqual(sem_consumo.altura_feixe_reta_mm, simples.altura_feixe_reta_mm)
        self.assertFalse(sem_consumo.resultado_iso_transposicao["calculavel"])
        self.assertIsNone(sem_consumo.n_transposicao)

        # 2 barras × 7 = 14 peças; teto(14/22)=1 tira; 1×16/1000=0,016 m
        editado = self._roebel(n_transposicao=7)
        self.assertEqual(editado.n_transposicao, 7)
        self.assertEqual(editado.resultado_iso_transposicao["tiras_necessarias"], 1)
        self.assertEqual(editado.resultado_iso_transposicao["metros_total"], Decimal("0.016"))

    def test_roebel_svg_distribui_total_sem_adicionar_condutores(self):
        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem

        for construcao, faixas_esperadas in (("simples", 2), ("dupla", 4)):
            with self.subTest(construcao=construcao):
                calculo = self._roebel(construcao=construcao, iso_colunas={"espessura_mm": "0.3"})
                visual = construir_visualizacao_bobinagem({
                    "status": "ok",
                    "is_multiespira": False,
                    "fundo": calculo,
                    "topo": None,
                    "barras_iguais": True,
                })
                secao = visual["secoes"][0]
                self.assertTrue(secao["valido"])
                self.assertEqual(len(secao["condutores"]), 12)
                self.assertEqual(sum(i["tipo"] == "transposicao" for i in secao["isolacoes"]), faixas_esperadas)
                self.assertEqual(sum(i["tipo"] == "entre_colunas" for i in secao["isolacoes"]), 1)
                self.assertEqual(secao["espiras"], 1)
                self.assertEqual(secao["condutor"]["codigo"], "TESTE-10X2")

    def test_roebel_contagens_invalidas_nao_geram_distribuicao_parcial(self):
        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem

        calculo = self._roebel(construcao="dupla", n_condutores=3)
        visual = construir_visualizacao_bobinagem({
            "status": "ok",
            "is_multiespira": False,
            "fundo": calculo,
            "topo": None,
            "barras_iguais": True,
        })
        self.assertFalse(visual["valido"])
        self.assertEqual(visual["secoes"][0]["condutores"], [])
        self.assertIn("N par", visual["secoes"][0]["aviso"])

        transposicao_invalida = self._roebel(n_transposicao=-1)
        self.assertFalse(transposicao_invalida.resultado_iso_transposicao["calculavel"])
        self.assertTrue(any(p["tipo"] == "erro" for p in transposicao_invalida.pendencias))

        material_colunas_incompleto = self._roebel(iso_colunas={"espessura_mm": "0"})
        self.assertFalse(material_colunas_incompleto.geometria_valida)
        self.assertIn("espessura positiva", material_colunas_incompleto.motivo_geometria_invalida)

        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem
        isolacao_espiras_incompleta = self._multiespiras(
            espiras=3,
            iso_espiras={"nome": "Isolação sem espessura"},
        )
        visual_multi = construir_visualizacao_bobinagem({
            "status": "ok",
            "is_multiespira": True,
            "fundo": isolacao_espiras_incompleta,
            "topo": None,
            "barras_iguais": True,
        })
        self.assertFalse(visual_multi["valido"])
        self.assertIn("espessura positiva", visual_multi["aviso"])


    def test_armalon_duplo_usa_geometrias_nua_e_isolada_nos_dois_tipos(self):
        material = {"nome": "Manta", "largura_mm": "1000", "comprimento_rolo_m": "10"}
        multi = self._multiespiras(armalon=material, protecao=material)
        roebel = self._roebel(armalon=material, protecao=material)

        for calculo in (multi, roebel):
            nua = calculo.resultado_protecao_forma_sem_adesivo
            isolada = calculo.resultado_armalon
            self.assertTrue(nua["calculavel"])
            self.assertTrue(isolada["calculavel"])
            self.assertEqual(nua["largura_tira_mm"], calculo.largura_feixe_mm)
            self.assertEqual(nua["altura_tira_mm"], calculo.altura_feixe_reta_mm)
            self.assertEqual(isolada["largura_tira_mm"], calculo.largura_barra_isolada_mm)
            self.assertEqual(isolada["altura_tira_mm"], calculo.altura_barra_isolada_reta_mm)
            self.assertGreater(isolada["largura_tira_mm"], nua["largura_tira_mm"])
            self.assertGreater(isolada["altura_tira_mm"], nua["altura_tira_mm"])

    def test_tinta_e_resina_para_consolidacao_sao_independentes(self):
        resina = {"nome": "Resina", "quantidade_embalagem": "1"}
        tinta = {"nome": "Tinta", "quantidade_embalagem": "1"}
        calculo = self._multiespiras(
            consolidacao_condutores=resina,
            tinta_acabamento=tinta,
            parametros={"resina_consolidacao_gramas_bobina": "100", "tinta_gramas_bobina": "25"},
        )

        self.assertEqual(calculo.resultado_resina_consolidacao["material"], resina)
        self.assertEqual(calculo.resultado_tinta["material"], tinta)
        self.assertEqual(calculo.resultado_resina_consolidacao["kg_total"], Decimal("0.2"))
        self.assertEqual(calculo.resultado_tinta["kg_total"], Decimal("0.05"))

    def test_quimicos_usam_explosao_compartilhada_e_respeitam_proporcao_da_massa(self):
        material = {
            "nome": "Resina A + Endurecedor B",
            "proporcao_mistura": "100:25",
            "quantidade_embalagem": "1",
        }
        multi = self._multiespiras(
            consolidacao_condutores=material,
            tinta_acabamento=material,
            verniz_condutivo=material,
            verniz_semicondutivo=material,
            resina_cy=material,
            resina_f=material,
            massa_condutiva=material,
        )
        roebel = self._roebel(
            consolidacao_condutores=material,
            tinta_acabamento=material,
            verniz_condutivo=material,
            resina_cy=material,
            resina_f=material,
            massa_condutiva=material,
        )

        resultados = [
            multi.resultado_resina_consolidacao, multi.resultado_tinta,
            multi.resultado_verniz_condutivo,
            multi.resultado_resina_cy, multi.resultado_resina_f, multi.resultado_massa_condutiva,
            roebel.resultado_resina_consolidacao, roebel.resultado_tinta,
            roebel.resultado_verniz_condutivo, roebel.resultado_resina_cy,
            roebel.resultado_resina_f, roebel.resultado_massa_condutiva,
        ]
        for resultado in resultados:
            self.assertTrue(resultado["calculavel"])
            componentes = resultado["componentes"]
            self.assertEqual(len(componentes), 2)
            self.assertEqual(
                componentes[1]["kg_total"] / componentes[0]["kg_total"],
                Decimal("0.25"),
            )


class MantaAntiaderenteTests(SimpleTestCase):
    MATERIAL = {"nome": "Manta de teste", "largura_mm": "1000", "comprimento_rolo_m": "30"}

    def _calcular(self, n_pernas, n_pecas, comprimento_tira="1000", material=None):
        from calculos.calculos.armalon import calcular_manta_antiaderente

        return calcular_manta_antiaderente(
            material=material or self.MATERIAL,
            largura_rolo_mm=(material or self.MATERIAL).get("largura_mm"),
            comprimento_rolo_m=(material or self.MATERIAL).get("comprimento_rolo_m"),
            largura_secao_mm="20",
            altura_secao_mm="80",
            comprimento_tira_mm=comprimento_tira,
            n_pernas=n_pernas,
            n_pecas=n_pecas,
            fator_margem="1",
        )

    def test_rendimento_de_referencia_multiespira_e_roebel(self):
        multiespira = self._calcular(n_pernas=2, n_pecas=75)
        roebel = self._calcular(n_pernas=1, n_pecas=150)

        self.assertEqual(multiespira["pares_rolinhos_por_rolo"], 10)
        self.assertEqual(multiespira["sobra_largura_rolo_mm"], Decimal("0"))
        self.assertEqual(multiespira["tiras_por_rolinho"], 30)
        self.assertEqual(multiespira["tiras_por_rolo_cada_lado"], 300)
        self.assertEqual(multiespira["pecas_por_rolo"], 75)
        self.assertEqual(multiespira["metros_barra"], Decimal("0.4"))
        self.assertEqual(multiespira["metros_total"], Decimal("30.0"))
        self.assertEqual(multiespira["rolos_total"], 1)

        self.assertEqual(roebel["tiras_por_peca_cada_lado"], 2)
        self.assertEqual(roebel["pecas_por_rolo"], 150)
        self.assertEqual(roebel["metros_barra"], Decimal("0.2"))
        self.assertEqual(roebel["metros_total"], Decimal("30.0"))
        self.assertEqual(roebel["rolos_total"], 1)

    def test_corte_descarta_ponta_e_rejeita_dimensoes_inviaveis(self):
        perda_ponta = self._calcular(n_pernas=1, n_pecas=1, comprimento_tira="1700")
        self.assertEqual(perda_ponta["tiras_por_rolinho"], 17)

        largura_insuficiente = self._calcular(
            n_pernas=1,
            n_pecas=1,
            material={"nome": "Rolo estreito", "largura_mm": "99", "comprimento_rolo_m": "30"},
        )
        self.assertFalse(largura_insuficiente["calculavel"])
        self.assertIn("menor que a soma", largura_insuficiente["motivo_indisponivel"])

        tira_maior_que_rolo = self._calcular(n_pernas=1, n_pecas=1, comprimento_tira="30001")
        self.assertFalse(tira_maior_que_rolo["calculavel"])
        self.assertIn("excede o comprimento", tira_maior_que_rolo["motivo_indisponivel"])

    def test_sem_comprimento_de_rolo_mantem_metros_e_omita_rolos(self):
        material = {"nome": "Rolo sem comprimento", "largura_mm": "1000", "comprimento_rolo_m": None}
        resultado = self._calcular(n_pernas=2, n_pecas=3, material=material)

        self.assertTrue(resultado["calculavel"])
        self.assertGreater(resultado["metros_total"], 0)
        self.assertEqual(resultado["tiras_por_rolinho"], 0)
        self.assertEqual(resultado["tiras_por_rolo_cada_lado"], 0)
        self.assertEqual(resultado["pecas_por_rolo"], 0)
        self.assertEqual(resultado["rolos_total"], 0)
        self.assertIn("Comprimento do rolo", resultado["aviso"])

    def test_consolida_fracoes_de_rolo_por_material_antes_do_arredondamento(self):
        from types import SimpleNamespace
        from calculos.calculos.compilador import CompiladorCalculos

        material_compartilhado = object()

        def lado(material, fracao):
            return SimpleNamespace(
                resultado_armalon={
                    "calculavel": True,
                    "material": material,
                    "fracao_rolos_total": Decimal(fracao),
                    "fracao_rolos_margem": Decimal(fracao),
                    "rolos_total": 1,
                    "rolos_total_margem": 1,
                    "tiras_total_cada_lado": 4,
                    "pecas_por_rolo": 75,
                },
                resultado_resina_consolidacao={},
            )

        mesmo_material = CompiladorCalculos._consolidar_fundo_topo(
            lado(material_compartilhado, "0.4"),
            lado(material_compartilhado, "0.4"),
        )
        self.assertEqual(mesmo_material["armalon_rolos_total"], 1)
        self.assertEqual(mesmo_material["armalon_rolos_margem"], 1)
        self.assertEqual(mesmo_material["armalon_tiras_total_cada_lado"], 8)
        self.assertEqual(mesmo_material["armalon_pecas_por_rolo"], 75)

        materiais_distintos = CompiladorCalculos._consolidar_fundo_topo(
            lado(object(), "0.4"),
            lado(object(), "0.4"),
        )
        self.assertEqual(materiais_distintos["armalon_rolos_total"], 2)

    def test_calculadoras_multiespira_e_roebel_usam_o_modulo_compartilhado(self):
        from calculos.calculos.bobina_multiespira import BobinaMultiespira
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada

        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            armalon = self.MATERIAL
            multi = BobinaMultiespira(
                dados_estator={"numero_bobinas": 2, "numero_condutores_por_espira": 2, "numero_espiras_por_bobina": 3},
                dados_geometricos={"ranhura_b": "40", "ranhura_c": "60"},
                dados_croqui={"A": "20", "L": "100", "B": "20", "C": "0", "D": "0"},
                condutor=BobinagemCalculoTests.CONDUTOR,
                armalon_adesivado=armalon,
            )
            roebel = BarraRoebelOndulada(
                dados_estator={"numero_barras": 2, "numero_condutores_barra": 12},
                dados_geometricos={"ranhura_b": "25", "ranhura_c": "60"},
                dados_croqui={"L": "100", "A": "20", "B": "20", "C": "0", "D": "0"},
                condutor=BobinagemCalculoTests.CONDUTOR,
                armalon_adesivado=armalon,
            )

        self.assertTrue(multi.resultado_armalon["calculavel"])
        self.assertEqual(multi.resultado_armalon["n_pernas"], 2)
        self.assertEqual(multi.resultado_armalon["comprimento_tira_mm"], Decimal("120"))
        self.assertTrue(roebel.resultado_armalon["calculavel"])
        self.assertEqual(roebel.resultado_armalon["n_pernas"], 1)
        self.assertEqual(roebel.resultado_armalon["comprimento_tira_mm"], roebel.comprimento_isolado_mm)
        self.assertEqual(
            roebel.resultado_armalon["base_calculo"]["formula_comprimento_tira"],
            "parte reta + cabeceira A + cabeceira B",
        )

    def test_armalon_cavalete_usa_parte_reta_mais_250_mm(self):
        resultado = BobinagemCalculoTests()._multiespiras(
            armalon=self.MATERIAL,
            parametros={"tipo_bobinado": "cavalete"},
        ).resultado_armalon

        self.assertTrue(resultado["calculavel"])
        self.assertEqual(resultado["comprimento_tira_mm"], Decimal("350"))
        self.assertEqual(
            resultado["base_calculo"]["formula_comprimento_tira"],
            "parte_reta + 250 mm (regra da bobina Cavalete)",
        )


class VariacoesBobinaCalculationTests(SimpleTestCase):
    def test_comprimento_por_tamanho_cavalete_e_sobressalente_na_maior(self):
        from calculos.calculos.variacoes_bobina import preparar_variacoes_bobina

        cabec_list = [1410, 1485, 1755, 1970, 2220]
        variacoes = [
            {
                "passo": str(indice),
                "quantidade": 1,
                "parte_reta_mm": 1150,
                "cabeceira_a_mm": cab,
                "ponta_mm": 0,
            }
            for indice, cab in enumerate(cabec_list, start=1)
        ]
        resultado = preparar_variacoes_bobina(
            variacoes,
            total_bobinas=5,
            sobressalentes=2,
            tipo_bobinado="cavalete",
            espiras_por_bobina=1,
        )

        self.assertEqual(
            [item["comprimento_espira_media_mm"] for item in resultado],
            [Decimal("5120"), Decimal("5270"), Decimal("5810"), Decimal("6240"), Decimal("6740")],
        )
        self.assertEqual([item["quantidade_total"] for item in resultado], [1, 1, 1, 1, 3])
        self.assertEqual(sum(item["quantidade_total"] for item in resultado), 7)


class QuimicosCompartilhadosTests(SimpleTestCase):
    def test_parseia_proporcoes_e_rejeita_entrada_invalida(self):
        from calculos.calculos.quimicos import parsear_proporcao_mistura

        self.assertEqual(parsear_proporcao_mistura("100,0 : 40,0"), [Decimal("100.0"), Decimal("40.0")])
        self.assertEqual(parsear_proporcao_mistura("100/25/5"), [Decimal("100"), Decimal("25"), Decimal("5")])
        self.assertEqual(parsear_proporcao_mistura("0:1"), [])
        self.assertEqual(parsear_proporcao_mistura("100:x"), [])
        self.assertEqual(parsear_proporcao_mistura("100"), [])

    def test_explode_proporcao_cadastrada_com_massa_margem_e_embalagens(self):
        from calculos.calculos.quimicos import explodir_componentes_quimico

        material = {
            "nome": "Resina A + Endurecedor B",
            "componentes_mistura": [
                {"proporcao": "100", "papel": "resina", "componente": {
                    "pk": 11, "codigo_material": "Q-A", "nome": "Resina A", "quantidade_embalagem": "0.4",
                }},
                {"proporcao": "25", "papel": "endurecedor", "componente": {
                    "pk": 12, "codigo_material": "Q-B", "nome": "Endurecedor B", "quantidade_embalagem": "0.2",
                }},
            ],
        }
        resultado = explodir_componentes_quimico(material, Decimal("1"), Decimal("1.25"))

        self.assertEqual([item["kg_total"] for item in resultado], [Decimal("0.8"), Decimal("0.2")])
        self.assertEqual([item["kg_total_margem"] for item in resultado], [Decimal("1.00"), Decimal("0.25")])
        self.assertEqual([item["embalagens_total"] for item in resultado], [2, 1])
        self.assertEqual([item["embalagens_total_margem"] for item in resultado], [3, 2])
        self.assertEqual([item["material_id"] for item in resultado], [11, 12])

    def test_fallback_cria_componentes_sinteticos_a_partir_da_proporcao(self):
        from calculos.calculos.quimicos import explodir_componentes_quimico

        material = {"nome": "Resina A + Endurecedor B", "proporcao_mistura": "100:25"}
        resultado = explodir_componentes_quimico(material, Decimal("1.25"), Decimal("1.5"))

        self.assertEqual([item["nome"] for item in resultado], ["Resina A", "Endurecedor B"])
        self.assertEqual([item["papel"] for item in resultado], ["resina", "endurecedor"])
        self.assertEqual([item["kg_total"] for item in resultado], [Decimal("1.00"), Decimal("0.25")])
        self.assertEqual([item["kg_total_margem"] for item in resultado], [Decimal("1.2"), Decimal("0.30")])
        self.assertTrue(all(item["material_id"] is None for item in resultado))
        self.assertTrue(all(item["origem"] == "proporcao_mistura" for item in resultado))


class ListaMateriaisExcelTests(SimpleTestCase):
    def test_coleta_novos_materiais_e_explode_componentes_quimicos(self):
        from calculos.services.lista_materiais_excel import coletar_itens_lista_materiais

        calculos = {
            "is_multiespira": True,
            "fundo": {
                "protecao_forma_sem_adesivo": {"nome": "Manta sem adesivo"},
                "resultado_protecao_forma_sem_adesivo": {
                    "calculavel": True, "metros_total": Decimal("3"), "metros_total_margem": Decimal("4"),
                },
                "consolidacao_condutores": {"nome": "Resina"},
                "resultado_resina_consolidacao": {
                    "calculavel": True, "kg_total": Decimal("1"), "kg_total_margem": Decimal("1.1"),
                },
                "tinta_acabamento": {"nome": "Sistema de tinta"},
                "resultado_tinta": {
                    "calculavel": True, "kg_total": Decimal("1"), "kg_total_margem": Decimal("1.2"),
                    "componentes": [
                        {"nome": "Base", "codigo_material": "T-A", "papel": "resina",
                         "kg_total": Decimal("0.8"), "kg_total_margem": Decimal("0.96")},
                        {"nome": "Endurecedor", "codigo_material": "T-B", "papel": "endurecedor",
                         "kg_total": Decimal("0.2"), "kg_total_margem": Decimal("0.24")},
                    ],
                },
            },
        }

        itens = coletar_itens_lista_materiais(calculos)
        por_nome = {item["material"]: item for item in itens}

        self.assertIn("Manta sem adesivo", por_nome)
        self.assertIn("Resina", por_nome)
        self.assertIn("Base", por_nome)
        self.assertIn("Endurecedor", por_nome)
        self.assertIn("Armalon sem adesivo", " ".join(por_nome["Manta sem adesivo"]["aplicacoes"]))
        self.assertIn("Resina para consolidação", " ".join(por_nome["Resina"]["aplicacoes"]))
        self.assertIn("Tinta", " ".join(por_nome["Base"]["aplicacoes"]))
        self.assertNotIn("Iso 3004", " ".join(
            aplicacao for item in itens for aplicacao in item["aplicacoes"]
        ))
        self.assertNotIn('Barra roscada 1"', por_nome)
        self.assertNotIn('Porca 1"', por_nome)

    def test_barra_roscada_1_e_porca_1_roebel_por_lote_no_excel_e_memoria(self):
        from io import BytesIO
        from types import SimpleNamespace
        from openpyxl import load_workbook
        from calculos.calculos.memoria_calculo import construir_memoria_ferramentas
        from calculos.services.lista_materiais_excel import (
            coletar_itens_lista_materiais,
            gerar_lista_materiais_excel,
        )
        from materiais.models import Condutor
        from maquinas.prontuario.fabricacao import calcular_ferramentas_automaticas

        calculos_roebel = {
            "is_multiespira": False,
            "quantidade_barras_considerada": 120,
            "fundo": {},
            "topo": {},
            "consolidado": {},
        }

        # 120 barras -> ceil(120 / 50) = 3 lotes -> 18 barras roscadas 1" e 288 porcas 1" (sem margem)
        itens = coletar_itens_lista_materiais(calculos_roebel)
        por_nome = {item["material"]: item for item in itens}
        self.assertIn('Barra roscada 1"', por_nome)
        self.assertIn('Porca 1"', por_nome)
        self.assertEqual(por_nome['Barra roscada 1"']["quantidade"], Decimal("18"))
        self.assertEqual(por_nome['Barra roscada 1"']["recomendada"], Decimal("18"))
        self.assertEqual(por_nome['Barra roscada 1"']["unidade"], "un.")
        self.assertEqual(por_nome['Porca 1"']["quantidade"], Decimal("288"))
        self.assertEqual(por_nome['Porca 1"']["recomendada"], Decimal("288"))

        # Ajuste manual sobrescreve recomendada preservando quantidade automática calculada
        itens_manual = coletar_itens_lista_materiais(
            calculos_roebel,
            ferramentas=SimpleNamespace(cura_cond_barra_roscada_qtd=20, cura_cond_porca_qtd=300),
        )
        por_nome_m = {item["material"]: item for item in itens_manual}
        self.assertEqual(por_nome_m['Barra roscada 1"']["quantidade"], Decimal("18"))
        self.assertEqual(por_nome_m['Barra roscada 1"']["recomendada"], Decimal("20"))
        self.assertEqual(por_nome_m['Porca 1"']["quantidade"], Decimal("288"))
        self.assertEqual(por_nome_m['Porca 1"']["recomendada"], Decimal("300"))

        # Planilha Excel gerada contém as duas linhas com valores numéricos
        conteudo = gerar_lista_materiais_excel(calculos_roebel, "OS-ROEBEL-FIX")
        wb = load_workbook(BytesIO(conteudo))
        ws = wb.active
        linhas = {ws.cell(row=r, column=2).value: (ws.cell(row=r, column=3).value, ws.cell(row=r, column=5).value) for r in range(5, ws.max_row + 1)}
        self.assertEqual(linhas['Barra roscada 1"'], (18, 18))
        self.assertEqual(linhas['Porca 1"'], (288, 288))

        # Memória de cálculo descreve lotes e quantidades em Roebel e omite em Multiespiras
        resumo_r = calcular_ferramentas_automaticas(calculos_roebel)
        mem_r = construir_memoria_ferramentas(resumo_r)
        self.assertIn("cura_cond_barra_roscada_1", mem_r)
        self.assertIn("cura_cond_porca_1", mem_r)
        self.assertIn("3 lote(s)", mem_r["cura_cond_barra_roscada_1"]["passos"][0]["substituicao"])
        self.assertIn("18 un.", mem_r["cura_cond_barra_roscada_1"]["passos"][1]["substituicao"])
        self.assertIn("288 un.", mem_r["cura_cond_porca_1"]["passos"][1]["substituicao"])

        mem_m = construir_memoria_ferramentas(
            calcular_ferramentas_automaticas({"is_multiespira": True, "quantidade_barras_considerada": 120})
        )
        self.assertNotIn("cura_cond_barra_roscada_1", mem_m)
        self.assertNotIn("cura_cond_porca_1", mem_m)


class CalculosFinalidadeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="tester_calc_fin", password="123")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Calculos")

        self.iso_principal = Isolacao.objects.create(
            codigo_material="CALC-I1", nome="Mica Principal", finalidades=["principal"]
        )
        self.iso_condutores = Isolacao.objects.create(
            codigo_material="CALC-I2", nome="Iso Transposicao", finalidades=["condutores"]
        )
        self.iso_panqueca = Isolacao.objects.create(
            codigo_material="CALC-I3", nome="Iso Panqueca", finalidades=["panqueca"]
        )
        self.iso_entre_espiras = Isolacao.objects.create(
            codigo_material="CALC-I4", nome="Iso Entre Espiras", finalidades=["entre_espiras"]
        )
        self.iso_estrutural = Isolacao.objects.create(
            codigo_material="CALC-I5", nome="Placa Estrutural", finalidades=["estrutural"]
        )

        # Máquina Roebel
        self.maq_roebel = Maquina.objects.create(numero_serie="CALC-ROEBEL-01")
        DadosEstator.objects.create(maquina=self.maq_roebel, tipo_bobina="barra_roebel")
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_roebel,
            posicao="topo",
            isolacao_principal=self.iso_estrutural,  # legado incompatível proposital
        )
        self.os_roebel = OrdemServico.objects.create(
            numero="OS-CALC-R1", cliente=self.cliente, maquina=self.maq_roebel
        )

        # Máquina Multiespira
        self.maq_multi = Maquina.objects.create(numero_serie="CALC-MULTI-01")
        DadosEstator.objects.create(maquina=self.maq_multi, tipo_bobina="multiespiras")
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_multi,
            posicao="unica",
            isolacao_principal=self.iso_principal,
        )
        self.os_multi = OrdemServico.objects.create(
            numero="OS-CALC-M1", cliente=self.cliente, maquina=self.maq_multi
        )

    def test_pagina_calculos_abre_os_com_variacoes_de_cavalete(self):
        from cadastros.models import BobinaVariacaoEstator
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import coletar_itens_lista_materiais
        from materiais.models import Condutor
        from materiais.models import Condutor

        estator = self.maq_multi.dados_estator
        estator.tipo_bobinado = "cavalete"
        estator.numero_bobinas = 9
        estator.numero_condutores_por_espira = 2
        estator.numero_espiras_por_bobina = 5
        estator.possui_varios_tamanhos_bobina = True
        estator.save()
        primeiro = BobinaVariacaoEstator.objects.create(dados_estator=estator, ordem=1, passo="20", quantidade=6)
        BobinaVariacaoEstator.objects.create(
            dados_estator=estator, ordem=2, passo="22", quantidade=3,
            parte_reta_mm=1150, cabeceira_a_mm=1485, ponta_mm=10,
        )
        condutor = Condutor.objects.create(
            nome="Cobre Cavalete", forma="retangular", largura_mm=12, altura_mm=4,
            largura_isolacao_mm=Decimal("12.3"), altura_isolacao_mm=Decimal("4.3"), densidade_kg_m3=8960,
        )
        MateriaisBobinagemRoebel.objects.filter(maquina=self.maq_multi, posicao="unica").update(
            condutor=condutor, coeficiente_seguranca_bobinas=Decimal("1.10"), sobressalente_bobinas=1,
        )

        url = reverse("calculos:home")
        resposta = self.client.get(url, {"os": self.os_multi.numero})
        self.assertEqual(resposta.status_code, 200)
        calculos = CompiladorCalculos(maquina=self.maq_multi).executar()
        self.assertEqual(calculos["status"], "incompleto")
        self.assertTrue(calculos["tem_pendencias"])

        primeiro.parte_reta_mm = 1150
        primeiro.cabeceira_a_mm = 1410
        primeiro.save()
        resposta = self.client.get(url, {"os": self.os_multi.numero})
        self.assertEqual(resposta.status_code, 200)
        calculos = resposta.context["initial_data"]["calculos"]
        self.assertEqual(calculos["status"], "ok")
        grupos = calculos["resultados_por_variacao"]
        self.assertEqual([grupo["passo"] for grupo in grupos], ["20", "22"])
        self.assertEqual([grupo["quantidade_total"] for grupo in grupos], [6, 4])
        self.assertEqual([grupo["comprimento_espira_media_mm"] for grupo in grupos], [5120, 5270])
        self.assertEqual([grupo["comprimento_cobre_por_bobina_mm"] for grupo in grupos], [25600, 26370])

        pesos = [grupo["dados"]["resultado_cobre"]["peso_total_kg"] for grupo in grupos]
        for peso, comp, qtd in zip(pesos, [25600, 26370], [6, 4]):
            self.assertAlmostEqual(peso, 96 * comp * 8960 * 1e-9 * qtd)
        cons = calculos["consolidado"]
        self.assertAlmostEqual(cons["peso_cobre_total_kg"], sum(pesos))
        self.assertAlmostEqual(cons["peso_cobre_total_margem_kg"], sum(pesos) * 1.10)
        memoria = calculos["fundo"]["resultado_cobre"]["memoria_calculo"]
        self.assertIn("passo 20", memoria["titulo"])
        planilha = coletar_itens_lista_materiais(calculos)
        cobre = next(item for item in planilha if item["material"] == condutor.nome)
        self.assertAlmostEqual(float(cobre["quantidade"]), sum(pesos))

    def test_roebel_e_multiespira_listam_isolacoes_ativas_sem_trava_finalidade(self):
        from materiais.models import Fita

        fita = Fita.objects.create(codigo_material="CALC-F1", nome="Fita Isolante", ativo=True)
        iso_inativa = Isolacao.objects.create(
            codigo_material="CALC-I-INAT", nome="Isolacao Inativa", ativo=False
        )
        url = reverse("calculos:api_compilar")
        todos_ids_ativos = {
            self.iso_principal.id,
            self.iso_condutores.id,
            self.iso_panqueca.id,
            self.iso_entre_espiras.id,
            self.iso_estrutural.id,
        }

        # Roebel: finalidade não bloqueia nem marca legado; apenas isolações ativas (nunca Fita ou inativas novas)
        resp_r = self.client.get(url, {"os": self.os_roebel.numero})
        self.assertEqual(resp_r.status_code, 200)
        data_r = resp_r.json()
        self.assertIn("api_selecao_material", data_r["urls"])
        ids_princ_r = {o["id"] for o in data_r["opcoes"]["isolacoes_principal"]}
        ids_sec_r = {o["id"] for o in data_r["opcoes"]["isolacoes_secundaria"]}
        self.assertEqual(ids_princ_r, todos_ids_ativos)
        self.assertEqual(ids_sec_r, todos_ids_ativos)
        self.assertNotIn(fita.id, ids_princ_r)
        self.assertNotIn(iso_inativa.id, ids_princ_r)
        self.assertNotIn("iso_principal_id", data_r["simulacao"]["selecoes_legadas"])
        self.assertEqual(data_r["simulacao"]["iso_principal_id"], self.iso_estrutural.id)

        # Multiespira: todas as isolações ativas disponíveis sem filtro por finalidade
        resp_m = self.client.get(url, {"os": self.os_multi.numero})
        self.assertEqual(resp_m.status_code, 200)
        data_m = resp_m.json()
        ids_sec_m = {o["id"] for o in data_m["opcoes"]["isolacoes_secundaria"]}
        self.assertEqual(ids_sec_m, todos_ids_ativos)

        # Se um registro inativo já estiver vinculado na máquina, permanece visível como seleção atual inativa
        MateriaisBobinagemRoebel.objects.filter(maquina=self.maq_roebel, posicao="topo").update(
            isolacao_principal=iso_inativa
        )
        resp_inat = self.client.get(url, {"os": self.os_roebel.numero})
        self.assertEqual(resp_inat.status_code, 200)
        opcoes_inat = resp_inat.json()["opcoes"]["isolacoes_principal"]
        item_inat = next(o for o in opcoes_inat if o["id"] == iso_inativa.id)
        self.assertTrue(item_inat["selecao_atual_inativa"])

    def test_post_aceita_qualquer_finalidade_e_rejeita_tipo_errado_ou_inativo(self):
        from materiais.models import Fita

        fita = Fita.objects.create(codigo_material="CALC-F-ERR", nome="Fita Condutiva", ativo=True)
        iso_inativa = Isolacao.objects.create(
            codigo_material="CALC-I-ERR", nome="Isolacao Inativa", ativo=False
        )
        url = reverse("calculos:api_compilar")

        # Roebel aceita placa estrutural na principal e panqueca na transposição (sem trava de finalidade)
        resp_ok = self.client.post(
            url,
            data={
                "os": self.os_roebel.numero,
                "iso_principal_id": str(self.iso_estrutural.id),
                "iso_condutores_id": str(self.iso_panqueca.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(resp_ok.json()["simulacao"]["iso_principal_id"], self.iso_estrutural.id)
        self.assertEqual(resp_ok.json()["simulacao"]["iso_condutores_id"], self.iso_panqueca.id)

        # Rejeita tipo concreto errado (Fita em campo de Isolacao) e material inativo não vinculado
        resp_err = self.client.post(
            url,
            data={
                "os": self.os_roebel.numero,
                "iso_principal_id": str(fita.id),
                "iso_condutores_id": str(iso_inativa.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_err.status_code, 400)
        erros = resp_err.json().get("erros_campos", {})
        self.assertIn("iso_principal_id", erros)
        self.assertIn("iso_condutores_id", erros)

        # Multiespira aceita qualquer isolação ativa (inclusive com finalidade 'condutores' ou 'entre_espiras')
        resp_m_ok = self.client.post(
            url,
            data={
                "os": self.os_multi.numero,
                "iso_panqueca_id": str(self.iso_condutores.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_m_ok.status_code, 200)
        self.assertEqual(
            resp_m_ok.json()["simulacao"]["iso_panqueca_id"], self.iso_condutores.id
        )

    def test_rotas_fabricacao_bobinagem_e_payload_etapas(self):
        from cadastros.models import FerramentasFabricacao, FixacaoCuraIsolacao

        ferr = FerramentasFabricacao.objects.create(
            maquina=self.maq_multi,
            cura_cond_pote_plastico_qtd=6,
            acab_cond_gabarito_qtd=2,
        )
        FixacaoCuraIsolacao.objects.create(
            ferramentas=ferr,
            tipo="barra_roscada",
            tamanho="M12",
            comprimento_mm=Decimal("250.00"),
            quantidade=16,
            ordem=0,
        )

        self.assertEqual(self.client.get(reverse("calculos:fabricacao")).status_code, 200)
        self.assertEqual(self.client.get(reverse("calculos:bobinagem")).status_code, 200)

        resp = self.client.get(reverse("calculos:api_compilar"), {"os": self.os_multi.numero})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("fabricacao", data["urls"])
        self.assertIn("bobinagem", data["urls"])
        self.assertIn("materiais_referencia", data)
        ferr_payload = data["ferramentas_fabricacao"]
        self.assertEqual(ferr_payload["campos"]["cura_cond_pote_plastico_qtd"], 6)
        self.assertEqual(ferr_payload["campos"]["acab_cond_gabarito_qtd"], 2)
        self.assertEqual(len(ferr_payload["fixacoes_cura_isolacao"]), 1)
        self.assertEqual(ferr_payload["fixacoes_cura_isolacao"][0]["tamanho"], "M12")
        self.assertIn("etiquetas", ferr_payload["memorias"])
        self.assertIn("lixas", ferr_payload["memorias"])

    def test_iso_transposicao_sinaliza_sem_comprimento_rolo_e_gera_memoria_calculo(self):
        from calculos.calculos.memoria_calculo import anexar_memorias_calculo
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada

        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            calc = BarraRoebelOndulada(
                dados_estator={"numero_barras": 10, "numero_condutores_barra": 2},
                dados_geometricos={"ranhura_b": "20", "ranhura_c": "60"},
                dados_croqui={"A": "50", "B": "100", "C": "50", "D": "100", "L": "1000"},
                condutor={"nome": "Cobre", "largura_mm": "4", "altura_mm": "2", "largura_isolacao_mm": "4.5", "altura_isolacao_mm": "2.5", "densidade_kg_m3": "8960"},
                iso_condutores={"nome": "Nomex 410", "espessura_mm": "0.25", "largura_mm": "914", "comprimento_rolo_m": None},
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=80,
                parametros={"margem_seguranca_pct": "10"},
            )
        self.assertTrue(calc.resultado_iso_transposicao["calculavel"])
        self.assertGreater(calc.resultado_iso_transposicao["metros_total"], Decimal("0"))
        self.assertFalse(calc.resultado_iso_transposicao["rolos_disponiveis"])
        self.assertIsNone(calc.resultado_iso_transposicao["rolos_equivalentes"])
        self.assertIsNone(calc.resultado_iso_transposicao["rolos_total_margem"])
        self.assertIn("comprimento_rolo_m", calc.resultado_iso_transposicao["aviso"])

        pacote = anexar_memorias_calculo({"status": "ok", "is_multiespira": False, "fundo": calc, "topo": None})
        mem = pacote["fundo"].resultado_iso_transposicao["memoria_calculo"]
        self.assertEqual(len(mem["passos"]), 6)
        self.assertEqual(mem["passos"][0]["titulo"], "Demanda de peças")
        self.assertIn("Rendimento transversal", mem["passos"][1]["titulo"])
        self.assertIn("Sobra transversal", mem["passos"][2]["titulo"])
        self.assertIn("tiras", mem["passos"][3]["titulo"].lower())
        self.assertIn("Metragem", mem["passos"][4]["titulo"])
        self.assertIn("Rolos equivalentes", mem["passos"][5]["titulo"])
        self.assertIn("comprimento_rolo_m", mem["passos"][5]["substituicao"])
        self.assertIn("comprimento_rolo_m", mem["observacao"])

    def test_simulacao_aceita_novos_materiais_valida_armalon_sem_adesivo_e_reseta(self):
        armalon_com_adesivo = Isolacao.objects.create(
            codigo_material="CALC-ARM-AD",
            nome="Armalon Adesivado",
            finalidades=["desmolde"],
            adesivado=True,
        )
        armalon_sem_adesivo = Isolacao.objects.create(
            codigo_material="CALC-ARM-NAO",
            nome="Armalon Sem Adesivo",
            finalidades=["desmolde"],
            adesivado=False,
        )
        url = reverse("calculos:api_compilar")

        resp_err = self.client.post(
            url,
            data={
                "os": self.os_multi.numero,
                "protecao_forma_sem_adesivo_id": str(armalon_com_adesivo.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_err.status_code, 400)
        self.assertIn("protecao_forma_sem_adesivo_id", resp_err.json().get("erros_campos", {}))

        resp_ok = self.client.post(
            url,
            data={
                "os": self.os_multi.numero,
                "protecao_forma_sem_adesivo_id": str(armalon_sem_adesivo.id),
                "armalon_adesivado_id": str(armalon_com_adesivo.id),
                "coeficiente_seguranca": "1.2",
            },
            content_type="application/json",
        )
        self.assertEqual(resp_ok.status_code, 200)
        sim = resp_ok.json()["simulacao"]
        self.assertTrue(sim["tem_simulacao_ativa"])
        self.assertEqual(sim["protecao_forma_sem_adesivo_id"], armalon_sem_adesivo.id)
        self.assertEqual(sim["armalon_adesivado_id"], armalon_com_adesivo.id)

        resp_reset = self.client.post(
            url,
            data={"os": self.os_multi.numero, "reset": True},
            content_type="application/json",
        )
        self.assertEqual(resp_reset.status_code, 200)
        self.assertFalse(resp_reset.json()["simulacao"]["tem_simulacao_ativa"])


class PerdaFitaRolosTests(SimpleTestCase):
    CONDUTOR = {
        "codigo": "PF-10X2",
        "nome": "Condutor teste 10x2",
        "forma": "retangular",
        "largura_mm": Decimal("10"),
        "altura_mm": Decimal("2"),
        "largura_isolacao_mm": Decimal("10.4"),
        "altura_isolacao_mm": Decimal("2.4"),
        "densidade_kg_m3": Decimal("8960"),
    }

    def test_referencia_numerica_todos_exemplos_secao_2(self):
        from calculos.calculos.rolos_fita import (
            calcular_rolos_fita_com_perda,
            consolidar_rolos_fitas,
        )

        # 1) 1 bobina x 289 m, rolo 30 m, coef 1.00 -> 11 rolos
        r1 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("289"),
            metros_total_margem=Decimal("289"),
            quantidade_pecas=1,
            comprimento_rolo_m=Decimal("30"),
        )
        self.assertEqual(r1["perda_metros"], Decimal("2"))
        self.assertEqual(r1["rolos_extras_perda"], 1)
        self.assertEqual(r1["rolos_total"], 11)
        self.assertEqual(r1["rolos_total_margem"], 11)

        # 2) 10 bobinas x 289 m, rolo 30 m, coef 1.00 -> 2890 m, 20 m perda, 1 extra, 98 rolos
        r2 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("2890"),
            metros_total_margem=Decimal("2890"),
            quantidade_pecas=10,
            comprimento_rolo_m=Decimal("30"),
        )
        self.assertEqual(r2["perda_metros"], Decimal("20"))
        self.assertEqual(r2["rolos_extras_perda"], 1)
        self.assertEqual(r2["rolos_total"], 98)
        self.assertEqual(r2["rolos_total_margem"], 98)

        # 3) Mesmo lote com coef 1.10 -> 3179 m, 20 m perda, 1 extra, 107 rolos recomendados
        r3 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("2890"),
            metros_total_margem=Decimal("3179"),
            quantidade_pecas=10,
            comprimento_rolo_m=Decimal("30"),
        )
        self.assertEqual(r3["perda_metros"], Decimal("20"))
        self.assertEqual(r3["rolos_extras_perda"], 1)
        self.assertEqual(r3["rolos_total"], 98)
        self.assertEqual(r3["rolos_total_margem"], 107)

        # 4) Dois grupos (2x289 + 3x301), mesmo material e finalidade, rolo 30 m, coef 1.00 -> 1481 m, 10 m perda, 1 extra, 51 rolos
        mat_a = {"id": 1, "nome": "Fita Prepreg 30m"}
        cons = consolidar_rolos_fitas([
            {"calculavel": True, "material": mat_a, "comprimento_rolo_m": Decimal("30"), "quantidade_pecas": 2, "metros_total": Decimal("578"), "metros_total_margem": Decimal("578")},
            {"calculavel": True, "material": mat_a, "comprimento_rolo_m": Decimal("30"), "quantidade_pecas": 3, "metros_total": Decimal("903"), "metros_total_margem": Decimal("903")},
        ])
        self.assertEqual(cons["metros_total"], Decimal("1481"))
        self.assertEqual(cons["quantidade_pecas"], 5)
        self.assertEqual(cons["perda_metros"], Decimal("10"))
        self.assertEqual(cons["rolos_extras_perda"], 1)
        self.assertEqual(cons["rolos_total"], 51)
        self.assertEqual(cons["rolos_total_margem"], 51)

        # 5) 2 barras de 14 m, rolo 30 m, coef 1.00 -> 28 m, 4 m perda, 1 extra, 2 rolos
        r5 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("28"),
            metros_total_margem=Decimal("28"),
            quantidade_pecas=2,
            comprimento_rolo_m=Decimal("30"),
        )
        self.assertEqual(r5["perda_metros"], Decimal("4"))
        self.assertEqual(r5["rolos_extras_perda"], 1)
        self.assertEqual(r5["rolos_total"], 2)

        # 6) 6 peças somando 40 m, rolo 10 m, coef 1.00 -> 4 eq, 12 m perda, 2 extras, 6 rolos
        r6 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("40"),
            metros_total_margem=Decimal("40"),
            quantidade_pecas=6,
            comprimento_rolo_m=Decimal("10"),
        )
        self.assertEqual(r6["rolos_equivalentes_consumo"], Decimal("4"))
        self.assertEqual(r6["perda_metros"], Decimal("12"))
        self.assertEqual(r6["rolos_extras_perda"], 2)
        self.assertEqual(r6["rolos_total"], 6)

        # 7) Sem comprimento de rolo -> preserva metros e perda, rolos indisponíveis
        r7 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("120"),
            metros_total_margem=Decimal("132"),
            quantidade_pecas=4,
            comprimento_rolo_m=Decimal("0"),
        )
        self.assertEqual(r7["perda_metros"], Decimal("8"))
        self.assertFalse(r7["rolos_disponiveis"])
        self.assertIsNone(r7["rolos_extras_perda"])
        self.assertEqual(r7["rolos_total_margem"], 0)

        # 8) Zero peças / zero consumo não gera perda
        r0 = calcular_rolos_fita_com_perda(
            metros_total=Decimal("0"),
            metros_total_margem=Decimal("0"),
            quantidade_pecas=10,
            comprimento_rolo_m=Decimal("30"),
        )
        self.assertEqual(r0["quantidade_pecas"], 0)
        self.assertEqual(r0["perda_metros"], Decimal("0"))
        self.assertEqual(r0["rolos_total"], 0)

    def test_consolidacao_materiais_distintos_e_subtotal_parcial(self):
        from calculos.calculos.rolos_fita import consolidar_rolos_fitas

        mat_com_rolo = {"id": 10, "nome": "Fita A 30m"}
        mat_sem_rolo = {"id": 11, "nome": "Fita B Sem Rolo"}
        cons = consolidar_rolos_fitas([
            {"calculavel": True, "material": mat_com_rolo, "comprimento_rolo_m": Decimal("30"), "quantidade_pecas": 2, "metros_total": Decimal("28"), "metros_total_margem": Decimal("28")},
            {"calculavel": True, "material": mat_sem_rolo, "comprimento_rolo_m": Decimal("0"), "quantidade_pecas": 3, "metros_total": Decimal("50"), "metros_total_margem": Decimal("50")},
        ])
        self.assertTrue(cons["parcial"])
        self.assertFalse(cons["rolos_disponiveis"])
        self.assertEqual(cons["materiais_pendentes"], ["Fita B Sem Rolo"])
        self.assertEqual(cons["perda_metros"], Decimal("10"))
        self.assertEqual(cons["rolos_total_margem"], 2)

    def test_escopo_politica_legado_vs_perda_fixa_e_preservacao_armalon_termo(self):
        from calculos.calculos.bobina_multiespira import BobinaMultiespira
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada
        from calculos.calculos.rolos_fita import POLITICA_ROLOS_PERDA_FIXA

        fita = {"id": 1, "nome": "Fita Mica", "largura_mm": Decimal("25"), "espessura_mm": Decimal("0.2"), "comprimento_rolo_m": Decimal("30")}
        armalon = {"id": 2, "nome": "Armalon", "largura_mm": Decimal("1000"), "comprimento_rolo_m": Decimal("30")}
        termo = {"id": 3, "nome": "Termo", "comprimento_rolo_m": Decimal("10")}

        with patch("calculos.services.parametros_service.obter_parametro_calculo", return_value=Decimal("8960")):
            m_leg = BobinaMultiespira(
                dados_estator={"numero_bobinas": 10, "numero_condutores_por_espira": 2, "numero_espiras_por_bobina": 3},
                dados_geometricos={"ranhura_b": "40", "ranhura_c": "60"},
                dados_croqui={"A": "20", "L": "100", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_espiras=fita,
                iso_panqueca=fita,
                iso_principal=fita,
                armalon_adesivado=armalon,
                protecao_forma_sem_adesivo=armalon,
                termoretratil=termo,
                parametros={"margem_seguranca_pct": "0"},
            )
            m_nova = BobinaMultiespira(
                dados_estator={"numero_bobinas": 10, "numero_condutores_por_espira": 2, "numero_espiras_por_bobina": 3},
                dados_geometricos={"ranhura_b": "40", "ranhura_c": "60"},
                dados_croqui={"A": "20", "L": "100", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_espiras=fita,
                iso_panqueca=fita,
                iso_principal=fita,
                armalon_adesivado=armalon,
                protecao_forma_sem_adesivo=armalon,
                termoretratil=termo,
                parametros={"margem_seguranca_pct": "0", "politica_rolos_fita": POLITICA_ROLOS_PERDA_FIXA},
            )
            r_nova = BarraRoebelOndulada(
                dados_estator={"numero_barras": 4, "numero_condutores_barra": 4},
                dados_geometricos={"ranhura_b": "25", "ranhura_c": "60"},
                dados_croqui={"L": "1000", "A": "200", "B": "200", "C": "50", "D": "50"},
                condutor=self.CONDUTOR,
                iso_condutores={
                    "id": 4,
                    "nome": "Fita Transp",
                    "espessura_mm": "0.15",
                    "largura_mm": "914",
                    "comprimento_rolo_m": "10",
                },
                iso_principal=fita,
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=8,
                parametros={"margem_seguranca_pct": "0", "politica_rolos_fita": POLITICA_ROLOS_PERDA_FIXA},
            )

        # Legado (Prontuário / Orçamento) não aplica perda de 2 m
        self.assertNotIn("politica_rolos", m_leg.resultado_iso_principal)
        self.assertNotIn("perda_metros", m_leg.resultado_iso_espiras)

        # Política nova aplica em fitas lineares + espiras, mas NÃO em transposição Roebel
        self.assertEqual(m_nova.resultado_iso_principal["politica_rolos"], POLITICA_ROLOS_PERDA_FIXA)
        self.assertEqual(m_nova.resultado_iso_principal["perda_metros"], Decimal("20"))
        self.assertEqual(m_nova.resultado_iso_principal["rolos_extras_perda"], 1)
        self.assertEqual(m_nova.resultado_iso_principal["rolos_total"], m_leg.resultado_iso_principal["rolos_total"] + 1)
        self.assertEqual(m_nova.resultado_iso_espiras["perda_metros"], Decimal("20"))
        self.assertEqual(r_nova.resultado_iso_principal["perda_metros"], Decimal("8"))
        self.assertNotIn("perda_metros", r_nova.resultado_iso_transposicao)
        self.assertNotIn("rolos_extras_perda", r_nova.resultado_iso_transposicao)
        self.assertNotIn("politica_rolos", r_nova.resultado_iso_transposicao)

        # Armalon, proteção de forma e termorretrátil preservam suas próprias regras
        self.assertEqual(m_nova.resultado_armalon["rolos_total_margem"], m_leg.resultado_armalon["rolos_total_margem"])
        self.assertEqual(
            m_nova.resultado_protecao_forma_sem_adesivo["rolos_total_margem"],
            m_leg.resultado_protecao_forma_sem_adesivo["rolos_total_margem"],
        )
        self.assertEqual(m_nova.resultado_termoretratil["rolos_total_margem"], m_leg.resultado_termoretratil["rolos_total_margem"])

    def test_helpers_memoria_fita_espiras_transposicao_e_consolidado(self):
        from calculos.calculos.memoria_calculo import _memoria_consolidada_fita, _passos_fita_politica_perda
        from calculos.calculos.rolos_fita import calcular_rolos_fita_com_perda, consolidar_rolos_fitas

        res = calcular_rolos_fita_com_perda(
            metros_total=Decimal("2890"),
            metros_total_margem=Decimal("2890"),
            quantidade_pecas=10,
            comprimento_rolo_m=Decimal("30"),
        )
        res["metros_barra"] = Decimal("289")
        passos, obs = _passos_fita_politica_perda(
            passos_base=[],
            res=res,
            n_pecas=10,
            sing="bobina",
            plur="bobinas",
            fator=Decimal("1"),
            comp_rolo=Decimal("30"),
        )
        texto = " | ".join(f"{p['titulo']}: {p['substituicao']}" for p in passos)
        self.assertIn("289,00 m × 10 = 2.890,00 m", texto)
        self.assertIn("2,00 m × 10 = 20,00 m", texto)
        self.assertIn("teto(20,00 m ÷ 30,00 m) = 1 rolo extra", texto)
        self.assertIn("97,333… rolos equivalentes", texto)
        self.assertIn("98 rolos inteiros para compra", texto)
        self.assertIn("próxima peça", obs)

        # Consolidado multi-grupo
        mat = {"id": 5, "nome": "Fita Principal"}
        g1 = {
            "calculavel": True, "material": mat, "comprimento_rolo_m": Decimal("30"),
            "quantidade_pecas": 2, "metros_total": Decimal("578"), "metros_total_margem": Decimal("578"),
        }
        g2 = {
            "calculavel": True, "material": mat, "comprimento_rolo_m": Decimal("30"),
            "quantidade_pecas": 3, "metros_total": Decimal("903"), "metros_total_margem": Decimal("903"),
        }
        det = consolidar_rolos_fitas([g1, g2])
        lado1 = type("L", (), {"n_bobinas": 2, "fator_margem": Decimal("1")})()
        lado2 = type("L", (), {"n_bobinas": 3, "fator_margem": Decimal("1")})()
        mem_cons = _memoria_consolidada_fita(
            titulo="Isolação principal",
            detalhe=det,
            entradas=[("Bobina 1, passo 1-8", lado1, g1), ("Bobina 2, passo 1-10", lado2, g2)],
            is_multiespira=True,
        )
        txt_cons = " | ".join(p["substituicao"] for p in mem_cons["passos"])
        self.assertIn("1.481,00 m", txt_cons)
        self.assertIn("2,00 m × 5 = 10,00 m", txt_cons)
        self.assertIn("51 rolos inteiros para compra", txt_cons)


class LoteSimuladoEExcelTests(TestCase):
    def setUp(self):
        from cadastros.models import (
            BobinaVariacaoEstator,
            DadosConstrutivosBobina,
            DadosGeometricosMaquina,
        )
        from materiais.models import Condutor, Fita, Termorretratil

        User = get_user_model()
        self.user = User.objects.create_user(username="eng_lote", password="123")
        self.client.force_login(self.user)

        self.cliente = Cliente.objects.create(nome="Cliente Lote")
        self.condutor = Condutor.objects.create(
            codigo_material="COND-LT-1",
            nome="Cobre Lote 10x2",
            forma="retangular",
            largura_mm=Decimal("10.00"),
            altura_mm=Decimal("2.00"),
            largura_isolacao_mm=Decimal("10.40"),
            altura_isolacao_mm=Decimal("2.40"),
            densidade_kg_m3=Decimal("8960.00"),
        )
        self.iso_principal = Isolacao.objects.create(
            codigo_material="ISO-LT-P",
            nome="Mica Lote 30m",
            finalidades=["principal"],
            largura_mm=Decimal("25.00"),
            espessura_mm=Decimal("0.20"),
            comprimento_rolo_m=Decimal("30.00"),
        )
        self.iso_sem_rolo = Isolacao.objects.create(
            codigo_material="ISO-LT-SR",
            nome="Mica Sem Rolo",
            finalidades=["principal"],
            largura_mm=Decimal("25.00"),
            espessura_mm=Decimal("0.20"),
            comprimento_rolo_m=None,
        )
        self.fita_acab = Fita.objects.create(
            codigo_material="FITA-LT-A",
            nome="Fita Vidro Lote",
            finalidades=["acabamento"],
            largura_mm=Decimal("25.00"),
            espessura_mm=Decimal("0.15"),
            comprimento_rolo_m=Decimal("30.00"),
        )
        self.termo = Termorretratil.objects.create(
            codigo_material="TERMO-LT-1",
            nome="Termo Lote",
            diametro_fornecido_mm=Decimal("12.00"),
            diametro_contraido_mm=Decimal("6.00"),
            comprimento_rolo_m=Decimal("10.00"),
        )

        # 1) Multiespira tamanho único (27 + 3 sobressalentes = 30)
        self.maq_unica = Maquina.objects.create(numero_serie="SN-LT-UNICA", cliente=self.cliente)
        DadosEstator.objects.create(
            maquina=self.maq_unica,
            tipo_bobina="multiespiras",
            tipo_bobinado="imbricado",
            numero_bobinas=27,
            numero_condutores_por_espira=2,
            numero_espiras_por_bobina=2,
        )
        DadosGeometricosMaquina.objects.create(maquina=self.maq_unica, ranhura_b=Decimal("40"), ranhura_c=Decimal("60"))
        DadosConstrutivosBobina.objects.create(maquina=self.maq_unica, croqui_j=Decimal("200"), croqui_k=Decimal("1000"), croqui_l=Decimal("200"), croqui_ponta=Decimal("50"))
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_unica,
            posicao="unica",
            condutor=self.condutor,
            isolacao_principal=self.iso_principal,
            fita_acabamento=self.fita_acab,
            termorretratil=self.termo,
            sobressalente_bobinas=3,
            coeficiente_seguranca_bobinas=Decimal("1.00"),
        )
        self.os_unica = OrdemServico.objects.create(numero="OS-LT-UNICA", nome="Unica", cliente=self.cliente, maquina=self.maq_unica)

        # 2) Multiespira Cavalete com 2 variações
        self.maq_cav = Maquina.objects.create(numero_serie="SN-LT-CAV", cliente=self.cliente)
        est_cav = DadosEstator.objects.create(
            maquina=self.maq_cav,
            tipo_bobina="multiespiras",
            tipo_bobinado="cavalete",
            possui_varios_tamanhos_bobina=True,
            numero_bobinas=10,
            numero_condutores_por_espira=2,
            numero_espiras_por_bobina=2,
        )
        self.var_1 = BobinaVariacaoEstator.objects.create(
            dados_estator=est_cav, ordem=0, passo="1-8", quantidade=4,
            parte_reta_mm=Decimal("1000"), cabeceira_a_mm=Decimal("1400"), ponta_mm=Decimal("50"),
        )
        self.var_2 = BobinaVariacaoEstator.objects.create(
            dados_estator=est_cav, ordem=1, passo="1-10", quantidade=6,
            parte_reta_mm=Decimal("1000"), cabeceira_a_mm=Decimal("1800"), ponta_mm=Decimal("50"),
        )
        DadosGeometricosMaquina.objects.create(maquina=self.maq_cav, ranhura_b=Decimal("40"), ranhura_c=Decimal("60"))
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_cav,
            posicao="unica",
            condutor=self.condutor,
            isolacao_principal=self.iso_principal,
            sobressalente_bobinas=2,
            coeficiente_seguranca_bobinas=Decimal("1.00"),
        )
        self.os_cav = OrdemServico.objects.create(numero="OS-LT-CAV", nome="Cavalete", cliente=self.cliente, maquina=self.maq_cav)

        # 3) Roebel com barras_topo_fundo_iguais=True (24 + 24 + 2 sobress. = 50)
        self.maq_roebel = Maquina.objects.create(numero_serie="SN-LT-ROB", cliente=self.cliente)
        DadosEstator.objects.create(
            maquina=self.maq_roebel,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            barras_topo_fundo_iguais=True,
            numero_barras_fundo=24,
            numero_barras_topo=24,
            condutores_barra_fundo=4,
            condutores_barra_topo=4,
        )
        DadosGeometricosMaquina.objects.create(maquina=self.maq_roebel, ranhura_b=Decimal("25"), ranhura_c=Decimal("60"))
        DadosConstrutivosBobina.objects.create(
            maquina=self.maq_roebel,
            barras_topo_fundo_iguais=True,
            fundo_a=Decimal("200"), fundo_b=Decimal("200"), fundo_c=Decimal("50"), fundo_d=Decimal("50"), fundo_l=Decimal("1000"),
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=self.maq_roebel,
                posicao=pos,
                condutor=self.condutor,
                isolacao_principal=self.iso_principal,
                fita_acabamento=self.fita_acab,
                sobressalente_bobinas=2,
                coeficiente_seguranca_bobinas=Decimal("1.00"),
            )
        self.os_roebel = OrdemServico.objects.create(numero="OS-LT-ROB", nome="Roebel", cliente=self.cliente, maquina=self.maq_roebel)

    def test_lote_padrao_simulado_validacoes_sessao_e_troca_os(self):
        url = reverse("calculos:api_compilar")

        # 1) Padrão da máquina (27 + 3 = 30)
        resp = self.client.get(url, {"os": self.os_unica.numero})
        self.assertEqual(resp.status_code, 200)
        d = resp.json()
        self.assertEqual(d["lote"]["modo"], "maquina")
        self.assertEqual(d["lote"]["quantidade_padrao_base"], 27)
        self.assertEqual(d["lote"]["sobressalentes_padrao"], 3)
        self.assertEqual(d["lote"]["quantidade_aplicada"], 30)
        self.assertIn("27 bobinas + 3 sobressalentes = 30 bobinas", d["lote"]["descricao_padrao"])
        self.assertEqual(d["calculos"]["quantidade_barras_considerada"], 30)

        # 2) Aplicar lote = 10 + override de coeficiente
        r_ov = self.client.post(url, data={"os": self.os_unica.numero, "coeficiente_seguranca": "1.10"}, content_type="application/json")
        self.assertEqual(r_ov.status_code, 200)
        r_sim = self.client.post(url, data={"os": self.os_unica.numero, "lote": {"tipo": "bobinas", "quantidade": 10}}, content_type="application/json")
        self.assertEqual(r_sim.status_code, 200)
        d_sim = r_sim.json()
        self.assertEqual(d_sim["lote"]["modo"], "simulado")
        self.assertEqual(d_sim["lote"]["quantidade_aplicada"], 10)
        self.assertEqual(d_sim["calculos"]["quantidade_barras_considerada"], 10)
        self.assertEqual(d_sim["ferramentas_fabricacao"]["etiquetas"]["automatico"], 10)
        self.assertEqual(d_sim["ferramentas_fabricacao"]["lixas"]["automatico"], 20)
        self.assertAlmostEqual(d_sim["simulacao"]["coeficiente_seguranca"], 1.10)

        # 3) Entradas inválidas retornam 400 e preservam lote anterior (10)
        for lote_invalido in (
            {"tipo": "bobinas", "quantidade": 0},
            {"tipo": "bobinas", "quantidade": -5},
            {"tipo": "bobinas", "quantidade": 1.5},
            {"tipo": "bobinas", "quantidade": True},
            {"tipo": "bobinas"},
            {"tipo": "roebel", "fundo": 5, "topo": 5},
        ):
            r_err = self.client.post(url, data={"os": self.os_unica.numero, "lote": lote_invalido}, content_type="application/json")
            self.assertEqual(r_err.status_code, 400, f"Deveria rejeitar {lote_invalido}")
            self.assertTrue(r_err.json().get("erros_campos"))
        self.assertEqual(self.client.get(url, {"os": self.os_unica.numero}).json()["lote"]["quantidade_aplicada"], 10)

        # 4) lote: null remove só o lote e preserva coeficiente 1.10
        r_pad = self.client.post(url, data={"os": self.os_unica.numero, "lote": None}, content_type="application/json")
        self.assertEqual(r_pad.status_code, 200)
        self.assertEqual(r_pad.json()["lote"]["modo"], "maquina")
        self.assertEqual(r_pad.json()["lote"]["quantidade_aplicada"], 30)
        self.assertAlmostEqual(r_pad.json()["simulacao"]["coeficiente_seguranca"], 1.10)

        # 5) Reset geral limpa tudo
        r_res = self.client.post(url, data={"os": self.os_unica.numero, "reset": True}, content_type="application/json")
        self.assertEqual(r_res.status_code, 200)
        self.assertAlmostEqual(r_res.json()["simulacao"]["coeficiente_seguranca"], 1.00)

        # 6) Troca de OS isola sessão e cadastro não foi alterado
        self.client.post(url, data={"os": self.os_unica.numero, "lote": {"tipo": "bobinas", "quantidade": 1}}, content_type="application/json")
        r_troca = self.client.get(url, {"os": self.os_roebel.numero})
        self.assertEqual(r_troca.json()["lote"]["tipo"], "roebel")
        self.assertEqual(r_troca.json()["lote"]["modo"], "maquina")
        self.assertEqual(r_troca.json()["lote"]["quantidade_aplicada"], 50)
        self.maq_unica.dados_estator.refresh_from_db()
        self.assertEqual(self.maq_unica.dados_estator.numero_bobinas, 27)

    def test_cavalete_variacoes_grupo_zerado_id_externo_e_lote_obsoleto(self):
        url = reverse("calculos:api_compilar")
        url_exp = reverse("calculos:exportar_materiais")

        # Rejeita soma zero, duplicado e ID externo
        for payload_lote in (
            {"tipo": "variacoes", "grupos": [{"id": self.var_1.id, "quantidade": 0}, {"id": self.var_2.id, "quantidade": 0}]},
            {"tipo": "variacoes", "grupos": [{"id": self.var_1.id, "quantidade": 2}, {"id": self.var_1.id, "quantidade": 3}]},
            {"tipo": "variacoes", "grupos": [{"id": self.var_1.id, "quantidade": 2}, {"id": 999999, "quantidade": 3}]},
            {"tipo": "variacoes", "grupos": [{"id": self.var_1.id, "quantidade": 2}]},
        ):
            r = self.client.post(url, data={"os": self.os_cav.numero, "lote": payload_lote}, content_type="application/json")
            self.assertEqual(r.status_code, 400)

        # Aplica var_1 = 3, var_2 = 0 (var_2 zerada sai de totais e resultados_por_variacao)
        r_ok = self.client.post(
            url,
            data={"os": self.os_cav.numero, "lote": {"tipo": "variacoes", "grupos": [{"id": self.var_1.id, "quantidade": 3}, {"id": self.var_2.id, "quantidade": 0}]}},
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        d = r_ok.json()
        self.assertEqual(d["lote"]["quantidade_aplicada"], 3)
        self.assertEqual(len(d["lote"]["grupos"]), 2)
        self.assertEqual(len(d["calculos"]["resultados_por_variacao"]), 1)
        self.assertEqual(d["calculos"]["resultados_por_variacao"][0]["passo"], "1-8")
        self.assertEqual(d["calculos"]["consolidado"]["fitas"]["iso_principal"]["perda_metros"], 6.0)

        # Simula remoção de variação após lote salvo -> sinaliza lote inválido e bloqueia exportação
        sessao = self.client.session
        from calculos.services.simulacao_sessao import CHAVE_SIMULACOES, chave_simulacao

        chave = chave_simulacao(self.os_cav.pk, self.maq_cav.pk)
        sessao[CHAVE_SIMULACOES][chave]["lote"] = {
            "tipo": "variacoes",
            "grupos": [{"id": self.var_1.id, "quantidade": 3}, {"id": 888888, "quantidade": 2}],
        }
        sessao.save()
        r_obs = self.client.get(url, {"os": self.os_cav.numero})
        self.assertTrue(r_obs.json()["lote"]["invalido"])
        r_exp_block = self.client.get(url_exp, {"os": self.os_cav.numero})
        self.assertEqual(r_exp_block.status_code, 400)

    def test_resina_consolidacao_roebel_usa_40_gramas_no_lote_e_na_memoria(self):
        from materiais.models import ResinaVerniz

        resina = ResinaVerniz.objects.create(
            codigo_material="RES-LT-CONS",
            nome="Resina de consolidação de teste",
            finalidades=["consolidacao"],
            quantidade_embalagem=Decimal("5"),
        )
        MateriaisBobinagemRoebel.objects.filter(maquina=self.maq_roebel).update(
            consolidacao_condutores=resina,
        )
        resp = self.client.post(
            reverse("calculos:api_compilar"),
            data={
                "os": self.os_roebel.numero,
                "lote": {"tipo": "roebel", "fundo": 0, "topo": 614},
                "coeficiente_seguranca": "1.10",
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        calculos = resp.json()["calculos"]
        resultado = calculos["topo"]["resultado_resina_consolidacao"]
        self.assertEqual(resultado["gramas_barra"], 40)
        self.assertEqual(resultado["kg_total"], 24.56)
        self.assertEqual(resultado["kg_total_margem"], 27.016)
        self.assertEqual(resultado["embalagens_total_margem"], 6)
        self.assertIn("40,00 g", resultado["memoria_calculo"]["passos"][0]["substituicao"])
        self.assertEqual(calculos["consolidado"]["resina_consolidacao_kg_total"], 24.56)
        self.assertIn("resina_consolidacao", calculos["consolidado"]["memorias"])

    def test_roebel_lote_so_fundo_assimetrico_e_excel_openpyxl(self):
        from io import BytesIO
        from openpyxl import load_workbook

        url = reverse("calculos:api_compilar")
        url_exp = reverse("calculos:exportar_materiais")

        # Roebel só fundo (topo = 0)
        r_f = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 10, "topo": 0}},
            content_type="application/json",
        )
        self.assertEqual(r_f.status_code, 200)
        df = r_f.json()
        self.assertEqual(df["calculos"]["quantidade_barras_considerada"], 10)
        self.assertIsNotNone(df["calculos"]["fundo"])
        self.assertIsNone(df["calculos"]["topo"])
        self.assertEqual(df["calculos"]["consolidado"]["fitas"]["iso_principal"]["perda_metros"], 20.0)

        # Roebel assimétrico (fundo=10, topo=3) mesmo com barras_topo_fundo_iguais=True
        r_asym = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 10, "topo": 3}},
            content_type="application/json",
        )
        self.assertEqual(r_asym.status_code, 200)
        da = r_asym.json()
        self.assertEqual(da["calculos"]["fundo"]["n_barras"], 10)
        self.assertEqual(da["calculos"]["topo"]["n_barras"], 3)
        self.assertEqual(da["calculos"]["quantidade_barras_considerada"], 13)
        fita_cons = da["calculos"]["consolidado"]["fitas"]["iso_principal"]
        self.assertEqual(fita_cons["quantidade_pecas"], 13)
        self.assertEqual(fita_cons["perda_metros"], 26.0)

        # Exporta Excel e valida cabeçalho, colunas e valores com openpyxl
        r_xlsx = self.client.get(url_exp, {"os": self.os_roebel.numero})
        self.assertEqual(r_xlsx.status_code, 200)
        wb = load_workbook(BytesIO(r_xlsx.content))
        ws = wb.active
        self.assertIn("13 barras", str(ws["A2"].value))
        self.assertIn("Fundo: 10", str(ws["A2"].value))
        self.assertIn("Topo: 3", str(ws["A2"].value))
        self.assertEqual(ws.max_column, 6)
        self.assertEqual([cell.value for cell in ws[4]], [
            "Nº", "Material", "Quantidade total calculada", "Unidade",
            "Quantidade recomendada", "Aplicação (etapa)",
        ])

        linhas = {}
        for row in range(5, ws.max_row + 1):
            mat_nome = ws.cell(row=row, column=2).value
            aplic = ws.cell(row=row, column=6).value
            linhas[(mat_nome, aplic)] = {
                "calc": ws.cell(row=row, column=3).value,
                "unid": ws.cell(row=row, column=4).value,
                "rec": ws.cell(row=row, column=5).value,
            }

        # Fundo + Topo consolidados na mesma linha sem repetir lados na descrição
        self.assertIn(("Mica Lote 30m", "Isolação principal (quantitativo provisório)"), linhas)
        row_iso = linhas[("Mica Lote 30m", "Isolação principal (quantitativo provisório)")]
        self.assertEqual(row_iso["unid"], "rolos")
        self.assertEqual(row_iso["calc"], fita_cons["rolos_total"] - fita_cons["rolos_extras_perda"])
        self.assertEqual(row_iso["rec"], fita_cons["rolos_total_margem"])
        self.assertEqual(linhas[("Cobre Lote 10x2", "Condutor")]["unid"], "kg")

        # Fita sem comprimento de rolo deixa rolos em branco e sinaliza pendência
        r_sr = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "iso_principal_id": str(self.iso_sem_rolo.id)},
            content_type="application/json",
        )
        self.assertEqual(r_sr.status_code, 200)
        r_xlsx_sr = self.client.get(url_exp, {"os": self.os_roebel.numero})
        wb_sr = load_workbook(BytesIO(r_xlsx_sr.content))
        ws_sr = wb_sr.active
        encontrou_pendencia = False
        for row in range(5, ws_sr.max_row + 1):
            if ws_sr.cell(row=row, column=2).value == "Mica Sem Rolo":
                self.assertEqual(ws_sr.cell(row=row, column=4).value, "m")
                self.assertIn("comprimento do rolo", str(ws_sr.cell(row=row, column=6).value).lower())
                encontrou_pendencia = True
        self.assertTrue(encontrou_pendencia)

    def test_projeto_separa_os_maquina_simulacao_exportacoes_e_reset(self):
        from io import BytesIO
        from urllib.parse import urlencode

        from openpyxl import load_workbook
        from pypdf import PdfReader

        from portal.projetos.contexto import url_prontuario, url_secao

        ordem = self.os_unica
        ordem.maquinas.add(self.maq_roebel)

        entrada = self.client.get(url_secao("calculos", ordem.pk))
        self.assertContains(entrada, "data-projetos-seletor")
        self.assertContains(entrada, url_secao("calculos", ordem.pk, maquina=self.maq_roebel.pk))
        dados_principal = entrada.context["initial_data"]
        self.assertTrue(dados_principal["em_projeto"])
        self.assertEqual(dados_principal["maquina"]["id"], self.maq_unica.pk)
        self.assertEqual(dados_principal["ordens"], [])

        fabrica = self.client.get(url_secao("calculos", ordem.pk, maquina=self.maq_roebel.pk, secao="fabricacao"))
        dados_roebel = fabrica.context["initial_data"]
        self.assertEqual(dados_roebel["secao_inicial"], "fabricacao")
        self.assertEqual(dados_roebel["maquina"]["id"], self.maq_roebel.pk)
        self.assertEqual(dados_roebel["maquina"]["prontuario_url"], url_prontuario(ordem, self.maq_roebel))
        api_bobina = dados_principal["urls"]["api_compilar"]
        api_barra = dados_roebel["urls"]["api_compilar"]

        for api, lote, coeficiente in (
            (api_bobina, {"tipo": "bobinas", "quantidade": 7}, "1.15"),
            (api_barra, {"tipo": "roebel", "fundo": 5, "topo": 3}, "1.20"),
        ):
            resp = self.client.post(
                api, {"os": ordem.numero, "lote": lote, "coeficiente_seguranca": coeficiente},
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 200)

        api_outra_os = dados_roebel["urls"]["api_compilar"].split("?")[0] + "?" + urlencode({
            "projeto_os": self.os_roebel.pk, "maquina": self.maq_roebel.pk,
        })
        self.assertEqual(self.client.get(api_outra_os).json()["lote"]["quantidade_aplicada"], 50)
        self.client.post(
            api_outra_os, {"lote": {"tipo": "roebel", "fundo": 2, "topo": 0}},
            content_type="application/json",
        )
        self.assertEqual(self.client.get(api_barra).json()["lote"]["quantidade_aplicada"], 8)
        self.assertEqual(self.client.get(api_bobina).json()["lote"]["quantidade_aplicada"], 7)
        self.assertAlmostEqual(self.client.get(api_bobina).json()["simulacao"]["coeficiente_seguranca"], 1.15)

        excel = self.client.get(dados_roebel["urls"]["exportar_materiais"])
        self.assertEqual(excel.status_code, 200)
        self.assertIn(self.maq_roebel.numero_serie, excel["Content-Disposition"])
        with BytesIO(excel.content) as arquivo:
            planilha = load_workbook(arquivo)
            texto = planilha.active["A2"].value
            planilha.close()
        self.assertIn(self.maq_roebel.numero_serie, texto)
        self.assertIn("8 barras", texto)
        pdf = self.client.get(dados_roebel["urls"]["exportar_resultados_pdf"])
        self.assertEqual(pdf.status_code, 200)
        self.assertIn(self.maq_roebel.numero_serie, pdf["Content-Disposition"])
        texto_pdf = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf.content)).pages)
        self.assertIn(self.maq_roebel.numero_serie, texto_pdf)
        self.assertIn("8 barras", texto_pdf)

        invalido = urlencode({"projeto_os": ordem.pk, "maquina": self.maq_cav.pk})
        self.assertEqual(self.client.get(url_secao("calculos", ordem.pk, maquina=self.maq_cav.pk)).status_code, 404)
        self.assertEqual(self.client.post(
            f"{reverse('calculos:api_compilar')}?{invalido}", {"reset": True}, content_type="application/json",
        ).status_code, 404)
        self.assertEqual(self.client.get(f"{reverse('calculos:exportar_materiais')}?{invalido}").status_code, 404)
        self.assertEqual(self.client.post(
            api_barra, {"os": self.os_roebel.numero, "reset": True}, content_type="application/json",
        ).status_code, 400)

        self.assertEqual(self.client.post(api_barra, {"reset": True}, content_type="application/json").status_code, 200)
        self.assertEqual(self.client.get(api_barra).json()["lote"]["quantidade_aplicada"], 50)
        self.assertEqual(self.client.get(api_bobina).json()["lote"]["quantidade_aplicada"], 7)
        self.assertEqual(self.client.get(api_outra_os).json()["lote"]["quantidade_aplicada"], 2)

    def test_atualizar_calculos_rele_cadastro_e_preserva_simulacao(self):
        from portal.projetos.contexto import url_secao

        janela = url_secao("calculos", self.os_unica.pk, janela=1)
        api = self.client.get(janela).context["initial_data"]["urls"]["api_compilar"]
        simulado = self.client.post(
            api, {"lote": {"tipo": "bobinas", "quantidade": 15}}, content_type="application/json",
        ).json()
        self.assertEqual(simulado["calculos"]["status"], "ok")
        peso_antes = simulado["calculos"]["fundo"]["peso_cobre_total_kg"]

        self.condutor.densidade_kg_m3 = Decimal("9020")
        self.condutor.save(update_fields=["densidade_kg_m3"])
        atualizado = self.client.get(f"{api}&secao=fabricacao").json()

        self.assertGreater(atualizado["calculos"]["fundo"]["peso_cobre_total_kg"], peso_antes)
        self.assertEqual(atualizado["lote"]["quantidade_aplicada"], 15)
        self.assertEqual(atualizado["secao_inicial"], "fabricacao")
        self.assertEqual(atualizado["maquina"]["id"], self.maq_unica.pk)

    def test_projeto_sem_principal_pede_escolha_e_conserva_simulacao_legada(self):
        from portal.projetos.contexto import url_secao

        sessao = self.client.session
        sessao["simulacao_calculos"] = {
            "os_numero": self.os_unica.numero, "lote": {"tipo": "bobinas", "quantidade": 12},
        }
        sessao.save()
        principal = self.client.get(url_secao("calculos", self.os_unica.pk)).context["initial_data"]
        self.assertEqual(principal["lote"]["quantidade_aplicada"], 12)

        ordem = OrdemServico.objects.create(numero="OS-LT-SEM-PRINCIPAL", cliente=self.cliente)
        ordem.maquinas.add(self.maq_unica, self.maq_roebel)
        resposta = self.client.get(url_secao("calculos", ordem.pk))
        self.assertContains(resposta, "Selecione uma máquina vinculada")
        self.assertContains(resposta, url_secao("calculos", ordem.pk, maquina=self.maq_roebel.pk))
        secundario = self.client.get(url_secao("calculos", ordem.pk, maquina=self.maq_unica.pk)).context["initial_data"]
        self.assertEqual(secundario["lote"]["quantidade_aplicada"], 30)
        ordem.maquinas.remove(self.maq_roebel)
        unica = self.client.get(url_secao("calculos", ordem.pk)).context["initial_data"]
        self.assertEqual(unica["maquina"]["id"], self.maq_unica.pk)

    def test_exportacao_pdf_conserva_lote_e_separa_etapas(self):
        from io import BytesIO
        from pypdf import PdfReader

        os_numero = self.os_roebel.numero
        self.client.post(
            reverse("calculos:api_compilar"),
            data={"os": os_numero, "lote": {"tipo": "roebel", "fundo": 10, "topo": 3}},
            content_type="application/json",
        )
        url = reverse("calculos:exportar_resultados_pdf")
        resposta = self.client.get(url, {"os": os_numero})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/pdf")
        self.assertTrue(resposta["Content-Disposition"].endswith('.pdf"'))
        texto = "\n".join(page.extract_text() for page in PdfReader(BytesIO(resposta.content)).pages)
        for trecho in (
            f"OS {os_numero}", "13 barras", "Fundo: 10", "Topo: 3",
            "Fabricação", "Corte de condutores", "Cobre Lote 10x2",
            "Isolação das barras", "Bobinagem",
        ):
            self.assertIn(trecho, texto)
        self.assertLess(texto.index("Fabricação"), texto.index("Bobinagem"))
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_excel_usa_unidade_da_cotacao_vigente(self):
        from io import BytesIO
        from openpyxl import load_workbook

        from cadastros.models import UnidadeMedida
        from materiais.models import PrecoFornecedorMaterial, ResinaVerniz
        from calculos.calculos.rolos_fita import POLITICA_ROLOS_PERDA_FIXA
        from calculos.services.lista_materiais_excel import gerar_lista_materiais_excel

        metros = UnidadeMedida.objects.create(nome="Metro", simbolo="m")
        gramas = UnidadeMedida.objects.create(nome="Grama", simbolo="g")
        lata = UnidadeMedida.objects.create(nome="Lata", simbolo="lata")
        PrecoFornecedorMaterial.objects.create(material=self.iso_principal, unidade_preco=metros)
        PrecoFornecedorMaterial.objects.create(
            material=self.iso_principal, unidade_preco=gramas, ativo=False, preferencial=True,
        )
        resina = ResinaVerniz.objects.create(nome="Resina de teste comercial", quantidade_embalagem=Decimal("5"))
        PrecoFornecedorMaterial.objects.create(material=resina, unidade_preco=lata)

        dados = {
            "is_multiespira": True,
            "politica_rolos_fita": POLITICA_ROLOS_PERDA_FIXA,
            "fundo": {
                "iso_principal": {"id": self.iso_principal.pk, "nome": self.iso_principal.nome},
                "resultado_iso_principal": {
                    "calculavel": True, "metros_total": 42, "metros_total_margem": 44,
                    "comprimento_rolo_m": 30, "quantidade_pecas": 2,
                },
                "resultado_resina_f": {
                    "calculavel": True, "kg_total": 5, "kg_total_margem": 6,
                    "componentes": [{
                        "material_id": resina.pk, "nome": resina.nome, "papel": "Base",
                        "kg_total": 5, "kg_total_margem": 6,
                    }],
                },
            },
        }
        ws = load_workbook(BytesIO(gerar_lista_materiais_excel(dados, "OS-COMERCIAL"))).active
        linhas = {row[1]: row[2:5] for row in ws.iter_rows(min_row=5, values_only=True)}
        self.assertEqual(linhas[self.iso_principal.nome], (42, "m", 48))
        self.assertEqual(linhas[resina.nome], (1, "latas", 2))

    def test_insumos_corte_condutores_funcoes_puras_e_bordas(self):
        from calculos.calculos.insumos_corte_condutores import (
            CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES,
            CAPACIDADE_FITA_CREPE_BOBINAS,
            CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS,
            calcular_escova_rotativa_roebel,
            calcular_fita_crepe_bobinas,
            calcular_fita_crepe_roebel,
            calcular_insumos_corte_bobinas,
            calcular_insumos_corte_roebel,
        )

        self.assertEqual(CAPACIDADE_FITA_CREPE_ROEBEL_BARRAS, 10)
        self.assertEqual(CAPACIDADE_FITA_CREPE_BOBINAS, 5)
        self.assertEqual(CAPACIDADE_ESCOVA_ROTATIVA_CONDUTORES, 300)

        # Roebel: 10 e 11 barras -> 1 e 2 rolos
        r10 = calcular_fita_crepe_roebel(5, 5)
        self.assertTrue(r10["calculavel"])
        self.assertEqual(r10["quantidade"], 1)
        self.assertEqual(r10["unidade"], "rolo")
        self.assertEqual(r10["base_tipo"], "barras")
        r11 = calcular_fita_crepe_roebel(6, 5)
        self.assertEqual(r11["quantidade"], 2)

        # Bobinas (Multiespiras e Cavalete): 5 e 6 bobinas -> 1 e 2 rolos, sem escova
        b5 = calcular_insumos_corte_bobinas(5)
        self.assertNotIn("escova_rotativa", b5)
        self.assertEqual(b5["fita_crepe"]["quantidade"], 1)
        self.assertEqual(b5["fita_crepe"]["base_tipo"], "bobinas")
        b6 = calcular_fita_crepe_bobinas(6)
        self.assertEqual(b6["quantidade"], 2)

        # Escova rotativa: 300 e 301 condutores -> 1 e 2 pares -> 2 e 4 unidades
        e300 = calcular_escova_rotativa_roebel(15, 0, 20, 0)
        self.assertTrue(e300["calculavel"])
        self.assertEqual(e300["total_condutores"], 300)
        self.assertEqual(e300["pares"], 1)
        self.assertEqual(e300["quantidade"], 2)
        self.assertEqual(e300["unidade"], "un.")
        e301 = calcular_escova_rotativa_roebel(1, 0, 301, 0)
        self.assertTrue(e301["calculavel"])
        self.assertEqual(e301["total_condutores"], 301)
        self.assertEqual(e301["pares"], 2)
        self.assertEqual(e301["quantidade"], 4)

        # Exemplo consolidado: 6*20 + 3*40 = 240 -> 1 rolo e 2 unidades (1 par)
        ex = calcular_insumos_corte_roebel(6, 3, 20, 40)
        self.assertEqual(ex["fita_crepe"]["quantidade"], 1)
        self.assertEqual(ex["fita_crepe"]["quantidade_pecas"], 9)
        self.assertEqual(ex["escova_rotativa"]["total_condutores"], 240)
        self.assertEqual(ex["escova_rotativa"]["pares"], 1)
        self.assertEqual(ex["escova_rotativa"]["quantidade"], 2)

        # Lado zerado dispensa condutores; lado ativo sem condutores gera pendência (quantidade=None)
        e_lado_zero = calcular_escova_rotativa_roebel(0, 10, None, 20)
        self.assertTrue(e_lado_zero["calculavel"])
        self.assertEqual(e_lado_zero["total_condutores"], 200)
        self.assertEqual(e_lado_zero["pares"], 1)
        self.assertEqual(e_lado_zero["quantidade"], 2)

        e_pend = calcular_escova_rotativa_roebel(10, 0, 0, 20)
        self.assertFalse(e_pend["calculavel"])
        self.assertIsNone(e_pend["quantidade"])
        self.assertIn("Barra de Fundo", e_pend["motivo_indisponivel"])

        # Zero explícito difere de quantidade indisponível (None)
        z_fita = calcular_fita_crepe_roebel(0, 0)
        self.assertTrue(z_fita["calculavel"])
        self.assertEqual(z_fita["quantidade"], 0)
        z_esc = calcular_escova_rotativa_roebel(0, 0, None, None)
        self.assertTrue(z_esc["calculavel"])
        self.assertEqual(z_esc["quantidade"], 0)

        n_fita = calcular_fita_crepe_roebel(None, 5)
        self.assertFalse(n_fita["calculavel"])
        self.assertIsNone(n_fita["quantidade"])
        n_bob = calcular_fita_crepe_bobinas(None)
        self.assertFalse(n_bob["calculavel"])
        self.assertIsNone(n_bob["quantidade"])

    def test_insumos_corte_condutores_integracao_memoria_lotes_e_excel(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from cadastros.models import DadosEstator

        url = reverse("calculos:api_compilar")
        url_exp = reverse("calculos:exportar_materiais")

        def _ler_linhas_excel(resp_xlsx):
            wb = load_workbook(BytesIO(resp_xlsx.content))
            ws = wb.active
            linhas = []
            for row in range(5, ws.max_row + 1):
                linhas.append({
                    "num": ws.cell(row=row, column=1).value,
                    "material": ws.cell(row=row, column=2).value,
                    "calc": ws.cell(row=row, column=3).value,
                    "unid": ws.cell(row=row, column=4).value,
                    "rec": ws.cell(row=row, column=5).value,
                    "aplic": ws.cell(row=row, column=6).value,
                })
            return linhas

        # 1) Roebel padrão (24 + 24 + 2 sobressalentes = 50 barras, 4 cond/barra = 200 condutores)
        r_pad = self.client.get(url, {"os": self.os_roebel.numero})
        self.assertEqual(r_pad.status_code, 200)
        ins_pad = r_pad.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_pad["fita_crepe"]["quantidade"], 5)
        self.assertEqual(ins_pad["fita_crepe"]["quantidade_pecas"], 50)
        self.assertEqual(ins_pad["escova_rotativa"]["total_condutores"], 200)
        self.assertEqual(ins_pad["escova_rotativa"]["pares"], 1)
        self.assertEqual(ins_pad["escova_rotativa"]["quantidade"], 2)

        # 2) Roebel 10 vs 11 barras no lote simulado -> 1 vs 2 rolos
        r10 = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 5, "topo": 5}},
            content_type="application/json",
        )
        self.assertEqual(r10.json()["calculos"]["insumos_corte_condutores"]["fita_crepe"]["quantidade"], 1)

        r11 = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 6, "topo": 5}},
            content_type="application/json",
        )
        self.assertEqual(r11.json()["calculos"]["insumos_corte_condutores"]["fita_crepe"]["quantidade"], 2)

        # 3) Roebel com lados distintos: 6 fundo x 20 condutores e 3 topo x 40 condutores -> 240 condutores, 1 rolo e 1 par
        est_r = DadosEstator.objects.get(maquina=self.maq_roebel)
        est_r.barras_topo_fundo_iguais = False
        est_r.condutores_barra_fundo = 20
        est_r.condutores_barra_topo = 40
        est_r.save()

        r_ex = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 6, "topo": 3}},
            content_type="application/json",
        )
        self.assertEqual(r_ex.status_code, 200)
        ins_ex = r_ex.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_ex["fita_crepe"]["quantidade"], 1)
        self.assertEqual(ins_ex["escova_rotativa"]["total_condutores"], 240)
        self.assertEqual(ins_ex["escova_rotativa"]["pares"], 1)
        self.assertEqual(ins_ex["escova_rotativa"]["quantidade"], 2)

        mem_fita = ins_ex["fita_crepe"]["memoria_calculo"]
        self.assertIn("6 + 3 = 9 barras", mem_fita["passos"][0]["substituicao"])
        self.assertIn("teto(9 ÷ 10) = 1 rolo", mem_fita["passos"][1]["substituicao"])

        mem_esc = ins_ex["escova_rotativa"]["memoria_calculo"]
        substs_esc = " | ".join(p["substituicao"] for p in mem_esc["passos"])
        self.assertIn("6 × 20 = 120 condutores", substs_esc)
        self.assertIn("3 × 40 = 120 condutores", substs_esc)
        self.assertIn("120 + 120 = 240 condutores", substs_esc)
        self.assertIn("teto(240 ÷ 300) = 1 par", substs_esc)
        self.assertIn("1 × 2 = 2 un.", substs_esc)

        # Excel Roebel: duas linhas, quantidade inteira em calc, unidade rolos/un., margem e extras vazios
        r_xlsx_ex = self.client.get(url_exp, {"os": self.os_roebel.numero})
        self.assertEqual(r_xlsx_ex.status_code, 200)
        linhas_ex = _ler_linhas_excel(r_xlsx_ex)
        fita_rows = [l for l in linhas_ex if l["material"] == "Fita crepe"]
        esc_rows = [l for l in linhas_ex if l["material"] == "Escova rotativa"]
        self.assertEqual(len(fita_rows), 1)
        self.assertEqual(len(esc_rows), 1)
        self.assertEqual(fita_rows[0]["calc"], 1)
        self.assertEqual(fita_rows[0]["unid"], "rolos")
        self.assertIsNone(fita_rows[0]["rec"])
        self.assertEqual(fita_rows[0]["aplic"], "Corte de condutores + Limpeza de pontas")
        self.assertEqual(esc_rows[0]["calc"], 2)
        self.assertEqual(esc_rows[0]["unid"], "un.")
        self.assertIsNone(esc_rows[0]["rec"])
        self.assertEqual(esc_rows[0]["aplic"], "Corte de condutores + Limpeza de pontas")

        # 4) Roebel 300 e 302 condutores -> 1 e 2 pares -> 2 e 4 unidades
        est_r.condutores_barra_fundo = 20
        est_r.condutores_barra_topo = 2
        est_r.save()
        r_300 = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 15, "topo": 0}},
            content_type="application/json",
        )
        ins_300 = r_300.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_300["escova_rotativa"]["total_condutores"], 300)
        self.assertEqual(ins_300["escova_rotativa"]["pares"], 1)
        self.assertEqual(ins_300["escova_rotativa"]["quantidade"], 2)

        r_302 = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 15, "topo": 1}},
            content_type="application/json",
        )
        ins_302 = r_302.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_302["escova_rotativa"]["total_condutores"], 302)
        self.assertEqual(ins_302["escova_rotativa"]["pares"], 2)
        self.assertEqual(ins_302["escova_rotativa"]["quantidade"], 4)

        # 5) Lado ativo sem condutores -> fita calculada, escova indisponível sem subtotal inventado e fora do Excel
        est_r.condutores_barra_fundo = 0
        est_r.condutores_barra_topo = 20
        est_r.save()
        r_pend = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 10, "topo": 0}},
            content_type="application/json",
        )
        ins_pend = r_pend.json()["calculos"]["insumos_corte_condutores"]
        self.assertTrue(ins_pend["fita_crepe"]["calculavel"])
        self.assertEqual(ins_pend["fita_crepe"]["quantidade"], 1)
        self.assertFalse(ins_pend["escova_rotativa"]["calculavel"])
        self.assertIsNone(ins_pend["escova_rotativa"]["quantidade"])
        self.assertIn("Barra de Fundo", ins_pend["escova_rotativa"]["motivo_indisponivel"])
        self.assertIn("indisponível", ins_pend["escova_rotativa"]["memoria_calculo"]["passos"][0]["substituicao"])
        linhas_pend = _ler_linhas_excel(self.client.get(url_exp, {"os": self.os_roebel.numero}))
        self.assertEqual(len([l for l in linhas_pend if l["material"] == "Fita crepe"]), 1)
        self.assertEqual(len([l for l in linhas_pend if l["material"] == "Escova rotativa"]), 0)

        # Restaurar padrão da máquina (lote: None) com ambos lados válidos (sobressalente entra uma vez)
        est_r.condutores_barra_fundo = 20
        est_r.condutores_barra_topo = 20
        est_r.save()
        r_rest = self.client.post(
            url,
            data={"os": self.os_roebel.numero, "lote": None},
            content_type="application/json",
        )
        ins_rest = r_rest.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_rest["fita_crepe"]["quantidade_pecas"], 50)
        self.assertEqual(ins_rest["fita_crepe"]["quantidade"], 5)
        self.assertEqual(ins_rest["escova_rotativa"]["total_condutores"], 1000)
        self.assertEqual(ins_rest["escova_rotativa"]["pares"], 4)
        self.assertEqual(ins_rest["escova_rotativa"]["quantidade"], 8)
        linhas_rest = _ler_linhas_excel(self.client.get(url_exp, {"os": self.os_roebel.numero}))
        self.assertEqual([l["calc"] for l in linhas_rest if l["material"] == "Fita crepe"], [5])
        self.assertEqual([l["calc"] for l in linhas_rest if l["material"] == "Escova rotativa"], [8])

        # 6) Multiespiras: 5 e 6 bobinas -> 1 e 2 rolos, sem escova na resposta nem no Excel
        r_m5 = self.client.post(
            url,
            data={"os": self.os_unica.numero, "lote": {"tipo": "bobinas", "quantidade": 5}},
            content_type="application/json",
        )
        ins_m5 = r_m5.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_m5["fita_crepe"]["quantidade"], 1)
        self.assertNotIn("escova_rotativa", ins_m5)
        r_m6 = self.client.post(
            url,
            data={"os": self.os_unica.numero, "lote": {"tipo": "bobinas", "quantidade": 6}},
            content_type="application/json",
        )
        self.assertEqual(r_m6.json()["calculos"]["insumos_corte_condutores"]["fita_crepe"]["quantidade"], 2)
        linhas_m6 = _ler_linhas_excel(self.client.get(url_exp, {"os": self.os_unica.numero}))
        self.assertEqual([l["calc"] for l in linhas_m6 if l["material"] == "Fita crepe"], [2])
        self.assertEqual([l["unid"] for l in linhas_m6 if l["material"] == "Fita crepe"], ["rolos"])
        self.assertEqual(len([l for l in linhas_m6 if l["material"] == "Escova rotativa"]), 0)

        # 7) Cavalete com vários passos: soma 2 + 3 = 5 -> 1 rolo; 3 + 3 = 6 -> 2 rolos (sem escova)
        r_c5 = self.client.post(
            url,
            data={
                "os": self.os_cav.numero,
                "lote": {
                    "tipo": "variacoes",
                    "grupos": [
                        {"id": self.var_1.id, "quantidade": 2},
                        {"id": self.var_2.id, "quantidade": 3},
                    ],
                },
            },
            content_type="application/json",
        )
        ins_c5 = r_c5.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_c5["fita_crepe"]["quantidade_pecas"], 5)
        self.assertEqual(ins_c5["fita_crepe"]["quantidade"], 1)
        self.assertNotIn("escova_rotativa", ins_c5)

        r_c6 = self.client.post(
            url,
            data={
                "os": self.os_cav.numero,
                "lote": {
                    "tipo": "variacoes",
                    "grupos": [
                        {"id": self.var_1.id, "quantidade": 3},
                        {"id": self.var_2.id, "quantidade": 3},
                    ],
                },
            },
            content_type="application/json",
        )
        ins_c6 = r_c6.json()["calculos"]["insumos_corte_condutores"]
        self.assertEqual(ins_c6["fita_crepe"]["quantidade_pecas"], 6)
        self.assertEqual(ins_c6["fita_crepe"]["quantidade"], 2)
        self.assertNotIn("escova_rotativa", ins_c6)
        linhas_c6 = _ler_linhas_excel(self.client.get(url_exp, {"os": self.os_cav.numero}))
        self.assertEqual([l["calc"] for l in linhas_c6 if l["material"] == "Fita crepe"], [2])
        self.assertEqual(len([l for l in linhas_c6 if l["material"] == "Escova rotativa"]), 0)


class IsolacaoTransposicaoRoebelTests(TestCase):
    """Cobertura completa das regras de corte transversal da isolação da transposição Roebel."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from cadastros.models import (
            Cliente,
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
            OrdemServico,
        )
        from materiais.models import Condutor, Isolacao

        User = get_user_model()
        self.user = User.objects.create_user(username="tester_transp_roebel", password="123")
        self.client.force_login(self.user)

        self.cliente = Cliente.objects.create(nome="Cliente Transposição")
        self.condutor = Condutor.objects.create(
            codigo_material="COND-TR-01",
            nome="Cobre Transp 10x2",
            forma="retangular",
            largura_mm=Decimal("10"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("10.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        self.iso_transp_914 = Isolacao.objects.create(
            codigo_material="ISO-TR-914",
            nome="Nomex Transposição 914mm",
            finalidades=["condutores", "entre_espiras"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=Decimal("30"),
        )
        self.iso_transp_alt = Isolacao.objects.create(
            codigo_material="ISO-TR-ALT",
            nome="Mylar Transposição 500mm",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("500"),
            comprimento_rolo_m=Decimal("25"),
        )
        self.iso_transp_sem_rolo = Isolacao.objects.create(
            codigo_material="ISO-TR-SR",
            nome="Nomex Sem Rolo",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=None,
        )
        self.iso_principal = Isolacao.objects.create(
            codigo_material="ISO-PR-TR",
            nome="Mica Principal TR",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("30"),
        )

        # Máquina Roebel de referência (288 fundo + 288 topo = 576 barras, 40 transp/barra, 40 mm, margem 0%)
        self.maq_roebel = Maquina.objects.create(numero_serie="ROEBEL-TR-576", cliente=self.cliente)
        DadosEstator.objects.create(
            maquina=self.maq_roebel,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            numero_barras_fundo=288,
            numero_barras_topo=288,
            barras_topo_fundo_iguais=True,
            condutores_barra_fundo=20,
            condutores_barra_topo=20,
        )
        DadosGeometricosMaquina.objects.create(
            maquina=self.maq_roebel, ranhura_b=Decimal("25"), ranhura_c=Decimal("80")
        )
        DadosConstrutivosBobina.objects.create(
            maquina=self.maq_roebel,
            fundo_l=Decimal("1000"),
            fundo_a=Decimal("200"),
            fundo_b=Decimal("200"),
            fundo_c=Decimal("50"),
            fundo_d=Decimal("50"),
            barras_topo_fundo_iguais=True,
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=self.maq_roebel,
                posicao=pos,
                condutor=self.condutor,
                isolacao_condutores=self.iso_transp_914,
                isolacao_principal=self.iso_principal,
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=40,
                coeficiente_seguranca_bobinas=Decimal("1.00"),
            )
        self.os_roebel = OrdemServico.objects.create(
            numero="OS-TR-576",
            nome="Gerador Roebel 576",
            cliente=self.cliente,
            maquina=self.maq_roebel,
        )

    def test_exemplo_referencia_e_margem_10_porcento(self):
        from calculos.calculos.isolacao_transposicao import (
            LARGURA_TIRA_TRANSPOSICAO_MM,
            calcular_isolacao_transposicao,
            formatar_metros_transposicao,
            formatar_rolos_transposicao,
        )

        self.assertEqual(LARGURA_TIRA_TRANSPOSICAO_MM, Decimal("16"))
        mat = {"id": 1, "nome": "Nomex 914", "largura_mm": Decimal("914"), "comprimento_rolo_m": Decimal("30")}

        # Exemplo sem margem
        res = calcular_isolacao_transposicao(
            material=mat,
            comprimento_transposicao_mm=Decimal("40"),
            n_transposicao=40,
            n_barras=576,
            fator_margem=Decimal("1"),
        )
        self.assertTrue(res["calculavel"])
        self.assertEqual(res["pecas_por_tira"], 22)
        self.assertEqual(res["sobra_transversal_mm"], Decimal("34"))
        self.assertEqual(res["pecas_necessarias"], 23040)
        self.assertEqual(res["tiras_necessarias"], 1048)
        self.assertEqual(res["pecas_excedentes"], 16)
        self.assertEqual(res["metros_total"], Decimal("16.768"))
        self.assertEqual(res["rolos_equivalentes"], Decimal("16.768") / Decimal("30"))
        self.assertEqual(formatar_metros_transposicao(res["metros_total"]), "16,768")
        self.assertEqual(formatar_rolos_transposicao(res["rolos_equivalentes"]), "0,6")
        # Empate no décimo arredonda para cima (ROUND_HALF_UP)
        self.assertEqual(formatar_rolos_transposicao(Decimal("0.25")), "0,3")

        # Exemplo com margem de 10%
        res_m = calcular_isolacao_transposicao(
            material=mat,
            comprimento_transposicao_mm=Decimal("40"),
            n_transposicao=40,
            n_barras=576,
            fator_margem=Decimal("1.10"),
        )
        self.assertEqual(res_m["pecas_necessarias_margem"], 25344)
        self.assertEqual(res_m["tiras_necessarias_margem"], 1152)
        self.assertEqual(res_m["metros_total_margem"], Decimal("18.432"))
        self.assertEqual(res_m["rolos_equivalentes_margem"], Decimal("18.432") / Decimal("30"))

    def test_corte_compativel_entre_fundo_e_topo_compartilha_tira_antes_do_teto(self):
        from calculos.calculos.isolacao_transposicao import (
            calcular_isolacao_transposicao,
            consolidar_isolacao_transposicao,
        )

        mat = {"id": 1, "nome": "Nomex 914", "largura_mm": Decimal("914"), "comprimento_rolo_m": Decimal("30")}
        r_fundo = calcular_isolacao_transposicao(
            material=mat, comprimento_transposicao_mm=Decimal("40"), n_transposicao=1, n_barras=1
        )
        r_topo = calcular_isolacao_transposicao(
            material=mat, comprimento_transposicao_mm=Decimal("40"), n_transposicao=21, n_barras=1
        )
        # Isolados teriam 1 tira cada (0,016 + 0,016 = 0,032 m)
        self.assertEqual(r_fundo["tiras_necessarias"], 1)
        self.assertEqual(r_topo["tiras_necessarias"], 1)

        # Consolidados somam 1 + 21 = 22 peças -> 1 única tira de 16 mm = 0,016 m
        cons = consolidar_isolacao_transposicao([("Barra de Fundo", r_fundo), ("Barra de Topo", r_topo)])
        self.assertTrue(cons["calculavel"])
        self.assertEqual(cons["pecas_necessarias"], 22)
        self.assertEqual(cons["tiras_necessarias"], 1)
        self.assertEqual(cons["pecas_excedentes"], 0)
        self.assertEqual(cons["metros_total"], Decimal("0.016"))
        self.assertEqual(len(cons["cortes"]), 1)
        self.assertEqual(cons["cortes"][0]["lados_labels"], ["Barra de Fundo", "Barra de Topo"])

    def test_cortes_diferentes_e_materiais_distintos(self):
        from calculos.calculos.isolacao_transposicao import (
            calcular_isolacao_transposicao,
            consolidar_isolacao_transposicao,
        )

        mat_a = {"id": 10, "nome": "Nomex A", "largura_mm": Decimal("914"), "comprimento_rolo_m": Decimal("30")}
        mat_b = {"id": 20, "nome": "Mylar B", "largura_mm": Decimal("500"), "comprimento_rolo_m": Decimal("25")}

        # Mesmo material com comprimentos diferentes: 40 mm (1 peça -> 1 tira) e 50 mm (1 peça -> 1 tira)
        c1 = calcular_isolacao_transposicao(
            material=mat_a, comprimento_transposicao_mm=Decimal("40"), n_transposicao=1, n_barras=1
        )
        c2 = calcular_isolacao_transposicao(
            material=mat_a, comprimento_transposicao_mm=Decimal("50"), n_transposicao=1, n_barras=1
        )
        cons_cortes = consolidar_isolacao_transposicao([("Barra de Fundo", c1), ("Barra de Topo", c2)])
        self.assertEqual(len(cons_cortes["cortes"]), 2)
        self.assertEqual(cons_cortes["tiras_necessarias"], 2)
        self.assertEqual(cons_cortes["metros_total"], Decimal("0.032"))
        self.assertEqual(cons_cortes["rolos_equivalentes"], Decimal("0.032") / Decimal("30"))

        # Materiais distintos: equivalentes independentes e equivalente geral = None
        cb = calcular_isolacao_transposicao(
            material=mat_b, comprimento_transposicao_mm=Decimal("50"), n_transposicao=10, n_barras=1
        )
        cons_mats = consolidar_isolacao_transposicao([("Barra de Fundo", c1), ("Barra de Topo", cb)])
        self.assertTrue(cons_mats["multiplos_materiais"])
        self.assertEqual(len(cons_mats["materiais"]), 2)
        self.assertIsNone(cons_mats["rolos_equivalentes"])
        self.assertIsNone(cons_mats["rolos_equivalentes_margem"])
        self.assertEqual(cons_mats["materiais"][0]["rolos_equivalentes"], Decimal("0.016") / Decimal("30"))
        self.assertEqual(cons_mats["materiais"][1]["rolos_equivalentes"], Decimal("0.016") / Decimal("25"))

    def test_dados_incompletos_zero_explicito_e_parcial(self):
        from calculos.calculos.isolacao_transposicao import (
            calcular_isolacao_transposicao,
            consolidar_isolacao_transposicao,
        )

        # Sem largura_mm -> pendência nomeando largura_mm
        sem_larg = calcular_isolacao_transposicao(
            material={"id": 1, "nome": "Sem Largura", "comprimento_rolo_m": Decimal("30")},
            comprimento_transposicao_mm=Decimal("40"),
            n_transposicao=10,
            n_barras=2,
        )
        self.assertFalse(sem_larg["calculavel"])
        self.assertIn("largura_mm", sem_larg["motivo_indisponivel"])

        # Largura menor que comprimento_transposicao_mm -> nenhuma peça cabe no corte
        sem_rend = calcular_isolacao_transposicao(
            material={"id": 1, "nome": "Estreito", "largura_mm": Decimal("30"), "comprimento_rolo_m": Decimal("30")},
            comprimento_transposicao_mm=Decimal("40"),
            n_transposicao=10,
            n_barras=2,
        )
        self.assertFalse(sem_rend["calculavel"])
        self.assertIn("Nenhuma peça cabe no corte", sem_rend["motivo_indisponivel"])

        # Zero transposições explícito -> consumo zero, sem pendências de rendimento nem de comprimento do rolo
        zero_exp = calcular_isolacao_transposicao(
            material={"id": 1, "nome": "Sem Dados", "largura_mm": None, "comprimento_rolo_m": None},
            comprimento_transposicao_mm=None,
            n_transposicao=0,
            n_barras=10,
        )
        self.assertTrue(zero_exp["calculavel"])
        self.assertEqual(zero_exp["pecas_necessarias"], 0)
        self.assertEqual(zero_exp["metros_total"], Decimal("0"))
        self.assertEqual(zero_exp["rolos_equivalentes"], Decimal("0"))
        self.assertEqual(zero_exp["pendencias"], [])
        self.assertIsNone(zero_exp["aviso"])

        # Lado pendente na consolidação -> sinaliza parcial e identifica o lado
        ok_lado = calcular_isolacao_transposicao(
            material={"id": 1, "nome": "Nomex", "largura_mm": Decimal("914"), "comprimento_rolo_m": Decimal("30")},
            comprimento_transposicao_mm=Decimal("40"),
            n_transposicao=22,
            n_barras=1,
        )
        cons_parcial = consolidar_isolacao_transposicao([("Barra de Fundo", ok_lado), ("Barra de Topo", sem_larg)])
        self.assertTrue(cons_parcial["calculavel"])
        self.assertTrue(cons_parcial["parcial"])
        self.assertEqual(cons_parcial["lados_pendentes"][0]["lado"], "Barra de Topo")

    def test_lote_simulado_restauracao_helper_e_excel_openpyxl(self):
        from io import BytesIO
        from openpyxl import load_workbook

        url_api = reverse("calculos:api_compilar")
        url_exp = reverse("calculos:exportar_materiais")

        # 1) Lote padrão (288 + 288 = 576 barras, margem 0% -> 16,768 m e 16,768/30 rolos)
        r_padrao = self.client.get(url_api, {"os": self.os_roebel.numero})
        self.assertEqual(r_padrao.status_code, 200)
        dp = r_padrao.json()
        cons_iso = dp["calculos"]["consolidado"]["iso_transposicao"]
        self.assertTrue(cons_iso["calculavel"])
        self.assertAlmostEqual(cons_iso["metros_total"], 16.768, places=6)
        self.assertAlmostEqual(cons_iso["rolos_equivalentes"], 16.768 / 30, places=6)
        self.assertNotIn("iso_transposicao", dp["calculos"]["consolidado"]["fitas"])
        mem_cons = dp["calculos"]["consolidado"]["memorias"]["iso_transposicao"]
        self.assertIn("23.040", mem_cons["passos"][0]["substituicao"])

        # Excel no lote padrão: célula numérica, formato até 3 casas (metros) e 1 casa (rolos), finalidade exata
        r_xlsx = self.client.get(url_exp, {"os": self.os_roebel.numero})
        self.assertEqual(r_xlsx.status_code, 200)
        wb = load_workbook(BytesIO(r_xlsx.content))
        ws = wb.active
        achou = False
        for row in range(5, ws.max_row + 1):
            if ws.cell(row=row, column=2).value == "Nomex Transposição 914mm":
                self.assertEqual(ws.cell(row=row, column=6).value, "Isolação da transposição")
                self.assertEqual(ws.cell(row=row, column=4).value, "rolos")
                for coluna in (3, 5):
                    celula = ws.cell(row=row, column=coluna)
                    self.assertAlmostEqual(float(celula.value), 16.768 / 30, places=6)
                    self.assertEqual(celula.number_format, "#,##0.0")
                achou = True
        self.assertTrue(achou)

        # 2) Lote simulado (somente fundo=10, topo=0 -> 10×40=400 peças -> teto(400/22)=19 tiras -> 0,304 m)
        r_sim = self.client.post(
            url_api,
            data={"os": self.os_roebel.numero, "lote": {"tipo": "roebel", "fundo": 10, "topo": 0}},
            content_type="application/json",
        )
        self.assertEqual(r_sim.status_code, 200)
        ds = r_sim.json()
        self.assertIsNone(ds["calculos"]["topo"])
        cons_sim = ds["calculos"]["consolidado"]["iso_transposicao"]
        self.assertEqual(cons_sim["pecas_necessarias"], 400)
        self.assertEqual(cons_sim["tiras_necessarias"], 19)
        self.assertAlmostEqual(cons_sim["metros_total"], 0.304, places=6)
        self.assertIn("400", ds["calculos"]["consolidado"]["memorias"]["iso_transposicao"]["passos"][0]["substituicao"])

        # Excel acompanha o lote simulado
        r_xlsx_sim = self.client.get(url_exp, {"os": self.os_roebel.numero})
        wb_sim = load_workbook(BytesIO(r_xlsx_sim.content))
        ws_sim = wb_sim.active
        for row in range(5, ws_sim.max_row + 1):
            if ws_sim.cell(row=row, column=2).value == "Nomex Transposição 914mm":
                self.assertEqual(ws_sim.cell(row=row, column=4).value, "rolos")
                self.assertAlmostEqual(float(ws_sim.cell(row=row, column=3).value), 0.304 / 30, places=6)

        # 3) Restaurar padrão restaura as 576 barras e 16,768 m
        r_rest = self.client.post(
            url_api,
            data={"os": self.os_roebel.numero, "lote": None},
            content_type="application/json",
        )
        self.assertEqual(r_rest.status_code, 200)
        dr = r_rest.json()
        self.assertEqual(dr["calculos"]["quantidade_barras_considerada"], 576)
        self.assertAlmostEqual(dr["calculos"]["consolidado"]["iso_transposicao"]["metros_total"], 16.768, places=6)

        # 4) Material sem comprimento de rolo deixa célula de rolos vazia no Excel e preserva metros
        r_sr = self.client.post(
            url_api,
            data={"os": self.os_roebel.numero, "iso_condutores_id": str(self.iso_transp_sem_rolo.id)},
            content_type="application/json",
        )
        self.assertEqual(r_sr.status_code, 200)
        dsr = r_sr.json()
        self.assertIsNone(dsr["calculos"]["consolidado"]["iso_transposicao_rolos_total"])
        self.assertAlmostEqual(dsr["calculos"]["consolidado"]["iso_transposicao"]["metros_total"], 16.768, places=6)
        r_xlsx_sr = self.client.get(url_exp, {"os": self.os_roebel.numero})
        wb_sr = load_workbook(BytesIO(r_xlsx_sr.content))
        ws_sr = wb_sr.active
        achou_sr = False
        for row in range(5, ws_sr.max_row + 1):
            if ws_sr.cell(row=row, column=2).value == "Nomex Sem Rolo":
                self.assertAlmostEqual(float(ws_sr.cell(row=row, column=3).value), 16.768, places=6)
                self.assertEqual(ws_sr.cell(row=row, column=4).value, "m")
                achou_sr = True
        self.assertTrue(achou_sr)

    def test_visibilidade_exclusiva_roebel_omite_transposicao_em_multiespiras_e_cavalete(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
            OrdemServico,
        )

        url_api = reverse("calculos:api_compilar")
        url_exp = reverse("calculos:exportar_materiais")

        for idx, tipo_bobinado in enumerate(("imbricado", "cavalete"), start=1):
            with self.subTest(tipo_bobinado=tipo_bobinado):
                maq = Maquina.objects.create(numero_serie=f"MULTI-OMIT-{idx}", cliente=self.cliente)
                DadosEstator.objects.create(
                    maquina=maq,
                    tipo_bobina="multiespiras",
                    tipo_bobinado=tipo_bobinado,
                    numero_bobinas=10,
                    numero_espiras_por_bobina=3,
                    numero_condutores_por_espira=2,
                )
                DadosGeometricosMaquina.objects.create(
                    maquina=maq, ranhura_b=Decimal("25"), ranhura_c=Decimal("80")
                )
                DadosConstrutivosBobina.objects.create(
                    maquina=maq,
                    croqui_k=Decimal("1000"),
                    croqui_j=Decimal("400"),
                    croqui_l=Decimal("400"),
                    croqui_ponta=Decimal("100"),
                )
                MateriaisBobinagemRoebel.objects.create(
                    maquina=maq,
                    posicao="unica",
                    condutor=self.condutor,
                    isolacao_condutores=self.iso_transp_914,  # preenchido para espiras!
                    isolacao_principal=self.iso_principal,
                    comprimento_transposicao_mm=Decimal("40"),
                    n_transposicao=40,
                )
                os_obj = OrdemServico.objects.create(
                    numero=f"OS-MULTI-OMIT-{idx}",
                    nome=f"Multiespira {tipo_bobinado}",
                    cliente=self.cliente,
                    maquina=maq,
                )

                resp = self.client.get(url_api, {"os": os_obj.numero})
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                cons = data["calculos"]["consolidado"]
                self.assertNotIn("iso_transposicao", cons)
                self.assertNotIn("iso_transposicao_metros_total", cons)
                self.assertNotIn("iso_transposicao_rolos_total", cons)
                self.assertNotIn("iso_transposicao", cons.get("memorias", {}))
                self.assertIsNone(data["simulacao"]["iso_condutores_id"])
                self.assertNotIn("resultado_iso_transposicao", data["calculos"]["fundo"])

                # Excel não contém Isolação da transposição
                r_xlsx = self.client.get(url_exp, {"os": os_obj.numero})
                wb = load_workbook(BytesIO(r_xlsx.content))
                ws = wb.active
                aplicacoes = [
                    str(ws.cell(row=r, column=6).value or "")
                    for r in range(5, ws.max_row + 1)
                ]
                self.assertFalse(any("transposi" in a.lower() for a in aplicacoes))
                self.assertTrue(any("espiras" in a.lower() for a in aplicacoes))

        # Roebel dupla também apresenta a aplicação
        self.maq_roebel.dados_estator.tipo_construcao_roebel = "dupla"
        self.maq_roebel.dados_estator.save(update_fields=["tipo_construcao_roebel"])
        resp_dupla = self.client.get(url_api, {"os": self.os_roebel.numero})
        self.assertEqual(resp_dupla.status_code, 200)
        self.assertTrue(resp_dupla.json()["calculos"]["consolidado"]["iso_transposicao"]["calculavel"])


class IsolacaoPapelFilmeMassaKgTests(TestCase):
    """Testa conversão metros -> kg via `metros_por_kg` em Papel / Filme Isolante."""

    def test_helper_massa_isolacao_apenas_papel_filme_positivo(self):
        from calculos.calculos.massa_isolacao import anexar_massa_isolacao, obter_metros_por_kg_isolacao

        mat_papel = {"categoria": "papel_filme", "metros_por_kg": Decimal("12.5")}
        mat_mica = {"categoria": "fita_mica", "metros_por_kg": Decimal("12.5")}
        mat_zero = {"categoria": "papel_filme", "metros_por_kg": Decimal("0")}

        self.assertEqual(obter_metros_por_kg_isolacao(mat_papel), Decimal("12.5"))
        self.assertIsNone(obter_metros_por_kg_isolacao(mat_mica))
        self.assertIsNone(obter_metros_por_kg_isolacao(mat_zero))

        res = {
            "calculavel": True,
            "metros_total": Decimal("25"),
            "metros_total_margem": Decimal("27.5"),
            "aviso": "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada.",
        }
        anexar_massa_isolacao(res, mat_papel)
        self.assertEqual(res["unidade_principal"], "kg")
        self.assertEqual(res["metros_por_kg"], Decimal("12.5"))
        self.assertEqual(res["kg_total"], Decimal("2"))
        self.assertEqual(res["kg_total_margem"], Decimal("2.2"))
        self.assertIsNone(res["aviso"])

    def test_roebel_transposicao_e_multiespira_espiras_em_kg_e_excel(self):
        from decimal import Decimal
        from io import BytesIO
        from django.contrib.auth import get_user_model
        from django.urls import reverse
        from openpyxl import load_workbook
        from cadastros.models import (
            Cliente,
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
            OrdemServico,
        )
        from materiais.models import Condutor, Isolacao

        user = get_user_model().objects.create_user(username="u_papel_kg", password="x")
        self.client.force_login(user)

        cliente = Cliente.objects.create(nome="Cliente Papel Kg")
        condutor = Condutor.objects.create(
            codigo_material="COND-PKG-1",
            nome="Condutor Teste Kg",
            forma="retangular",
            largura_mm=Decimal("2.0"),
            altura_mm=Decimal("6.0"),
            largura_isolacao_mm=Decimal("2.4"),
            altura_isolacao_mm=Decimal("6.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        papel_transp = Isolacao.objects.create(
            codigo_material="ISO-PF-TR",
            nome="Nomex Papel 10 m/kg",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["condutores"],
            espessura_mm=Decimal("0.30"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=None,
            metros_por_kg=Decimal("10"),
        )
        papel_espiras = Isolacao.objects.create(
            codigo_material="ISO-PF-ESP",
            nome="Filme Poliéster 20 m/kg",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["entre_espiras"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=None,
            metros_por_kg=Decimal("20"),
        )
        iso_princ = Isolacao.objects.create(
            codigo_material="ISO-PR-KG",
            nome="Fita Mica Principal",
            categoria=Isolacao.Categoria.FITA_MICA,
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("50"),
        )

        # 1) Roebel com papel_filme na transposição (sem comprimento_rolo_m)
        maq_r = Maquina.objects.create(numero_serie="ROEBEL-PF-KG", cliente=cliente)
        DadosEstator.objects.create(
            maquina=maq_r,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            numero_barras_fundo=10,
            numero_barras_topo=10,
            barras_topo_fundo_iguais=True,
            condutores_barra_fundo=10,
            condutores_barra_topo=10,
        )
        DadosGeometricosMaquina.objects.create(maquina=maq_r, ranhura_b=Decimal("20"), ranhura_c=Decimal("120"))
        DadosConstrutivosBobina.objects.create(
            maquina=maq_r,
            fundo_l=Decimal("1000"),
            fundo_a=Decimal("400"),
            fundo_b=Decimal("400"),
            fundo_c=Decimal("100"),
            fundo_d=Decimal("100"),
            barras_topo_fundo_iguais=True,
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=maq_r,
                posicao=pos,
                condutor=condutor,
                isolacao_condutores=papel_transp,
                isolacao_principal=iso_princ,
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=20,
                coeficiente_seguranca_bobinas=Decimal("1.10"),
            )
        os_r = OrdemServico.objects.create(numero="OS-PF-R", nome="Roebel Papel Kg", cliente=cliente, maquina=maq_r)

        resp_r = self.client.get(reverse("calculos:api_compilar"), {"os": os_r.numero})
        self.assertEqual(resp_r.status_code, 200)
        cons_r = resp_r.json()["calculos"]["consolidado"]
        cons_iso = cons_r["iso_transposicao"]
        self.assertEqual(cons_iso["unidade_principal"], "kg")
        self.assertAlmostEqual(cons_iso["kg_total"], cons_iso["metros_total"] / 10.0, places=6)
        self.assertAlmostEqual(cons_iso["kg_total_margem"], cons_iso["metros_total_margem"] / 10.0, places=6)
        self.assertIsNone(cons_iso["aviso"])
        titulos_mem_r = [p["titulo"] for p in cons_r["memorias"]["iso_transposicao"]["passos"]]
        self.assertTrue(any("Massa total necessária (kg)" in t for t in titulos_mem_r))

        r_xlsx = self.client.get(reverse("calculos:exportar_materiais"), {"os": os_r.numero})
        self.assertEqual(r_xlsx.status_code, 200)
        wb = load_workbook(BytesIO(r_xlsx.content))
        ws = wb.active
        linhas_transp = [
            [ws.cell(row=r, column=c).value for c in range(1, 7)]
            for r in range(5, ws.max_row + 1)
            if "transposi" in str(ws.cell(row=r, column=6).value or "").lower()
        ]
        self.assertEqual(len(linhas_transp), 1)
        linha_t = linhas_transp[0]
        self.assertEqual(linha_t[3], "kg")
        self.assertAlmostEqual(float(linha_t[2]), cons_iso["kg_total"], places=4)
        self.assertAlmostEqual(float(linha_t[4]), cons_iso["kg_total_margem"], places=4)

        # 2) Multiespiras com papel_filme em isolação entre espiras
        maq_m = Maquina.objects.create(numero_serie="MULTI-PF-KG", cliente=cliente)
        DadosEstator.objects.create(
            maquina=maq_m,
            tipo_bobina="multiespiras",
            tipo_bobinado="imbricado",
            numero_bobinas=10,
            numero_espiras_por_bobina=3,
            numero_condutores_por_espira=2,
        )
        DadosGeometricosMaquina.objects.create(maquina=maq_m, ranhura_b=Decimal("25"), ranhura_c=Decimal("80"))
        DadosConstrutivosBobina.objects.create(
            maquina=maq_m,
            croqui_k=Decimal("1000"),
            croqui_j=Decimal("400"),
            croqui_l=Decimal("400"),
            croqui_ponta=Decimal("100"),
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_m,
            posicao="unica",
            condutor=condutor,
            isolacao_condutores=papel_espiras,
            isolacao_principal=iso_princ,
            coeficiente_seguranca_bobinas=Decimal("1.10"),
        )
        os_m = OrdemServico.objects.create(numero="OS-PF-M", nome="Multi Papel Kg", cliente=cliente, maquina=maq_m)

        resp_m = self.client.get(reverse("calculos:api_compilar"), {"os": os_m.numero})
        self.assertEqual(resp_m.status_code, 200)
        cons_m = resp_m.json()["calculos"]["consolidado"]
        self.assertEqual(cons_m["iso_espiras_unidade_principal"], "kg")
        self.assertAlmostEqual(cons_m["iso_espiras_kg_total"], cons_m["iso_espiras_metros_total"] / 20.0, places=6)
        self.assertAlmostEqual(cons_m["iso_espiras_kg_margem"], cons_m["iso_espiras_metros_margem"] / 20.0, places=6)
        titulos_mem_m = [p["titulo"] for p in cons_m["memorias"]["iso_espiras"]["passos"]]
        self.assertTrue(any("Massa total necessária (kg)" in t for t in titulos_mem_m))

        r_xlsx_m = self.client.get(reverse("calculos:exportar_materiais"), {"os": os_m.numero})
        wb_m = load_workbook(BytesIO(r_xlsx_m.content))
        ws_m = wb_m.active
        linhas_esp = [
            [ws_m.cell(row=r, column=c).value for c in range(1, 7)]
            for r in range(5, ws_m.max_row + 1)
            if "espiras" in str(ws_m.cell(row=r, column=6).value or "").lower()
        ]
        self.assertEqual(len(linhas_esp), 1)
        self.assertEqual(linhas_esp[0][3], "kg")
        self.assertAlmostEqual(float(linhas_esp[0][2]), cons_m["iso_espiras_kg_total"], places=4)
        self.assertEqual(linhas_esp[0][5], "Isolação entre espiras")


class RanhuraTipo2Tests(TestCase):
    """Testa geração parametrizada, validações e enchimento da Ranhura Tipo 2."""

    def test_geometria_referencia_e_segunda_combinacao_com_d_ausente(self):
        from calculos.calculos.perfis_ranhura import construir_perfil_ranhura_tipo_2

        # Referência: A=70, B=24, C=60, D=10, E=8 -> [(8,0), (0,10), (0,70), (24,70), (24,10), (16,0)]
        perfil = construir_perfil_ranhura_tipo_2(
            ranhura_a=Decimal("70"),
            ranhura_b=Decimal("24"),
            ranhura_c=Decimal("60"),
            ranhura_d=Decimal("10"),
            ranhura_e=Decimal("8"),
        )
        self.assertTrue(perfil["valido"])
        self.assertEqual(
            perfil["contorno_ranhura"],
            [
                {"x": 8.0, "y": 0.0},
                {"x": 0.0, "y": 10.0},
                {"x": 0.0, "y": 70.0},
                {"x": 24.0, "y": 70.0},
                {"x": 24.0, "y": 10.0},
                {"x": 16.0, "y": 0.0},
            ],
        )
        self.assertEqual(perfil["inicio_util_y_mm"], 10.0)
        self.assertEqual(perfil["altura_ombro_mm"], 10.0)
        self.assertEqual(perfil["largura_boca_mm"], 8.0)

        # Outro conjunto com D ausente -> deriva A - C = 15 mm
        perfil2 = construir_perfil_ranhura_tipo_2(
            ranhura_a=Decimal("85"),
            ranhura_b=Decimal("30"),
            ranhura_c=Decimal("70"),
            ranhura_d=None,
            ranhura_e=Decimal("12"),
        )
        self.assertTrue(perfil2["valido"])
        self.assertEqual(
            perfil2["contorno_ranhura"],
            [
                {"x": 9.0, "y": 0.0},
                {"x": 0.0, "y": 15.0},
                {"x": 0.0, "y": 85.0},
                {"x": 30.0, "y": 85.0},
                {"x": 30.0, "y": 15.0},
                {"x": 21.0, "y": 0.0},
            ],
        )
        self.assertEqual(perfil2["altura_ombro_mm"], 15.0)

        # D dentro da tolerância 0,01 mm é aceito e posiciona rampas em A - C
        perfil_tol = construir_perfil_ranhura_tipo_2(
            ranhura_a=Decimal("70"),
            ranhura_b=Decimal("24"),
            ranhura_c=Decimal("60"),
            ranhura_d=Decimal("10.01"),
            ranhura_e=Decimal("8"),
        )
        self.assertTrue(perfil_tol["valido"])
        self.assertEqual(perfil_tol["altura_ombro_mm"], 10.0)

    def test_validacoes_inconsistentes_e_ausentes_tipo_2(self):
        from calculos.calculos.perfis_ranhura import construir_perfil_ranhura_tipo_2

        # E vazia -> pendência específica
        sem_e = construir_perfil_ranhura_tipo_2(
            ranhura_a=70, ranhura_b=24, ranhura_c=60, ranhura_d=10, ranhura_e=None
        )
        self.assertFalse(sem_e["valido"])
        self.assertIn("Informe a largura da boca (E) para o Tipo 2", sem_e["aviso"])

        # E = 0 ou E >= B
        for e_inv in (0, 24, 28):
            res = construir_perfil_ranhura_tipo_2(
                ranhura_a=70, ranhura_b=24, ranhura_c=60, ranhura_d=10, ranhura_e=e_inv
            )
            self.assertFalse(res["valido"])
            self.assertIn("ranhura_e", res["erros"])

        # A <= C
        res_ac = construir_perfil_ranhura_tipo_2(
            ranhura_a=60, ranhura_b=24, ranhura_c=60, ranhura_d=None, ranhura_e=8
        )
        self.assertFalse(res_ac["valido"])
        self.assertIn("ranhura_a", res_ac["erros"])

        # D explícito zero ou incompatível além de 0,01 mm
        for d_inv in (0, Decimal("10.02"), Decimal("8")):
            res_d = construir_perfil_ranhura_tipo_2(
                ranhura_a=70, ranhura_b=24, ranhura_c=60, ranhura_d=d_inv, ranhura_e=8
            )
            self.assertFalse(res_d["valido"])
            self.assertIn("ranhura_d", res_d["erros"])

    def test_enchimento_tipo_2_montagem_dupla_cheia_cunha_e_regressao_tipo_1(self):
        from types import SimpleNamespace
        from calculos.calculos.visualizacao_bobinagem import anexar_enchimento_ranhura

        secao = {
            "posicao": "compartilhada",
            "valido": True,
            "largura_mm": 22.0,
            "altura_mm": 24.0,
            "paredes_mm": 2.0,
            "isolacao_principal": True,
            "condutores": [],
            "isolacoes": [],
            "envelope": {"x": 0, "y": 0, "width": 22.0, "height": 24.0, "inner_x": 2.0, "inner_y": 2.0, "inner_width": 18.0, "inner_height": 20.0},
        }
        vis_base = {"tipo": "roebel", "valido": True, "secoes": [secao]}
        perif = SimpleNamespace(
            calcos_ranhura=[
                SimpleNamespace(id=1, posicao="fundo", ordem=1, espessura_mm=2, quantidade=1),
                SimpleNamespace(id=2, posicao="meio", ordem=1, espessura_mm=1.5, quantidade=2),
                SimpleNamespace(id=3, posicao="topo", ordem=1, espessura_mm=2, quantidade=1),
            ]
        )

        # Canal duplo com trecho livre em C (24+24 + 2+3+2 = 55 mm < 60 mm) e cunha trapezoidal ajustada às rampas
        geo_t2 = SimpleNamespace(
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
        res_duplo = anexar_enchimento_ranhura(vis_base, geo_t2, perif)
        ench = res_duplo["enchimento_ranhura"]
        self.assertTrue(ench["valido"])
        self.assertEqual(ench["tipo_ranhura"], "ranhura2")
        self.assertEqual(ench["altura_empilhada_mm"], 55.0)
        self.assertEqual(ench["altura_livre_mm"], 5.0)
        self.assertEqual(len(ench["contorno_ranhura"]), 6)
        self.assertEqual(ench["contorno_ranhura"][0], {"x": 8.0, "y": 0.0})
        self.assertEqual(ench["contorno_ranhura"][-1], {"x": 16.0, "y": 0.0})
        self.assertNotIn("interfere nas rampas", ench.get("aviso") or "")

        # Canal cheio com calço de meio cadastrado gera aviso e monta uma única perna
        geo_t2_cheio = SimpleNamespace(**{**geo_t2.__dict__, "tipo_canal": "cheia"})
        res_cheio = anexar_enchimento_ranhura(vis_base, geo_t2_cheio, perif)
        ench_c = res_cheio["enchimento_ranhura"]
        self.assertTrue(ench_c["valido"])
        self.assertEqual(sum(1 for comp in ench_c["componentes"] if comp["tipo"] == "perna"), 1)
        self.assertIn("canal cheio", ench_c["aviso"].lower())

        # Cunha retangular larga (24×10) interfere nas rampas do Tipo 2 -> aviso sem alterar medidas da cunha
        geo_t2_interf = SimpleNamespace(**{**geo_t2.__dict__, "tipo_calco": "retangular", "calco_a": Decimal("24"), "calco_b": Decimal("10"), "calco_c": None})
        res_interf = anexar_enchimento_ranhura(vis_base, geo_t2_interf, perif)
        self.assertTrue(res_interf["enchimento_ranhura"]["valido"])
        self.assertIn("interfere nas rampas", res_interf["enchimento_ranhura"]["aviso"])
        self.assertEqual(res_interf["enchimento_ranhura"]["cunha"]["largura_mm"], 24.0)

        # Regressão Tipo 1: E vazio continua assumindo E = B
        geo_t1 = SimpleNamespace(**{**geo_t2.__dict__, "tipo_ranhura": "ranhura1", "ranhura_e": None})
        res_t1 = anexar_enchimento_ranhura(vis_base, geo_t1, perif)
        self.assertTrue(res_t1["enchimento_ranhura"]["valido"])
        self.assertEqual(res_t1["enchimento_ranhura"]["largura_boca_mm"], 24.0)


class RanhuraTipo1Tests(SimpleTestCase):
    def test_perfil_com_encaixe_e_boca_aberta(self):
        from calculos.calculos.perfis_ranhura import construir_perfil_ranhura_tipo_1

        cotas = dict(ranhura_a="68", ranhura_b="22.5", ranhura_c="53.25", ranhura_f="43.4")
        perfil = construir_perfil_ranhura_tipo_1(**cotas, ranhura_e="22.75", ranhura_d="14.74")
        self.assertTrue(perfil["valido"], perfil)
        self.assertEqual(perfil["altura_ombro_mm"], 14.75)
        self.assertEqual(perfil["largura_encaixe_mm"], 43.4)
        pontos = [(p["x"], p["y"]) for p in perfil["contorno_ranhura"]]
        self.assertEqual(pontos, [
            (-0.125, 0), (-10.45, 14.75), (0, 14.75), (0, 68),
            (22.5, 68), (22.5, 14.75), (32.95, 14.75), (22.625, 0),
        ])
        perfil_sem_e_d = construir_perfil_ranhura_tipo_1(**cotas)
        self.assertEqual(perfil_sem_e_d["largura_boca_mm"], 22.5)
        self.assertEqual(perfil_sem_e_d["abertura_mm"], 14.75)

    def test_rejeita_encaixe_fora_do_perfil_ou_altura_divergente(self):
        from calculos.calculos.perfis_ranhura import construir_perfil_ranhura_tipo_1

        cotas = dict(ranhura_a=70, ranhura_b=24, ranhura_c=60, ranhura_e=28, ranhura_f=36)
        for campo, valor in (("ranhura_f", 28), ("ranhura_f", 24), ("ranhura_f", -1), ("ranhura_d", 9)):
            with self.subTest(campo=campo, valor=valor):
                perfil = construir_perfil_ranhura_tipo_1(**{**cotas, campo: valor})
                self.assertFalse(perfil["valido"])
                self.assertIn(campo, perfil["erros"])

    def test_previa_encaixa_cunha_mais_larga_que_b_e_preserva_geometria_legada(self):
        from calculos.calculos.visualizacao_bobinagem import anexar_enchimento_ranhura

        secao = dict(posicao="unica", valido=True, largura_mm=22, altura_mm=24, envelope={"width": 22})
        visualizacao = {"secoes": [secao]}
        geo = dict(
            tipo_ranhura="ranhura1", tipo_canal="duplo",
            ranhura_a=70, ranhura_b=24, ranhura_c=60, ranhura_f=40,
            tipo_calco="trapezoidal", calco_a=38, calco_b=24, calco_c=10, calco_d=500,
        )
        enchimento = anexar_enchimento_ranhura(visualizacao, geo)["enchimento_ranhura"]
        self.assertTrue(enchimento["valido"])
        self.assertEqual(enchimento["cunha"]["largura_mm"], 38)
        self.assertEqual(enchimento["largura_encaixe_mm"], 40)
        self.assertNotIn("A cunha", enchimento["aviso"] or "")
        pernas = [(c["x_mm"], c["y_mm"]) for c in enchimento["componentes"]]
        self.assertEqual(pernas, [(1, 46), (1, 22)])

        geo["calco_a"] = 42
        interferencia = anexar_enchimento_ranhura(visualizacao, geo)["enchimento_ranhura"]
        self.assertTrue(interferencia["valido"])
        self.assertIn("A cunha interfere nas rampas", interferencia["aviso"])

        geo.update(ranhura_f=0, ranhura_d=9)
        legado = anexar_enchimento_ranhura(visualizacao, geo)["enchimento_ranhura"]
        self.assertTrue(legado["valido"])
        self.assertEqual(legado["largura_boca_mm"], 24)
        self.assertEqual(legado["altura_ombro_mm"], 9)
        self.assertEqual(len(legado["contorno_ranhura"]), 6)
        self.assertIn("Informe a largura do encaixe (F)", legado["aviso"])


class IsolacaoEntreColunasRoebelTests(TestCase):
    def _criar_material_colunas(self, codigo, largura_mm=Decimal("1000"), comprimento_rolo_m=None, metros_por_kg=None):
        return Isolacao.objects.create(
            codigo_material=codigo,
            nome=f"Isolante Entre Colunas {codigo}",
            categoria="papel_filme",
            finalidades=["entre_colunas", "condutores"],
            espessura_mm=Decimal("0.30"),
            largura_mm=largura_mm,
            comprimento_rolo_m=comprimento_rolo_m,
            metros_por_kg=metros_por_kg,
        )

    def test_caso_referencia_200_barras_margem_e_fronteiras_teto(self):
        from calculos.calculos.isolacao_entre_colunas import calcular_isolacao_entre_colunas

        mat = self._criar_material_colunas("IEC-REF-1", largura_mm=Decimal("1000"))

        res = calcular_isolacao_entre_colunas(
            material=mat,
            altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"),
            n_barras=200,
            fator_margem=Decimal("1.00"),
        )
        self.assertTrue(res["calculavel"])
        self.assertEqual(res["unidade_principal"], "m")
        self.assertEqual(res["largura_corte_mm"], Decimal("52.50"))
        self.assertEqual(res["tiras_por_comprimento"], 19)
        self.assertEqual(res["tiras_necessarias"], 200)
        self.assertEqual(res["comprimentos_de_corte"], 11)
        self.assertEqual(res["tiras_obtidas"], 209)
        self.assertEqual(res["tiras_sobrantes"], 9)
        self.assertEqual(res["metros_total"], Decimal("16.5"))
        self.assertEqual(res["metros_total_margem"], Decimal("16.5"))

        res_m = calcular_isolacao_entre_colunas(
            material=mat,
            altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"),
            n_barras=200,
            fator_margem=Decimal("1.10"),
        )
        self.assertEqual(res_m["tiras_necessarias_margem"], 220)
        self.assertEqual(res_m["comprimentos_de_corte_margem"], 12)
        self.assertEqual(res_m["metros_total_margem"], Decimal("18"))

        # Fronteira do teto: 19 -> 1 comprimento (1.5 m), 20 -> 2 comprimentos (3 m)
        res_19 = calcular_isolacao_entre_colunas(
            material=mat,
            altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"),
            n_barras=19,
            fator_margem=Decimal("1.00"),
        )
        self.assertEqual(res_19["comprimentos_de_corte"], 1)
        self.assertEqual(res_19["tiras_sobrantes"], 0)
        self.assertEqual(res_19["metros_total"], Decimal("1.5"))

        res_20 = calcular_isolacao_entre_colunas(
            material=mat,
            altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"),
            n_barras=20,
            fator_margem=Decimal("1.00"),
        )
        self.assertEqual(res_20["comprimentos_de_corte"], 2)
        self.assertEqual(res_20["tiras_sobrantes"], 18)
        self.assertEqual(res_20["metros_total"], Decimal("3"))

    def test_consolidacao_compativel_incompativel_materiais_distintos_e_parcial(self):
        from calculos.calculos.isolacao_entre_colunas import (
            calcular_isolacao_entre_colunas,
            consolidar_isolacao_entre_colunas,
        )

        mat_a = self._criar_material_colunas("IEC-CON-A", largura_mm=Decimal("1000"))
        mat_b = self._criar_material_colunas("IEC-CON-B", largura_mm=Decimal("1000"))

        # 1) Compatível: Fundo 10 + Topo 9 -> 19 tiras -> 1 comprimento (1.5 m), não 3 m
        r_f = calcular_isolacao_entre_colunas(
            material=mat_a, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=10, fator_margem=Decimal("1.00"),
        )
        r_t = calcular_isolacao_entre_colunas(
            material=mat_a, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=9, fator_margem=Decimal("1.00"),
        )
        cons = consolidar_isolacao_entre_colunas([("Barra de Fundo", r_f), ("Barra de Topo", r_t)])
        self.assertTrue(cons["calculavel"])
        self.assertFalse(cons["parcial"])
        self.assertEqual(cons["tiras_necessarias"], 19)
        self.assertEqual(cons["comprimentos_de_corte"], 1)
        self.assertEqual(cons["metros_total"], Decimal("1.5"))

        # 2) Fatores distintos por lado: 10*1.00 + 10*1.10 = 21 tiras -> 2 comprimentos = 3 m
        r_f2 = calcular_isolacao_entre_colunas(
            material=mat_a, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=10, fator_margem=Decimal("1.00"),
        )
        r_t2 = calcular_isolacao_entre_colunas(
            material=mat_a, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=10, fator_margem=Decimal("1.10"),
        )
        cons_f = consolidar_isolacao_entre_colunas([("Barra de Fundo", r_f2), ("Barra de Topo", r_t2)])
        self.assertEqual(cons_f["tiras_necessarias"], 20)
        self.assertEqual(cons_f["tiras_necessarias_margem"], 21)
        self.assertEqual(cons_f["comprimentos_de_corte_margem"], 2)
        self.assertEqual(cons_f["metros_total_margem"], Decimal("3"))

        # 3) Cortes incompatíveis do mesmo material -> tetos independentes somados
        r_t_inc = calcular_isolacao_entre_colunas(
            material=mat_a, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1960"), n_barras=9, fator_margem=Decimal("1.00"),
        )
        cons_inc = consolidar_isolacao_entre_colunas([("Barra de Fundo", r_f), ("Barra de Topo", r_t_inc)])
        self.assertEqual(len(cons_inc["cortes"]), 2)
        self.assertEqual(len(cons_inc["materiais"]), 1)
        self.assertEqual(cons_inc["metros_total"], Decimal("3.5"))  # 1.5 m + 2.0 m

        # 4) Materiais distintos -> 2 entradas em materiais[]
        r_t_b = calcular_isolacao_entre_colunas(
            material=mat_b, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=9, fator_margem=Decimal("1.00"),
        )
        cons_mat = consolidar_isolacao_entre_colunas([("Barra de Fundo", r_f), ("Barra de Topo", r_t_b)])
        self.assertTrue(cons_mat["multiplos_materiais"])
        self.assertEqual(len(cons_mat["materiais"]), 2)

        # 5) Lado parcial (um válido, outro sem largura)
        mat_sem_larg = self._criar_material_colunas("IEC-SEM-LARG", largura_mm=None)
        r_err = calcular_isolacao_entre_colunas(
            material=mat_sem_larg, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=5, fator_margem=Decimal("1.00"),
        )
        self.assertFalse(r_err["calculavel"])
        cons_parc = consolidar_isolacao_entre_colunas([("Barra de Fundo", r_f), ("Barra de Topo", r_err)])
        self.assertTrue(cons_parc["calculavel"])
        self.assertTrue(cons_parc["parcial"])
        self.assertEqual(len(cons_parc["lados_pendentes"]), 1)
        self.assertEqual(len(cons_parc["materiais"]), 2)
        self.assertEqual(cons_parc["materiais"][1]["status"], "indisponivel")

    def test_validacoes_opcional_lote_zero_largura_e_rolo_menor_que_tira(self):
        from calculos.calculos.isolacao_entre_colunas import calcular_isolacao_entre_colunas

        # Sem material -> opcional, sem pendências
        res_vazio = calcular_isolacao_entre_colunas(
            material=None, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=20,
        )
        self.assertFalse(res_vazio["calculavel"])
        self.assertEqual(res_vazio["pendencias"], [])

        # Lote explicitamente zero -> 0 m sem pendência
        mat_ok = self._criar_material_colunas("IEC-VAL-1", largura_mm=Decimal("1000"))
        res_zero = calcular_isolacao_entre_colunas(
            material=mat_ok, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=0,
        )
        self.assertTrue(res_zero["calculavel"])
        self.assertEqual(res_zero["metros_total"], Decimal("0"))
        self.assertEqual(res_zero["pendencias"], [])

        # Largura do rolo menor que largura reservada (+5%) -> erro
        mat_estreito = self._criar_material_colunas("IEC-VAL-2", largura_mm=Decimal("52"))
        res_est = calcular_isolacao_entre_colunas(
            material=mat_estreito, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=10,
        )
        self.assertFalse(res_est["calculavel"])
        self.assertTrue(res_est["pendencias"])

        # Comprimento do rolo menor que comprimento da tira -> erro
        mat_rolo_curto = self._criar_material_colunas(
            "IEC-VAL-3", largura_mm=Decimal("1000"), comprimento_rolo_m=Decimal("1.0")
        )
        res_curto = calcular_isolacao_entre_colunas(
            material=mat_rolo_curto, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=Decimal("1460"), n_barras=10,
        )
        self.assertFalse(res_curto["calculavel"])
        self.assertIn("menor que o comprimento de uma tira", res_curto["motivo_indisponivel"])

        # Sem L positivo, os 40 mm de excedente não formam uma tira válida.
        res_sem_reta = calcular_isolacao_entre_colunas(
            material=mat_ok, altura_feixe_reta_mm=Decimal("50"),
            comprimento_parte_reta_mm=0, n_barras=10,
        )
        self.assertFalse(res_sem_reta["calculavel"])
        self.assertIn("parte reta da barra", res_sem_reta["motivo_indisponivel"])

    def test_roebel_simples_dupla_pontas_parede_papel_filme_lote_e_excel(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
        )
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import (
            coletar_itens_lista_materiais,
            gerar_lista_materiais_excel,
        )
        from materiais.models import Condutor

        cond = Condutor.objects.create(
            codigo_material="IEC-C1",
            nome="Cobre Entre Colunas",
            forma="retangular",
            largura_mm=Decimal("8"),
            altura_mm=Decimal("4"),
            largura_isolacao_mm=Decimal("8.5"),
            altura_isolacao_mm=Decimal("5.0"),
            densidade_kg_m3=Decimal("8960"),
        )
        # Mesmo material papel_filme com metros_por_kg=10 usado tanto na transposição quanto entre colunas
        mat_pf = self._criar_material_colunas(
            "IEC-PF-10",
            largura_mm=Decimal("1000"),
            comprimento_rolo_m=Decimal("30"),
            metros_por_kg=Decimal("10"),
        )
        iso_princ = Isolacao.objects.create(
            codigo_material="IEC-PRINC",
            nome="Mica Principal IEC",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=Decimal("50"),
        )

        maq = Maquina.objects.create(numero_serie="MAQ-IEC-01")
        est = DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            barras_topo_fundo_iguais=False,
            numero_barras_fundo=10,
            numero_barras_topo=8,
            condutores_barra_fundo=18,  # 18 condutores * 5.0 + 2*0.30 (iso_condutores) = 50.6 mm -> 18 tiras/comp
            condutores_barra_topo=18,
        )
        geo = DadosGeometricosMaquina.objects.create(
            maquina=maq,
            ranhura_a=Decimal("80"),
            ranhura_b=Decimal("24"),
            ranhura_c=Decimal("70"),
            folga_ranhura=Decimal("0.5"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq,
            barras_topo_fundo_iguais=True,
            topo_l=Decimal("1000"),
            topo_a=Decimal("200"),
            topo_b=Decimal("200"),
            topo_c=Decimal("50"),
            topo_d=Decimal("50"),
            fundo_l=Decimal("1000"),
            fundo_a=Decimal("200"),
            fundo_b=Decimal("200"),
            fundo_c=Decimal("50"),
            fundo_d=Decimal("50"),
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=maq,
                posicao=pos,
                condutor=cond,
                isolacao_condutores=mat_pf,
                isolacao_entre_colunas=mat_pf,
                isolacao_principal=iso_princ,
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=36,
                sobressalente_bobinas=Decimal("0"),
                coeficiente_seguranca_bobinas=Decimal("1.00"),
            )

        res_simples = CompiladorCalculos(maquina=maq).executar()
        self.assertEqual(res_simples["status"], "ok")
        fundo = res_simples["fundo"]
        self.assertEqual(fundo.comprimento_total_cobre_mm, Decimal("1500"))
        self.assertEqual(fundo.resultado_iso_entre_colunas["comprimento_tira_mm"], Decimal("1040"))
        # altura_feixe_reta_mm em Roebel simples com 18 condutores de 5.0 mm + 2 * 0.30 mm transposição = 50.600 mm
        self.assertEqual(fundo.resultado_iso_entre_colunas["altura_feixe_reta_mm"], Decimal("50.600"))
        # Mesmo sendo papel_filme com metros_por_kg=10, entre colunas fica em METROS!
        self.assertEqual(fundo.resultado_iso_entre_colunas["unidade_principal"], "m")
        self.assertNotIn("kg_total", fundo.resultado_iso_entre_colunas)
        memoria_fundo = fundo.resultado_iso_entre_colunas["memoria_calculo"]
        memoria_total = res_simples["consolidado"]["memorias"]["iso_entre_colunas"]
        for memoria in (memoria_fundo, memoria_total):
            passo = next(p for p in memoria["passos"] if "Comprimento de cada tira" in p["titulo"])
            self.assertIn("20 mm em cada extremidade", passo["formula"])
            self.assertEqual(passo["substituicao"], "1.000,00 mm + 20 mm + 20 mm = 1.040,00 mm")

        cons_col = res_simples["consolidado"]["iso_entre_colunas"]
        # O rolo rende 18 tiras e atende às 18 barras em um corte de 1,04 m.
        self.assertEqual(cons_col["tiras_necessarias"], 18)
        self.assertEqual(cons_col["comprimentos_de_corte"], 1)
        self.assertEqual(cons_col["metros_total"], Decimal("1.04"))
        self.assertEqual(cons_col["unidade_principal"], "m")
        self.assertIn("iso_entre_colunas", res_simples["consolidado"]["memorias"])

        # Alterar parede externa (ranhura_b) NÃO altera altura_feixe_reta_mm nem metros entre colunas
        geo.ranhura_b = Decimal("30")
        geo.save(update_fields=["ranhura_b"])
        maq.refresh_from_db()
        res_parede_maior = CompiladorCalculos(maquina=maq).executar()
        self.assertEqual(
            res_parede_maior["fundo"].resultado_iso_entre_colunas["altura_feixe_reta_mm"],
            Decimal("50.600"),
        )
        self.assertEqual(
            res_parede_maior["consolidado"]["iso_entre_colunas"]["metros_total"],
            Decimal("1.04"),
        )

        # Roebel dupla: altura interna aumenta, mas continua 1 tira por barra
        est.tipo_construcao_roebel = "dupla"
        est.save(update_fields=["tipo_construcao_roebel"])
        maq.refresh_from_db()
        res_dupla = CompiladorCalculos(maquina=maq).executar()
        self.assertGreater(
            res_dupla["fundo"].resultado_iso_entre_colunas["altura_feixe_reta_mm"],
            Decimal("50.600"),
        )
        self.assertEqual(res_dupla["fundo"].resultado_iso_entre_colunas["tiras_por_barra"], 1)

        # Volta para simples e verifica Excel + lote simulado + duas linhas distintas para o mesmo material
        est.tipo_construcao_roebel = "simples"
        est.save(update_fields=["tipo_construcao_roebel"])
        maq.refresh_from_db()
        res_lote = CompiladorCalculos(
            maquina=maq,
            lote={"tipo": "roebel", "fundo": 100, "topo": 100},
        ).executar()
        # 200 barras ÷ 18 tiras por corte exige 12 cortes de 1,04 m.
        self.assertEqual(res_lote["consolidado"]["iso_entre_colunas"]["metros_total"], Decimal("12.48"))

        itens_excel = coletar_itens_lista_materiais(res_lote)
        linhas_entre_col = [i for i in itens_excel if "Isolação entre colunas" in i["aplicacoes"][0]]
        linhas_transp = [i for i in itens_excel if "Isolação da transposição" in i["aplicacoes"][0]]
        self.assertEqual(len(linhas_entre_col), 1)
        self.assertEqual(len(linhas_transp), 1)
        self.assertEqual(linhas_entre_col[0]["unidade"], "m")
        self.assertEqual(linhas_entre_col[0]["quantidade"], Decimal("12.48"))
        self.assertIsNone(linhas_entre_col[0]["perda_metros"])
        self.assertIsNone(linhas_entre_col[0]["rolos_extras_perda"])
        self.assertIsNone(linhas_entre_col[0]["rolos_recomendados"])
        # Transposição com metros_por_kg continua em kg, enquanto entre colunas fica em m!
        self.assertEqual(linhas_transp[0]["unidade"], "kg")

        xlsx_bytes = gerar_lista_materiais_excel(res_lote, "OS-IEC", "Projeto IEC")
        wb = load_workbook(BytesIO(xlsx_bytes))
        ws = wb.active
        linhas_planilha = list(ws.iter_rows(min_row=5, values_only=True))
        linha_col = next(r for r in linhas_planilha if r[5] and "Isolação entre colunas" in str(r[5]))
        self.assertEqual(float(linha_col[2]), 12.48)
        self.assertEqual(linha_col[3], "m")
        self.assertEqual(ws.max_column, 6)

    def test_omitido_em_multiespiras_e_cavalete(self):
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
        )
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import coletar_itens_lista_materiais
        from materiais.models import Condutor

        cond = Condutor.objects.create(
            codigo_material="IEC-MULT-C",
            nome="Cobre Mult",
            forma="retangular",
            largura_mm=Decimal("6"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("6.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        mat_col = self._criar_material_colunas("IEC-MULT-I", largura_mm=Decimal("1000"))

        for bobinado in ("imbricado", "cavalete"):
            maq = Maquina.objects.create(numero_serie=f"MAQ-IEC-{bobinado}")
            DadosEstator.objects.create(
                maquina=maq,
                tipo_bobina="multiespiras",
                tipo_bobinado=bobinado,
                numero_bobinas=12,
                numero_espiras_por_bobina=4,
                numero_condutores_por_espira=2,
            )
            DadosGeometricosMaquina.objects.create(
                maquina=maq, ranhura_a=Decimal("60"), ranhura_b=Decimal("20"), ranhura_c=Decimal("50"),
            )
            DadosConstrutivosBobina.objects.create(
                maquina=maq, croqui_k=Decimal("1000"), croqui_j=Decimal("200"), croqui_l=Decimal("200"), croqui_ponta=Decimal("50"),
            )
            MateriaisBobinagemRoebel.objects.create(
                maquina=maq, posicao="unica", condutor=cond, isolacao_entre_colunas=mat_col,
            )
            res = CompiladorCalculos(maquina=maq).executar()
            self.assertEqual(res["status"], "ok")
            self.assertNotIn("iso_entre_colunas", res["consolidado"])
            itens_excel = coletar_itens_lista_materiais(res)
            self.assertFalse(any("Isolação entre colunas" in i["aplicacoes"][0] for i in itens_excel))


class PendenciasEdicaoRapidaMaterialTests(TestCase):
    """Testa projeção de `edicao_material`, permissões, fluxos Roebel/Multiespiras/Cavalete, simulação, lote e Excel."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from cadastros.models import (
            BobinaVariacaoEstator,
            Cliente,
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
            OrdemServico,
        )
        from materiais.models import Condutor, Fita, Isolacao, Termorretratil

        self.BobinaVariacaoEstator = BobinaVariacaoEstator
        User = get_user_model()
        self.marcelo_super = User.objects.create_superuser(
            username="marcelo.neto",
            email="marcelo@example.com",
            password="123",
        )
        self.outro_super = User.objects.create_superuser(
            username="outro.super",
            email="outro@example.com",
            password="123",
        )
        self.user_perm_mat = User.objects.create_user(username="editor.mat", password="123")
        self.user_perm_mat.user_permissions.add(
            *Permission.objects.filter(codename__in=["change_material", "change_isolacao"])
        )
        self.user_leitura = User.objects.create_user(username="leitura.calc", password="123")

        self.cliente = Cliente.objects.create(nome="Cliente Edição Rápida")
        self.cond_fundo = Condutor.objects.create(
            codigo_material="COND-ER-F",
            nome="Cobre Fundo ER",
            forma="retangular",
            largura_mm=Decimal("8.0"),
            altura_mm=Decimal("2.0"),
            largura_isolacao_mm=Decimal("8.4"),
            altura_isolacao_mm=Decimal("2.4"),
        )
        self.cond_topo = Condutor.objects.create(
            codigo_material="COND-ER-T",
            nome="Cobre Topo ER",
            forma="retangular",
            largura_mm=Decimal("8.0"),
            altura_mm=Decimal("2.0"),
            largura_isolacao_mm=Decimal("8.4"),
            altura_isolacao_mm=Decimal("2.4"),
        )
        self.iso_princ_fundo = Isolacao.objects.create(
            codigo_material="ISO-ER-PF",
            nome="Mica Fundo Sem Largura",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=None,
            comprimento_rolo_m=Decimal("30"),
        )
        self.iso_princ_topo = Isolacao.objects.create(
            codigo_material="ISO-ER-PT",
            nome="Mica Topo Sem Rolo",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=None,
        )
        self.iso_princ_sim = Isolacao.objects.create(
            codigo_material="ISO-ER-SIM",
            nome="Mica Simulada Sem Largura",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=None,
            comprimento_rolo_m=Decimal("50"),
        )
        self.fita_cond = Fita.objects.create(
            codigo_material="FITA-ER-C",
            nome="Fita Condutiva Sem Rolo",
            finalidades=["condutiva"],
            largura_mm=Decimal("25"),
            comprimento_rolo_m=None,
        )
        self.armalon = Isolacao.objects.create(
            codigo_material="ARM-ER-1",
            nome="Armalon Sem Largura",
            categoria=Isolacao.Categoria.PELICULA_ANTIADERENTE,
            finalidades=["desmolde"],
            largura_mm=None,
            comprimento_rolo_m=Decimal("30"),
        )
        self.termo = Termorretratil.objects.create(
            codigo_material="TERMO-ER-1",
            nome="Termo Sem Rolo",
            diametro_fornecido_mm=Decimal("10"),
            comprimento_rolo_m=None,
        )
        self.iso_transp_sem_esp = Isolacao.objects.create(
            codigo_material="TR-ER-SE",
            nome="Transposição Sem Espessura",
            finalidades=["condutores"],
            espessura_mm=None,
            largura_mm=Decimal("914"),
            comprimento_rolo_m=Decimal("30"),
        )
        self.iso_colunas_sem_larg = Isolacao.objects.create(
            codigo_material="EC-ER-SL",
            nome="Entre Colunas Sem Largura",
            finalidades=["entre_colunas"],
            espessura_mm=Decimal("0.50"),
            largura_mm=None,
            comprimento_rolo_m=None,
        )

        self.iso_colunas_topo = Isolacao.objects.create(
            codigo_material="EC-ER-SLT",
            nome="Entre Colunas Topo Sem Largura",
            finalidades=["entre_colunas"],
            espessura_mm=Decimal("0.50"),
            largura_mm=None,
            comprimento_rolo_m=None,
        )

        # Máquina Roebel com materiais diferentes no fundo e no topo
        self.maq_roebel = Maquina.objects.create(numero_serie="ROEBEL-ER-01", cliente=self.cliente)
        DadosEstator.objects.create(
            maquina=self.maq_roebel,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            numero_barras_fundo=10,
            numero_barras_topo=10,
            barras_topo_fundo_iguais=True,
            condutores_barra_fundo=12,
            condutores_barra_topo=12,
        )
        DadosGeometricosMaquina.objects.create(
            maquina=self.maq_roebel,
            ranhura_b=Decimal("25"),
            ranhura_c=Decimal("120"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=self.maq_roebel,
            fundo_l=Decimal("1000"),
            fundo_a=Decimal("300"),
            fundo_b=Decimal("300"),
            fundo_c=Decimal("80"),
            fundo_d=Decimal("80"),
            barras_topo_fundo_iguais=True,
        )
        self.mat_fundo = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_roebel,
            posicao="fundo",
            condutor=self.cond_fundo,
            isolacao_principal=self.iso_princ_fundo,
            isolacao_entre_colunas=self.iso_colunas_sem_larg,
            fita_condutiva=self.fita_cond,
            isolacao_antiaderente=self.armalon,
            termorretratil=self.termo,
            coeficiente_seguranca_bobinas=Decimal("1.10"),
        )
        self.mat_topo = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_roebel,
            posicao="topo",
            condutor=self.cond_topo,
            isolacao_principal=self.iso_princ_topo,
            isolacao_entre_colunas=self.iso_colunas_topo,
            fita_condutiva=self.fita_cond,
            isolacao_antiaderente=self.armalon,
            termorretratil=self.termo,
            coeficiente_seguranca_bobinas=Decimal("1.10"),
        )
        self.os_roebel = OrdemServico.objects.create(
            numero="OS-ER-ROEBEL",
            nome="Roebel Edição Rápida",
            cliente=self.cliente,
            maquina=self.maq_roebel,
        )

    @staticmethod
    def _contem_chave_recursiva(obj, chave_alvo: str) -> bool:
        if isinstance(obj, dict):
            if chave_alvo in obj:
                return True
            return any(
                PendenciasEdicaoRapidaMaterialTests._contem_chave_recursiva(v, chave_alvo)
                for v in obj.values()
            )
        if isinstance(obj, list):
            return any(
                PendenciasEdicaoRapidaMaterialTests._contem_chave_recursiva(v, chave_alvo)
                for v in obj
            )
        return False

    def test_controle_acesso_projecao_e_nunca_vaza_cadastro_material(self):
        url_api = reverse("calculos:api_compilar")

        # Outros usuários nunca recebem edicao_material nem cadastro_material
        for usuario in (self.outro_super, self.user_perm_mat, self.user_leitura):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                resp = self.client.get(url_api, {"os": self.os_roebel.numero})
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                pendencias = data["calculos"]["pendencias"]
                self.assertGreater(len(pendencias), 0)
                self.assertFalse(any("edicao_material" in p for p in pendencias))
                self.assertFalse(self._contem_chave_recursiva(data, "cadastro_material"))

        # marcelo.neto sem is_superuser também não recebe
        self.marcelo_super.is_superuser = False
        self.marcelo_super.save(update_fields=["is_superuser"])
        self.client.force_login(self.marcelo_super)
        data_sem_super = self.client.get(url_api, {"os": self.os_roebel.numero}).json()
        self.assertFalse(any("edicao_material" in p for p in data_sem_super["calculos"]["pendencias"]))

        # marcelo.neto com is_superuser=True recebe edicao_material nas elegíveis e nunca cadastro_material
        self.marcelo_super.is_superuser = True
        self.marcelo_super.save(update_fields=["is_superuser"])
        self.client.force_login(self.marcelo_super)
        data_ok = self.client.get(url_api, {"os": self.os_roebel.numero}).json()
        self.assertFalse(self._contem_chave_recursiva(data_ok, "cadastro_material"))

        pendencias = data_ok["calculos"]["pendencias"]
        por_chave = {(p["lado"], p["item"]): p for p in pendencias}

        # Fundo vs Topo apontam para seus respectivos materiais distintos (entre colunas)
        p_col_fundo = por_chave[("Barra de Fundo", "Isolação entre colunas")]
        self.assertEqual(p_col_fundo["edicao_material"]["material_id"], self.iso_colunas_sem_larg.pk)
        self.assertEqual(p_col_fundo["edicao_material"]["campos"], ["largura_mm"])

        p_col_topo = por_chave[("Barra de Topo", "Isolação entre colunas")]
        self.assertEqual(p_col_topo["edicao_material"]["material_id"], self.iso_colunas_topo.pk)
        self.assertEqual(p_col_topo["edicao_material"]["campos"], ["largura_mm"])

        # Isolação principal, Fita, Armalon e Termorretrátil também recebem ação
        pendencia_rolo = next(
            p for p in pendencias
            if p["lado"] == "Barra de Topo" and p["item"] == "Isolação Principal"
            and p.get("edicao_material", {}).get("campos") == ["comprimento_rolo_m"]
        )
        self.assertEqual(pendencia_rolo["edicao_material"]["campos"], ["comprimento_rolo_m"])
        self.assertEqual(
            por_chave[("Barra de Fundo", "Fita Condutiva")]["edicao_material"]["campos"],
            ["comprimento_rolo_m"],
        )
        self.assertEqual(
            por_chave[("Barra de Fundo", "Isolação Antiaderente (Armalon)")]["edicao_material"]["campos"],
            ["largura_mm"],
        )
        self.assertEqual(
            por_chave[("Barra de Fundo", "Tubo Termorretrátil")]["edicao_material"]["campos"],
            ["comprimento_rolo_m"],
        )

        # Condutores distintos entre Fundo e Topo também apontam para seus respectivos IDs
        self.cond_fundo.largura_mm = None
        self.cond_fundo.save(update_fields=["largura_mm"])
        self.cond_topo.altura_mm = None
        self.cond_topo.save(update_fields=["altura_mm"])
        data_cond = self.client.get(url_api, {"os": self.os_roebel.numero}).json()
        por_chave_cond = {(p["lado"], p["item"]): p for p in data_cond["calculos"]["pendencias"]}
        self.assertEqual(
            por_chave_cond[("Barra de Fundo", "Peso do Cobre")]["edicao_material"]["material_id"],
            self.cond_fundo.pk,
        )
        self.assertEqual(
            por_chave_cond[("Barra de Fundo", "Peso do Cobre")]["edicao_material"]["campos"],
            ["largura_mm"],
        )
        self.assertEqual(
            por_chave_cond[("Barra de Topo", "Peso do Cobre")]["edicao_material"]["material_id"],
            self.cond_topo.pk,
        )
        self.assertEqual(
            por_chave_cond[("Barra de Topo", "Peso do Cobre")]["edicao_material"]["campos"],
            ["altura_mm"],
        )

        # Material não selecionado (ex.: Fita Semicondutiva) continua informativo sem edicao_material
        p_semi = por_chave[("Barra de Fundo", "Fita Semicondutiva")]
        self.assertNotIn("edicao_material", p_semi)

    def test_roebel_transposicao_espessura_acao_no_aviso_especifico_e_nao_duplicada(self):
        for mat_lado in (self.mat_fundo, self.mat_topo):
            mat_lado.isolacao_condutores = self.iso_transp_sem_esp
            mat_lado.n_transposicao = 20
            mat_lado.comprimento_transposicao_mm = Decimal("40")
            mat_lado.save()

        self.client.force_login(self.marcelo_super)
        resp = self.client.get(reverse("calculos:api_compilar"), {"os": self.os_roebel.numero})
        self.assertEqual(resp.status_code, 200)
        pendencias = resp.json()["calculos"]["pendencias"]

        p_aviso_tr = next(
            p for p in pendencias
            if p["lado"] == "Barra de Fundo" and p["item"] == "Isolação Condutores (Transposição)"
        )
        self.assertEqual(p_aviso_tr["edicao_material"]["material_id"], self.iso_transp_sem_esp.pk)
        self.assertEqual(p_aviso_tr["edicao_material"]["campos"], ["espessura_mm"])

        # Resumo de geometria mantém mensagem sem duplicar a ação de transposição
        p_geom = next(
            p for p in pendencias
            if p["lado"] == "Barra de Fundo" and p["item"] == "Geometria da Barra"
        )
        self.assertNotIn("edicao_material", p_geom)

    def test_nao_elegiveis_corte_inviavel_papel_kg_sintetico_e_forma_incompativel(self):
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada
        from materiais.models import Condutor, Isolacao

        # 1) Condutor sintético (dict) nunca gera referência de cadastro
        calc_sint = BarraRoebelOndulada(
            dados_estator={"numero_barras": 10, "numero_condutores_barra": 10},
            dados_geometricos={"ranhura_b": Decimal("25"), "ranhura_c": Decimal("100")},
            dados_croqui={"L": Decimal("1000"), "A": Decimal("200"), "B": Decimal("200"), "C": 0, "D": 0},
            condutor={"nome": "Feixe manual (sem cobre)", "forma": "retangular"},
        )
        self.assertFalse(any("cadastro_material" in p for p in calc_sint.pendencias))

        # 2) Condutor redondo sem largura_isolacao_mm (geometria exige retangular): fica informativo!
        cond_red = Condutor.objects.create(
            codigo_material="COND-RED-ER",
            nome="Fio Redondo ER",
            forma=Condutor.Forma.REDONDO,
            diametro_mm=Decimal("3.0"),
            diametro_isolacao_mm=Decimal("3.2"),
        )
        self.mat_fundo.condutor = cond_red
        self.mat_fundo.save(update_fields=["condutor"])

        # 3) Rolo já positivo mas estreito para corte de transposição -> sem edicao_material
        iso_estreito = Isolacao.objects.create(
            codigo_material="ISO-EST-ER",
            nome="Transposição Estreita 30mm",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("30"),
            comprimento_rolo_m=Decimal("30"),
        )
        self.mat_topo.isolacao_condutores = iso_estreito
        self.mat_topo.comprimento_transposicao_mm = Decimal("40")
        self.mat_topo.n_transposicao = 20
        self.mat_topo.save()

        # 4) Papel/filme com metros_por_kg dispensa comprimento_rolo_m (sem pendência de rolo)
        papel_kg = Isolacao.objects.create(
            codigo_material="ISO-PF-ER",
            nome="Papel Kg Sem Rolo",
            categoria=Isolacao.Categoria.PAPEL_FILME,
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=Decimal("25"),
            comprimento_rolo_m=None,
            metros_por_kg=Decimal("12"),
        )
        self.mat_topo.isolacao_principal = papel_kg
        self.mat_topo.save(update_fields=["isolacao_principal"])

        self.client.force_login(self.marcelo_super)
        data = self.client.get(reverse("calculos:api_compilar"), {"os": self.os_roebel.numero}).json()
        pendencias = data["calculos"]["pendencias"]

        p_geom_red = next(
            p for p in pendencias
            if p["lado"] == "Barra de Fundo" and p["item"] == "Geometria da Barra / Isolação"
        )
        self.assertNotIn("edicao_material", p_geom_red)

        p_est = next(
            p for p in pendencias
            if p["lado"] == "Barra de Topo" and p["item"] == "Isolação da transposição"
        )
        self.assertIn("Nenhuma peça cabe no corte", p_est["motivo"])
        self.assertNotIn("edicao_material", p_est)

        # Nenhuma pendência de Isolação Principal no Topo (papel em kg dispensa comprimento_rolo_m)
        self.assertFalse(
            any(
                p["lado"] == "Barra de Topo" and p["item"] == "Isolação Principal" and "edicao_material" in p
                for p in pendencias
            )
        )

    def test_fluxo_completo_simulacao_lote_salvar_recalcular_e_excel(self):
        from io import BytesIO
        from openpyxl import load_workbook

        self.client.force_login(self.marcelo_super)
        url_compilar = reverse("calculos:api_compilar")
        url_exportar = reverse("calculos:exportar_materiais")

        # 1) Aplica simulação trocando isolação principal para iso_princ_sim (sem largura) e lote simulado (fundo=6, topo=0)
        r_sim = self.client.post(
            url_compilar,
            data={
                "os": self.os_roebel.numero,
                "iso_principal_id": str(self.iso_princ_sim.pk),
                "lote": {"tipo": "roebel", "fundo": 6, "topo": 0},
            },
            content_type="application/json",
        )
        self.assertEqual(r_sim.status_code, 200)
        dados_antes = r_sim.json()
        self.assertEqual(dados_antes["lote"]["modo"], "simulado")
        self.assertEqual(dados_antes["lote"]["quantidade_aplicada"], 6)
        self.assertIsNone(dados_antes["calculos"]["topo"])

        # Pendência aponta para o material SIMULADO (não para o FK original da máquina)
        pendencias_antes = dados_antes["calculos"]["pendencias"]
        p_sim = next(
            p for p in pendencias_antes
            if p["lado"] == "Barra de Fundo" and p["item"] == "Isolação Principal" and "edicao_material" in p
        )
        acao = p_sim["edicao_material"]
        self.assertEqual(acao["material_id"], self.iso_princ_sim.pk)
        self.assertEqual(acao["campos"], ["largura_mm"])

        # 2) GET na API de completar parâmetros + POST com vírgula
        r_get_mat = self.client.get(acao["url"], {"campos": acao["campos"]})
        self.assertEqual(r_get_mat.status_code, 200)
        campo_info = r_get_mat.json()["campos"][0]
        self.assertEqual(campo_info["nome"], "largura_mm")
        self.assertEqual(campo_info["unidade"], "mm")
        self.assertIsNone(campo_info["valor"])

        r_post_mat = self.client.post(
            acao["url"],
            data={
                "valores": {"largura_mm": "25,5"},
                "valores_esperados": {"largura_mm": campo_info["valor"]},
            },
            content_type="application/json",
        )
        self.assertEqual(r_post_mat.status_code, 200)
        self.iso_princ_sim.refresh_from_db()
        self.iso_princ_fundo.refresh_from_db()
        self.assertEqual(self.iso_princ_sim.largura_mm, Decimal("25.50"))
        # FK original da máquina permanece intocado
        self.assertIsNone(self.iso_princ_fundo.largura_mm)

        # 3) Recálculo apenas via GET preserva simulação ativa e lote simulado, e resolve a pendência
        r_depois = self.client.get(url_compilar, {"os": self.os_roebel.numero, "secao": "fabricacao"})
        self.assertEqual(r_depois.status_code, 200)
        dados_depois = r_depois.json()
        self.assertEqual(dados_depois["simulacao"]["iso_principal_id"], self.iso_princ_sim.pk)
        self.assertEqual(dados_depois["lote"]["modo"], "simulado")
        self.assertEqual(dados_depois["lote"]["quantidade_aplicada"], 6)
        self.assertFalse(
            any(
                p["item"] == "Isolação Principal" and "edicao_material" in p
                for p in dados_depois["calculos"]["pendencias"]
            )
        )


        self.assertGreater(dados_depois["calculos"]["consolidado"]["iso_principal_metros_total"], 0)

        # 4) Excel reflete material completado e lote simulado (6 barras)
        r_xlsx = self.client.get(url_exportar, {"os": self.os_roebel.numero})
        self.assertEqual(r_xlsx.status_code, 200)
        wb = load_workbook(BytesIO(r_xlsx.content))
        ws = wb.active
        nomes_excel = [str(ws.cell(row=r, column=2).value or "") for r in range(5, ws.max_row + 1)]
        self.assertIn("Mica Simulada Sem Largura", nomes_excel)

        # 5) Drawer de materiais continua funcionando normalmente
        r_drawer = self.client.get(reverse("materiais:material_painel", kwargs={"pk": self.iso_princ_sim.pk}))
        self.assertEqual(r_drawer.status_code, 200)

    def test_cavalete_variacoes_mantem_lado_e_resolucao_compartilhada(self):
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
            OrdemServico,
        )
        from materiais.models import Isolacao

        iso_cav = Isolacao.objects.create(
            codigo_material="ISO-CAV-ER",
            nome="Mica Cavalete Sem Largura",
            finalidades=["principal"],
            espessura_mm=Decimal("0.18"),
            largura_mm=None,
            comprimento_rolo_m=Decimal("30"),
        )
        maq = Maquina.objects.create(numero_serie="CAV-ER-01", cliente=self.cliente)
        estator = DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="multiespiras",
            tipo_bobinado="cavalete",
            numero_bobinas=10,
            numero_espiras_por_bobina=2,
            numero_condutores_por_espira=2,
            possui_varios_tamanhos_bobina=True,
        )
        self.BobinaVariacaoEstator.objects.create(
            dados_estator=estator,
            ordem=1,
            passo="1-10",
            quantidade=4,
            parte_reta_mm=Decimal("1000"),
            cabeceira_a_mm=Decimal("1400"),
        )
        self.BobinaVariacaoEstator.objects.create(
            dados_estator=estator,
            ordem=2,
            passo="1-12",
            quantidade=6,
            parte_reta_mm=Decimal("1000"),
            cabeceira_a_mm=Decimal("1600"),
        )
        DadosGeometricosMaquina.objects.create(
            maquina=maq, ranhura_b=Decimal("25"), ranhura_c=Decimal("80")
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq, croqui_k=Decimal("1000"), croqui_j=Decimal("1400"), croqui_l=Decimal("1400")
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="unica",
            condutor=self.cond_fundo,
            isolacao_principal=iso_cav,
        )
        os_cav = OrdemServico.objects.create(
            numero="OS-ER-CAV",
            nome="Cavalete Variações ER",
            cliente=self.cliente,
            maquina=maq,
        )

        self.client.force_login(self.marcelo_super)
        url_api = reverse("calculos:api_compilar")
        dados_antes = self.client.get(url_api, {"os": os_cav.numero}).json()
        pends_iso = [
            p for p in dados_antes["calculos"]["pendencias"]
            if p["item"] == "Isolação Principal" and "edicao_material" in p
        ]
        self.assertEqual(len(pends_iso), 2)
        self.assertEqual({p["lado"] for p in pends_iso}, {"Bobina 1 - Passo 1-10", "Bobina 2 - Passo 1-12"})
        for p in pends_iso:
            self.assertEqual(p["edicao_material"]["material_id"], iso_cav.pk)
            self.assertEqual(p["edicao_material"]["campos"], ["largura_mm"])

        # Completar uma vez resolve as pendências de ambas as variações no recálculo
        acao = pends_iso[0]["edicao_material"]
        r_save = self.client.post(
            acao["url"],
            data={"valores": {"largura_mm": "25"}, "valores_esperados": {"largura_mm": None}},
            content_type="application/json",
        )
        self.assertEqual(r_save.status_code, 200)
        dados_depois = self.client.get(url_api, {"os": os_cav.numero}).json()
        self.assertFalse(
            any(
                p["item"] == "Isolação Principal" and "edicao_material" in p
                for p in dados_depois["calculos"]["pendencias"]
            )
        )


class CompactacaoIsolacaoPrincipalTests(TestCase):
    """Valida compactação de 65% em Resin Rich, VPI/manual, bloqueio de fitas e resina CY."""

    def setUp(self):
        from cadastros.models import (
            BobinaVariacaoEstator,
            Cliente,
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
        )
        from materiais.models import Condutor, Isolacao, ResinaVerniz, TipoFitaIsolante

        self.BobinaVariacaoEstator = BobinaVariacaoEstator
        self.DadosEstator = DadosEstator
        self.DadosGeometricosMaquina = DadosGeometricosMaquina
        self.DadosConstrutivosBobina = DadosConstrutivosBobina
        self.MateriaisBobinagemRoebel = MateriaisBobinagemRoebel
        self.Maquina = Maquina
        self.TipoFitaIsolante = TipoFitaIsolante

        self.cliente = Cliente.objects.create(nome="Cliente Compactação")
        # Condutor com largura_isolacao = 5.5 -> 2 colunas = 11.0 mm; ranhura_b = 18.40, folga = 0.80 -> parede = (18.4 - 0.8 - 11.0) / 2 = 3.30 mm!
        self.condutor = Condutor.objects.create(
            codigo_material="COMP-COND-01",
            nome="Cobre 3.30mm Parede",
            largura_mm=Decimal("5.00"),
            altura_mm=Decimal("2.00"),
            largura_isolacao_mm=Decimal("5.50"),
            altura_isolacao_mm=Decimal("2.50"),
            densidade_kg_m3=Decimal("8900"),
            ativo=True,
        )
        self.fita_prepreg = Isolacao.objects.create(
            codigo_material="COMP-PRE-01",
            nome="Prepreg 0,20mm",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.PREPREG,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("30.00"),
            ativo=True,
        )
        self.fita_mica_seca = Isolacao.objects.create(
            codigo_material="COMP-MS-01",
            nome="Mica Seca 0,20mm",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante=TipoFitaIsolante.MICA_SECA,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("30.00"),
            ativo=True,
        )
        self.fita_sem_class = Isolacao.objects.create(
            codigo_material="COMP-NC-01",
            nome="Fita Sem Classificação 0,20mm",
            categoria=Isolacao.Categoria.FITA_MICA,
            tipo_fita_isolante="",
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("30.00"),
            ativo=True,
        )
        self.resina_consol = ResinaVerniz.objects.create(
            codigo_material="COMP-CONSOL-01",
            nome="Resina Consolidação",
            ativo=True,
        )
        self.resina_impreg = ResinaVerniz.objects.create(
            codigo_material="COMP-CY-01",
            nome="Resina Impregnação CY",
            ativo=True,
        )

    def test_funcao_pura_calculo_camadas_referencia_330mm(self):
        from calculos.calculos.isolacao_principal import calcular_camadas_isolacao_principal

        # Resin Rich (65%): 3,30 / 0,65 = 5,076923... -> 13 camadas -> 5,20 mm nominal -> 3,38 mm final (+0,08 mm)
        res_rr = calcular_camadas_isolacao_principal(
            parede_projeto_mm=Decimal("3.30"),
            espessura_fita_mm=Decimal("0.20"),
            sobreposicao_pct=Decimal("50"),
            material=self.fita_prepreg,
            processo_efetivo_explicito="resin_rich",
        )
        self.assertTrue(res_rr["calculavel"])
        self.assertTrue(res_rr["confirmado"])
        self.assertEqual(res_rr["espessura_por_camada_mm"], Decimal("0.40"))
        self.assertEqual(res_rr["meta_nominal_mm"].quantize(Decimal("0.01")), Decimal("5.08"))
        self.assertEqual(res_rr["n_camadas"], 13)
        self.assertEqual(res_rr["espessura_nominal_aplicada_mm"], Decimal("5.20"))
        self.assertEqual(res_rr["espessura_final_estimada_mm"], Decimal("3.38"))
        self.assertEqual(res_rr["excedente_parede_mm"], Decimal("0.08"))
        self.assertEqual(res_rr["compactacao_texto"], "65%")

        # VPI / Impregnação manual (sem compactação): 3,30 / 0,40 = 8,25 -> 9 camadas -> 3,60 mm final (+0,30 mm)
        for proc in ("vpi", "manual"):
            res_sem = calcular_camadas_isolacao_principal(
                parede_projeto_mm=Decimal("3.30"),
                espessura_fita_mm=Decimal("0.20"),
                sobreposicao_pct=Decimal("50"),
                material=self.fita_mica_seca,
                processo_efetivo_explicito=proc,
            )
            self.assertTrue(res_sem["calculavel"])
            self.assertTrue(res_sem["confirmado"])
            self.assertEqual(res_sem["n_camadas"], 9)
            self.assertEqual(res_sem["espessura_final_estimada_mm"], Decimal("3.60"))
            self.assertEqual(res_sem["excedente_parede_mm"], Decimal("0.30"))
            self.assertEqual(res_sem["compactacao_texto"], "Não aplicável")

    def _criar_roebel(self, serie: str, tensao_v: Decimal | None, processo: str, fita):
        maq = self.Maquina.objects.create(numero_serie=serie, cliente=self.cliente, tensao_v=tensao_v)
        self.DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            barras_topo_fundo_iguais=True,
            numero_barras_fundo=10,
            numero_barras_topo=10,
            condutores_barra_fundo=10,
            condutores_barra_topo=10,
            processo_impregnacao=processo,
        )
        self.DadosGeometricosMaquina.objects.create(
            maquina=maq,
            ranhura_a=Decimal("80"),
            ranhura_b=Decimal("18.40"),
            ranhura_c=Decimal("70"),
            folga_ranhura=Decimal("0.80"),
        )
        self.DadosConstrutivosBobina.objects.create(
            maquina=maq,
            barras_topo_fundo_iguais=True,
            topo_l=Decimal("1000"), topo_a=Decimal("200"), topo_b=Decimal("200"),
            topo_c=Decimal("50"), topo_d=Decimal("50"),
            fundo_l=Decimal("1000"), fundo_a=Decimal("200"), fundo_b=Decimal("200"),
            fundo_c=Decimal("50"), fundo_d=Decimal("50"),
        )
        for pos in ("fundo", "topo"):
            self.MateriaisBobinagemRoebel.objects.create(
                maquina=maq,
                posicao=pos,
                condutor=self.condutor,
                isolacao_principal=fita,
                consolidacao_condutores=self.resina_consol,
                resina_impregnacao=self.resina_impreg,
                sobreposicao_iso_principal=Decimal("50"),
                sobressalente_bobinas=Decimal("0"),
                coeficiente_seguranca_bobinas=Decimal("1.10"),
            )
        return maq

    def test_roebel_resin_rich_vs_vpi_resina_cy_e_bloqueio_incompativel(self):
        from calculos.calculos.compilador import CompiladorCalculos

        # 1. 13.800 V (Resin Rich) com Prepreg: 13 camadas, parede preservada 3,30 mm, resina CY omitida, consolidação mantida
        maq_rr = self._criar_roebel("COMP-RR-13800", Decimal("13800"), "resin_rich", self.fita_prepreg)
        out_rr = CompiladorCalculos(maquina=maq_rr).executar()
        self.assertEqual(out_rr["status"], "ok")
        self.assertEqual(out_rr["fundo"].parede_isolacao_mm, Decimal("3.30"))
        res_iso_rr = out_rr["fundo"].resultado_iso_principal
        self.assertTrue(res_iso_rr["calculavel"])
        self.assertEqual(res_iso_rr["n_camadas"], 13)
        self.assertEqual(res_iso_rr["espessura_final_estimada_mm"], Decimal("3.38"))
        self.assertFalse(res_iso_rr["provisorio"])

        # Resina de impregnação omitida no Resin Rich, sem apagar FK nem tocar consolidação
        self.assertTrue(out_rr["fundo"].resultado_resina_cy["omitido_por_processo"])
        self.assertFalse(out_rr["fundo"].resultado_resina_cy["calculavel"])
        self.assertEqual(out_rr["consolidado"]["resina_cy_kg_total"], Decimal("0"))
        self.assertTrue(out_rr["fundo"].resultado_resina_consolidacao["calculavel"])
        self.assertGreater(out_rr["consolidado"]["resina_consolidacao_kg_total"], Decimal("0"))

        # Memória consolidada mostra compactação 65%
        mem_rr = out_rr["consolidado"]["memorias"]["iso_principal"]
        self.assertTrue(any("65%" in p["substituicao"] or "65%" in p["formula"] for p in mem_rr["passos"]))

        # 2. 6.600 V com VPI e Mica Seca: 9 camadas, compactação Não aplicável, resina CY pendente (não usa 40 g/barra)
        maq_vpi = self._criar_roebel("COMP-VPI-6600", Decimal("6600"), "vpi", self.fita_mica_seca)
        out_vpi = CompiladorCalculos(maquina=maq_vpi).executar()
        res_iso_vpi = out_vpi["fundo"].resultado_iso_principal
        self.assertTrue(res_iso_vpi["calculavel"])
        self.assertEqual(res_iso_vpi["n_camadas"], 9)
        self.assertEqual(res_iso_vpi["espessura_final_estimada_mm"], Decimal("3.60"))
        self.assertEqual(res_iso_vpi["compactacao_texto"], "Não aplicável")
        self.assertTrue(out_vpi["fundo"].resultado_resina_cy["quantidade_pendente"])
        self.assertFalse(out_vpi["fundo"].resultado_resina_cy["calculavel"])
        self.assertEqual(out_vpi["consolidado"]["resina_cy_kg_total"], Decimal("0"))
        self.assertGreater(out_rr["consolidado"]["iso_principal_metros_total"], out_vpi["consolidado"]["iso_principal_metros_total"])

        # 3. Fita incompatível ou não classificada com processo ativo: sem quantitativo confirmado
        for fita_inv, serie in ((self.fita_mica_seca, "COMP-INV-MS"), (self.fita_sem_class, "COMP-INV-NC")):
            maq_inv = self._criar_roebel(serie, Decimal("13800"), "resin_rich", fita_inv)
            out_inv = CompiladorCalculos(maquina=maq_inv).executar()
            self.assertFalse(out_inv["fundo"].resultado_iso_principal["calculavel"])
            self.assertFalse(out_inv["consolidado"]["iso_principal_confirmado"])
            self.assertEqual(out_inv["consolidado"]["iso_principal_metros_total"], Decimal("0"))

        # 4. Máquina legada sem tensão/processo -> cálculo provisório
        maq_leg = self._criar_roebel("COMP-LEG", None, "", self.fita_sem_class)
        out_leg = CompiladorCalculos(maquina=maq_leg).executar()
        self.assertTrue(out_leg["fundo"].resultado_iso_principal["calculavel"])
        self.assertTrue(out_leg["fundo"].resultado_iso_principal["provisorio"])
        self.assertTrue(out_leg["consolidado"]["iso_principal_provisorio"])

    def test_multiespiras_cavalete_e_excel_paridade(self):
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import gerar_lista_materiais_excel
        from openpyxl import load_workbook
        from io import BytesIO

        # Multiespiras (Cavalete com 2 variações) em 13.800 V -> Resin Rich (13 camadas em cada variação)
        # Condutor com largura_isolacao = 5.50, 2 cond/espira em 1 coluna -> feixe = 11.0 mm -> parede = 3.30 mm
        maq_cav = self.Maquina.objects.create(
            numero_serie="COMP-CAV-13800", cliente=self.cliente, tensao_v=Decimal("13800")
        )
        est = self.DadosEstator.objects.create(
            maquina=maq_cav,
            tipo_bobina="multiespiras",
            tipo_bobinado="cavalete",
            numero_bobinas=6,
            numero_espiras_por_bobina=2,
            numero_condutores_por_espira=2,
            possui_varios_tamanhos_bobina=True,
            processo_impregnacao="resin_rich",
        )
        self.BobinaVariacaoEstator.objects.create(
            dados_estator=est, ordem=1, passo="1-10", quantidade=2,
            parte_reta_mm=Decimal("1000"), cabeceira_a_mm=Decimal("1400"),
        )
        self.BobinaVariacaoEstator.objects.create(
            dados_estator=est, ordem=2, passo="1-12", quantidade=4,
            parte_reta_mm=Decimal("1000"), cabeceira_a_mm=Decimal("1600"),
        )
        self.DadosGeometricosMaquina.objects.create(
            maquina=maq_cav, ranhura_a=Decimal("80"), ranhura_b=Decimal("18.40"),
            ranhura_c=Decimal("70"), folga_ranhura=Decimal("0.80"),
        )
        self.DadosConstrutivosBobina.objects.create(
            maquina=maq_cav, croqui_k=Decimal("1000"), croqui_j=Decimal("1400"), croqui_l=Decimal("1400")
        )
        self.MateriaisBobinagemRoebel.objects.create(
            maquina=maq_cav,
            posicao="unica",
            condutor=self.condutor,
            isolacao_principal=self.fita_prepreg,
            consolidacao_condutores=self.resina_consol,
            resina_impregnacao=self.resina_impreg,
            sobreposicao_iso_principal=Decimal("50"),
            sobressalente_bobinas=Decimal("0"),
            coeficiente_seguranca_bobinas=Decimal("1.10"),
        )

        out = CompiladorCalculos(maquina=maq_cav).executar()
        self.assertEqual(out["status"], "ok")
        self.assertEqual(len(out["resultados_por_variacao"]), 2)
        for var in out["resultados_por_variacao"]:
            self.assertEqual(var["dados"]["resultado_iso_principal"]["n_camadas"], 13)
            self.assertTrue(var["dados"]["resultado_resina_cy"]["omitido_por_processo"])

        # Cada tamanho deve usar seu próprio comprimento de cabeceira.
        self.MateriaisBobinagemRoebel.objects.filter(maquina=maq_cav).update(
            isolacao_principal_cabeceira=self.fita_mica_seca,
        )
        out = CompiladorCalculos(maquina=maq_cav).executar()
        resultados_cab = [
            var["dados"]["resultado_iso_principal_cabeceira"]
            for var in out["resultados_por_variacao"]
        ]
        self.assertTrue(all(res["n_camadas"] == 9 for res in resultados_cab))
        self.assertLess(resultados_cab[0]["metros_barra"], resultados_cab[1]["metros_barra"])
        self.assertEqual(
            out["consolidado"]["iso_principal_cabeceira_metros_total"],
            sum(res["metros_total"] for res in resultados_cab),
        )

        # Excel omite Resina de impregnação no Resin Rich e inclui os dois trechos.
        from calculos.views import _para_json

        xlsx_bytes = gerar_lista_materiais_excel(_para_json(out), "OS-COMP-CAV")
        wb = load_workbook(BytesIO(xlsx_bytes))
        ws = wb.active
        textos = " | ".join(
            str(cell) for row in ws.iter_rows(values_only=True) for cell in row if cell is not None
        )
        self.assertIn("Isolação principal — Parte reta", textos)
        self.assertIn("Isolação principal — Cabeceiras", textos)
        self.assertIn("Resina para consolidação", textos)
        self.assertNotIn("Resina de impregnação", textos)

    def test_isolacao_propria_das_cabeceiras_roebel_por_classificacao(self):
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import coletar_itens_lista_materiais
        from calculos.views import _para_json

        cenarios = (
            ("resin_rich", "13800", self.fita_prepreg, self.fita_mica_seca, 13, 9),
            ("vpi", "6600", self.fita_mica_seca, self.fita_prepreg, 9, 13),
        )
        for processo, tensao, fita_reta, fita_cab, camadas_reta, camadas_cab in cenarios:
            with self.subTest(processo=processo):
                maq = self._criar_roebel(f"COMP-CAB-{processo}", Decimal(tensao), processo, fita_reta)
                materiais = self.MateriaisBobinagemRoebel.objects.filter(maquina=maq)
                original = CompiladorCalculos(maquina=maq).executar()["fundo"]
                materiais.update(isolacao_principal_cabeceira=fita_reta)
                compartilhado = CompiladorCalculos(maquina=maq).executar()["fundo"]
                self.assertIsNone(compartilhado.resultado_iso_principal_cabeceira)
                self.assertEqual(compartilhado.resultado_iso_principal, original.resultado_iso_principal)

                materiais.update(isolacao_principal_cabeceira=fita_cab)
                calculos = CompiladorCalculos(maquina=maq).executar()
                barra = calculos["fundo"]
                reta = barra.resultado_iso_principal
                cabeceiras = barra.resultado_iso_principal_cabeceira
                self.assertEqual(reta["n_camadas"], camadas_reta)
                self.assertEqual(cabeceiras["n_camadas"], camadas_cab)
                self.assertTrue(cabeceiras["confirmado"])
                passos = cabeceiras["memoria_calculo"]["passos"]
                self.assertEqual(any("÷ 0,65" in passo["formula"] for passo in passos), camadas_cab == 13)
                self.assertEqual(cabeceiras["material"], fita_cab)
                self.assertEqual(reta["base_calculo"]["trechos"], [{
                    "comprimento_mm": Decimal("1000"), "perimetro_mm": barra.perimetro_med_reta_mm,
                }])
                self.assertEqual(cabeceiras["base_calculo"]["trechos"], [{
                    "comprimento_mm": Decimal("400"), "perimetro_mm": barra.perimetro_med_cabeceira_mm,
                }])
                self.assertEqual(
                    cabeceiras["metros_barra"],
                    Decimal("400") / Decimal("12.5") * barra.perimetro_med_cabeceira_mm * camadas_cab / 1000,
                )
                itens = coletar_itens_lista_materiais(_para_json(calculos))
                for trecho, fita in (("Parte reta", fita_reta), ("Cabeceiras", fita_cab)):
                    item = next(i for i in itens if i["aplicacoes"] == [f"Isolação principal — {trecho}"])
                    self.assertEqual(item["material"], fita.nome)

        materiais.update(isolacao_principal_cabeceira=self.fita_sem_class)
        calculos = CompiladorCalculos(maquina=maq).executar()
        cab = calculos["fundo"].resultado_iso_principal_cabeceira
        self.assertTrue(cab["provisorio"])
        self.assertFalse(cab["confirmado"])
        itens = coletar_itens_lista_materiais(_para_json(calculos))
        self.assertTrue(any("Cabeceiras (quantitativo provisório)" in " ".join(i["aplicacoes"]) for i in itens))

    def test_resina_cy_legada_provisoria_e_mistura_invalida_ou_volume_sem_densidade_em_calculos_e_excel(self):
        from calculos.calculos.compilador import CompiladorCalculos
        from calculos.services.lista_materiais_excel import coletar_itens_lista_materiais
        from calculos.views import _para_json
        from materiais.models import ComponenteMistura, Isolacao, ResinaVerniz, TipoFitaIsolante

        # 1. Máquina legada sem processo -> resina_cy fica provisório (confirmado=False) e consolidação segue confirmada
        maq_leg = self._criar_roebel("COMP-LEG-CY", None, "", self.fita_sem_class)
        out_leg = CompiladorCalculos(maquina=maq_leg).executar()
        res_cy_leg = out_leg["fundo"].resultado_resina_cy
        self.assertTrue(res_cy_leg["calculavel"])
        self.assertTrue(res_cy_leg["provisorio"])
        self.assertFalse(res_cy_leg["confirmado"])
        self.assertEqual(res_cy_leg["situacao_tecnica"], "provisorio")
        self.assertTrue(out_leg["fundo"].resultado_resina_consolidacao["confirmado"])

        itens_leg = coletar_itens_lista_materiais(_para_json(out_leg))
        linhas_cy = [i for i in itens_leg if "Resina de impregnação" in " ".join(i["aplicacoes"])]
        self.assertEqual(len(linhas_cy), 1)
        self.assertTrue(linhas_cy[0]["provisorio"])
        self.assertIn("quantitativo provisório", " ".join(linhas_cy[0]["aplicacoes"]))

        # 2. Mistura em volume sem densidade em resina de consolidação: preserva kg_total, mas NÃO gera componentes no Excel
        comp_a = ResinaVerniz.objects.create(
            codigo_material="COMP-VOL-A", nome="Comp Vol A",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
            densidade_kg_m3=Decimal("1200"), ativo=True,
        )
        comp_b = ResinaVerniz.objects.create(
            codigo_material="COMP-VOL-B", nome="Comp Vol B",
            sistema_componentes=ResinaVerniz.SistemaComponentes.PARTE_SISTEMA,
            densidade_kg_m3=None, ativo=True,
        )
        ComponenteMistura.objects.create(
            sistema=self.resina_consol, componente=comp_a, papel="base_a",
            proporcao=Decimal("2"), tipo_proporcao="volume",
        )
        ComponenteMistura.objects.create(
            sistema=self.resina_consol, componente=comp_b, papel="endurecedor_b",
            proporcao=Decimal("1"), tipo_proporcao="volume",
        )
        maq_vol = self._criar_roebel("COMP-VOL-PEND", Decimal("13800"), "resin_rich", self.fita_prepreg)
        out_vol = CompiladorCalculos(maquina=maq_vol).executar()
        res_cons = out_vol["fundo"].resultado_resina_consolidacao
        self.assertTrue(res_cons["calculavel"])
        self.assertGreater(res_cons["kg_total"], Decimal("0"))
        self.assertTrue(res_cons["componentes_pendentes"])
        self.assertEqual(res_cons["componentes"], [])
        itens_vol = coletar_itens_lista_materiais(_para_json(out_vol))
        nomes_vol = {i["material"] for i in itens_vol}
        self.assertNotIn("Comp Vol A", nomes_vol)
        self.assertNotIn("Comp Vol B", nomes_vol)
        self.assertTrue(any("componentes pendentes" in " ".join(i["aplicacoes"]) for i in itens_vol))

        # 3. Valor legado de tipo_fita_isolante em isolante fora de mica é ignorado no cálculo de camadas
        manta_leg = Isolacao.objects.create(
            codigo_material="COMP-MANTA-LEG",
            nome="Manta Antiaderente Legada",
            categoria=Isolacao.Categoria.PELICULA_ANTIADERENTE,
            espessura_mm=Decimal("0.20"),
            largura_mm=Decimal("25"),
            ativo=True,
        )
        Isolacao.objects.filter(pk=manta_leg.pk).update(tipo_fita_isolante=TipoFitaIsolante.PREPREG)
        manta_leg.refresh_from_db()
        from calculos.calculos.isolacao_principal import calcular_camadas_isolacao_principal
        res_cam = calcular_camadas_isolacao_principal(
            parede_projeto_mm=Decimal("3.30"),
            espessura_fita_mm=Decimal("0.20"),
            sobreposicao_pct=Decimal("50"),
            material=manta_leg,
            processo_efetivo_explicito="resin_rich",
        )
        self.assertFalse(res_cam["calculavel"])
        self.assertEqual(res_cam["situacao_tecnica"], "indisponivel")
